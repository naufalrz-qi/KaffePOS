"""Proses event outbox dari HP (desain §5).

Setiap event idempotent lewat kunci entitasnya. Penjualan tidak pernah ditolak karena aturan bisnis:
`Reject` hanya untuk data rusak/akses salah, `Retry` untuk ketergantungan yang belum diterima. Error lain juga
dibalas "retry": data tetap di HP dan event lain di batch yang sama tetap jalan.
"""
import logging
from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError as Refused
from django.db import transaction
from django.utils import timezone
from pydantic import AfterValidator, AwareDatetime, BaseModel, BeforeValidator, Field, StringConstraints, ValidationError

from catalog.models import Product
from core.audit import record, rupiah
from core.models import AuditLog, User, token_hash
from core.text import clip
from finance.models import ExpenseCategory
from loyalty import members, stamps
from loyalty.models import CardActivation
from sales.models import CashMovement, Payment, Sale, SaleItem, SaleItemModifier, Shift
from sales.shifts import expected_cash, recount, void_sale
from sales.totals import compute_totals
from stock import selling, warehouse
from stock.forms import MAX_BOTTLES
from stock.models import Item, StockDoc

logger = logging.getLogger(__name__)


class Retry(Exception):
    pass


class Reject(Exception):
    pass


def text(limit: int):
    """Teks dari HP dipotong, tidak ditolak: batas di HP menghitung satu emoji sebagai 1 karakter, kolomnya tidak."""
    return Annotated[str, AfterValidator(lambda s: clip(s, limit))]


# Data ukur (PRD K-30). Nilai yang tidak masuk akal, mis. durasi minus karena jam HP berubah, dibuang;
# event-nya tetap diterima. Versi app lama tidak mengirimnya.
Metric = Annotated[int | None, BeforeValidator(lambda v: v if type(v) is int and 0 <= v < 2**31 else None)]


def uuid_or_none(value):
    try:
        return UUID(str(value))
    except ValueError:
        return None


def local_time(dt: datetime, tz: str) -> datetime:
    return dt.astimezone(ZoneInfo(tz))


def staff_for(device, staff_id):
    staff = User.objects.filter(pk=staff_id, tenant_id=device.tenant_id).first()
    if staff is None:
        raise Reject("unknown_staff")
    return staff


def approver_for(device, user_id):
    """Penyetuju bersifat opsional: tidak dikenal -> None (tidak menolak transaksi)."""
    if not user_id:
        return None
    return User.objects.filter(pk=user_id, tenant_id=device.tenant_id).first()


def shift_for(device, shift_id):
    shift = Shift.objects.filter(pk=shift_id).first()
    if shift is None:
        raise Retry("shift_unknown")
    if shift.device_id != device.id:
        raise Reject("forbidden")
    return shift


class ShiftOpened(BaseModel):
    shift_id: UUID
    staff_id: UUID
    opened_at: AwareDatetime
    opening_cash: int = Field(ge=0)


def shift_opened(device, data):
    d = ShiftOpened.model_validate(data)
    if Shift.objects.filter(pk=d.shift_id).exists():
        return "duplicate"
    Shift.objects.create(id=d.shift_id, outlet_id=device.outlet_id, device=device,
                         staff=staff_for(device, d.staff_id), opened_at=d.opened_at,
                         opening_cash=d.opening_cash,
                         business_date=local_time(d.opened_at, device.outlet.timezone).date())
    return "ok"


class CashMoved(BaseModel):
    id: UUID
    shift_id: UUID
    staff_id: UUID
    at: AwareDatetime
    direction: Literal["IN", "OUT"]
    amount: int = Field(gt=0)
    note: text(120) = ""
    # Yang rusak dianggap kosong, tidak ditolak: uangnya sudah keluar.
    purpose: Annotated[str, BeforeValidator(lambda v: v if isinstance(v, str) else "")] = ""
    category_id: Annotated[UUID | None, BeforeValidator(uuid_or_none)] = None


def cash_moved(device, data):
    d = CashMoved.model_validate(data)
    if CashMovement.objects.filter(pk=d.id).exists():
        return "duplicate"
    shift = shift_for(device, d.shift_id)
    purpose, category = d.purpose if d.direction == "OUT" else "", None
    if purpose == "EXPENSE":
        # Yang bukan untuk kasir, mis. gaji, dari HP yang daftarnya masih lama: owner yang memilih. Yang baru dinonaktifkan tetap berlaku.
        category = ExpenseCategory.objects.filter(pk=d.category_id, for_cashier=True).first()
    if not category and purpose not in ("DEPOSIT", "PURCHASE"):
        purpose = ""  # tidak dikenal: uangnya sudah keluar, jadi tetap dicatat dan owner yang memilih jenisnya
    CashMovement.objects.create(id=d.id, shift=shift, staff=staff_for(device, d.staff_id), at=d.at, direction=d.direction,
                                amount=d.amount, note=d.note, purpose=purpose, category=category)
    recount(shift)
    return "ok"


class ShiftClosed(BaseModel):
    shift_id: UUID
    staff_id: UUID
    closed_at: AwareDatetime
    counted_cash: int = Field(ge=0)
    sales_count: Metric = None
    sales_total: Metric = None


def shift_closed(device, data):
    d = ShiftClosed.model_validate(data)
    shift = shift_for(device, d.shift_id)
    if shift.closed_at:
        return "duplicate"
    shift.closed_at, shift.closed_by, shift.counted_cash = d.closed_at, staff_for(device, d.staff_id), d.counted_cash
    shift.reported_count, shift.reported_total = d.sales_count, d.sales_total
    shift.expected_cash = expected_cash(shift)
    shift.save(update_fields=["closed_at", "closed_by", "counted_cash", "reported_count", "reported_total",
                              "expected_cash"])
    return "ok"


class ModifierIn(BaseModel):
    option_id: UUID
    group_name: text(40)
    name: text(40)
    price_delta: int = Field(ge=0)


class ItemIn(BaseModel):
    id: UUID
    product_id: UUID
    name: text(80)
    category_name: text(60) = ""
    qty: int = Field(gt=0)
    unit_price: int = Field(ge=0)  # item reward dikirim dengan unit_price 0
    discount: int = Field(0, ge=0)
    earns_stamp: bool = False
    is_reward: bool = False
    note: text(120) = ""
    modifiers: list[ModifierIn] = []


class PaymentIn(BaseModel):
    id: UUID
    method: Literal["CASH", "QRIS", "TRANSFER", "EWALLET"]
    amount: int = Field(ge=0)
    tendered: int | None = Field(None, ge=0)
    change: int | None = Field(None, ge=0)
    reference: text(60) | None = None


class PricingIn(BaseModel):
    tax_enabled: bool
    tax_rate_bp: int = Field(ge=0, le=10000)
    tax_inclusive: bool
    rounding_unit: Literal[0, 100, 500, 1000]


class MemberRefIn(BaseModel):
    code: text(40) | None = None
    phone: text(40) | None = None


class SaleCompleted(BaseModel):
    sale_id: UUID
    shift_id: UUID
    staff_id: UUID
    receipt_no: text(40)
    created_at: AwareDatetime
    customer_label: text(40) = ""
    member: MemberRefIn | None = None
    pricing: PricingIn
    items: list[ItemIn] = Field(min_length=1)
    order_discount: int = Field(0, ge=0)
    discount_reason: text(120) | None = None
    discount_approved_by_id: UUID | None = None
    subtotal: int
    tax_total: int
    rounding: int
    total: int
    payments: list[PaymentIn] = Field(min_length=1)
    duration_s: Metric = None
    online: bool | None = None


def sale_completed(device, data):
    d = SaleCompleted.model_validate(data)
    if Sale.objects.filter(pk=d.sale_id).exists():
        return "duplicate"
    shift = shift_for(device, d.shift_id)
    calc = compute_totals([i.model_dump() for i in d.items], d.order_discount, **d.pricing.model_dump())
    flags = []
    if calc != {"subtotal": d.subtotal, "tax_total": d.tax_total, "rounding": d.rounding, "total": d.total}:
        flags.append("total_mismatch")
    if Sale.objects.filter(receipt_no=d.receipt_no).exists():
        flags.append("duplicate_receipt_no")
    if d.created_at > timezone.now() + timedelta(minutes=5):
        flags.append("clock_ahead")
    staff = staff_for(device, d.staff_id)
    approver = approver_for(device, d.discount_approved_by_id)
    if d.discount_approved_by_id and approver is None:
        flags.append("unknown_approver")  # metadata sekunder: penjualan tetap diterima
    member = members.find(d.member.code, d.member.phone) if d.member else None
    if d.member and member is None:
        flags.append("member_unknown")
    sale = Sale.objects.create(
        id=d.sale_id, outlet=device.outlet, device=device, shift=shift,
        staff=staff, discount_approved_by=approver, receipt_no=d.receipt_no, created_at=d.created_at,
        business_date=shift.business_date,
        local_hour=local_time(d.created_at, device.outlet.timezone).hour,
        customer_label=d.customer_label, member=member,
        # No HP yang tidak terdaftar tidak punya persetujuan, jadi tidak disimpan utuh (PRD K-22).
        member_ref=(d.member.code or members.mask(d.member.phone or "")) if d.member and not member else "",
        subtotal=d.subtotal, discount_total=sum(i.discount for i in d.items) + d.order_discount,
        discount_reason=d.discount_reason or "", tax_total=d.tax_total, rounding=d.rounding,
        total=d.total, flags=",".join(flags), duration_s=d.duration_s, online=d.online, **d.pricing.model_dump())
    for i in d.items:
        modifiers_total = sum(m.price_delta for m in i.modifiers)
        item = SaleItem.objects.create(
            id=i.id, sale=sale, product_id=i.product_id, name=i.name, category_name=i.category_name,
            qty=i.qty, unit_price=i.unit_price, modifiers_total=modifiers_total, discount=i.discount,
            line_total=(i.unit_price + modifiers_total) * i.qty - i.discount,
            is_reward=i.is_reward, earns_stamp=i.earns_stamp, note=i.note)
        for m in i.modifiers:
            SaleItemModifier.objects.create(sale_item=item, option_id=m.option_id, group_name=m.group_name,
                                            name=m.name, price_delta=m.price_delta)
    for p in d.payments:
        Payment.objects.create(id=p.id, sale=sale, method=p.method, amount=p.amount, tendered=p.tendered,
                               change_amount=p.change, reference=p.reference or "")
    recount(shift)
    extra = stamps.settle(sale, d.items)
    if extra:
        sale.add_flags(*extra)
    selling.sell(sale)
    if sale.discount_total > 0:
        approved = f", disetujui {approver.display_name}" if approver else ""
        record(AuditLog.Action.DISCOUNT, sale, actor=staff, device=device,
               detail=f"{sale.receipt_no}: diskon {rupiah(sale.discount_total)} ({sale.discount_reason or '-'}){approved}")
    return "ok"


class SaleVoided(BaseModel):
    sale_id: UUID
    staff_id: UUID
    approved_by_id: UUID | None = None
    voided_at: AwareDatetime
    reason: text(120) = Field(min_length=1)


def sale_voided(device, data):
    d = SaleVoided.model_validate(data)
    sale = Sale.objects.filter(pk=d.sale_id).first()
    if sale is None:
        raise Retry("sale_unknown")
    if sale.device_id != device.id:
        raise Reject("forbidden")
    approver = approver_for(device, d.approved_by_id)
    if not void_sale(sale, by=staff_for(device, d.staff_id), at=d.voided_at, reason=d.reason, approver=approver,
                     device=device):
        return "duplicate"
    if d.approved_by_id and approver is None:
        sale.add_flags("unknown_approver")
    return "ok"


class BottlesIn(BaseModel):
    product_id: UUID
    qty: int = Field(gt=0, le=MAX_BOTTLES)


class StockWasted(BaseModel):
    id: UUID
    shift_id: UUID
    staff_id: UUID
    at: AwareDatetime
    note: text(200) = Field(pattern=r"\S")  # spasi saja bukan alasan
    lines: list[BottlesIn] = Field(min_length=1)


class CountedIn(BottlesIn):
    qty: int = Field(ge=0, le=MAX_BOTTLES)


class StockCounted(StockWasted):
    note: text(200) = ""
    lines: list[CountedIn] = Field(min_length=1)


def _stock_doc(device, d, kind, save):
    """Catatan stok dari kasir di outlet HP-nya. Menu yang stoknya sudah dimatikan owner dilewati."""
    if StockDoc.objects.filter(pk=d.id).exists():
        return "duplicate"
    shift = shift_for(device, d.shift_id)
    menus = Product.objects.filter(track_stock=True).defer("photo").in_bulk([line.product_id for line in d.lines])
    lines = [(Item.bottle(menus[line.product_id], shift.outlet), line.qty) for line in d.lines if line.product_id in menus]
    if lines:
        # Jam HP yang terlalu cepat tidak boleh menaruh kejadian ini sesudah hitungan yang belum dilakukan
        doc = StockDoc(id=d.id, kind=kind, outlet=shift.outlet, business_date=shift.business_date, at=min(d.at, timezone.now()),
                       actor=staff_for(device, d.staff_id), device=device, note=d.note)
        try:
            save(doc, lines)
        except Refused as e:  # angkanya melewati batas buku stok, jadi mengirim ulang tidak akan pernah berhasil
            raise Reject(f"stock_refused: {e.messages[0]}")
    return "ok"


def stock_wasted(device, data):
    return _stock_doc(device, StockWasted.model_validate(data), StockDoc.Kind.WASTE, warehouse.waste)


def _count(doc, lines):
    """Botol yang HPP-nya sama sekali belum diketahui dilewati, karena mencatatnya akan membuat HPP-nya nol."""
    priced = [(item, qty, None if item.unit_cost is not None else warehouse.guess(item.product)) for item, qty in lines]
    warehouse.count(doc, [line for line in priced if line[0].unit_cost is not None or line[2] is not None])


def stock_counted(device, data):
    return _stock_doc(device, StockCounted.model_validate(data), StockDoc.Kind.COUNT, _count)


class MemberRegistered(BaseModel):
    phone: str
    username: Annotated[text(30), StringConstraints(strip_whitespace=True, min_length=1)]
    registered_at: AwareDatetime
    consent_version: str = Field(min_length=1, max_length=20)  # versi teks yang dibacakan kasir
    activation_token: str = Field(min_length=32, max_length=100)


def member_registered(device, data):
    d = MemberRegistered.model_validate(data)
    phone = members.normalize_phone(d.phone)
    if phone is None:
        raise Reject("invalid_payload: phone")
    if CardActivation.objects.filter(token_hash=token_hash(d.activation_token)).exists():
        return "duplicate"
    members.register(phone=phone, username=d.username, at=d.registered_at, consent_version=d.consent_version,
                     token=d.activation_token)
    return "ok"


class CardIssued(BaseModel):
    member_code: str
    staff_id: UUID
    issued_at: AwareDatetime
    activation_token: str = Field(min_length=32, max_length=100)


def card_issued(device, data):
    d = CardIssued.model_validate(data)
    if CardActivation.objects.filter(token_hash=token_hash(d.activation_token)).exists():
        return "duplicate"
    member = members.find(code=d.member_code)
    if member is None:
        raise Reject("member_unknown")
    members.issue_card(member, d.activation_token, CardActivation.Source.POS)
    record(AuditLog.Action.CARD_ISSUE, member, member.code, actor=staff_for(device, d.staff_id), device=device)
    return "ok"


class RedeemCancelled(BaseModel):
    sale_id: UUID


def redeem_cancelled(device, data):
    """Stamp sudah dipotong, tapi transaksinya tidak jadi. Tanpa event ini baru kembali 7 hari lagi (daily_jobs)."""
    d = RedeemCancelled.model_validate(data)
    if not Sale.objects.filter(pk=d.sale_id).exists():
        stamps.reverse(stamps.Kind.REDEEM, d.sale_id, "Transaksi tidak jadi")
    return "ok"


MOVES_STOCK = {"sale.completed", "sale.voided", "stock.wasted", "stock.counted"}
HANDLERS = {
    "shift.opened": shift_opened,
    "cash.moved": cash_moved,
    "sale.completed": sale_completed,
    "sale.voided": sale_voided,
    "shift.closed": shift_closed,
    "member.registered": member_registered,
    "card.issued": card_issued,
    "redeem.cancelled": redeem_cancelled,
    "stock.wasted": stock_wasted,
    "stock.counted": stock_counted,
}


def process_event(device, event_id, type_, data) -> dict:
    result = {"id": str(event_id)}
    try:
        if type_ not in HANDLERS:
            raise Reject(f"unknown_type: {type_}")
        with transaction.atomic():  # savepoint per event: satu event gagal tidak membatalkan event lain
            return result | {"status": HANDLERS[type_](device, data)}
    except Retry as e:
        return result | {"status": "retry", "reason": str(e)}
    except (Reject, ValidationError) as e:
        reason = str(e) if isinstance(e, Reject) else "invalid_payload: " + ".".join(str(p) for p in e.errors()[0]["loc"])
        logger.error("Event %r %s ditolak: %r", type_, event_id, reason)  # tidak wajar, dan tidak akan masuk laporan
        return result | {"status": "rejected", "reason": reason}
    except Exception:  # termasuk event sama yang sedang diproses request lain: belum tentu tersimpan, jadi bukan "duplicate"
        if transaction.get_rollback():  # database membatalkan seluruh push (mis. deadlock): event sebelumnya ikut hilang
            raise
        logger.exception("Event %s %s gagal disimpan", type_, event_id)
        return result | {"status": "retry", "reason": "server_error"}
