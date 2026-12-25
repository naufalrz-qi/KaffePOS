"""Hitungan stamp (desain §7.3). Semua perubahan saldo lewat post(), setelah lock()."""
import uuid

from django.db.models import F, Sum
from django.utils import timezone

from .models import Member, StampLedger, StampRule

Kind = StampLedger.Kind


class RedeemError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


def lock(member_id):
    """Kunci baris member sampai commit (portabel, tanpa select_for_update), lalu baca saldo terbarunya."""
    Member.objects.filter(pk=member_id).update(stamp_balance=F("stamp_balance"))
    return Member.objects.get(pk=member_id)


def post(member, kind, qty, *, ref=None, business_date=None, **extra):
    entry = StampLedger.objects.create(member=member, kind=kind, qty=qty, ref=ref or f"{kind}:{uuid.uuid4()}",
                                       business_date=business_date or timezone.localdate(), **extra)
    Member.objects.filter(pk=member.pk).update(stamp_balance=F("stamp_balance") + qty)
    return entry


def entry_for(kind, sale_id):
    return StampLedger.objects.filter(ref=f"{kind}:{sale_id}").select_related("member").first()


def settle(sale, items):
    """Dipanggil sekali saat penjualan diterima: cocokkan reward, beri stamp. Mengembalikan flag tambahan."""
    flags = []
    rewards = sum(i.qty for i in items if i.is_reward)
    redeem = entry_for(Kind.REDEEM, sale.pk)
    if rewards and not (rewards == 1 and redeem and redeem.member_id == sale.member_id
                        and not entry_for(Kind.REVERSE_REDEEM, sale.pk)):
        flags.append("reward_unverified")
    elif redeem and not rewards:  # stamp sudah dipotong, tapi kasir akhirnya menjual tanpa reward
        reverse(Kind.REDEEM, sale.pk, "Transaksi tanpa reward")
    if sale.member_id:
        sale.stamps_earned = _earn(sale, sum(i.qty for i in items if i.earns_stamp and not i.is_reward))
        sale.save(update_fields=["stamps_earned"])
    return flags


def _earn(sale, eligible) -> int:
    member = lock(sale.member_id)
    seen = min(sale.created_at, timezone.now())  # jam HP bisa di depan
    if seen > member.last_activity_at:
        Member.objects.filter(pk=member.pk).update(last_activity_at=seen)
    rule = StampRule.at(sale.created_at)
    if rule is None or member.is_blocked:
        return 0
    # Transaksi yang di-void mengembalikan jatah hari itu.
    today = (StampLedger.objects.filter(member=member, business_date=sale.business_date,
                                        kind__in=(Kind.EARN, Kind.REVERSE_EARN)).aggregate(n=Sum("qty"))["n"] or 0)
    earned = min(eligible, max(0, rule.daily_cap - today))
    if earned:
        post(member, Kind.EARN, earned, ref=f"{Kind.EARN}:{sale.pk}", business_date=sale.business_date,
             at=sale.created_at, outlet_id=sale.outlet_id, sale_id=sale.pk)
    return earned


def redeem(member, sale_id, product_id, outlet) -> StampLedger:
    """Potong stamp untuk 1 reward (PRD K-24). Aman diulang dengan `sale_id` yang sama."""
    member = lock(member.pk)
    done = entry_for(Kind.REDEEM, sale_id)
    if done:
        if done.member_id != member.pk or entry_for(Kind.REVERSE_REDEEM, sale_id):
            raise RedeemError("reward_not_allowed", "Reward transaksi ini sudah dibatalkan. Ulangi dari transaksi baru.")
        return done
    rule = StampRule.at()
    if member.is_blocked:
        raise RedeemError("member_blocked", "Kartu member ini diblokir. Hubungi owner.")
    if rule is None or not rule.reward_products.filter(pk=product_id, is_active=True).exists():
        raise RedeemError("reward_not_allowed", "Produk ini bukan pilihan reward.")
    if member.stamp_balance < rule.stamps_per_reward:
        raise RedeemError("insufficient_stamps",
                          f"Stamp belum cukup: {member.stamp_balance} dari {rule.stamps_per_reward}.")
    return post(member, Kind.REDEEM, -rule.stamps_per_reward, ref=f"{Kind.REDEEM}:{sale_id}", outlet=outlet,
                sale_id=sale_id)


def reverse(kind, sale_id, reason="") -> bool:
    """Balikkan EARN/REDEEM milik satu penjualan. Saldo boleh jadi minus; ditandai di dashboard (PRD L-03)."""
    entry = entry_for(kind, sale_id)
    if entry is None:
        return False
    lock(entry.member_id)
    if entry_for(f"REVERSE_{kind}", sale_id):
        return False
    post(entry.member, Kind(f"REVERSE_{kind}"), -entry.qty, ref=f"REVERSE_{kind}:{sale_id}", sale_id=sale_id,
         business_date=entry.business_date, outlet_id=entry.outlet_id, reason=reason)
    return True


def void(sale):
    for kind in (Kind.EARN, Kind.REDEEM):
        reverse(kind, sale.pk)


def expire(member, reason):
    member = lock(member.pk)
    if member.stamp_balance > 0:
        post(member, Kind.EXPIRE, -member.stamp_balance, reason=reason)
