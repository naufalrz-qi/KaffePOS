"""Laporan stok (docs/DESAIN-TEKNIS.md §7.8), dihitung langsung dari buku stok. Tanggalnya selalu tanggal bisnis."""
from decimal import Decimal

from django.db.models import Max, Q, Sum

from .models import Item, StockEntry

Kind = StockEntry.Kind
GONE = Q(doc__cancelled_at__isnull=False) & ~Q(kind=Kind.COST_FIX)  # isi catatan yang dibatalkan, beserta entri pembatalnya


def cancelled_openings():
    """ID stok awal yang dibatalkan dari halaman barangnya. Stok awal dari hitung stok ikut catatannya."""
    refs = StockEntry.objects.filter(kind=Kind.CANCEL, doc=None, sale=None).values_list("ref", flat=True)
    return [int(ref.removeprefix("CANCEL:")) for ref in refs]


def live():
    """Buku stok seolah-olah yang dibatalkan tidak pernah ada, sama dengan cara laba rugi menghitungnya. Penjualan yang di-void tetap di sini,
    karena entri batalnya bertanggal sama dan saling meniadakan. Jumlah semuanya selalu sama dengan stok sekarang."""
    return StockEntry.objects.exclude(GONE).exclude(kind=Kind.CANCEL, doc=None, sale=None).exclude(pk__in=cancelled_openings())


def at(outlets, general):
    """Barang di `outlets`, dan yang di gudang kalau `general`."""
    found = Q(item__outlet__in=[outlet.pk for outlet in outlets])
    return found | Q(item__outlet=None) if general else found


def balances(outlets, day, general):
    """[(barang, stok, nilai)] di akhir `day`. Yang stok dan nilainya nol tidak ikut."""
    sums = live().filter(at(outlets, general), business_date__lte=day).order_by().values_list("item").annotate(qty=Sum("qty"), value=Sum("value"))
    items = {item.pk: item for item in Item.objects.select_related("product").defer("product__photo")}
    return [(items[pk], qty, value) for pk, qty, value in sums if qty or value]


def price(item, qty, value):
    """Harga rata-rata per satuan yang biasa dipakai saat belanja, atau '-' kalau stoknya nol."""
    return item.price_label(Decimal(value) / qty) if qty else "-"


def worth(outlets, dari, sampai, general):
    """Nilai stok di akhir `sampai`: per bahan, dan per menu di setiap lokasi."""
    goods, menus = [], {}
    for item, qty, value in balances(outlets, sampai, general):
        cell = {"item": item, "name": item.product or item.name, "qty": qty, "value": value, "price": price(item, qty, value)}
        if item.product is None:
            goods.append(cell)
        else:
            menus.setdefault(item.product, {})[item.outlet_id] = cell
    held = {place for places in menus.values() for place in places}
    columns = [*([(None, "Gudang")] if general else []), *((o.pk, o.name) for o in outlets if o.is_active or o.pk in held)]
    bottles = [{"menu": menu, "cells": [places.get(key) for key, _ in columns], "qty": sum(c["qty"] for c in places.values()),
                "value": sum(c["value"] for c in places.values())} for menu, places in menus.items()]
    in_store = sum(places[None]["value"] for places in menus.values() if None in places)
    all_goods, all_bottles = sum(cell["value"] for cell in goods), sum(row["value"] for row in bottles)
    before = live().filter(at(outlets, general), business_date__lt=dari).aggregate(n=Sum("value"))["n"] or 0
    return {"columns": [name for _, name in columns], "goods": sorted(goods, key=lambda cell: cell["name"].lower()),
            "bottles": sorted(bottles, key=lambda row: row["menu"].name.lower()), "all_goods": all_goods, "in_store": in_store,
            "in_outlets": all_bottles - in_store, "total": all_goods + all_bottles, "before": before}


def card(item, dari, sampai):
    """Kartu stok satu barang, yang lama dulu: sisa awal, setiap kejadian beserta sisa sesudahnya, lalu sisa akhir. Penjualan diringkas per hari.
    Catatan yang dibatalkan tetap tampil, tetapi tidak mengubah sisa. Entri pembatalnya tidak ditampilkan lagi."""
    book, days, void = live().filter(item=item), {"business_date__range": (dari, sampai)}, cancelled_openings()
    before = book.filter(business_date__lt=dari).aggregate(qty=Sum("qty"), value=Sum("value"))
    rows = [{"date": day["business_date"], "pk": day["last"], "what": "Penjualan sehari", "qty": day["qty"], "value": day["value"], "gone": False}
            for day in book.exclude(sale=None).filter(**days).order_by().values("business_date").annotate(qty=Sum("qty"), value=Sum("value"), last=Max("pk"))
            if day["qty"] or day["value"]]
    for entry in StockEntry.objects.filter(item=item, sale=None, **days).exclude(kind=Kind.CANCEL).select_related("actor", "doc"):
        gone = entry.pk in void or bool(entry.doc and entry.doc.cancelled_at and entry.kind != Kind.COST_FIX)
        rows.append({"date": entry.business_date, "pk": entry.pk, "what": entry.get_kind_display(), "qty": entry.qty, "value": entry.value, "gone": gone,
                     "doc": entry.doc, "counted": entry.counted, "by": entry.actor.display_name if entry.actor else ""})
    qty, value = first = before["qty"] or 0, before["value"] or 0
    rows.sort(key=lambda row: (row["date"], row["pk"]))
    for row in rows:
        if not row["gone"]:
            qty, value = qty + row["qty"], value + row["value"]
        row |= {"left": qty, "worth": value}
    return {"first": first, "rows": rows, "last": (qty, value)}
