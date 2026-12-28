"""Halaman Stok di dashboard (docs/RENCANA-STOK-KEUANGAN.md bagian 4)."""
import re
import uuid
from datetime import date, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, ModifierGroup, ModifierOption, Product
from core.models import AuditLog, Outlet, User
from stock import ledger
from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry
from tests.factories import make_sale, make_shift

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
    assert html.count('aria-current="page">Bahan</a>') == 3  # dua menu dan baris tab di HP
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
    assert "<h2>Es Kopi Susu (Gudang)</h2>" in html and 'aria-current="page">Stok sekarang</a>' in html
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


@pytest.fixture
def dapur(tctx):
    """Bahan dengan harga dari docs/RENCANA-STOK-KEUANGAN.md bagian 1, dan takaran resepnya untuk 20 botol."""
    takaran = {}
    for nama, satuan, isi, harga, dipakai in (("Kopi", "g", 1000, 180_000, 400), ("Susu", "ml", 12_000, 216_000, 3000), ("Gula", "g", 5000, 85_000, 300),
                                              ("Botol dan tutup", "pcs", 200, 240_000, 20), ("Label", "pcs", 500, 100_000, 20)):
        bahan = Item.objects.create(name=nama, unit=satuan)
        ledger.receive(bahan.pk, Kind.OPENING, isi, harga)
        takaran[f"qty_{bahan.pk.hex}"] = dipakai
    return takaran


def isi_resep(client, url, isian):
    """Kirim form resep yang baru dibuka."""
    return client.post(url, isian | {"seen": client.get(url).context["form"]["seen"].value()}, follow=True)


def test_resep_menampilkan_perkiraan_hpp(owner_client, dapur, es):
    assert baris(owner_client, "Es Kopi Susu", "resep_list") == "Es Kopi Susu Belum ada resep - - 18.000 -"
    url = reverse("resep", args=[es.pk])
    assert owner_client.post(url, dapur | {"yield_qty": 20}).url == reverse("resep_list")
    assert baris(owner_client, "Es Kopi Susu", "resep_list") == "Es Kopi Susu 20 botol 7.955 18.000 10.045 (56%)"
    log = AuditLog.objects.first()
    assert log.detail == "Resep Es Kopi Susu: 20 botol, Botol dan tutup 20 pcs, Gula 300 g, Kopi 400 g, Label 20 pcs, Susu 3.000 ml"
    kopi, gula = Item.objects.get(name="Kopi"), Item.objects.get(name="Gula")
    Item.objects.filter(pk=kopi.pk).update(is_active=False)
    html = owner_client.get(url).content.decode()
    assert f'name="qty_{kopi.pk.hex}" value="400"' in html and "Gula (g)" in html  # yang dipakai tetap tampil walaupun nonaktif
    isi_resep(owner_client, url, dapur | {"yield_qty": 20, f"qty_{gula.pk.hex}": ""})
    assert Recipe.objects.get().lines.count() == 4
    ledger.cancel(ledger.live_opening(kopi))
    assert baris(owner_client, "Es Kopi Susu", "resep_list") == "Es Kopi Susu 20 botol - 18.000 -"  # harga kopi tidak diketahui
    owner_client.post(url, {"delete": 1})
    assert not Recipe.objects.exists() and AuditLog.objects.first().detail == "Resep Es Kopi Susu: dihapus"


def test_resep_salah_ditolak(owner_client, dapur, es):
    url = reverse("resep", args=[es.pk])
    for isi, pesan in (({"yield_qty": 20}, "Isi takaran minimal satu bahan."), (dapur, 'class="errorlist"'),
                       (dapur | {"yield_qty": 0}, 'class="errorlist"'), (dapur | {"yield_qty": 20, next(iter(dapur)): "0,5"}, "Isi dengan bilangan bulat")):
        r = owner_client.post(url, isi)
        assert r.status_code == 200 and pesan in r.content.decode()
    assert not Recipe.objects.exists()


def teks(client, url):
    """Isi halaman tanpa menu dan tanpa tag."""
    return " ".join(re.sub(r"<[^>]+>", " ", client.get(url).content.decode().split("<main")[1]).split())


def beli(*isian, **lain):
    """Isian form pembelian. `isian`: (barang, jumlah kemasan, isi per kemasan, total harga)."""
    data = {"id": uuid.uuid4(), "business_date": timezone.localdate(), "paid": "on"} | lain
    for barang, *angka in isian:
        data |= {f"{nama}_{barang.pk.hex}": n for nama, n in zip(("packs", "size", "value"), angka)}
    return data


def test_pembelian_menambah_stok_dan_hpp(owner_client, owner, kopi):
    susu = Item.objects.create(name="Susu", unit="ml")
    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
    kemarin = timezone.localdate() - timedelta(1)
    data = beli((kopi, 3, "1.000", "630.000"), (susu, 2, 12_000, 432_000), supplier="Toko Biji", note="Nota 17", business_date=kemarin)
    r = owner_client.post(reverse("pembelian_create"), data)
    doc = StockDoc.objects.get()
    assert r.url == reverse("catatan", args=[doc.pk]) and (doc.pk, doc.paid_on, doc.actor) == (data["id"], kemarin, owner)
    kopi.refresh_from_db()
    assert (kopi.qty, kopi.value, kopi.unit_cost) == (4000, 810_000, 202.5)
    assert set(doc.entries.values_list("business_date", "actor")) == {(kemarin, owner.pk)}
    isi = teks(owner_client, r.url)
    assert "Total: 1.062.000 Beli di: Toko Biji Catatan: Nota 17 Dicatat oleh Pak Owner" in isi
    assert "Kopi +3.000 g +630.000 210.000 / kg Susu +24.000 ml +432.000 18.000 / liter" in isi
    assert baris(owner_client, "Toko Biji", "pembelian_list") == f"{kemarin:%d/%m/%Y} Toko Biji 1.062.000"
    assert f'href="{r.url}">Pembelian</a>' in owner_client.get(reverse("bahan_stok", args=[kopi.pk])).content.decode()
    r = owner_client.post(reverse("pembelian_create"), data, follow=True)  # tombol tertekan dua kali
    assert "sudah tersimpan sebelumnya" in r.content.decode() and StockDoc.objects.count() == 1 and kopi.entries.count() == 2


def test_pembelian_yang_belum_dibayar(owner_client, kopi):
    data = beli((kopi, 1, 1000, 180_000), supplier="Toko Biji")
    del data["paid"]
    url = owner_client.post(reverse("pembelian_create"), data).url
    assert "Belum dibayar" in baris(owner_client, "Toko Biji", "pembelian_list")
    hari = timezone.localdate()
    r = owner_client.post(url, {"pay": 1, "paid_on": hari + timedelta(1)})
    assert r.status_code == 200 and "Isi tanggal antara hari pembelian dan hari ini." in r.content.decode()
    owner_client.post(url, {"pay": 1, "paid_on": hari})
    assert StockDoc.objects.get().paid_on == hari and "Belum dibayar" not in baris(owner_client, "Toko Biji", "pembelian_list")
    log = AuditLog.objects.get()
    assert log.detail == f"Pembelian {hari:%d/%m/%Y} Toko Biji — Dibayar tanggal: - → {hari}"
    owner_client.post(url, {"pay": 1, "paid_on": hari})
    assert AuditLog.objects.count() == 1  # tidak ada yang berubah
    owner_client.post(url, {"pay": 1, "paid_on": ""})
    assert StockDoc.objects.get().paid_on is None


def test_pembelian_dibatalkan(owner_client, kopi):
    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
    url = owner_client.post(reverse("pembelian_create"), beli((kopi, 1, 1000, 1_800_000), supplier="Toko Biji")).url
    for _ in range(2):
        owner_client.post(url, {"cancel": 1})
    kopi.refresh_from_db()
    assert (kopi.qty, kopi.value, kopi.unit_cost) == (1000, 180_000, 180) and kopi.entries.count() == 3
    isi = teks(owner_client, url)
    assert "Dibatalkan" in isi and "Batalkan catatan" not in isi and "Simpan pembayaran" not in isi and "Kopi +1.000 g" in isi
    assert "Dibatalkan" in baris(owner_client, "Toko Biji", "pembelian_list")
    owner_client.post(url, {"pay": 1, "paid_on": ""})
    assert StockDoc.objects.get().paid_on  # catatan yang batal tidak bisa diubah lagi


def test_menu_yang_dibeli_jadi(owner_client, dapur, es):
    air = Product.objects.create(category=es.category, name="Air Mineral", price=5000)
    owner_client.post(reverse("resep", args=[es.pk]), dapur | {"yield_qty": 20})
    Item.objects.create(name="Sirup lama", is_active=False)
    html = owner_client.get(reverse("pembelian_create")).content.decode()
    assert "Air Mineral (menu, pcs)" in html and "Kopi (g)" in html and "Es Kopi Susu" not in html and "Sirup lama" not in html
    url = owner_client.post(reverse("pembelian_create"), beli((air, 2, 24, 96_000))).url
    assert "Air Mineral (Gudang) +48 pcs +96.000 2.000 / pcs" in teks(owner_client, url)
    assert baris(owner_client, "Air Mineral", "botol_list") == "Air Mineral 48 2.000 / pcs 5.000"


@pytest.mark.parametrize("isian, lain, pesan", [
    ((), {}, "Isi minimal satu barang yang dibeli."), ((3, 1000, ""), {}, "Isi juga yang ini, atau kosongkan semuanya."),
    ((0, 1000, 180_000), {}, "lebih besar"), ((1, "1.5", 180_000), {}, "Isi dengan bilangan bulat"), ((1, 1000, 10**12), {}, "lebih kecil"),
    ((1, 1000, 180_000), {"business_date": timezone.localdate() + timedelta(1)}, "paling lama 90 hari yang lalu"),
    ((1, 1000, 180_000), {"business_date": timezone.localdate() - timedelta(91)}, "paling lama 90 hari yang lalu"),
    ((1, 1000, 180_000), {"business_date": "0001-01-01"}, "paling lama 90 hari yang lalu"), ((1, 1000, 180_000), {"id": "bukan-id"}, "UUID"),
    ((1, 1000, 180_000), {"supplier": "x" * 61}, "paling banyak 60 karakter")])
def test_pembelian_salah_ditolak(owner_client, kopi, isian, lain, pesan):
    r = owner_client.post(reverse("pembelian_create"), beli(*([(kopi, *isian)] if isian else []), **lain))
    assert r.status_code == 200 and pesan in r.content.decode() and 'class="errorlist' in r.content.decode()
    assert not StockDoc.objects.exists() and not kopi.entries.exists()


def racik(planned, made, **lain):
    return {"id": uuid.uuid4(), "business_date": timezone.localdate(), "planned": planned, "made": made} | lain


@pytest.fixture
def resep(owner_client, dapur, es):
    """Resep es kopi susu dari rencana. Menghasilkan alamat form raciknya."""
    owner_client.post(reverse("resep", args=[es.pk]), dapur | {"yield_qty": 20})
    return reverse("racik_create", args=[es.pk])


def test_racik_memindahkan_biaya_bahan_ke_botol(owner_client, resep, es):
    html = owner_client.get(resep).content.decode()
    assert 'name="planned" value="20"' in html and '<td class="angka">3.000 ml</td><td class="angka">12.000 ml</td>' in html
    data = racik(20, 19, note="Pagi")
    r = owner_client.post(resep, data)
    owner_client.post(resep, data)  # tombol tertekan dua kali
    doc, botol = StockDoc.objects.get(), Item.bottle(es)
    assert r.url == reverse("catatan", args=[doc.pk]) and (botol.qty, botol.value) == (19, 159_100)
    assert sum(doc.entries.values_list("value", flat=True)) == 0
    assert dict(Item.ingredients.values_list("name", "qty")) == {"Kopi": 600, "Susu": 9000, "Gula": 4700, "Botol dan tutup": 180, "Label": 480}
    isi = teks(owner_client, r.url)
    assert "Menu: Es Kopi Susu , takaran untuk 20 botol Jadi: 19 botol HPP per botol: 8.374" in isi and "Es Kopi Susu (Gudang) +19 pcs +159.100 8.374 / pcs" in isi
    assert baris(owner_client, "Es Kopi Susu", "racik_list").endswith("Es Kopi Susu 20 19 8.374")
    owner_client.post(r.url, {"cancel": 1})
    botol.refresh_from_db()
    assert (botol.qty, botol.value, botol.unit_cost) == (0, 0, None)
    assert dict(Item.ingredients.values_list("name", "value")) == {"Kopi": 180_000, "Susu": 216_000, "Gula": 85_000, "Botol dan tutup": 240_000, "Label": 100_000}
    assert "Dibatalkan" in baris(owner_client, "Es Kopi Susu", "racik_list")


def test_racik_separuh_takaran_dan_bahan_boleh_minus(owner_client, resep, es):
    url = owner_client.post(resep, racik(10, 10)).url
    assert "Kopi -200 g -36.000 180.000 / kg" in teks(owner_client, url)
    url = owner_client.post(resep, racik(50, 50)).url  # butuh 1.000 g, tinggal 800 g
    assert "Kopi Stok minus -1.000 g -180.000" in teks(owner_client, url)
    botol = Item.bottle(es)
    assert (botol.qty, botol.value) == (60, 60 * 7955)
    assert Item.objects.get(name="Kopi").qty == -200 and '<mark class="bahaya">-200 g</mark>' in owner_client.get(resep).content.decode()


def test_mengubah_resep_tidak_mengubah_racik_lama(owner_client, resep, dapur, es):
    url = owner_client.post(resep, racik(20, 20)).url
    sebelum = teks(owner_client, url)
    isi_resep(owner_client, reverse("resep", args=[es.pk]), dapur | {"yield_qty": 40})
    assert Recipe.objects.get().yield_qty == 40
    assert teks(owner_client, url) == sebelum


@pytest.mark.parametrize("isian, pesan", [
    (racik(20, 0), "lebih besar"), (racik(0, 1), "lebih besar"), (racik("", 1), "tidak boleh kosong"), (racik(20, "1,5"), "Isi dengan bilangan bulat"),
    (racik(20, 41), "Lebih dari dua kali takarannya."), (racik(20, 20, business_date=timezone.localdate() + timedelta(1)), "paling lama 90 hari")])
def test_racik_salah_ditolak(owner_client, resep, isian, pesan):
    r = owner_client.post(resep, isian)
    assert r.status_code == 200 and pesan in r.content.decode() and not StockDoc.objects.exists()


def test_racik_ditolak_kalau_harga_bahan_belum_diketahui(owner_client, resep):
    ledger.cancel(ledger.live_opening(Item.objects.get(name="Gula")))
    r = owner_client.post(resep, racik(20, 20))
    assert "Harga Gula belum diketahui" in r.content.decode() and not StockDoc.objects.exists()


def test_menu_nonaktif_tidak_bisa_diracik(owner_client, resep):
    Product.objects.update(is_active=False)
    assert owner_client.get(resep).status_code == 404 and resep not in owner_client.get(reverse("racik_list")).content.decode()


def pindah(*isian, **lain):
    """Isian form kirim dan retur. `isian`: (menu, jumlah)."""
    return {"id": uuid.uuid4(), "business_date": timezone.localdate()} | {f"qty_{menu.pk.hex}": n for menu, n in isian} | lain


def test_kirim_dan_retur_membawa_hpp(owner_client, es, outlet):
    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 20, 159_100)
    kirim, retur = reverse("kirim_create", args=[outlet.pk]), reverse("retur_create", args=[outlet.pk])
    assert "Tidak ada botol yang bisa dipindahkan." in teks(owner_client, retur)
    assert "Es Kopi Susu (stok 20)" in teks(owner_client, kirim)
    data = pindah((es, 12))
    url = owner_client.post(kirim, data).url
    owner_client.post(kirim, data)  # tombol tertekan dua kali
    gudang, gerobak = Item.bottle(es), Item.bottle(es, outlet)
    assert (gudang.qty, gudang.value, gerobak.qty, gerobak.value) == (8, 63_640, 12, 95_460)
    isi = teks(owner_client, url)
    assert "Outlet: Gerobak Sudirman" in isi
    assert "Es Kopi Susu (Gudang) -12 pcs -95.460 7.955 / pcs Es Kopi Susu (Gerobak Sudirman) +12 pcs +95.460 7.955 / pcs" in isi
    ledger.receive(gudang.pk, Kind.COOK, 8, 80_000)  # HPP di gudang naik, yang diretur tetap membawa HPP lamanya
    assert "Es Kopi Susu (stok 12)" in teks(owner_client, retur)
    url = owner_client.post(retur, pindah((es, 2))).url
    gudang.refresh_from_db(), gerobak.refresh_from_db()
    assert (gudang.qty, gudang.value, gerobak.qty, gerobak.value) == (18, 63_640 + 80_000 + 15_910, 10, 79_550)
    hari = f"{timezone.localdate():%d/%m/%Y}"
    assert f"{hari} Gerobak Sudirman Retur 2 15.910 {hari} Gerobak Sudirman Kirim 12 95.460" in teks(owner_client, reverse("kirim_list"))
    owner_client.post(url, {"cancel": 1})
    gudang.refresh_from_db(), gerobak.refresh_from_db()
    assert (gudang.qty, gudang.value, gerobak.qty, gerobak.value) == (16, 63_640 + 80_000, 12, 95_460)
    assert Item.objects.filter(entries__kind=Kind.COST_FIX).count() == 0


def test_kirim_melebihi_stok_boleh_dan_ditandai(owner_client, es, outlet):
    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 10, 80_000)
    url = owner_client.post(reverse("kirim_create", args=[outlet.pk]), pindah((es, 15))).url
    assert "Es Kopi Susu (Gudang) Stok minus -15 pcs -120.000" in teks(owner_client, url)
    assert Item.bottle(es, outlet).value == 120_000


def test_kirim_salah_ditolak(owner_client, es, outlet):
    kirim = reverse("kirim_create", args=[outlet.pk])
    for isian, pesan in ((pindah(), "Isi jumlah minimal satu menu."), (pindah((es, 0)), "lebih besar"), (pindah((es, "1,5")), "Isi dengan bilangan bulat"),
                         (pindah((es, 5)), "HPP-nya belum diketahui.")):
        r = owner_client.post(kirim, isian)
        assert r.status_code == 200 and pesan in r.content.decode()
    assert not StockDoc.objects.exists() and not StockEntry.objects.exists()


def test_outlet_nonaktif_hanya_bisa_retur(owner_client, es, outlet):
    ledger.receive(Item.bottle(es, outlet).pk, Kind.OPENING, 5, 40_000)
    Outlet.objects.update(is_active=False)
    halaman = owner_client.get(reverse("kirim_list")).content.decode()
    assert reverse("retur_create", args=[outlet.pk]) in halaman and reverse("kirim_create", args=[outlet.pk]) not in halaman
    assert owner_client.get(reverse("kirim_create", args=[outlet.pk])).status_code == 404
    owner_client.post(reverse("retur_create", args=[outlet.pk]), pindah((es, 5)))
    assert Item.bottle(es).qty == 5 and "Gerobak Sudirman" not in owner_client.get(reverse("botol_list")).content.decode()


def test_baris_yang_sudah_tidak_ada_ditolak(owner_client, kopi, es, outlet):
    """Form dibuka saat barangnya masih ada, lalu barangnya berubah di tab lain sebelum Simpan ditekan."""
    susu, asing = Item.objects.create(name="Susu", unit="ml", is_active=False), uuid.uuid4().hex
    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
    Recipe.objects.create(product=es, yield_qty=1)
    beli_baru, resep = reverse("pembelian_create"), reverse("resep", args=[es.pk])
    isi_beli, takaran = beli((kopi, 1, 1000, 180_000)), {"yield_qty": 20, f"qty_{kopi.pk.hex}": 400}
    for url, isian, nama in (
            (beli_baru, beli((kopi, 1, 1000, 180_000), (susu, 1, 1000, 18_000)), "Susu"),  # dinonaktifkan
            (beli_baru, beli((kopi, 1, 1000, 180_000), (es, 2, 24, 96_000)), "Es Kopi Susu"),  # baru diberi resep
            (beli_baru, isi_beli | {f"packs_{asing}": 1}, "Sebagian barang"), (resep, takaran | {f"qty_{susu.pk.hex}": 3000}, "Susu"),
            (reverse("retur_create", args=[outlet.pk]), pindah((es, 5)), "Es Kopi Susu")):  # sudah diretur orang lain
        r = owner_client.post(url, isian)
        assert r.status_code == 200 and f"{nama} tidak bisa dipilih lagi di sini, jadi belum ada yang disimpan." in r.content.decode()
    assert not StockDoc.objects.exists() and not Recipe.objects.get().lines.exists()
    assert owner_client.post(beli_baru, isi_beli | {f"packs_{susu.pk.hex}": " "}).status_code == 302  # baris kosong tidak masalah
    isi_resep(owner_client, resep, takaran)
    assert Recipe.objects.get().lines.count() == 1


@pytest.mark.parametrize("aktif", [True, False])
def test_retur_habis_yang_tertekan_dua_kali(owner_client, es, outlet, aktif):
    ledger.receive(Item.bottle(es, outlet).pk, Kind.OPENING, 5, 40_000)
    Outlet.objects.update(is_active=aktif)
    url, data = reverse("retur_create", args=[outlet.pk]), pindah((es, 5))
    assert owner_client.post(url, data).status_code == 302
    r = owner_client.post(url, data, follow=True)
    assert "sudah tersimpan sebelumnya" in r.content.decode() and "Retur ke gudang" in r.content.decode() and StockDoc.objects.count() == 1


@pytest.mark.parametrize("jumlah, harga, takaran, hasil, planned", [
    (1000, 180_000, 100_000, 1, 100_000), (1, 10**11, 100, 1, 1), (1, 10**11, 10**7, 1, 100_000)])
def test_racik_dengan_angka_terlalu_besar_ditolak(owner_client, kopi, es, jumlah, harga, takaran, hasil, planned):
    ledger.receive(kopi.pk, Kind.OPENING, jumlah, harga)
    RecipeLine.objects.create(recipe=Recipe.objects.create(product=es, yield_qty=1), item=kopi, qty=takaran)
    r = owner_client.post(reverse("racik_create", args=[es.pk]), racik(planned, hasil))
    assert r.status_code == 200 and "Angkanya terlalu besar untuk dihitung." in r.content.decode()
    kopi.refresh_from_db()
    assert (kopi.qty, kopi.value) == (jumlah, harga) and not StockDoc.objects.exists() and StockEntry.objects.count() == 1


def test_racik_tanpa_biaya_ditolak(owner_client, kopi, es):
    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
    RecipeLine.objects.create(recipe=Recipe.objects.create(product=es, yield_qty=100), item=kopi, qty=40)
    url = reverse("racik_create", args=[es.pk])
    r = owner_client.post(url, racik(1, 1))  # 0,4 g dibulatkan menjadi 0
    assert r.status_code == 200 and "Biaya bahannya menjadi Rp0" in r.content.decode() and not StockDoc.objects.exists()
    assert owner_client.post(url, racik(2, 2)).status_code == 302 and Item.bottle(es).value == 180


def test_nama_panjang_dipecah_supaya_angkanya_terlihat_di_hp(owner_client, resep, es, outlet):
    """Kolom nama bertanda `barang` (lihat _gaya.html), sama seperti judulnya."""
    catatan = owner_client.post(resep, racik(20, 20)).url
    owner_client.post(reverse("pembelian_create"), beli((Item.objects.get(name="Kopi"), 1, 1000, 180_000)))
    owner_client.post(reverse("kirim_create", args=[outlet.pk]), pindah((es, 5)))
    for url in (*map(reverse, ("bahan_list", "botol_list", "resep_list", "racik_list", "pembelian_list", "kirim_list")), resep, catatan):
        for tabel in re.findall("<table>.*?</table>", owner_client.get(url).content.decode(), re.S):
            assert tabel.count('<th class="barang">') == 1 and tabel.count('<td class="barang">') == tabel.count("<tr>") - 1 > 0, url


def test_stok_awal_dan_pembatalan_dengan_angka_terlalu_besar_ditolak(owner_client, kopi, es):
    """Tiap angkanya sah. Yang terlalu besar baru hasilnya, saat stok minus dinilai dengan harga yang salah ketik."""
    ledger.receive(kopi.pk, Kind.OPENING, 10**9, 10**9)
    ledger.issue(kopi.pk, Kind.USE, 10**9)
    ledger.receive(kopi.pk, Kind.PURCHASE, 1, 10**11)
    r = owner_client.post(reverse("bahan_stok", args=[kopi.pk]), {"cancel": 1}, follow=True)
    assert "Belum bisa dibatalkan" in r.content.decode() and ledger.live_opening(kopi)
    beli_awal = owner_client.post(reverse("pembelian_create"), beli((kopi, 1000, 10**6, 10**9), (es, 1, 24, 96_000))).url
    ledger.issue(kopi.pk, Kind.USE, 10**9)
    r = owner_client.post(beli_awal, {"cancel": 1}, follow=True)
    assert "Belum bisa dibatalkan" in r.content.decode() and "Batalkan catatan</button>" in r.content.decode()
    assert not StockDoc.objects.get().cancelled_at and not StockEntry.objects.filter(kind=Kind.CANCEL).exists() and Item.bottle(es).qty == 24
    susu = Item.objects.create(name="Susu")
    ledger.cancel(ledger.receive(susu.pk, Kind.OPENING, 1, 1))
    ledger.issue(susu.pk, Kind.USE, 10**9)
    r = owner_client.post(reverse("bahan_stok", args=[susu.pk]), {"opening": 1, "qty": 1, "value": 10**11})
    assert r.status_code == 200 and "Angkanya terlalu besar untuk dihitung." in r.content.decode() and not ledger.live_opening(susu)


def test_resep_yang_dibuka_di_dua_tab_tidak_saling_menimpa(owner_client, dapur, es):
    url, (kopi, *_) = reverse("resep", args=[es.pk]), dapur
    tab = {}
    for nama in "ab":  # keduanya dibuka sebelum ada resep
        tab[nama] = owner_client.get(url).context["form"]["seen"].value()
    lama, baru = dapur | {"yield_qty": 20}, dapur | {"yield_qty": 20, kopi: 500}
    assert [owner_client.post(url, lama | {"seen": tab["a"]}).url for _ in range(2)] == [reverse("resep_list")] * 2  # tertekan dua kali
    r = owner_client.post(url, baru | {"seen": tab["b"]}, follow=True)
    assert "Resep ini sudah berubah" in r.content.decode() and f'name="{kopi}" value="400"' in r.content.decode()
    catatan = AuditLog.objects.count()
    assert owner_client.post(url, dapur | {"yield_qty": 40}).url == url  # tanpa penanda dianggap basi
    assert Recipe.objects.get().lines.get(item__name="Kopi").qty == 400 and AuditLog.objects.count() == catatan
    assert owner_client.post(url, baru | {"seen": r.context["form"]["seen"].value()}).url == reverse("resep_list")
    assert Recipe.objects.get().lines.get(item__name="Kopi").qty == 500
    basi = owner_client.get(url).context["form"]["seen"].value()
    owner_client.post(url, {"delete": 1})
    assert owner_client.post(url, lama | {"seen": basi}).url == url and not Recipe.objects.exists()  # tidak menghidupkan yang dihapus


def test_menu_tanpa_stok_tidak_ikut_dihitung(owner_client, resep, es, outlet):
    air = Product.objects.create(category=es.category, name="Air Mineral", price=5_000)
    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 10, 80_000)
    data = {"category": es.category_id, "price": "18.000", "sort": 0, "is_active": "on", "cost": "2.500"}
    for menu in (es, air):  # `track_stock` tidak dicentang
        assert owner_client.post(reverse("produk_update", args=[menu.pk]), data | {"name": menu.name}).status_code == 302
    es.refresh_from_db()
    assert (es.track_stock, es.cost) == (False, 2_500)
    log = AuditLog.objects.filter(object_id=str(es.pk)).first().detail
    assert "Pakai stok: Ya → Tidak" in log and "HPP manual: - → 2.500" in log
    # Yang botolnya masih ada tetap tampil dan bisa dikirim, supaya sisanya bisa dihabiskan
    assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Tanpa stok 10 0 8.000 / pcs 18.000"
    halaman = {nama: owner_client.get(reverse(nama, args=args)).content.decode() for nama, args in
               [("botol_list", []), ("resep_list", []), ("racik_list", []), ("pembelian_create", []), ("kirim_create", [outlet.pk])]}
    assert not any("Air Mineral" in html for html in halaman.values())
    assert [nama for nama, html in halaman.items() if "Es Kopi Susu" in html] == ["botol_list", "kirim_create"]
    assert owner_client.get(reverse("racik_create", args=[es.pk])).status_code == 404
    assert "Tambahan HPP" in owner_client.get(reverse("opsi_create")).content.decode()


def test_hpp_tidak_dikirim_ke_hp(client, auth, es):
    grup = ModifierGroup.objects.create(name="Ukuran")
    ModifierOption.objects.create(group=grup, name="Large", price_delta=5_000, cost=1_717)
    es.cost, es.track_stock = 7_373, False
    es.save()
    kiriman = client.get("/api/v1/sync/master?version=0", **auth).content.decode()
    assert "Es Kopi Susu" in kiriman and "Large" in kiriman
    assert not any(rahasia in kiriman for rahasia in ("1717", "7373", "cost", "track_stock"))


def test_stok_minimum_botol_per_lokasi(owner_client, kopi, es, outlet):
    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 20, 160_000)
    ledger.receive(Item.bottle(es, outlet).pk, Kind.SEND, 4, 32_000)
    alamat, isian = reverse("minimum", args=[outlet.pk]), f"min_{es.pk.hex}"
    assert "Stok minimum Gerobak Sudirman" in teks(owner_client, alamat) and "Stok minimum Gudang" in teks(owner_client, reverse("minimum"))
    assert owner_client.post(alamat, {isian: "5"}).url == reverse("botol_list")
    assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Menipis 20 4 8.000 / pcs 18.000"
    assert "<mark>4</mark>" in owner_client.get(reverse("botol_list")).content.decode()
    assert AuditLog.objects.first().detail == "Stok minimum Gerobak Sudirman: Es Kopi Susu 0 → 5"
    assert f'name="{isian}" value="5"' in owner_client.get(alamat).content.decode()
    sebelum = AuditLog.objects.count()
    owner_client.post(alamat, {isian: "5"})  # tidak ada yang berubah
    assert AuditLog.objects.count() == sebelum
    assert "min_" in owner_client.post(alamat, {isian: "-1"}).content.decode()  # ditolak, formnya tampil lagi
    owner_client.post(alamat, {isian: ""})
    botol = Item.bottle(es, outlet)
    assert (botol.min_qty, botol.qty, botol.value, Item.bottle(es).min_qty) == (0, 4, 32_000, 0)


def test_bahan_yang_menipis_tampil_di_stok_sekarang(owner_client, kopi):
    Item.objects.create(name="Gula")
    assert baris(owner_client, "Kopi", "botol_list") == "Kopi Menipis 0 g 500 g"
    ledger.issue(kopi.pk, Kind.USE, 100)
    assert baris(owner_client, "Kopi", "botol_list") == "Kopi Minus -100 g 500 g"
    assert "Gula" not in owner_client.get(reverse("botol_list")).content.decode()
    ledger.receive(kopi.pk, Kind.PURCHASE, 700, 126_000)
    assert "Bahan yang perlu ditambah" not in owner_client.get(reverse("botol_list")).content.decode()


def test_riwayat_meringkas_penjualan_per_hari(owner_client, owner, es, outlet):
    botol = Item.bottle(es, outlet)
    ledger.receive(botol.pk, Kind.SEND, 20, 160_000, actor=owner)
    for hari, jumlah in ((date(2026, 11, 19), [2, 3]), (date(2026, 11, 20), [4])):
        shift = make_shift(outlet, owner, day=hari)
        for qty in jumlah:
            terakhir = ledger.issue(botol.pk, Kind.SALE, qty, sale=make_sale(shift, 0), business_date=hari)
        ledger.issue(botol.pk, Kind.RETURN, 1, actor=owner)
    ledger.cancel(terakhir, sale=terakhir.sale, business_date=terakhir.business_date)  # void: hari itu menjadi 0
    html = owner_client.get(reverse("bahan_stok", args=[botol.pk])).content.decode()
    isi = [" ".join(re.sub("<[^>]+>", " ", tr).split()) for tr in re.findall(r"<tr><td>.*?</tr>", html, re.S)]
    assert isi[0] == "20/11/26 Penjualan sehari 0 0 -" and isi[3] == "19/11/26 Penjualan sehari -5 -40.000 -"
    assert [re.sub(r"^\S+ \S+ ", "", i) for i in (isi[1], isi[2], isi[4])] == [
        "Retur ke gudang -1 -8.000 Pak Owner", "Retur ke gudang -1 -8.000 Pak Owner", "Kirim ke outlet +20 +160.000 Pak Owner"]


def test_manager_melihat_stok_outletnya_tanpa_harga_modal(manager_client, kopi, es, outlet):
    lain = Outlet.objects.create(code="TKO01", name="Toko Kemang")
    habis = Product.objects.create(category=es.category, name="Menu lama", price=9_000, is_active=False)
    for tujuan, qty in ((None, 77), (outlet, 4), (lain, 66)):
        ledger.receive(Item.bottle(es, tujuan).pk, Kind.SEND, qty, qty * 7_955)
    ledger.receive(Item.bottle(habis, lain).pk, Kind.SEND, 5, 5)
    Item.objects.filter(pk=Item.bottle(es, outlet).pk).update(min_qty=5)
    html = manager_client.get(reverse("botol_list")).content.decode()
    assert baris(manager_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Menipis 4"
    isi = html.split("<main")[1]
    assert "Gerobak Sudirman" in isi and re.findall("<a [^>]*>([^<]+)</a>", isi) == ["Stok sekarang", "Hitung dan rusak"]
    for rahasia in ("Toko Kemang", "Gudang", "77", "66", "7.955", "18.000", "HPP", "Kopi Menipis", "Menu lama"):
        assert rahasia not in isi, rahasia
    assert html.split("<main")[0].count(">Stok</a>") == 2
    ledger.issue(Item.bottle(es).pk, Kind.USE, 99)  # stok gudang yang minus juga tidak bocor lewat tandanya
    assert baris(manager_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Menipis 4"
    User.objects.get(display_name="Sari").outlets.clear()
    isi = teks(manager_client, reverse("botol_list"))
    assert "Belum ada outlet yang ditugaskan" in isi and "Es Kopi Susu" not in isi
