import uuid
from hashlib import sha256

from django.db import models

from core.tenancy import TenantScoped


class Category(TenantScoped):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    name = models.CharField("Nama", max_length=60)
    sort = models.PositiveSmallIntegerField("Urutan", default=0)
    is_active = models.BooleanField("Aktif", default=True)

    class Meta:
        ordering = ["sort", "name"]

    def __str__(self):
        return self.name


class ModifierGroup(TenantScoped):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    name = models.CharField("Nama", max_length=40)
    required = models.BooleanField("Wajib dipilih", default=False)
    multi = models.BooleanField("Boleh pilih banyak", default=False)
    sort = models.PositiveSmallIntegerField("Urutan", default=0)

    class Meta:
        ordering = ["sort", "name"]

    def __str__(self):
        return self.name


class ModifierOption(TenantScoped):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    group = models.ForeignKey(ModifierGroup, on_delete=models.CASCADE, related_name="options", verbose_name="Grup")
    name = models.CharField("Nama", max_length=40)
    price_delta = models.PositiveIntegerField("Tambahan harga", default=0)
    cost = models.PositiveIntegerField("Tambahan HPP", null=True, blank=True,
                                       help_text="Modal tambahan tiap pilihan ini, misalnya 1 shot kopi. Boleh dikosongkan.")
    sort = models.PositiveSmallIntegerField("Urutan", default=0)
    is_active = models.BooleanField("Aktif", default=True)

    class Meta:
        ordering = ["sort", "name"]

    def __str__(self):
        return self.name


class Product(TenantScoped):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="Kategori")
    name = models.CharField("Nama", max_length=80)
    price = models.PositiveIntegerField("Harga")
    photo = models.BinaryField("Foto", null=True, blank=True, editable=True)
    photo_hash = models.CharField(max_length=16, blank=True, editable=False)  # penanda bagi HP: foto berubah atau tidak
    earns_stamp = models.BooleanField("Dapat stamp", default=True)
    track_stock = models.BooleanField("Pakai stok", default=True, help_text="Matikan untuk menu yang tidak dihitung botolnya.")
    cost = models.PositiveIntegerField("HPP manual", null=True, blank=True,
                                       help_text="Hanya untuk menu yang tidak pakai stok. HPP menu lain dihitung dari racik atau pembelian.")
    modifier_groups = models.ManyToManyField(ModifierGroup, blank=True, related_name="+", verbose_name="Grup modifier")
    available_outlets = models.ManyToManyField(
        "core.Outlet", blank=True, related_name="+", verbose_name="Tersedia di outlet",
        help_text="Kosongkan = tersedia di semua outlet.")
    sort = models.PositiveSmallIntegerField("Urutan", default=0)
    is_active = models.BooleanField("Aktif", default=True)

    class Meta:
        ordering = ["sort", "name"]

    def save(self, *args, **kwargs):
        self.photo_hash = sha256(self.photo).hexdigest()[:16] if self.photo else ""
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
