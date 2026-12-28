"""Isi unduhan Excel laporan stok. Angkanya diambil dari reports.py, sama dengan yang tampil di halamannya."""
from . import reports
from .models import StockEntry


def _per_unit(item, price):
    """Harga per kg, liter, atau pcs, dan nama satuannya. Tanda '-' kalau harganya tidak ada."""
    if price is None:
        return "-", "-"
    size, name = item.BIG_UNIT[item.unit]
    return round(price * size), name


def content(form, dari, sampai, outlet):
    """(baris tambahan di lembar Ringkasan, lembar-lembar lainnya)"""
    days, general = (dari, sampai), not outlet
    worth, damage = reports.worth(form.chosen, *days, general), reports.damage(form.chosen, *days, general)
    notes = [("Nilai stok di awal periode", worth["before"]), ("Nilai stok di akhir periode", worth["total"]), ("Rusak dan selisih stok", damage["total"]["value"])]
    sheets = [("Nilai botol", ["Menu", *(f"{name} ({what})" for name in worth["columns"] for what in ("botol", "Rp")), "Total (botol)", "Total (Rp)"],
               [(r["menu"].name, *(n for c in r["cells"] for n in ((c["qty"], c["value"]) if c else (0, 0))), r["qty"], r["value"]) for r in worth["bottles"]])]
    if general:
        buy, header = reports.purchases(*days), ["Tanggal", "Beli di", "Barang", "Jumlah", "Satuan", "Total", "Dibayar", "Dicatat oleh"]
        lines = StockEntry.objects.filter(kind=StockEntry.Kind.PURCHASE, doc__cancelled_at=None, business_date__range=days).select_related(
            "item__product", "item__outlet", "doc", "actor").defer("item__product__photo", "item__outlet__qris_image").order_by("business_date", "pk")
        notes += [("Total belanja", buy["total"]), ("Belanja yang belum dibayar", buy["unpaid"])]
        sheets += [
            ("Nilai bahan", ["Bahan", "Stok", "Satuan", "Harga rata-rata", "Per", "Nilai"],
             [(c["name"], c["qty"], c["item"].unit, *_per_unit(c["item"], reports.average(c["qty"], c["value"])), c["value"]) for c in worth["goods"]]),
            ("Beli per barang", ["Barang", "Jumlah", "Satuan", "Total", "Berapa kali", "Harga rata-rata", "Termurah", "Termahal", "Terakhir", "Per"],
             [(r["name"], r["qty"], r["item"].unit, r["value"], r["times"],
               *(_per_unit(r["item"], price)[0] for price in (r["value"] / r["qty"], min(r["prices"]), max(r["prices"]), r["prices"][-1])),
               _per_unit(r["item"], 0)[1]) for r in buy["goods"]]),
            ("Beli per pemasok", ["Beli di", "Total", "Berapa kali", "Belum dibayar"], [(r["name"], r["value"], len(r["docs"]), r["unpaid"]) for r in buy["shops"]]),
            ("Pembelian", header, [(e.business_date, e.doc.supplier, str(e.item), e.qty, e.item.unit, e.value, e.doc.paid_on or "Belum",
                                    e.actor.display_name if e.actor else "") for e in lines]),
            ("Racik per menu", ["Menu", "Berapa kali", "Takaran", "Jadi", "Hasil", "HPP rata-rata", "Termurah", "Termahal", "Terakhir"],
             [(r["name"], r["times"], r["planned"], r["made"], r["yield"], r["average"], r["low"], r["high"], r["last"]) for r in reports.cooking(*days)]),
            ("Racik", ["Tanggal", "Menu", "Takaran", "Jadi", "Biaya bahan", "HPP per botol", "Dicatat oleh"],
             [(d.business_date, d.product.name, d.planned, d.made, d.cost, round(d.cost / d.made), d.actor.display_name if d.actor else "") for d in reports.batches(*days)])]
    sheets.append(("Rusak dan selisih", ["Barang", "Satuan", "Rusak", "Nilai rusak", "Selisih", "Nilai selisih", "Total"],
                   [(r["name"], r["item"].unit, r["WASTE_qty"], r["WASTE_value"], r["COUNT_qty"], r["COUNT_value"], r["value"]) for r in damage["goods"]]))
    return notes, sheets


def card(item, dari, sampai):
    """Sama, untuk kartu stok satu barang."""
    found = reports.card(item, dari, sampai)
    rows = [(r["date"], r["what"], r["qty"], r["left"], r["value"], r["worth"], r.get("by", ""), "Ya" if r["gone"] else "") for r in found["rows"]]
    return [("Barang", str(item)), ("Satuan", item.unit)], [
        ("Kartu stok", ["Tanggal", "Kejadian", "Jumlah", "Sisa", "Nilai", "Nilai sisa", "Dicatat oleh", "Dibatalkan"],
         [(dari, "Sisa awal", None, found["first"][0], None, found["first"][1]), *rows, (sampai, "Sisa akhir", None, found["last"][0], None, found["last"][1])])]
