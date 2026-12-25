from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.audit import record
from core.models import AuditLog, Tenant
from core.tenancy import tenant_context
from loyalty import members, stamps
from loyalty.models import Member, StampLedger, StampRule, shift_months
from loyalty.terms import RETENTION_MONTHS
from sales.models import Sale


class Command(BaseCommand):
    help = "Tugas harian member: stamp hangus, tukar reward yang transaksinya tidak pernah ada, hapus data member lama."

    def handle(self, *args, **options):
        for tenant_id in Tenant.objects.values_list("pk", flat=True):
            with tenant_context(tenant_id):
                done = {"stamp hangus": self.expire(), "reward dibatalkan": self.orphans(), "member dihapus": self.forget()}
            self.stdout.write(", ".join(f"{label}: {n}" for label, n in done.items()))

    def each(self, rows, action):
        """Satu transaksi per baris: satu yang gagal tidak membatalkan yang lain."""
        for row in rows:
            with transaction.atomic():
                action(row)
        return len(rows)

    def expire(self):
        rule, now = StampRule.at(), timezone.now()
        if rule is None or not rule.expiry_months:
            return 0
        idle = Member.objects.filter(stamp_balance__gt=0, last_activity_at__lt=shift_months(now, -rule.expiry_months))
        return self.each(list(idle), lambda m: stamps.expire(m, f"{rule.expiry_months} bulan tidak bertransaksi"))

    def orphans(self):
        """App mati tepat setelah stamp dipotong: penjualannya tidak pernah ada, jadi stamp-nya dikembalikan."""
        redeems = StampLedger.objects.filter(kind=StampLedger.Kind.REDEEM, at__lt=timezone.now() - timedelta(days=7))
        redeems = redeems.exclude(sale_id__in=Sale.objects.values("pk")).exclude(
            sale_id__in=StampLedger.objects.filter(kind=StampLedger.Kind.REVERSE_REDEEM).values("sale_id"))

        def give_back(entry):
            stamps.reverse(StampLedger.Kind.REDEEM, entry.sale_id, "Transaksinya tidak pernah diterima")
            record(AuditLog.Action.STAMP_ADJUST, entry.member,
                   f"{entry.member.code}: +{-entry.qty} stamp, tukar reward tanpa transaksi")
        return self.each(list(redeems.select_related("member")), give_back)

    def forget(self):
        def delete(member):
            members.anonymize(member, f"{RETENTION_MONTHS} bulan tidak bertransaksi")
            record(AuditLog.Action.MEMBER_DELETE, member, f"{member.code}: {RETENTION_MONTHS} bulan tidak bertransaksi")
        idle = Member.objects.filter(anonymized_at=None,
                                     last_activity_at__lt=shift_months(timezone.now(), -RETENTION_MONTHS))
        return self.each(list(idle), delete)
