"""Catatan gudang (desain §7.6). Satu catatan menulis beberapa entri buku stok sekaligus, dan dibatalkan sekaligus."""
from collections import Counter

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from sales.totals import half_up

from . import ledger
from .models import Item, Recipe, StockBook, StockDoc, StockEntry

Kind = StockEntry.Kind


def _origin(doc):
    return {"doc": doc, "actor": doc.actor, "business_date": doc.business_date}


def purchase(doc, lines):
    """`lines`: (barang, jumlah, total harga)."""
    doc.save(force_insert=True)
    for item, qty, value in lines:
        ledger.receive(item.pk, Kind.PURCHASE, qty, value, **_origin(doc))


def cook(doc, recipe, made):
    """Bahan berkurang menurut takaran untuk `doc.planned` botol. Biayanya dibagi ke `made` botol yang benar-benar jadi.

    ValidationError kalau biayanya Rp0, jadi panggil di dalam transaction.atomic()."""
    doc.save(force_insert=True)
    cost = 0
    for line in recipe.lines.all():
        qty = half_up(line.qty * doc.planned, recipe.yield_qty)
        if qty:
            cost -= ledger.issue(line.item_id, Kind.USE, qty, **_origin(doc)).value
    if not cost:
        raise ValidationError("Biaya bahannya menjadi Rp0, jadi HPP botolnya tidak bisa dihitung. Naikkan takarannya, atau periksa harga bahannya.")
    ledger.receive(Item.bottle(doc.product).pk, Kind.COOK, made, cost, **_origin(doc))


def move(doc, lines):
    """Kirim ke outlet, atau retur ke gudang. `lines`: (menu, jumlah). Nilainya ikut pindah, jadi HPP di tujuan mengikuti asalnya."""
    doc.save(force_insert=True)
    for product, qty in lines:
        source, target = Item.bottle(product), Item.bottle(product, doc.outlet)
        if doc.kind == StockDoc.Kind.RETURN:
            source, target = target, source
        worth = -ledger.issue(source.pk, doc.kind, qty, **_origin(doc)).value
        ledger.receive(target.pk, doc.kind, qty, worth, **_origin(doc))


def guess(product):
    """Perkiraan HPP botol yang belum pernah tercatat masuk di outletnya: HPP di gudang, atau hitungan resepnya. None kalau keduanya belum ada."""
    stored = Item.objects.filter(product=product, outlet=None).first()
    recipe = Recipe.objects.filter(product=product).first()
    return stored.unit_cost if stored and stored.unit_cost is not None else recipe and recipe.unit_cost


def _since(doc, items):
    """Perubahan jumlah tiap barang yang terjadi sesudah hitungan `doc`, tetapi lebih dulu tercatat. Hanya ada kalau hitungannya dari HP yang
    terlambat mengirim. Catatan dashboard dilihat tanggal dan jamnya: yang tanggalnya sebelum hari menghitung dianggap sudah ikut terhitung,
    walaupun baru dicatat sesudahnya. Catatan HP dilihat jamnya saja, karena tanggalnya mengikuti shift."""
    changes, day = Counter(), timezone.localdate(doc.at)
    found = StockEntry.objects.filter(item__in=items, at__gt=doc.at).values_list(
        "item", "qty", "kind", "at", "doc__at", "doc__business_date", "doc__device", "sale__created_at", "sale__voided_at")
    for item, qty, kind, at, noted, date, device, sold, voided in found:
        if sold:
            at = voided if kind == Kind.CANCEL else sold
        elif noted:  # juga untuk pembatalannya: catatan yang batal dianggap tidak pernah ada
            at = noted if device or date >= day else doc.at
        if at > doc.at:
            changes[item] += qty
    return changes


def count(doc, lines):
    """Samakan stok dengan hasil hitung fisik pada `doc.at`. `lines`: (barang, hasil hitung, perkiraan HPP kalau HPP-nya belum diketahui)."""
    doc.save(force_insert=True)
    since, entries = _since(doc, [item.pk for item, *_ in lines]), []
    for item, counted, price in lines:
        item, extra = ledger.lock(item.pk), _origin(doc) | {"counted": counted}
        missing = item.qty - since[item.pk] - counted
        if missing >= 0:  # yang cocok ikut dicatat, sebagai tanda sudah dihitung
            entries.append(ledger.issue(item.pk, Kind.COUNT, missing, **extra))
        else:
            # Barang yang belum pernah tercatat masuk adalah stok awal, bukan selisih yang menguntungkan
            kind, price = (Kind.OPENING, price) if item.unit_cost is None else (Kind.COUNT, item.unit_cost)
            entries.append(ledger.receive(item.pk, kind, -missing, ledger.worth_of(price, -missing), **extra))
    absorb(doc.outlet_id, doc.at, entries)


def absorb(outlet, at, entries):
    """`entries` terjadi pada `at`, tetapi baru sampai sekarang. Kalau botolnya sudah dihitung sesudah itu, hasil hitungnya sudah
    memuat kejadian ini. Jadi yang dibetulkan selisih hitungannya, dan stoknya tetap sama dengan hasil hitung."""
    counts = list(StockDoc.objects.filter(kind=StockDoc.Kind.COUNT, outlet=outlet, cancelled_at=None, at__gt=at))
    for entry in entries if counts else []:
        first = StockEntry.objects.filter(doc__in=counts, item=entry.item, counted__isnull=False).order_by("doc__at", "pk").first()
        if first is None or not entry.qty or entry.item.unit_cost is None:  # HPP belum diketahui: biarkan minus sampai kirimannya dicatat
            continue
        extra = {"doc": first.doc, "actor": entry.actor, "business_date": first.business_date}
        if entry.qty < 0:
            ledger.receive(entry.item_id, first.kind, -entry.qty, -entry.value, **extra)
        else:
            ledger.issue(entry.item_id, first.kind, entry.qty, **extra)


def waste(doc, lines):
    """Barang yang rusak, tumpah, atau basi. `lines`: (barang, jumlah). Nilainya 0 kalau HPP-nya belum diketahui; biayanya menyusul lewat COST_FIX."""
    doc.save(force_insert=True)
    absorb(doc.outlet_id, doc.at, [ledger.issue(item.pk, Kind.WASTE, qty, **_origin(doc)) for item, qty in lines])


def item_lines(doc):
    """Isi catatan per barang, urut nama. `doc.moves` diisi views.docs()."""
    rows = {}
    for entry in doc.moves:
        row = rows.setdefault(entry.item_id, {"item": entry.item, "name": entry.item.product or entry.item.name, "qty": 0, "value": 0,
                                              "counted": None, "opening": False})
        row["qty"] += entry.qty
        row["value"] += entry.value
        if entry.counted is not None:
            row |= {"counted": entry.counted, "opening": entry.kind == Kind.OPENING}
    for row in rows.values():
        if row["counted"] is not None:
            row["recorded"] = row["counted"] - row["qty"]
    return sorted(rows.values(), key=lambda row: str(row["name"]).lower())


def recounted(doc):
    """Nama barang di catatan ini yang sudah dihitung fisik sesudahnya. Hasil hitung itu sudah memuat catatan ini, atau justru
    kekurangannya, jadi mengubahnya sekarang membuat stoknya meleset."""
    after = Q(doc__at__gt=doc.at)
    if not doc.device_id:  # tanggal catatan HP mengikuti shift, jadi hanya jamnya yang berarti
        after |= Q(doc__at__date__gt=doc.business_date)
    later = StockEntry.objects.filter(counted__isnull=False, doc__cancelled_at=None, item__in=doc.entries.values("item")).exclude(doc=doc).filter(after)
    return sorted({product or name for product, name in later.values_list("item__product__name", "item__name")})


@transaction.atomic
def cancel(doc, actor):
    """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan. Kalau satu entri ditolak, semuanya tidak jadi."""
    StockBook.lock()
    if not StockDoc.objects.filter(pk=doc.pk, cancelled_at=None).update(cancelled_at=timezone.now()):
        return False
    for entry in doc.entries.exclude(kind__in=ledger.DERIVED).order_by("-pk"):
        ledger.cancel(entry, doc=doc, actor=actor)
    return True
