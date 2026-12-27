"""Buku stok dan HPP rata-rata (desain §7.6). Semua perubahan stok lewat receive(), issue(), dan cancel().

Nilai stok disimpan sebagai Rupiah bulat di samping jumlahnya, jadi jumlah nilai semua entri selalu sama dengan nilai
stok sekarang. Selisih karena stok minus atau pembatalan ditulis sebagai entri COST_FIX, tidak pernah hilang."""
import uuid
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.utils import timezone

from sales.totals import half_up

from .models import Item, StockBook, StockEntry

Kind = StockEntry.Kind
LIMIT = 10**12  # jumlah dan nilai satu barang harus di bawah ini, supaya hitungannya dan jumlah di daftar tidak melebihi kolom database
DERIVED = (Kind.CANCEL, Kind.COST_FIX)  # ditulis oleh hitungan sendiri, jadi tidak dihitung ulang dan tidak bisa dibatalkan


def lock(item_id):
    """Kunci buku stok usaha ini sampai commit, lalu baca isi barangnya yang terbaru."""
    StockBook.lock()
    return Item.objects.get(pk=item_id)


def worth_of(price, qty):
    """Nilai `qty` barang dalam Rupiah bulat. `price` None = harganya belum diketahui, jadi 0."""
    return int((Decimal(price or 0) * qty).quantize(Decimal(1), ROUND_HALF_UP))


def _set_cost(item, value, qty):
    item.unit_cost = (Decimal(value) / qty).quantize(Decimal("0.000001"), ROUND_HALF_UP)  # sama dengan yang disimpan database


def _add(item, qty, value):
    """Aturan barang masuk. Mengembalikan koreksi HPP."""
    was_minus = item.qty < 0
    item.qty += qty
    item.value += value
    if not was_minus:
        _set_cost(item, item.value, item.qty)
        return 0
    # Yang terlanjur keluar baru diketahui harganya sekarang, jadi seluruh stok dinilai dengan harga yang baru datang
    before, item.value = item.value, worth_of(Decimal(value) / qty, item.qty)
    _set_cost(item, value, qty)
    return item.value - before


def _take(item, qty):
    """Aturan barang keluar. Mengembalikan nilai yang keluar."""
    owned = max(0, min(qty, item.qty))
    worth = (half_up(item.value * owned, item.qty) if owned else 0) + worth_of(item.unit_cost, qty - owned)
    item.qty -= qty
    item.value -= worth
    return worth


def _post(item, kind, qty, value, fix=0, ref=None, business_date=None, counted=None, **extra):
    """Simpan barang, tulis entrinya, lalu koreksi HPP-nya kalau ada. ValidationError kalau angkanya melewati LIMIT, sebelum ada yang tersimpan."""
    if max(abs(item.qty), abs(item.value), abs(value)) >= LIMIT:
        raise ValidationError("Angkanya terlalu besar untuk dihitung. Periksa lagi jumlah dan harganya.")
    item.save(update_fields=["qty", "value", "unit_cost"])
    extra |= {"item": item, "business_date": business_date or timezone.localdate()}
    entry = StockEntry.objects.create(kind=kind, qty=qty, value=value, counted=counted, ref=ref or f"{kind}:{uuid.uuid4()}", **extra)
    if fix:
        StockEntry.objects.create(kind=Kind.COST_FIX, qty=0, value=fix, ref=f"{Kind.COST_FIX}:{uuid.uuid4()}", **extra)
    return entry


def receive(item_id, kind, qty, value, **extra):
    """Barang masuk seharga `value` untuk seluruh `qty`. HPP menjadi rata-rata stok lama dan yang baru datang."""
    item = lock(item_id)
    fix = _add(item, qty, value)
    return _post(item, kind, qty, value, fix, **extra)


def issue(item_id, kind, qty, **extra):
    """Barang keluar dengan HPP sekarang. Stok boleh minus. Nilainya 0 kalau HPP belum pernah diketahui."""
    item = lock(item_id)
    worth = _take(item, qty)
    return _post(item, kind, -qty, -worth, **extra)


def _cancelled(entry):
    return StockEntry.objects.filter(ref=f"CANCEL:{entry.pk}").exists()


def cancel(entry, **extra):
    """Tulis kebalikan `entry` dengan nilai yang sama. None kalau entri itu sudah pernah dibatalkan.

    Sesudahnya stok, nilai, dan HPP sama seperti kalau entri itu tidak pernah ada. Entri lain tidak diubah,
    jadi selisih dari barang yang terlanjur keluar dengan harga salah ditulis sebagai koreksi HPP."""
    if entry.kind in DERIVED:
        raise ValueError(f"Entri {entry.kind} tidak bisa dibatalkan")
    item = lock(entry.item_id)
    if _cancelled(entry):
        return None
    void = {int(ref.removeprefix("CANCEL:")) for ref in item.entries.filter(kind=Kind.CANCEL).values_list("ref", flat=True)}
    before, item.qty, item.value, item.unit_cost = item.value, 0, 0, None
    # ponytail: seluruh buku barang ini dihitung ulang; simpan saldo per entri kalau bukunya sudah ratusan ribu baris
    for pk, qty, value in item.entries.exclude(kind__in=DERIVED).order_by("pk").values_list("pk", "qty", "value"):
        if pk != entry.pk and pk not in void:
            _add(item, qty, value) if qty > 0 else _take(item, -qty)
    fix = item.value - (before - entry.value)
    return _post(item, Kind.CANCEL, -entry.qty, -entry.value, fix, ref=f"CANCEL:{entry.pk}", **extra)


def live_opening(item):
    """Stok awal yang masih berlaku, atau None."""
    entry = item.entries.filter(kind=Kind.OPENING).order_by("-pk").first()
    return entry if entry and not _cancelled(entry) else None


def can_open(item):
    """Stok awal boleh diisi: bukunya kosong, atau stok awal yang lama sudah dibatalkan."""
    return live_opening(item) is None and (is_blank(item) or item.entries.filter(kind=Kind.OPENING).exists())


def is_blank(item):
    """Belum ada apa pun di buku, atau semua isinya sudah dibatalkan."""
    entries = item.entries.exclude(kind=Kind.COST_FIX)
    return entries.count() == 2 * entries.filter(kind=Kind.CANCEL).count()
