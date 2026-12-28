"""Laporan stok (docs/DESAIN-TEKNIS.md §7.8), dihitung langsung dari buku stok. Tanggalnya selalu tanggal bisnis."""
from decimal import Decimal

from django.db.models import Max, Q, Sum

from .models import Item, StockDoc, StockEntry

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


def losses(entries):
    """Barang rusak dan selisih hitung stok di antara `entries`. Yang dibatalkan dianggap tidak pernah ada, dan stok awal dari hitungan pertama
    bukan selisih. Laba rugi memakai saringan yang sama."""
    return entries.filter(kind__in=[Kind.WASTE, Kind.COUNT], doc__cancelled_at=None)


def balances(outlets, day, general):
    """[(barang, stok, nilai)] di akhir `day`. Yang stok dan nilainya nol tidak ikut."""
    sums = live().filter(at(outlets, general), business_date__lte=day).order_by().values_list("item").annotate(qty=Sum("qty"), value=Sum("value"))
    items = {item.pk: item for item in Item.objects.select_related("product").defer("product__photo")}
    return [(items[pk], qty, value) for pk, qty, value in sums if qty or value]


def average(qty, value):
    """Harga rata-rata per satuan dasar. None kalau stoknya nol, atau kalau hasilnya minus: yang terpakai dengan harga salah
    baru dikoreksi di tanggal pembatalannya, jadi nilai di tanggal sebelumnya bisa minus."""
    found = Decimal(value) / qty if qty else None
    return None if found is None or found < 0 else found


def price(item, qty, value):
    """Harga rata-rata per satuan yang biasa dipakai saat belanja, atau '-' kalau tidak ada."""
    return item.price_label(average(qty, value))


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


def purchases(dari, sampai):
    """Pembelian yang tidak dibatalkan: per barang beserta riwayat harganya, dan per pemasok."""
    bought = StockEntry.objects.filter(kind=Kind.PURCHASE, doc__cancelled_at=None, business_date__range=(dari, sampai)).select_related(
        "item__product", "item__outlet", "doc").defer("item__product__photo", "item__outlet__qris_image").order_by("business_date", "pk")
    goods, shops = {}, {}
    for entry in bought:
        good = goods.setdefault(entry.item_id, {"item": entry.item, "name": str(entry.item), "times": 0, "qty": 0, "value": 0, "prices": []})
        good["times"] += 1
        good["qty"] += entry.qty
        good["value"] += entry.value
        good["prices"].append(Decimal(entry.value) / entry.qty)
        shop = shops.setdefault(entry.doc.supplier.casefold(), {"docs": set(), "value": 0, "unpaid": 0})  # "toko jaya" dan "Toko Jaya" satu pemasok
        shop["name"] = entry.doc.supplier or "Tanpa nama"
        shop["docs"].add(entry.doc_id)
        shop["value"] += entry.value
        shop["unpaid"] += entry.value if entry.doc.paid_on is None else 0
    for good in goods.values():
        prices, label = good["prices"], good["item"].price_label
        good |= {"average": price(good["item"], good["qty"], good["value"]), "low": label(min(prices)), "high": label(max(prices)), "last": label(prices[-1])}
    by_value = {"key": lambda row: (-row["value"], row["name"].lower())}
    return {"goods": sorted(goods.values(), **by_value), "shops": sorted(shops.values(), **by_value),
            "total": sum(shop["value"] for shop in shops.values()), "unpaid": sum(shop["unpaid"] for shop in shops.values())}


def batches(dari, sampai):
    """Catatan racik yang tidak dibatalkan, yang lama dulu. `made` = botol yang jadi, `cost` = biaya bahannya."""
    result = Q(entries__kind=Kind.COOK)
    return StockDoc.objects.filter(kind=StockDoc.Kind.COOK, cancelled_at=None, business_date__range=(dari, sampai)).select_related("product", "actor").defer(
        "product__photo").annotate(made=Sum("entries__qty", filter=result), cost=Sum("entries__value", filter=result)).order_by("business_date", "at")


def cooking(dari, sampai):
    """Hasil racik per menu dibanding takaran resepnya, dan HPP per botolnya."""
    menus = {}
    for doc in batches(dari, sampai):
        row = menus.setdefault(doc.product_id, {"name": doc.product.name, "times": 0, "planned": 0, "made": 0, "cost": 0, "prices": []})
        row["times"] += 1
        row["planned"] += doc.planned
        row["made"] += doc.made
        row["cost"] += doc.cost
        row["prices"].append(doc.cost / doc.made)
    for row in menus.values():
        row |= {"yield": f"{round(100 * row['made'] / row['planned'])}%", "average": round(row["cost"] / row["made"]),
                "low": round(min(row["prices"])), "high": round(max(row["prices"])), "last": round(row["prices"][-1])}
    return sorted(menus.values(), key=lambda row: row["name"].lower())


def damage(outlets, dari, sampai, general):
    """Barang rusak dan selisih hitung stok, per lokasi dan per barang. Minus = mengurangi laba."""
    found = losses(StockEntry.objects.filter(at(outlets, general), business_date__range=(dari, sampai)))
    empty = {f"{kind}_{unit}": 0 for kind in (Kind.WASTE, Kind.COUNT) for unit in ("qty", "value")} | {"value": 0}
    goods, places, total = {}, {}, dict(empty)
    items = {item.pk: item for item in Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image")}
    for pk, kind, qty, value in found.order_by().values_list("item", "kind").annotate(qty=Sum("qty"), value=Sum("value")):
        item = items[pk]
        place = item.outlet.name if item.outlet else "Gudang"
        for row in (goods.setdefault(pk, {"item": item, "name": str(item), **empty}), places.setdefault(item.outlet_id, {"name": place, **empty}), total):
            row[f"{kind}_qty"] += qty
            row[f"{kind}_value"] += value
            row["value"] += value
    by_value = {"key": lambda row: (row["value"], row["name"].lower())}  # yang paling merugikan dulu
    return {"goods": sorted((row for row in goods.values() if any(row[key] for key in empty)), **by_value),
            "places": sorted((row for row in places.values() if any(row[key] for key in empty)), **by_value), "total": total}
