"""Pengeluaran usaha (docs/DESAIN-TEKNIS.md §4 dan §7.7). Hanya owner yang melihatnya."""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.audit import rupiah
from core.tenancy import TenantScoped, current_tenant_id


class ExpenseCategory(TenantScoped):
    # (nama, masuk laba rugi, bisa dipilih kasir). Dipakai sekali, saat usaha ini belum punya kategori sama sekali
    DEFAULTS = [("Gaji", True, False), ("Sewa tempat", True, False), ("Listrik, air, dan gas", True, True), ("Bensin dan parkir", True, True),
                ("Perlengkapan", True, True), ("Perbaikan", True, True), ("Promosi", True, False), ("Lain-lain", True, True),
                ("Ambil pribadi", False, False), ("Cicilan pokok", False, False), ("Beli alat", False, False)]

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    name = models.CharField("Nama", max_length=40)
    in_profit = models.BooleanField("Masuk laba rugi", default=True,
                                    help_text="Matikan untuk uang keluar yang bukan biaya usaha, misalnya ambil pribadi atau cicilan pokok.")
    for_cashier = models.BooleanField("Bisa dipilih kasir", default=False,
                                      help_text="Muncul sebagai jenis kas keluar di HP kasir. Nyalakan hanya untuk keperluan operasional.")
    is_active = models.BooleanField("Aktif", default=True, help_text="Yang nonaktif tidak bisa dipilih lagi. Catatan lamanya tetap dihitung.")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def clean(self):
        if ExpenseCategory.objects.filter(name=self.name).exclude(pk=self.pk).exists():
            raise ValidationError({"name": "Nama ini sudah dipakai."})

    @classmethod
    def ready(cls):
        """Kategori usaha ini. Yang belum punya dibuatkan daftar awalnya, dengan ID tetap supaya tidak bisa kembar."""
        if not cls.objects.exists():
            for name, in_profit, for_cashier in cls.DEFAULTS:
                cls.objects.get_or_create(pk=uuid.uuid5(current_tenant_id(), name),
                                          defaults={"name": name, "in_profit": in_profit, "for_cashier": for_cashier})
        return cls.objects.all()


class Expense(TenantScoped):
    """Pengeluaran yang dicatat owner di dashboard. Salah catat dibatalkan, tidak diubah dan tidak dihapus."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    business_date = models.DateField()
    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT, related_name="+")
    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")  # null = Umum, bukan biaya satu outlet
    amount = models.BigIntegerField()
    note = models.CharField(max_length=200, blank=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField(default=timezone.now)
    cancelled_at = models.DateTimeField(null=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "business_date"])]

    def __str__(self):
        return f"{self.category} {self.business_date:%d/%m/%Y} Rp{rupiah(self.amount)}"
