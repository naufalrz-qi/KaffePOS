"""Member, kartu, dan buku besar stamp (desain §4 & §7.3–7.4)."""
import uuid
from calendar import monthrange

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from core.tenancy import TenantScoped

USER = settings.AUTH_USER_MODEL


def shift_months(dt, n):
    """dt + n bulan (n boleh minus). 31 Januari + 1 bulan = 28/29 Februari."""
    year, month = divmod(dt.year * 12 + dt.month - 1 + n, 12)
    return dt.replace(year=year, month=month + 1, day=min(dt.day, monthrange(year, month + 1)[1]))


class Member(TenantScoped):
    """Data pribadinya hanya username pilihan pelanggan dan no HP (PRD Q8)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    code = models.CharField("Kode", max_length=8, editable=False)
    username = models.CharField("Username", max_length=30, blank=True)
    phone = models.CharField("No HP", max_length=45)  # E.164, atau "deleted:<id>" setelah dianonimkan
    stamp_balance = models.IntegerField("Saldo stamp", default=0, editable=False)  # cache; sumbernya StampLedger
    last_activity_at = models.DateTimeField(default=timezone.now, editable=False)  # daftar / transaksi terakhir
    # Bukti persetujuan (UU PDP pasal 24): dicentang kasir saat mendaftar, lalu disetujui pelanggan sendiri di kartunya.
    consent_at = models.DateTimeField(editable=False)
    consent_version = models.CharField(max_length=20, editable=False)
    self_consent_at = models.DateTimeField(null=True, editable=False)
    self_consent_version = models.CharField(max_length=20, blank=True, editable=False)
    card_epoch = models.PositiveIntegerField(default=1, editable=False)  # naik = semua kartu yang terbuka tidak berlaku
    card_activated_at = models.DateTimeField(null=True, editable=False)
    is_blocked = models.BooleanField("Diblokir", default=False, editable=False)
    anonymized_at = models.DateTimeField(null=True, editable=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], name="uniq_member_code_per_tenant"),
                       models.UniqueConstraint(fields=["tenant", "phone"], name="uniq_member_phone_per_tenant")]


class CardActivation(TenantScoped):
    class Source(models.TextChoices):
        POS = "POS", "Kasir"
        DASHBOARD = "DASHBOARD", "Dashboard"

    NEEDS_REISSUE, REPLACED = "needs_reissue", "replaced"

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="activations")
    token_hash = models.CharField(max_length=64, db_index=True)
    source = models.CharField(max_length=9, choices=Source.choices)
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True)
    revoked_at = models.DateTimeField(null=True)
    revoke_reason = models.CharField(max_length=20, blank=True)


class StampRule(TenantScoped):
    """Setiap perubahan aturan = baris baru, supaya transaksi offline lama tetap memakai aturan lamanya (PRD L-05).
    Belum ada aturan = program stamp belum jalan, dan app kasir tidak menampilkan menu member."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    version = models.PositiveIntegerField(editable=False)
    effective_from = models.DateTimeField(default=timezone.now, editable=False)
    stamps_per_reward = models.PositiveSmallIntegerField("Stamp untuk 1 reward", default=10,
                                                         validators=[MinValueValidator(1), MaxValueValidator(50)])
    daily_cap = models.PositiveSmallIntegerField("Maksimal stamp per member per hari", default=10,
                                                 validators=[MinValueValidator(1)])
    expiry_months = models.PositiveSmallIntegerField(
        "Stamp hangus setelah tidak bertransaksi (bulan)", null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(24)],
        help_text="Kosongkan = tidak hangus.")
    reward_products = models.ManyToManyField("catalog.Product", related_name="+", verbose_name="Pilihan reward")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "version"], name="uniq_stamp_rule_version_per_tenant")]

    @classmethod
    def at(cls, when=None):
        """Aturan yang berlaku pada waktu itu; None = program stamp belum dimulai."""
        return cls.objects.filter(effective_from__lte=when or timezone.now()).order_by("-version").first()

    def choices(self):
        """Pilihan reward yang bisa ditukar sekarang: menu dan kategorinya aktif, sama seperti menu di app kasir."""
        return self.reward_products.filter(is_active=True, category__is_active=True).order_by("name")


class StampLedger(TenantScoped):
    """Hanya ditambah lewat stamps.post(), tidak pernah diubah. Saldo member = jumlah `qty`."""

    class Kind(models.TextChoices):
        EARN = "EARN", "Dari transaksi"
        REDEEM = "REDEEM", "Tukar reward"
        REVERSE_EARN = "REVERSE_EARN", "Transaksi dibatalkan"
        REVERSE_REDEEM = "REVERSE_REDEEM", "Reward dibatalkan"
        ADJUST = "ADJUST", "Koreksi"
        EXPIRE = "EXPIRE", "Hangus"

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name="ledger")
    at = models.DateTimeField(default=timezone.now)
    business_date = models.DateField()
    kind = models.CharField(max_length=14, choices=Kind.choices)
    qty = models.IntegerField()
    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")
    sale_id = models.UUIDField(null=True)  # tanpa FK: REDEEM tercatat sebelum penjualannya sampai di server
    ref = models.CharField(max_length=60)  # "{kind}:{sale_id}" membuat setiap entri hanya bisa masuk sekali
    reason = models.CharField(max_length=120, blank=True)
    actor = models.ForeignKey(USER, on_delete=models.PROTECT, null=True, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "ref"], name="uniq_stamp_ref_per_tenant")]
        indexes = [models.Index(fields=["member", "business_date"])]
