"""Hitung stok dan barang rusak di dashboard (docs/DESAIN-TEKNIS.md §7.6)."""
import re
import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import Outlet
from stock import ledger, warehouse
from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry

Kind = StockEntry.Kind


@pytest.fixture
def es(tctx):
    return Product.objects.create(category=Category.objects.create(name="Minuman"), name="Es Kopi Susu", price=18_000)


@pytest.fixture
def latte(es):
    return Product.objects.create(category=es.category, name="Latte", price=20_000)


@pytest.fixture
def botol(es, outlet):
    """20 botol di outlet, HPP Rp8.000."""
    item = Item.bottle(es, outlet)
    ledger.receive(item.pk, Kind.SEND, 20, 160_000)
    return item


def isian(*isi, **lain):
    """Isian form. `isi`: (menu atau bahan, jumlah)."""
    return {"id": uuid.uuid4(), "note": ""} | {f"qty_{barang.pk.hex}": jumlah for barang, jumlah in isi} | lain


def tabel(client, url):
    """Isi tiap baris tabel terakhir di halaman."""
    html = client.get(url).content.decode().split("<table>")[-1]
    return [" ".join(re.sub("<[^>]+>", " ", tr).split()) for tr in re.findall(r"<tr>\s*<td.*?</tr>", html, re.S)]


def isi(item):
    item.refresh_from_db()
    assert sum(item.entries.values_list("value", flat=True)) == item.value
    return item.qty, item.value


def test_manager_menghitung_stok_outletnya(manager_client, es, latte, botol, outlet):
    ledger.receive(Item.bottle(latte, outlet).pk, Kind.SEND, 5, 50_000)
    teh = Item.bottle(Product.objects.create(category=es.category, name="Teh", price=8_000), outlet)
    ledger.receive(teh.pk, Kind.SEND, 7, 7_000)
    Item.objects.create(name="Kopi bubuk")
    assert "Kopi bubuk" not in manager_client.get(reverse("hitung_create", args=[outlet.pk])).content.decode()  # bahan hanya ada di gudang
    r = manager_client.post(reverse("hitung_create", args=[outlet.pk]), isian((es, "18"), (latte, "6"), (teh.product, "7"), note="Tutup toko"))
    doc = StockDoc.objects.get()
    assert r.url == reverse("catatan", args=[doc.pk]) and (doc.kind, doc.outlet, doc.actor.display_name) == ("COUNT", outlet, "Sari")
    assert isi(botol) == (18, 144_000) and isi(Item.bottle(latte, outlet)) == (6, 60_000) and isi(teh) == (7, 7_000)
    assert tabel(manager_client, r.url) == ["Es Kopi Susu 20 18 -2", "Latte 5 6 +1", "Teh 7 7 0"]
    halaman = manager_client.get(r.url).content.decode() + manager_client.get(reverse("hitung_list")).content.decode()
    assert "16.000" not in halaman and "10.000" not in halaman and "Nilai" not in halaman and "Tutup toko" in halaman
    assert tabel(manager_client, reverse("hitung_list"))[0].endswith("Hitung Gerobak Sudirman Es Kopi Susu: -2 Latte: +1 3 barang dihitung")
    manager_client.post(r.url, {"cancel": 1})
    assert isi(botol) == (20, 160_000) and "Dibatalkan" in tabel(manager_client, reverse("hitung_list"))[0]


def test_owner_menghitung_gudang_termasuk_bahan(owner_client, es):
    kopi, gudang = Item.objects.create(name="Kopi"), Item.bottle(es)
    ledger.receive(kopi.pk, Kind.PURCHASE, 1000, 180_000)
    ledger.receive(gudang.pk, Kind.COOK, 10, 80_000)
    for nama, sisa in (("Gula sisa", 5), ("Vanila habis", 0)):  # yang nonaktif tetap bisa dihitung selama masih ada
        Item.objects.create(name=nama, is_active=False, qty=sisa)
    form = owner_client.get(reverse("hitung_create")).content.decode()
    assert "Gula sisa" in form and "Vanila habis" not in form
    r = owner_client.post(reverse("hitung_create"), isian((kopi, "950"), (es, "0")))
    assert isi(kopi) == (950, 171_000) and isi(gudang) == (0, 0)
    assert tabel(owner_client, r.url) == ["Es Kopi Susu 10 0 -10 -80.000", "Kopi 1.000 950 -50 -9.000"]
    assert "Lokasi: <strong>Gudang</strong>" in owner_client.get(r.url).content.decode()


@pytest.mark.parametrize("asal", ["gudang", "resep"])
def test_hitungan_pertama_menjadi_stok_awal(owner_client, es, outlet, asal):
    """12 botol terjual sebelum ada kiriman yang tercatat, lalu yang ada di outlet dihitung 30."""
    if asal == "gudang":
        ledger.receive(Item.bottle(es).pk, Kind.OPENING, 10, 80_000)
    else:
        susu = Item.objects.create(name="Susu", unit="ml")
        ledger.receive(susu.pk, Kind.PURCHASE, 1000, 40_000)
        RecipeLine.objects.create(recipe=Recipe.objects.create(product=es, yield_qty=2), item=susu, qty=400)
    botol = Item.bottle(es, outlet)
    ledger.issue(botol.pk, Kind.SALE, 12)
    r = owner_client.post(reverse("hitung_create", args=[outlet.pk]), isian((es, "30")))
    assert isi(botol) == (30, 240_000)
    assert [(e.kind, e.qty, e.value, e.counted) for e in botol.entries.order_by("pk")] == [
        ("SALE", -12, 0, None), ("OPENING", 42, 336_000, 30), ("COST_FIX", 0, -96_000, None)]
    assert tabel(owner_client, r.url) == ["Es Kopi Susu Stok awal -12 30 +42 +336.000"]
    assert "stok awal 30" in tabel(owner_client, reverse("hitung_list"))[0]
    stok = reverse("bahan_stok", args=[botol.pk])  # stok awalnya milik catatan itu, jadi tidak dibatalkan sendirian
    html = owner_client.get(stok).content.decode()
    assert "Batalkan stok awal" not in html and "Simpan stok awal" not in html
    owner_client.post(stok, {"cancel": 1})
    assert isi(botol) == (30, 240_000)
    owner_client.post(r.url, {"cancel": 1})
    assert isi(botol) == (-12, 0) and botol.unit_cost is None


def test_barang_yang_harganya_belum_diketahui_ditolak(owner_client, es, latte, botol, outlet):
    kopi = Item.objects.create(name="Kopi")
    for url, barang in ((reverse("hitung_create", args=[outlet.pk]), latte), (reverse("hitung_create"), kopi), (reverse("hitung_create"), latte)):
        r = owner_client.post(url, isian((barang, "3")))
        assert r.status_code == 200 and "Belum bisa dihitung, karena pembelian, racik, atau stok awalnya" in r.content.decode()
    assert not StockDoc.objects.exists()
    owner_client.post(reverse("hitung_create", args=[outlet.pk]), isian((latte, "0"), (es, "20")))  # memang tidak ada: tidak perlu harga
    assert StockDoc.objects.get().entries.count() == 2 and Item.bottle(latte, outlet).unit_cost is None


@pytest.mark.parametrize("jumlah, pesan", [("", "Isi hasil hitung minimal satu barang."), ("-1", "lebih besar dari atau sama dengan 0"),
                                           ("1,5", "Isi dengan bilangan bulat"), ("100001", "lebih kecil dari atau sama dengan 100000")])
def test_hitungan_salah_ditolak(manager_client, es, botol, outlet, jumlah, pesan):
    r = manager_client.post(reverse("hitung_create", args=[outlet.pk]), isian((es, jumlah)))
    assert r.status_code == 200 and pesan in r.content.decode()
    assert isi(botol) == (20, 160_000) and not StockDoc.objects.exists()


def test_simpan_tertekan_dua_kali(manager_client, es, botol, outlet):
    alamat, data = reverse("hitung_create", args=[outlet.pk]), isian((es, "18"))
    pertama = manager_client.post(alamat, data).url
    ledger.issue(botol.pk, Kind.SALE, 1)  # terjual di antara dua tekanan
    assert manager_client.post(alamat, data).url == pertama and isi(botol) == (17, 136_000)


def test_manager_hanya_untuk_outletnya(manager_client, es, outlet):
    lain, orang = Outlet.objects.create(code="TKO01", name="Toko Kemang"), manager_client.get(reverse("home")).wsgi_request.user
    ledger.receive(Item.bottle(es, lain).pk, Kind.SEND, 5, 40_000)
    assert manager_client.get(reverse("hitung_create")).status_code == 403
    for r in (manager_client.get(reverse("hitung_create", args=[lain.pk])), manager_client.post(reverse("hitung_create", args=[lain.pk]), isian((es, "1")))):
        assert r.status_code == 404
    beli, hitung = StockDoc(kind="PURCHASE", business_date="2026-12-01", outlet=outlet), StockDoc(kind="COUNT", business_date="2026-12-01", outlet=lain, actor=orang)
    gudang = StockDoc(kind="COUNT", business_date="2026-12-01")
    beli.save()
    for doc in (hitung, gudang):
        warehouse.count(doc, [(Item.bottle(es, doc.outlet), 0, None)])
    for doc in (beli, hitung, gudang):
        alamat = reverse("catatan", args=[doc.pk])
        assert manager_client.get(alamat).status_code == manager_client.post(alamat, {"cancel": 1}).status_code == 404
        assert StockDoc.objects.get(pk=doc.pk).cancelled_at is None
    assert tabel(manager_client, reverse("hitung_list")) == ["Belum ada catatan."]


def test_manager_mencatat_barang_rusak(manager_client, es, botol, outlet):
    alamat = reverse("rusak_create", args=[outlet.pk])
    data = isian((es, "3"), business_date=timezone.localdate() - timedelta(1), note="Tumpah")
    r = manager_client.post(alamat, data)
    doc = StockDoc.objects.get()
    assert r.url == manager_client.post(alamat, data).url == reverse("catatan", args=[doc.pk])
    assert (doc.kind, doc.outlet, doc.business_date) == ("WASTE", outlet, data["business_date"]) and isi(botol) == (17, 136_000)
    assert doc.entries.get().kind == Kind.WASTE  # bukan selisih hitung stok, supaya kerugiannya terpisah di laporan
    assert tabel(manager_client, r.url) == ["Es Kopi Susu -3"]
    halaman = manager_client.get(r.url).content.decode()
    assert "Alasan: <strong>Tumpah</strong>" in halaman and "24.000" not in halaman and "Nilai" not in halaman
    assert tabel(manager_client, reverse("hitung_list"))[0].endswith("Rusak Gerobak Sudirman Es Kopi Susu: -3 Tumpah")
    manager_client.post(r.url, {"cancel": 1})
    assert isi(botol) == (20, 160_000)


def test_owner_mencatat_barang_rusak_di_gudang(owner_client, es):
    susu, gudang = Item.objects.create(name="Susu", unit="ml"), Item.bottle(es)
    ledger.receive(susu.pk, Kind.PURCHASE, 1000, 18_000)
    r = owner_client.post(reverse("rusak_create"), isian((susu, "250"), (es, "2"), business_date=timezone.localdate(), note="Basi"))
    assert isi(susu) == (750, 13_500) and isi(gudang) == (-2, 0)  # botolnya belum pernah tercatat masuk
    assert tabel(owner_client, r.url) == ["Es Kopi Susu -2 0", "Susu -250 -4.500"]
    ledger.receive(gudang.pk, Kind.COOK, 10, 80_000)
    assert isi(gudang) == (8, 64_000) and gudang.entries.get(kind=Kind.COST_FIX).value == -16_000


@pytest.mark.parametrize("jumlah, lain, pesan", [("0", {}, "lebih besar dari atau sama dengan 1"), ("", {}, "Isi jumlah minimal satu barang."),
                                                 ("1", {"note": " "}, "Bidang ini tidak boleh kosong"), ("1", {"business_date": "2020-01-01"}, "paling lama 90 hari")])
def test_barang_rusak_salah_ditolak(manager_client, es, botol, outlet, jumlah, lain, pesan):
    r = manager_client.post(reverse("rusak_create", args=[outlet.pk]), isian((es, jumlah), **{"business_date": timezone.localdate(), "note": "x"} | lain))
    assert r.status_code == 200 and pesan in r.content.decode()
    assert isi(botol) == (20, 160_000) and not StockDoc.objects.exists()


def test_manager_tidak_mencatat_rusak_di_tempat_lain(manager_client):
    lain = Outlet.objects.create(code="TKO01", name="Toko Kemang")
    assert manager_client.get(reverse("rusak_create", args=[lain.pk])).status_code == 404
    assert manager_client.get(reverse("rusak_create")).status_code == 403


def pesan(client, url, data=None):
    """Isi pesan di halaman yang tampil setelah menyimpan."""
    html = client.post(url, data or {"cancel": 1}, follow=True).content.decode().split("<main")[1].split("<nav")[0]
    return " ".join(re.sub("<[^>]+>", " ", html).split())


def test_hitungan_lama_tidak_bisa_dibatalkan(manager_client, es, latte, botol, outlet):
    alamat = reverse("hitung_create", args=[outlet.pk])
    ledger.receive(Item.bottle(latte, outlet).pk, Kind.SEND, 5, 50_000)
    lama = manager_client.post(alamat, isian((es, "15"), (latte, "5"))).url
    baru = manager_client.post(alamat, isian((es, "14"))).url
    assert "Es Kopi Susu sudah dihitung lagi sesudahnya, jadi hitungan ini tidak bisa dibatalkan." in pesan(manager_client, lama)
    assert isi(botol) == (14, 112_000)
    for catatan in (baru, lama):  # yang baru dulu, sesudah itu yang lama bisa
        assert "dibatalkan." not in pesan(manager_client, catatan)
    assert isi(botol) == (20, 160_000)
    assert "sudah dihitung" not in pesan(manager_client, lama)  # sudah batal, tombolnya tertekan lagi


def test_catatan_lama_sesudah_dihitung_diberi_peringatan(owner_client, es, latte, outlet):
    for menu in (es, latte):
        ledger.receive(Item.bottle(menu).pk, Kind.OPENING, 100, 800_000)
    hari, kirim = timezone.localdate(), reverse("kirim_create", args=[outlet.pk])
    r = owner_client.post(kirim, isian((es, "50"), business_date=hari))
    assert "sudah dihitung" not in owner_client.get(r.url).content.decode()
    owner_client.post(reverse("hitung_create", args=[outlet.pk]), isian((es, "40")))
    peringatan = "Es Kopi Susu sudah dihitung sesudah tanggal catatan ini, jadi stoknya sekarang bisa salah. Hitung ulang supaya benar."
    assert peringatan in pesan(owner_client, r.url)  # kiriman sebelum dihitung dibatalkan
    assert "sudah dihitung" not in pesan(owner_client, r.url)  # tombolnya tertekan lagi
    assert "sudah dihitung" not in pesan(owner_client, kirim, isian((latte, "1"), business_date=hari - timedelta(1)))  # Latte belum pernah dihitung
    assert "sudah dihitung" not in pesan(owner_client, kirim, isian((es, "10"), business_date=hari))
    assert peringatan in pesan(owner_client, kirim, isian((es, "10"), business_date=hari - timedelta(1)))
    assert StockDoc.objects.filter(kind="SEND").count() == 4  # hanya peringatan, tetap tersimpan
