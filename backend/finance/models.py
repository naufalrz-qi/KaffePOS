"""Pengeluaran usaha (docs/DESAIN-TEKNIS.md §4 dan §7.7). Hanya owner yang melihatnya."""
import uuid

from django.core.exceptions import ValidationError
from django.db import models

from core.tenancy import TenantScoped, current_tenant_id


class ExpenseCategory(TenantScoped):
    # (nama, masuk laba rugi). Dipakai sekali, saat usaha ini belum punya kategori sama sekali
    DEFAULTS = [("Gaji", True), ("Sewa tempat", True), ("Listrik, air, dan gas", True), ("Bensin dan parkir", True), ("Perlengkapan", True),
                ("Perbaikan", True), ("Promosi", True), ("Lain-lain", True), ("Ambil pribadi", False), ("Cicilan pokok", False), ("Beli alat", False)]

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    name = models.CharField("Nama", max_length=40)
    in_profit = models.BooleanField("Masuk laba rugi", default=True,
                                    help_text="Matikan untuk uang keluar yang bukan biaya usaha, misalnya ambil pribadi atau cicilan pokok.")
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
            for name, in_profit in cls.DEFAULTS:
                cls.objects.get_or_create(pk=uuid.uuid5(current_tenant_id(), name), defaults={"name": name, "in_profit": in_profit})
        return cls.objects.all()
