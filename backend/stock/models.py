"""Barang dan buku stok (docs/DESAIN-TEKNIS.md §4 dan §7.6). Jumlah dan nilai hanya diubah lewat stock/ledger.py."""
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from catalog.models import Product
from core.audit import rupiah
from core.tenancy import TenantManager, TenantScoped, current_tenant_id


def stocked_menus(also=()):
    """Menu aktif yang pakai stok, urut nama. `also`: ID menu yang tetap ikut walaupun nonaktif atau tidak pakai stok lagi."""
    return Product.objects.filter(models.Q(is_active=True, track_stock=True) | models.Q(pk__in=also)).defer("photo").order_by("name")


class StockBook(models.Model):
    """Satu baris per usaha, dikunci paling awal oleh setiap perubahan stok. Racik dan kirim mengubah beberapa barang
    sekaligus; dengan satu kunci, dua perubahan selalu bergantian dan tidak pernah saling menunggu (deadlock)."""
    tenant = models.OneToOneField("core.Tenant", on_delete=models.PROTECT, primary_key=True, related_name="+")
    version = models.BigIntegerField(default=0)

    @classmethod
    def lock(cls):
        """Tahan kuncinya sampai commit. Yang dibaca sesudah ini sudah pasti yang terbaru."""
        book = cls.objects.filter(pk=current_tenant_id())
        while not book.update(version=models.F("version") + 1):
            cls.objects.get_or_create(pk=current_tenant_id())


class IngredientManager(TenantManager):
    def get_queryset(self):
        return super().get_queryset().filter(product=None)


class Item(TenantScoped):
    """Bahan di gudang, atau botol jadi (`product` terisi) di satu lokasi. Botol tanpa `outlet` berarti ada di gudang."""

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
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, null=True, editable=False, related_name="+")
    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, editable=False, related_name="+")
    qty = models.BigIntegerField("Stok", default=0, editable=False)
    value = models.BigIntegerField("Nilai stok", default=0, editable=False)  # Rupiah
    unit_cost = models.DecimalField(max_digits=18, decimal_places=6, null=True, editable=False)  # HPP; null = belum diketahui

    objects = TenantManager()  # ditulis ulang supaya tetap menjadi manager bawaan
    ingredients = IngredientManager()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.product} ({self.outlet.name if self.outlet else 'Gudang'})" if self.product else self.name

    @classmethod
    def bottle(cls, product, outlet=None):
        """Stok botol satu menu di satu lokasi, dibuat saat pertama dipakai. ID-nya selalu sama, jadi tidak bisa kembar."""
        pk = uuid.uuid5(product.pk, str(outlet.pk) if outlet else "gudang")
        return cls.objects.get_or_create(pk=pk, defaults={"unit": cls.Unit.PCS, "product": product, "outlet": outlet})[0]

    def clean(self):
        if Item.ingredients.filter(name=self.name).exclude(pk=self.pk).exists():
            raise ValidationError({"name": "Nama ini sudah dipakai."})
        if self.entries.exists() and Item.objects.get(pk=self.pk).unit != self.unit:
            raise ValidationError({"unit": "Satuan tidak bisa diubah karena barang ini sudah punya riwayat stok."})

    def save(self, *args, **kwargs):
        if not self._state.adding and kwargs.get("update_fields") is None:
            # Stok, nilai, dan HPP hanya ditulis ledger.py. Tanpa ini, form Ubah menimpanya dengan angka saat form dibaca.
            kwargs["update_fields"] = [f.name for f in self._meta.fields if f.editable]
            StockBook.lock()
        super().save(*args, **kwargs)

    @property
    def is_low(self):
        return self.qty < self.min_qty

    def price_label(self, price):
        """Harga per satuan yang biasa dipakai saat belanja, mis. '180.000 / kg'."""
        if price is None:
            return "-"
        size, name = self.BIG_UNIT[self.unit]
        return f"{rupiah(round(price * size))} / {name}"

    @property
    def cost_label(self):
        return self.price_label(self.unit_cost)


class StockDoc(TenantScoped):
    """Satu catatan gudang: pembelian, racik, kirim, retur, hitung stok, atau barang rusak. Barang dan nilainya ada di buku stok (`entries`).
    Salah catat dibatalkan lewat warehouse.cancel(), tidak diubah dan tidak dihapus."""

    class Kind(models.TextChoices):  # sama dengan StockEntry.Kind untuk barang yang masuk
        PURCHASE = "PURCHASE", "Pembelian"
        COOK = "COOK", "Racik"
        SEND = "SEND", "Kirim ke outlet"
        RETURN = "RETURN", "Retur ke gudang"
        COUNT = "COUNT", "Hitung stok"
        WASTE = "WASTE", "Barang rusak"

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    business_date = models.DateField()
    at = models.DateTimeField(default=timezone.now)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
    note = models.CharField(max_length=200, blank=True)
    supplier = models.CharField(max_length=60, blank=True)
    paid_on = models.DateField(null=True)  # pembelian: null = belum dibayar
    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, null=True, related_name="+")  # racik
    planned = models.PositiveIntegerField(null=True)  # racik: takaran resepnya untuk berapa botol
    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")  # kirim, retur, hitung stok, dan barang rusak (dua terakhir: kosong = gudang)
    device = models.ForeignKey("core.Device", on_delete=models.PROTECT, null=True, related_name="+")  # HP yang mencatat; kosong = dashboard
    cancelled_at = models.DateTimeField(null=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "kind", "business_date"])]

    @property
    def bottle_cost(self):
        """HPP per botol. Hanya untuk catatan dari views.docs(), yang membawa `masuk` dan `nilai`."""
        return round(self.nilai / self.masuk)


class StockEntry(TenantScoped):
    """Buku stok. Hanya ditambah, tidak pernah diubah. Stok = jumlah `qty`, nilai stok = jumlah `value`."""

    class Kind(models.TextChoices):
        OPENING = "OPENING", "Stok awal"
        PURCHASE = "PURCHASE", "Pembelian"
        USE = "USE", "Dipakai racik"
        COOK = "COOK", "Hasil racik"
        SEND = "SEND", "Kirim ke outlet"
        RETURN = "RETURN", "Retur ke gudang"
        SALE = "SALE", "Penjualan"
        COUNT = "COUNT", "Hitung stok"
        WASTE = "WASTE", "Barang rusak"
        CANCEL = "CANCEL", "Dibatalkan"
        COST_FIX = "COST_FIX", "Koreksi HPP"

    id = models.BigAutoField(primary_key=True)  # bukan UUID: urutannya harus sama persis dengan urutan kejadian
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="entries")
    at = models.DateTimeField(default=timezone.now)
    business_date = models.DateField()
    kind = models.CharField(max_length=10, choices=Kind.choices)
    qty = models.BigIntegerField()
    value = models.BigIntegerField()
    counted = models.BigIntegerField(null=True)  # hitung stok: hasil hitung fisiknya. `qty` adalah bedanya dengan catatan
    ref = models.CharField(max_length=60)  # membuat setiap kejadian hanya bisa masuk sekali
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
    doc = models.ForeignKey(StockDoc, on_delete=models.PROTECT, null=True, related_name="entries")
    sale = models.ForeignKey("sales.Sale", on_delete=models.PROTECT, null=True, related_name="+")  # penjualan, dan void-nya

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "ref"], name="uniq_stock_ref_per_tenant")]

    @property
    def price_label(self):
        """Harga per satuan di kejadian ini. Hanya untuk entri yang jumlahnya bukan 0."""
        return self.item.price_label(Decimal(self.value) / self.qty)


class Recipe(TenantScoped):
    """Takaran sekali racik. Hanya acuan: racik yang sudah dicatat tidak berubah kalau resepnya diubah."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    product = models.OneToOneField("catalog.Product", on_delete=models.PROTECT, related_name="recipe")
    yield_qty = models.PositiveIntegerField()  # sekali racik jadi berapa botol

    @property
    def unit_cost(self):
        """Perkiraan HPP per botol dengan harga bahan sekarang. None kalau ada bahan yang harganya belum diketahui."""
        lines = [(line.qty, line.item.unit_cost) for line in self.lines.all()]
        return None if any(cost is None for _, cost in lines) else sum(qty * cost for qty, cost in lines) / self.yield_qty


class RecipeLine(TenantScoped):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    qty = models.PositiveIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["recipe", "item"], name="uniq_item_per_recipe")]
