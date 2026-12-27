"""Halaman Stok di dashboard (docs/RENCANA-STOK-KEUANGAN.md bagian 4)."""
import re

import pytest
from django.urls import reverse

from catalog.models import Category, Product
from core.models import AuditLog
from stock import ledger
from stock.models import Item, StockEntry

Kind = StockEntry.Kind


@pytest.fixture
def kopi(tctx):
    return Item.objects.create(name="Kopi", min_qty=500)


@pytest.fixture
def es(tctx):
    return Product.objects.create(category=Category.objects.create(name="Minuman"), name="Es Kopi Susu", price=18_000)


def baris(client, nama, halaman="bahan_list"):
    """Teks satu baris di daftar bahan, atau di halaman stok lain."""
    html = client.get(reverse(halaman)).content.decode()
    tr = next(tr for tr in re.findall(r"<tr>.*?</tr>", html, re.S) if nama in tr)
    return " ".join(re.sub(r"<[^>]+>", " ", tr).split())


def test_owner_menambah_dan_mengubah_bahan(owner_client):
    data = {"name": "Susu UHT", "unit": "ml", "min_qty": 2000, "is_active": "on"}
    assert owner_client.post(reverse("bahan_create"), data).url == reverse("bahan_list")
    susu = Item.objects.get(name="Susu UHT")
    r = owner_client.post(reverse("bahan_create"), data | {"name": "susu uht"})
    assert r.status_code == 200 and "Nama ini sudah dipakai." in r.content.decode()
    owner_client.post(reverse("bahan_update", args=[susu.pk]), data | {"min_qty": 3000})
    assert "Stok minimum: 2.000 → 3.000" in AuditLog.objects.first().detail


def test_satuan_terkunci_setelah_ada_riwayat(owner_client, kopi):
    data = {"name": "Kopi", "unit": "pcs", "min_qty": 0, "is_active": "on"}
    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
    r = owner_client.post(reverse("bahan_update", args=[kopi.pk]), data)
    assert r.status_code == 200 and "Satuan tidak bisa diubah" in r.content.decode()
    assert owner_client.post(reverse("bahan_update", args=[kopi.pk]), data | {"unit": "g"}).status_code == 302


def test_form_ubah_tidak_menimpa_gerakan_stok(owner_client, kopi, monkeypatch):
    periksa = Item.clean

    def clean(self):  # stok masuk tersimpan sesudah form dibaca dan sebelum form disimpan
        periksa(self)
        ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
    monkeypatch.setattr(Item, "clean", clean)
    r = owner_client.post(reverse("bahan_update", args=[kopi.pk]), {"name": "Kopi Gayo", "unit": "g", "min_qty": 0, "is_active": "on"})
    kopi.refresh_from_db()
    assert r.status_code == 302 and (kopi.name, kopi.qty, kopi.value, kopi.unit_cost) == ("Kopi Gayo", 1000, 180_000, 180)


def test_daftar_menandai_menipis_minus_dan_nonaktif(owner_client, kopi):
    ledger.receive(kopi.pk, Kind.OPENING, 1200, 216_000)
    assert baris(owner_client, "Kopi") == "Kopi 1.200 g 180.000 / kg 216.000 Ubah"
    ledger.issue(kopi.pk, Kind.USE, 701)
    assert baris(owner_client, "Kopi").startswith("Kopi Menipis 499 g")
    ledger.issue(kopi.pk, Kind.USE, 500)
    assert baris(owner_client, "Kopi").startswith("Kopi Minus -1 g")
    assert '<mark class="bahaya">-1 g</mark>' in owner_client.get(reverse("bahan_list")).content.decode()
    Item.objects.create(name="Sirup lama", is_active=False)
    assert baris(owner_client, "Sirup lama") == "Sirup lama Nonaktif 0 g - 0 Ubah"


def test_stok_awal_diisi_sekali_dan_bisa_dibatalkan(owner_client, owner, kopi):
    url = reverse("bahan_stok", args=[kopi.pk])
    assert "Simpan stok awal" in owner_client.get(url).content.decode()
    assert owner_client.post(url, {"opening": 1, "qty": "1.000", "value": "180.000"}).url == url
    html = owner_client.get(url).content.decode()
    assert "Simpan stok awal" not in html and "180.000 / kg" in html and "Pak Owner" in html
    assert html.count('aria-current="page">Stok</a>') == 2
    r = owner_client.post(url, {"opening": 1, "qty": 1000, "value": 180_000}, follow=True)  # tombol tertekan dua kali
    assert "Stok awal sudah diisi." in r.content.decode()
    kopi.refresh_from_db()
    assert (kopi.qty, kopi.value) == (1000, 180_000)
    owner_client.post(url, {"cancel": 1})
    owner_client.post(url, {"cancel": 1})
    kopi.refresh_from_db()
    assert (kopi.qty, kopi.value, kopi.unit_cost) == (0, 0, None)
    html = owner_client.get(url).content.decode()
    assert "Simpan stok awal" in html and "Batalkan stok awal" not in html and "Dibatalkan" in html


@pytest.mark.parametrize("salah", [{"qty": 0}, {"qty": -5}, {"qty": ""}, {"qty": "1,5"}, {"qty": "1.5"}, {"value": 0}, {"value": 10**12}])
def test_stok_awal_salah_ditolak(owner_client, kopi, salah):
    r = owner_client.post(reverse("bahan_stok", args=[kopi.pk]), {"opening": 1, "qty": 1000, "value": 180_000} | salah)
    assert r.status_code == 200 and 'class="errorlist"' in r.content.decode()
    assert not kopi.entries.exists()


def test_stok_awal_yang_sebagian_terpakai_bisa_diisi_ulang(owner_client, kopi):
    url = reverse("bahan_stok", args=[kopi.pk])
    owner_client.post(url, {"opening": 1, "qty": 1000, "value": "1.800.000"})  # salah ketik, harusnya 180.000
    ledger.issue(kopi.pk, Kind.USE, 400)
    owner_client.post(url, {"cancel": 1})
    assert "Simpan stok awal" in owner_client.get(url).content.decode()
    owner_client.post(url, {"opening": 1, "qty": 1000, "value": "180.000"})
    kopi.refresh_from_db()
    assert (kopi.qty, kopi.value, kopi.unit_cost) == (600, 108_000, 180)


def test_stok_awal_ditolak_kalau_sudah_ada_riwayat(owner_client, kopi):
    ledger.receive(kopi.pk, Kind.PURCHASE, 10, 1000)
    r = owner_client.post(reverse("bahan_stok", args=[kopi.pk]), {"opening": 1, "qty": 5, "value": 500}, follow=True)
    assert "sudah punya riwayat stok" in r.content.decode() and "Simpan stok awal" not in r.content.decode()
    assert kopi.entries.count() == 1


def test_stok_botol_per_lokasi(owner_client, kopi, es, outlet):
    assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu 0 0 - 18.000"
    r = owner_client.get(reverse("botol", args=[es.pk]), follow=True)
    html = r.content.decode()
    assert "<h2>Es Kopi Susu (Gudang)</h2>" in html and 'aria-current="page">Botol</a>' in html
    owner_client.post(r.redirect_chain[0][0], {"opening": 1, "qty": 20, "value": "159.100"})
    ledger.issue(Item.bottle(es).pk, Kind.SEND, 12)
    ledger.receive(Item.bottle(es, outlet).pk, Kind.SEND, 12, 95_460)
    assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu 8 12 7.955 / pcs 18.000"
    ledger.issue(Item.bottle(es).pk, Kind.SEND, 9)
    assert baris(owner_client, "Es Kopi Susu", "botol_list").startswith("Es Kopi Susu Minus -1 12")
    assert "Es Kopi Susu" not in owner_client.get(reverse("bahan_list")).content.decode()
    assert owner_client.get(reverse("bahan_update", args=[Item.bottle(es).pk])).status_code == 404  # botol bukan bahan


def test_menu_nonaktif_tampil_selama_botolnya_masih_ada(owner_client, es):
    Product.objects.update(is_active=False)
    assert "Es Kopi Susu" not in owner_client.get(reverse("botol_list")).content.decode()
    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 3, 24_000)
    assert baris(owner_client, "Es Kopi Susu", "botol_list").startswith("Es Kopi Susu Nonaktif 3")
