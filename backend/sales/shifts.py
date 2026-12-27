"""Kas shift & void (desain §7.5). Dipakai event dari HP (api/push.py) dan void owner di dashboard (PRD W-07)."""
from django.db.models import Sum

from core.audit import record, rupiah
from core.models import AuditLog
from loyalty import stamps
from stock import selling
from stock.models import StockBook

from .models import Payment, Sale, Shift


def expected_cash(shift) -> int:
    """Modal + tunai dari penjualan yang tidak di-void + kas masuk − kas keluar."""
    cash_sales = (Payment.objects
                  .filter(sale__shift=shift, sale__status=Sale.Status.COMPLETED, method=Payment.Method.CASH)
                  .aggregate(total=Sum("amount"))["total"] or 0)
    moves = dict(shift.cash_movements.values_list("direction").annotate(total=Sum("amount")))
    return shift.opening_cash + cash_sales + moves.get("IN", 0) - moves.get("OUT", 0)


def recount(shift):
    """Shift yang sudah ditutup dihitung ulang saat datanya berubah: void dari dashboard, atau event yang terlambat."""
    if shift.closed_at:
        row = Shift.objects.filter(pk=shift.pk)
        row.update(expected_cash=None)  # mengunci barisnya sampai commit: dua void bersamaan tidak saling menimpa
        row.update(expected_cash=expected_cash(shift))


def void_sale(sale, *, by, at, reason, approver=None, device=None) -> bool:
    """False jika penjualan itu sudah di-void. `device` kosong = void dari dashboard."""
    StockBook.lock()  # sebelum baris penjualannya, urutannya sama dengan push dari HP
    changed = Sale.objects.filter(pk=sale.pk, status=Sale.Status.COMPLETED).update(
        status=Sale.Status.VOIDED, voided_at=at, voided_by=by, void_reason=reason, void_approved_by=approver,
        voided_on_dashboard=device is None)
    if not changed:
        return False
    recount(sale.shift)
    stamps.void(sale)
    selling.unsell(sale, by, at)
    approved = f", disetujui {approver.display_name}" if approver else ""
    record(AuditLog.Action.VOID, sale, actor=by, device=device,
           detail=f"{sale.receipt_no}: {rupiah(sale.total)} ({reason}){approved}")
    return True
