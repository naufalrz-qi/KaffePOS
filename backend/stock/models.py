"""Barang dan buku stok (docs/DESAIN-TEKNIS.md §4 dan §7.6). Jumlah dan nilai hanya diubah lewat stock/ledger.py."""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.audit import rupiah
from core.tenancy import TenantScoped


class Item(TenantScoped):
    class Unit(models.TextChoices):
        GRAM = "g", "g"
        ML = "ml", "ml"
        PCS = "pcs", "pcs"

    BIG_UNIT = {Unit.GRAM: (1000, "kg"), Unit.ML: (1000, "liter"), Unit.PCS: (1, "pcs")}  # satuan saat menampilkan harga

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    name = models.CharField("Nama", max_length=60)
    unit = models.CharField("Satuan", max_length=3, choices=Unit.choices, default=Unit.GRAM,
                            help_text="Dipakai untuk stok dan resep. 1 kg = 1.000 g, 1 liter = 1.000 ml.")
    min_qty = models.PositiveIntegerField("Stok minimum", default=0,
                                          help_text="Ditandai menipis kalau stoknya di bawah angka ini. 0 = tidak ditandai.")
    is_active = models.BooleanField("Aktif", default=True)
    qty = models.BigIntegerField("Stok", default=0, editable=False)
    value = models.BigIntegerField("Nilai stok", default=0, editable=False)  # Rupiah
    unit_cost = models.DecimalField(max_digits=18, decimal_places=6, null=True, editable=False)  # HPP; null = belum diketahui

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def clean(self):
        if Item.objects.filter(name=self.name).exclude(pk=self.pk).exists():
            raise ValidationError({"name": "Nama ini sudah dipakai."})
        if self.entries.exists() and Item.objects.get(pk=self.pk).unit != self.unit:
            raise ValidationError({"unit": "Satuan tidak bisa diubah karena barang ini sudah punya riwayat stok."})

    def save(self, *args, **kwargs):
        if not self._state.adding and kwargs.get("update_fields") is None:
            # Stok, nilai, dan HPP hanya ditulis ledger.py. Tanpa ini, form Ubah menimpanya dengan angka saat form dibaca.
            kwargs["update_fields"] = [f.name for f in self._meta.fields if f.editable]
            Item.objects.filter(pk=self.pk).update(qty=models.F("qty"))  # kunci dulu seperti ledger.lock, supaya tidak deadlock
        super().save(*args, **kwargs)

    @property
    def is_low(self):
        return 0 <= self.qty < self.min_qty

    @property
    def cost_label(self):
        """HPP per satuan yang biasa dipakai saat belanja, mis. '180.000 / kg'."""
        if self.unit_cost is None:
            return "-"
        size, name = self.BIG_UNIT[self.unit]
        return f"{rupiah(round(self.unit_cost * size))} / {name}"


class StockEntry(TenantScoped):
    """Buku stok. Hanya ditambah, tidak pernah diubah. Stok = jumlah `qty`, nilai stok = jumlah `value`."""

    class Kind(models.TextChoices):
        OPENING = "OPENING", "Stok awal"
        PURCHASE = "PURCHASE", "Pembelian"
        USE = "USE", "Dipakai racik"
        CANCEL = "CANCEL", "Dibatalkan"
        COST_FIX = "COST_FIX", "Koreksi HPP"

    id = models.BigAutoField(primary_key=True)  # bukan UUID: urutannya harus sama persis dengan urutan kejadian
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="entries")
    at = models.DateTimeField(default=timezone.now)
    business_date = models.DateField()
    kind = models.CharField(max_length=10, choices=Kind.choices)
    qty = models.BigIntegerField()
    value = models.BigIntegerField()
    ref = models.CharField(max_length=60)  # membuat setiap kejadian hanya bisa masuk sekali
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "ref"], name="uniq_stock_ref_per_tenant")]
