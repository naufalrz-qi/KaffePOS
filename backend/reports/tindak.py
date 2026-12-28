"""Isi ubin "Perlu ditindak" di Beranda. Hanya memuat yang jumlahnya lebih dari 0, dengan urutan tetap."""
from django.db.models import Count, F, Q, Sum
from django.urls import reverse
from django.utils import timezone

from core.audit import rupiah
from core.models import User
from sales.models import CashMovement
from stock.models import Item

from . import queries as q


def _row(jenis, judul, ket, url=None):
    return {"jenis": jenis, "judul": judul, "ket": ket, "url": url}


def perlu_ditindak(user, outlets, devices):
    """`outlets`: outlet yang boleh dilihat `user`, urut nama. `devices`: hasil q.device_status() untuk outlet itu."""
    ids, is_owner = [o.pk for o in outlets], user.role == User.Role.OWNER
    rows = [_row("shift", f"Shift {s.staff.display_name} terbuka lebih dari 24 jam", s.outlet.name) for s in q.stale_shifts(ids)]
    rows += [_row("hp", f"{d['nama']} belum sync lebih dari 24 jam",
                  f"{d['outlet']}, ada {d['menunggu']} data menunggu saat sync terakhir") for d in devices if d["telat"]]
    if is_owner:
        rows += _unsorted_cash(ids)
    rows += _low_menus([o for o in outlets if o.is_active], is_owner)
    if is_owner and (n := Item.ingredients.filter(is_active=True, qty__lt=F("min_qty")).count()):
        rows.append(_row("bahan", f"{n} bahan menipis", "Di bawah stok minimum", reverse("bahan_list")))
    return rows


def _unsorted_cash(ids):
    """Saringannya sama dengan halaman Kas keluar, supaya jumlahnya sama dengan yang tampil saat tautannya dibuka."""
    today = timezone.localdate()
    first = today.replace(day=1)
    found = CashMovement.objects.filter(direction=CashMovement.Direction.OUT, purpose="", shift__outlet__in=ids,
                                        shift__business_date__range=(first, today)).aggregate(n=Count("pk"), total=Sum("amount"))
    if not found["n"]:
        return []
    return [_row("kas", f"{found['n']} kas keluar belum dipilih jenisnya",
                 f"Rp{rupiah(found['total'])} bulan ini belum dihitung di laba rugi",
                 f"{reverse('kas_keluar')}?dari={first.isoformat()}&sampai={today.isoformat()}&belum=on")]


def _low_menus(outlets, with_warehouse):
    """Satu menu dihitung sekali walau menipis di beberapa tempat. Stok minus ikut, karena min_qty paling kecil 0."""
    places = Q(outlet__in=[o.pk for o in outlets])
    if with_warehouse:
        places |= Q(outlet=None)
    low = list(Item.objects.filter(places, product__is_active=True, product__track_stock=True, qty__lt=F("min_qty"))
               .values_list("product_id", "outlet_id"))
    if not low:
        return []
    where = {outlet_id for _, outlet_id in low}
    names = [o.name for o in outlets if o.pk in where] + (["Gudang"] if None in where else [])
    return [_row("stok", f"{len({menu for menu, _ in low})} menu menipis", ", ".join(names), reverse("botol_list"))]
