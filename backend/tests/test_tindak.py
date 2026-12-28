"""Isi ubin "Perlu ditindak" di Beranda (reports/tindak.py)."""
import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import Device, Outlet, Tenant, User
from core.tenancy import tenant_context
from reports import queries as q
from reports.filters import allowed_outlets
from reports.tindak import perlu_ditindak
from sales.models import CashMovement
from stock.models import Item
from tests.factories import make_sale, make_shift, make_staff

HARI = timezone.localdate()
AWAL = HARI.replace(day=1)


@pytest.fixture
def kemang(tctx):
    return Outlet.objects.create(code="KMG", name="Kemang")


@pytest.fixture
def manager(tctx, outlet):
    return make_staff(tctx, outlet, "Sari", User.Role.MANAGER)


def menu(nama, **lain):
    return Product.objects.create(category=Category.objects.get_or_create(name="Kopi")[0], name=nama, price=18_000, **lain)


def stok(produk, tempat, qty, minimum=5):
    Item.objects.filter(pk=Item.bottle(produk, tempat).pk).update(qty=qty, min_qty=minimum)


def ambil(shift, jumlah, arah="OUT", jenis=""):
    return CashMovement.objects.create(id=uuid.uuid4(), shift=shift, staff=shift.staff, at=timezone.now(), direction=arah,
                                       amount=jumlah, purpose=jenis)


def shift_di(tempat, nama="Andi", **lain):
    return make_shift(tempat, make_staff(tempat.tenant, tempat, nama), **{"day": HARI} | lain)


def isi(user, jenis=None):
    outlets = list(allowed_outlets(user))
    rows = perlu_ditindak(user, outlets, q.device_status([o.pk for o in outlets]))
    return [r for r in rows if jenis in (None, r["jenis"])]


@pytest.fixture
def ramai(outlet, kemang, device):
    """Kelima jenis ada di kedua outlet, dan menu yang berbeda menipis di gudang."""
    Device.objects.create(outlet=kemang, name="HP Kemang")
    Device.objects.update(activated_at=timezone.now(), last_sync_at=timezone.now() - timedelta(hours=25), pending_count=3)
    for tempat, nama, jumlah in ((outlet, "Andi", 15_000), (kemang, "Budi", 70_000)):
        ambil(shift_di(tempat, nama, closed=False), jumlah)
    for nama, tempat in (("Es Kopi Susu", outlet), ("Americano", kemang), ("Teh Lemon", None)):
        stok(menu(nama), tempat, 4)
    for nama in ("Kopi", "Susu"):
        Item.objects.create(name=nama, min_qty=500)


def test_owner_melihat_kelima_jenis(owner, ramai):
    rows = isi(owner)
    assert [r["jenis"] for r in rows] == ["shift", "shift", "hp", "hp", "kas", "stok", "bahan"]
    assert sorted((r["judul"], r["ket"], r["url"]) for r in rows[:2]) == [
        ("Shift Andi terbuka lebih dari 24 jam", "Gerobak Sudirman", None), ("Shift Budi terbuka lebih dari 24 jam", "Kemang", None)]
    assert [(r["judul"], r["ket"], r["url"]) for r in rows[2:]] == [
        ("HP Kasir 1 belum sync lebih dari 24 jam", "Gerobak Sudirman, ada 3 data menunggu saat sync terakhir", None),
        ("HP Kemang belum sync lebih dari 24 jam", "Kemang, ada 3 data menunggu saat sync terakhir", None),
        ("2 kas keluar belum dipilih jenisnya", "Rp85.000 bulan ini belum dihitung di laba rugi",
         f"{reverse('kas_keluar')}?dari={AWAL}&sampai={HARI}&belum=on"),
        ("3 menu menipis", "Gerobak Sudirman, Kemang, Gudang", reverse("botol_list")),
        ("2 bahan menipis", "Di bawah stok minimum", reverse("bahan_list"))]


def test_manager_hanya_melihat_outletnya(manager, ramai):
    assert [(r["judul"], r["ket"], r["url"]) for r in isi(manager)] == [
        ("Shift Andi terbuka lebih dari 24 jam", "Gerobak Sudirman", None),
        ("HP Kasir 1 belum sync lebih dari 24 jam", "Gerobak Sudirman, ada 3 data menunggu saat sync terakhir", None),
        ("1 menu menipis", "Gerobak Sudirman", reverse("botol_list"))]
    manager.outlets.clear()
    assert isi(manager) == []


def test_kosong_kalau_semua_beres(owner, outlet, device):
    Device.objects.update(activated_at=timezone.now(), last_sync_at=timezone.now())
    ambil(shift_di(outlet), 15_000, jenis="DEPOSIT")
    stok(menu("Es Kopi Susu"), outlet, 5)  # tepat di stok minimum: belum menipis
    stok(menu("Americano"), None, 0, minimum=0)
    Item.objects.create(name="Kopi")
    Item.objects.create(name="Sirup lama", min_qty=500, is_active=False)
    assert isi(owner) == []


def test_menu_yang_tidak_dijual_lagi_tidak_dihitung(owner, outlet, kemang):
    stok(menu("Menu lama", is_active=False), outlet, 0)
    stok(menu("Air Mineral", track_stock=False), None, 0)
    stok(menu("Es Kopi Susu"), kemang, 0)
    Outlet.objects.filter(pk=kemang.pk).update(is_active=False)
    assert isi(owner) == []


def test_menu_di_dua_tempat_dihitung_sekali(owner, outlet, kemang):
    es = menu("Es Kopi Susu")
    stok(es, kemang, 4)
    stok(es, outlet, 0)
    assert [(r["judul"], r["ket"]) for r in isi(owner)] == [("1 menu menipis", "Gerobak Sudirman, Kemang")]


def test_stok_minus_ikut_walau_tanpa_stok_minimum(owner, manager, outlet):
    stok(menu("Es Kopi Susu"), outlet, -1, minimum=0)
    Item.objects.create(name="Kopi", qty=-1)
    assert [r["judul"] for r in isi(owner)] == ["1 menu menipis", "1 bahan menipis"]
    assert [r["judul"] for r in isi(manager)] == ["1 menu menipis"]


def test_kas_keluar_yang_dihitung_sama_dengan_halamannya(owner_client, owner, outlet, kemang):
    Outlet.objects.filter(pk=kemang.pk).update(is_active=False)  # kas keluarnya tetap harus dipilih jenisnya
    bulan_ini, lalu = shift_di(outlet), shift_di(outlet, "Lama", day=AWAL - timedelta(1))
    ambil(bulan_ini, 15_000), ambil(shift_di(kemang, "Budi", day=AWAL), 1_000_000)
    ambil(lalu, 30_000), ambil(bulan_ini, 40_000, jenis="PURCHASE"), ambil(bulan_ini, 50_000, arah="IN")
    [kas] = isi(owner, "kas")
    assert (kas["judul"], kas["ket"]) == ("2 kas keluar belum dipilih jenisnya", "Rp1.015.000 bulan ini belum dihitung di laba rugi")
    assert len(owner_client.get(kas["url"]).context["kinds"].rows) == 2


def test_usaha_lain_tidak_terlihat(owner):
    lain = Tenant.objects.create(name="Usaha lain")
    with tenant_context(lain.pk):
        asing = Outlet.objects.create(code="ASG", name="Asing")
        ambil(shift_di(asing, closed=False), 15_000)
        Device.objects.update(activated_at=timezone.now())
        stok(menu("Es Kopi Susu"), asing, 0)
        stok(menu("Americano"), None, 0)
        Item.objects.create(name="Kopi", min_qty=500)
    assert isi(owner) == []


def test_beranda_membawa_data_ubinnya(owner_client, outlet, kemang):
    make_sale(shift_di(outlet), 20_000, items=(("Es Kopi Susu", "Kopi", 4),))
    make_sale(shift_di(kemang, "Budi"), 5_000, "QRIS", items=(("Americano", "Kopi", 1),))
    stok(menu("Es Kopi Susu"), outlet, 0)
    ctx = owner_client.get("/").context
    assert [r["jenis"] for r in ctx["tindak"]] == ["stok"]
    assert [(r["label"], r["persen"]) for r in ctx["per_outlet"]] == [("Gerobak Sudirman", 100), ("Kemang", 25)]
    assert [(r["label"], r["persen"]) for r in ctx["terlaris"]] == [("Es Kopi Susu", 100), ("Americano", 25)]
