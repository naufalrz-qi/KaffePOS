"""Buku stok dan HPP rata-rata (desain §7.6). Semua perubahan stok lewat receive(), issue(), dan cancel().

Nilai stok disimpan sebagai Rupiah bulat di samping jumlahnya, jadi jumlah nilai semua entri selalu sama dengan nilai
stok sekarang. Selisih karena stok minus atau pembatalan ditulis sebagai entri COST_FIX, tidak pernah hilang."""
import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import F
from django.utils import timezone

from sales.totals import half_up

from .models import Item, StockEntry

Kind = StockEntry.Kind
RECEIPTS = (Kind.OPENING, Kind.PURCHASE)  # entri yang membawa harga beli


def lock(item_id):
    """Kunci baris barang sampai commit (portabel, tanpa select_for_update), lalu baca isinya yang terbaru."""
    Item.objects.filter(pk=item_id).update(qty=F("qty"))
    return Item.objects.get(pk=item_id)


def _worth(price, qty):
    """Nilai `qty` barang dalam Rupiah bulat. `price` None = harganya belum diketahui, jadi 0."""
    return int((Decimal(price or 0) * qty).quantize(Decimal(1), ROUND_HALF_UP))


def _write(item, kind, qty, value, ref=None, business_date=None, **extra):
    item.qty += qty
    item.value += value
    return StockEntry.objects.create(item=item, kind=kind, qty=qty, value=value, ref=ref or f"{kind}:{uuid.uuid4()}",
                                     business_date=business_date or timezone.localdate(), **extra)


def _settle(item, price, revalue, **extra):
    """Hitung HPP lalu simpan. `revalue`, atau stok yang habis atau minus: seluruh stok dinilai dengan `price`."""
    if revalue or item.qty <= 0:
        gap = _worth(price, item.qty) - item.value
        if gap:
            _write(item, Kind.COST_FIX, 0, gap, **extra)
        item.unit_cost = price
    else:
        item.unit_cost = Decimal(item.value) / item.qty
    item.save(update_fields=["qty", "value", "unit_cost"])


def receive(item_id, kind, qty, value, **extra):
    """Barang masuk seharga `value` untuk seluruh `qty`. HPP menjadi rata-rata stok lama dan yang baru datang."""
    item = lock(item_id)
    minus = item.qty < 0  # yang terlanjur keluar baru diketahui harganya sekarang
    entry = _write(item, kind, qty, value, **extra)
    _settle(item, Decimal(value) / qty, minus, **extra)
    return entry


def issue(item_id, kind, qty, **extra):
    """Barang keluar dengan HPP sekarang. Stok boleh minus. Nilainya 0 kalau HPP belum pernah diketahui."""
    item = lock(item_id)
    owned = max(0, min(qty, item.qty))
    value = half_up(item.value * owned, item.qty) if owned else 0
    entry = _write(item, kind, -qty, -value - _worth(item.unit_cost, qty - owned), **extra)
    item.save(update_fields=["qty", "value"])
    return entry


def _cancelled(entry):
    return StockEntry.objects.filter(ref=f"CANCEL:{entry.pk}").exists()


def cancel(entry, **extra):
    """Tulis kebalikan `entry` dengan nilai yang sama. None kalau entri itu sudah pernah dibatalkan."""
    item = lock(entry.item_id)
    if _cancelled(entry):
        return None
    since = item.entries.filter(pk__gt=entry.pk)
    revalue = item.qty < 0 or since.filter(kind=Kind.COST_FIX).exists()
    price = item.unit_cost
    result = _write(item, Kind.CANCEL, -entry.qty, -entry.value, ref=f"CANCEL:{entry.pk}", **extra)
    if entry.kind in RECEIPTS:
        # Yang keluar sesudahnya membawa harga dari entri ini, jadi sisa stok dinilai dengan harga beli sah terakhir.
        revalue = revalue or since.filter(qty__lt=0).exclude(kind=Kind.CANCEL).exists()
        receipts = item.entries.filter(kind__in=RECEIPTS).order_by("-pk")
        valid = next((e for e in receipts if not _cancelled(e)), None)
        if valid:
            price = Decimal(valid.value) / valid.qty
        elif item.qty == 0:
            price = None  # tidak ada lagi harga yang sah
    _settle(item, price, revalue, **extra)
    return result


def live_opening(item):
    """Stok awal yang masih berlaku, atau None."""
    entry = item.entries.filter(kind=Kind.OPENING).order_by("-pk").first()
    return entry if entry and not _cancelled(entry) else None


def is_blank(item):
    """Belum ada apa pun di buku, atau semua isinya sudah dibatalkan."""
    entries = item.entries.exclude(kind=Kind.COST_FIX)
    return entries.count() == 2 * entries.filter(kind=Kind.CANCEL).count()
