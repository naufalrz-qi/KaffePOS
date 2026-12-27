"""Form stok yang punya satu baris isian per barang."""
from django import forms

from core.audit import rupiah
from dashboard.forms import NumberField

from .models import Item

MAX_BOTTLES = 10**5


class RowsForm(forms.Form):
    """Daftar semua barang dengan isian di tiap barisnya. Baris yang dikosongkan berarti tidak dipakai, jadi tidak perlu
    tombol tambah baris dan satu barang tidak bisa terisi dua kali."""
    empty = "Isi minimal satu baris."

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
        return [self[name] for name in self.base_fields]

    @property
    def rows(self):
        return [(label, [self[key] for key in keys.values()]) for label, keys in self.things.values()]

    def clean(self):
        super().clean()
        self.filled = []  # (barang, isian baris itu)
        for thing, (_, keys) in self.things.items():
            values = {name: self.cleaned_data.get(key) for name, key in keys.items()}
            if all(v is None for v in values.values()):
                continue
            for name, key in keys.items():
                if values[name] is None and key not in self.errors:
                    self.add_error(key, "Isi juga yang ini, atau kosongkan semuanya.")
            self.filled.append((thing, values))
        if not self.filled and not self.errors:
            raise forms.ValidationError(self.empty)


class RecipeForm(RowsForm):
    empty = "Isi takaran minimal satu bahan."
    yield_qty = NumberField(label="Sekali racik jadi berapa botol", min_value=1, max_value=MAX_BOTTLES)

    def __init__(self, *args, recipe, **kwargs):
        super().__init__(*args, **kwargs)
        used = {line.item_id: line.qty for line in recipe.lines.all()} if recipe else {}
        if recipe:
            self.initial["yield_qty"] = recipe.yield_qty
        for item in Item.ingredients.order_by("name"):
            if item.is_active or item.pk in used:
                self.add_row(item, f"{item} ({item.unit})",
                             qty=NumberField(label="Takaran", min_value=1, max_value=10**7, initial=used.get(item.pk)))

    def summary(self):
        """Isi resep untuk audit log."""
        return ", ".join([f"{rupiah(self.cleaned_data['yield_qty'])} botol",
                          *(f"{item} {rupiah(values['qty'])} {item.unit}" for item, values in self.filled)])
