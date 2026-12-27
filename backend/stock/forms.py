"""Form stok yang punya satu baris isian per barang."""
import re
import uuid
from datetime import timedelta

from django import forms
from django.db.models import Q
from django.utils import timezone

from catalog.models import Product
from core.audit import rupiah
from dashboard.forms import NumberField

from . import warehouse
from .models import Item, Recipe, StockDoc, stocked_menus

MAX_BOTTLES = 10**5
MAX_BACKDATE = 90  # hari
ROW_KEY = re.compile("[a-z]+_([0-9a-f]{32})")  # nama isian yang dibuat add_row()


def date_input():
    return forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})


class RowsForm(forms.Form):
    """Daftar semua barang dengan isian di tiap barisnya. Baris yang dikosongkan berarti tidak dipakai, jadi tidak perlu
    tombol tambah baris dan satu barang tidak bisa terisi dua kali."""
    empty = "Isi minimal satu baris."  # kosong = form ini tidak punya baris

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.things = {}

    def add_row(self, thing, label, **fields):
        self.things[thing] = label, {name: f"{name}_{thing.pk.hex}" for name in fields}
        for name, field in fields.items():
            field.required = False
            field.widget.attrs["aria-label"] = f"{field.label} {label}"  # judul kolomnya tidak dibaca bersama isiannya
            self.fields[f"{name}_{thing.pk.hex}"] = field

    @property
    def main(self):
        """Isian di atas daftar barang."""
        return [self[name] for name in self.fields if name in self.base_fields]

    @property
    def rows(self):
        return [(label, [self[key] for key in keys.values()]) for label, keys in self.things.values()]

    def _refuse_gone(self):
        """Tolak isian yang barisnya sudah tidak ada, misalnya karena barangnya dinonaktifkan di tab lain sejak form dibuka.
        Tanpa ini baris itu dibuang tanpa pesan, dan sisanya tersimpan seolah lengkap."""
        gone = {found[1] for key, value in self.data.items() if key not in self.fields and value.strip() and (found := ROW_KEY.fullmatch(key))}
        if gone:
            names = [*Item.ingredients.filter(pk__in=gone), *Product.objects.filter(pk__in=gone).defer("photo")]
            raise forms.ValidationError(f"{', '.join(map(str, names)) or 'Sebagian barang'} tidak bisa dipilih lagi di sini, jadi belum ada yang "
                                        "disimpan. Periksa lagi isiannya, lalu simpan ulang.")

    def clean(self):
        super().clean()
        self._refuse_gone()
        self.filled = []  # (barang, isian baris itu)
        for thing, (_, keys) in self.things.items():
            values = {name: self.cleaned_data.get(key) for name, key in keys.items()}
            if all(v is None for v in values.values()):
                continue
            for name, key in keys.items():
                if values[name] is None and key not in self.errors:
                    self.add_error(key, "Isi juga yang ini, atau kosongkan semuanya.")
            self.filled.append((thing, values))
        if self.empty and not self.filled and not self.errors:
            raise forms.ValidationError(self.empty)


class RecipeForm(RowsForm):
    empty = "Isi takaran minimal satu bahan."
    seen = forms.CharField(widget=forms.HiddenInput, required=False)  # isi resep saat form dibuka
    yield_qty = NumberField(label="Sekali racik jadi berapa botol", min_value=1, max_value=MAX_BOTTLES)

    def __init__(self, *args, recipe, **kwargs):
        super().__init__(*args, **kwargs)
        used = {line.item_id: line.qty for line in recipe.lines.all()} if recipe else {}
        self.saved = self._content(recipe.yield_qty, used) if recipe else ""
        self.initial["seen"] = self.saved
        if recipe:
            self.initial["yield_qty"] = recipe.yield_qty
        for item in Item.ingredients.order_by("name"):
            if item.is_active or item.pk in used:
                self.add_row(item, f"{item} ({item.unit})",
                             qty=NumberField(label="Takaran", min_value=1, max_value=10**7, initial=used.get(item.pk)))

    @staticmethod
    def _content(yield_qty, used):
        """Isi resep dalam satu teks. `used`: {ID bahan: takaran}."""
        return " ".join([str(yield_qty), *sorted(f"{pk.hex}:{qty}" for pk, qty in used.items())])

    @property
    def is_stale(self):
        """Resepnya sudah diubah orang atau tab lain sejak form ini dibuka, dan isinya bukan yang sedang disimpan ini."""
        wanted = self._content(self.cleaned_data["yield_qty"], {item.pk: values["qty"] for item, values in self.filled})
        return self.saved not in (self.cleaned_data["seen"], wanted)

    def summary(self):
        """Isi resep untuk audit log."""
        return ", ".join([f"{rupiah(self.cleaned_data['yield_qty'])} botol",
                          *(f"{item} {rupiah(values['qty'])} {item.unit}" for item, values in self.filled)])


class MinimumForm(RowsForm):
    empty = ""

    def __init__(self, *args, outlet, **kwargs):
        super().__init__(*args, **kwargs)
        self.outlet = outlet
        self.saved = {item.product_id: item.min_qty for item in Item.objects.exclude(product=None).filter(outlet=outlet)}
        for menu in stocked_menus():
            self.add_row(menu, menu.name, min=NumberField(label="Stok minimum", min_value=0, max_value=MAX_BOTTLES,
                                                          initial=self.saved.get(menu.pk) or None))

    def save(self):
        """Simpan yang berubah saja. Mengembalikan teks perubahannya untuk audit log."""
        wanted, changes = {menu: values["min"] for menu, values in self.filled}, []
        for menu in self.things:
            old, new = self.saved.get(menu.pk, 0), wanted.get(menu, 0)
            if old != new:
                item = Item.bottle(menu, self.outlet)
                item.min_qty = new
                item.save()
                changes.append(f"{menu} {rupiah(old)} → {rupiah(new)}")
        return changes


class DocForm(RowsForm):
    """Dasar form catatan gudang. ID catatannya dibuat saat form dibuka, jadi tombol Simpan yang tertekan dua kali
    tetap menghasilkan satu catatan."""
    id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid7)
    business_date = forms.DateField(label="Tanggal", initial=timezone.localdate, widget=date_input())
    note = forms.CharField(label="Catatan", max_length=200, required=False)

    def clean_id(self):
        # Catatan milik usaha sendiri sudah ditangani DocCreate.post. Yang sampai di sini milik usaha lain
        if StockDoc.all_tenants.filter(pk=self.cleaned_data["id"]).exists():
            raise forms.ValidationError("ID catatan ini tidak bisa dipakai. Buka ulang halamannya, lalu isi lagi.")
        return self.cleaned_data["id"]

    def clean_business_date(self):
        date, today = self.cleaned_data["business_date"], timezone.localdate()
        if not today - timedelta(MAX_BACKDATE) <= date <= today:
            raise forms.ValidationError(f"Isi hari ini, atau paling lama {MAX_BACKDATE} hari yang lalu.")
        return date

    def doc(self, actor):
        data = self.cleaned_data
        return StockDoc(id=data["id"], business_date=data.get("business_date") or timezone.localdate(), note=data["note"], actor=actor)


class PurchaseForm(DocForm):
    empty = "Isi minimal satu barang yang dibeli."
    supplier = forms.CharField(label="Beli di", max_length=60, required=False)
    paid = forms.BooleanField(label="Sudah dibayar", required=False, initial=True)
    field_order = ["id", "business_date", "supplier", "paid", "note"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        menus = stocked_menus().filter(recipe=None)  # dibeli jadi, tanpa racik
        for thing in [*Item.ingredients.filter(is_active=True), *menus]:
            unit = getattr(thing, "unit", Item.Unit.PCS)
            self.add_row(thing, f"{thing} ({unit})" if isinstance(thing, Item) else f"{thing} (menu, {unit})",
                         packs=NumberField(label="Jumlah kemasan", min_value=1, max_value=10**5),
                         size=NumberField(label=f"Isi per kemasan ({unit})", min_value=1, max_value=10**6),
                         value=NumberField(label="Total harga (Rp)", min_value=1, max_value=10**11))

    def save(self, actor):
        doc = self.doc(actor)
        doc.kind, doc.supplier = StockDoc.Kind.PURCHASE, self.cleaned_data["supplier"]
        doc.paid_on = doc.business_date if self.cleaned_data["paid"] else None
        warehouse.purchase(doc, [(thing if isinstance(thing, Item) else Item.bottle(thing), row["packs"] * row["size"], row["value"])
                                 for thing, row in self.filled])


class CookForm(DocForm):
    empty = ""
    planned = NumberField(label="Takaran untuk berapa botol", min_value=1, max_value=MAX_BOTTLES,
                          help_text="Bahan yang dipakai dihitung dari resep untuk jumlah ini.")
    made = NumberField(label="Yang benar-benar jadi (botol)", min_value=1, max_value=MAX_BOTTLES,
                       help_text="Hitung botolnya. Yang tumpah atau gagal tidak ikut, supaya HPP-nya benar.")
    field_order = ["id", "business_date", "planned", "made", "note"]

    def __init__(self, *args, recipe, **kwargs):
        super().__init__(*args, **kwargs)
        self.recipe = recipe
        self.initial["planned"] = recipe.yield_qty

    def clean(self):
        super().clean()
        planned, made = self.cleaned_data.get("planned"), self.cleaned_data.get("made")
        if planned and made and made > 2 * planned:
            self.add_error("made", "Lebih dari dua kali takarannya. Periksa lagi kedua angkanya.")
        unknown = [line.item.name for line in self.recipe.lines.all() if line.item.unit_cost is None]
        if unknown:
            raise forms.ValidationError(f"Harga {', '.join(unknown)} belum diketahui, jadi HPP botolnya tidak bisa dihitung. "
                                        "Isi stok awalnya atau catat pembeliannya dulu.")

    def save(self, actor):
        doc = self.doc(actor)
        doc.kind, doc.product, doc.planned = StockDoc.Kind.COOK, self.recipe.product, self.cleaned_data["planned"]
        warehouse.cook(doc, self.recipe, self.cleaned_data["made"])


class MoveForm(DocForm):
    empty = "Isi jumlah minimal satu menu."

    def __init__(self, *args, kind, outlet, **kwargs):
        super().__init__(*args, **kwargs)
        self.kind, self.outlet = kind, outlet
        source = None if kind == StockDoc.Kind.SEND else outlet  # None = gudang
        self.stock = {item.product_id: item for item in Item.objects.exclude(product=None).filter(outlet=source)}
        left = [pk for pk, item in self.stock.items() if item.qty]
        for menu in stocked_menus(also=left) if source is None else Product.objects.filter(pk__in=left).defer("photo").order_by("name"):
            item = self.stock.get(menu.pk)
            self.add_row(menu, f"{menu} (stok {rupiah(item.qty if item else 0)})", qty=NumberField(label="Jumlah", min_value=1, max_value=MAX_BOTTLES))

    def clean(self):
        super().clean()
        for menu, _ in self.filled:
            item = self.stock.get(menu.pk)
            if item is None or item.unit_cost is None:
                self.add_error(f"qty_{menu.pk.hex}", "HPP-nya belum diketahui. Catat racik, pembelian, atau stok awalnya dulu.")

    def save(self, actor):
        doc = self.doc(actor)
        doc.kind, doc.outlet = self.kind, self.outlet
        warehouse.move(doc, [(menu, row["qty"]) for menu, row in self.filled])


class PlaceForm(DocForm):
    """Dasar form untuk barang di satu lokasi. `outlet` None = gudang, yang juga menyimpan bahan."""
    label, least = "Jumlah", 1

    def __init__(self, *args, outlet, **kwargs):
        super().__init__(*args, **kwargs)
        self.outlet = outlet
        self.bottles = {item.product_id: item for item in Item.objects.exclude(product=None).filter(outlet=outlet)}
        ingredients = [] if outlet else Item.ingredients.filter(Q(is_active=True) | ~Q(qty=0)).order_by("name")
        for thing in [*ingredients, *stocked_menus(also=[pk for pk, item in self.bottles.items() if item.qty])]:
            is_menu = isinstance(thing, Product)
            self.add_row(thing, f"{thing} ({'botol' if is_menu else thing.unit})",
                         qty=NumberField(label=self.label, min_value=self.least, max_value=MAX_BOTTLES if is_menu else 10**9))

    def stored(self, thing):
        """Barang di buku stok. Botol yang belum pernah ada di lokasi ini dibuatkan barisnya."""
        return thing if isinstance(thing, Item) else Item.bottle(thing, self.outlet)


class CountForm(PlaceForm):
    empty = "Isi hasil hitung minimal satu barang."
    label, least = "Hasil hitung", 0
    business_date = None  # selalu hari ini, karena dibandingkan dengan stok sekarang

    def _guess(self, thing):
        """Perkiraan HPP botol yang belum pernah tercatat masuk di sini: HPP di gudang, atau hitungan resepnya."""
        if isinstance(thing, Item):
            return None
        stored = Item.objects.filter(product=thing, outlet=None).first()
        recipe = Recipe.objects.filter(product=thing).first()
        return stored.unit_cost if stored and stored.unit_cost is not None else recipe and recipe.unit_cost

    def clean(self):
        super().clean()
        self.lines = []
        for thing, row in self.filled:
            item, guess = thing if isinstance(thing, Item) else self.bottles.get(thing.pk), None
            if row["qty"] is not None and (item is None or item.unit_cost is None) and row["qty"] > (item.qty if item else 0):
                guess = self._guess(thing)
                if guess is None:
                    self.add_error(f"qty_{thing.pk.hex}", "Belum bisa dihitung, karena pembelian, racik, atau stok awalnya di gudang belum dicatat.")
            self.lines.append((thing, row["qty"], guess))

    def save(self, actor):
        doc = self.doc(actor)
        doc.kind, doc.outlet = StockDoc.Kind.COUNT, self.outlet
        warehouse.count(doc, [(self.stored(thing), counted, guess) for thing, counted, guess in self.lines])


class WasteForm(PlaceForm):
    empty = "Isi jumlah minimal satu barang."
    note = forms.CharField(label="Alasan", max_length=200, help_text="Misalnya tumpah, basi, atau botolnya pecah.")

    def save(self, actor):
        doc = self.doc(actor)
        doc.kind, doc.outlet = StockDoc.Kind.WASTE, self.outlet
        warehouse.waste(doc, [(self.stored(thing), row["qty"]) for thing, row in self.filled])


class PaidForm(forms.Form):
    paid_on = forms.DateField(label="Dibayar tanggal", required=False, widget=date_input(), help_text="Kosongkan kalau belum dibayar.")

    def __init__(self, *args, doc, **kwargs):
        super().__init__(*args, initial={"paid_on": doc.paid_on}, **kwargs)
        self.doc = doc

    def clean_paid_on(self):
        date = self.cleaned_data["paid_on"]
        if date and not self.doc.business_date <= date <= timezone.localdate():
            raise forms.ValidationError("Isi tanggal antara hari pembelian dan hari ini.")
        return date
