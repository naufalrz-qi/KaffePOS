"""Laporan stok (docs/DESAIN-TEKNIS.md §7.8). Angka harapannya dihitung tangan."""
import io
import uuid
from datetime import timedelta

import pytest
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from catalog.models import Category, Product
from core.models import Outlet, Tenant
from core.tenancy import tenant_context
from stock import ledger, warehouse
from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry
from tests.factories import make_sale, make_shift, make_staff
from tests.test_finance import HARI, baris, teks

Kind = StockEntry.Kind


def lalu(hari):
    return HARI - timedelta(hari)


@pytest.fixture
def catat(owner):
    """Catatan gudang yang siap ditulis: catat(jenis, berapa hari lalu)."""
    return lambda jenis, hari=0, outlet=None, **lain: StockDoc(kind=jenis, business_date=lalu(hari), outlet=outlet, actor=owner, **lain)


@pytest.fixture
def es(tctx):
    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es Kopi", price=18_000)


@pytest.fixture
def usaha(owner, outlet, es, catat):
    """Kopi: stok awal 1.000 g Rp100.000, lalu beli 1.000 g Rp140.000. Es Kopi: 10 botol Rp80.000 di gudang, 4 dikirim, 1 pecah di outlet.
    Satu pembelian dan satu stok awal yang salah dibatalkan hari ini."""
    kopi, gudang = Item.objects.create(name="Kopi", min_qty=1), Item.bottle(es)
    salah = ledger.receive(kopi.pk, Kind.OPENING, 5, 700_000, business_date=lalu(12))
    ledger.cancel(salah, actor=owner)
    ledger.receive(kopi.pk, Kind.OPENING, 1000, 100_000, business_date=lalu(10), actor=owner)
    ledger.receive(gudang.pk, Kind.OPENING, 10, 80_000, business_date=lalu(10), actor=owner)
    warehouse.purchase(catat("PURCHASE", 5, supplier="Toko Jaya", paid_on=lalu(5)), [(kopi, 1000, 140_000)])
    batal = catat("PURCHASE", 5, supplier="Salah ketik")
    warehouse.purchase(batal, [(kopi, 500, 900_000)])
    warehouse.cancel(batal, owner)
    warehouse.move(catat("SEND", 3, outlet), [(es, 4)])
    warehouse.waste(catat("WASTE", 2, outlet, note="pecah"), [(Item.bottle(es, outlet), 1)])
    return {"kopi": kopi, "gudang": gudang, "outlet": Item.bottle(es, outlet)}


def nilai(client, hari=0, **saring):
    r = client.get(reverse("stok_nilai"), {"dari": lalu(30), "sampai": lalu(hari)} | saring)
    assert r.status_code == 200
    return r.context["n"]


def test_nilai_stok_di_akhir_tanggal(owner_client, usaha, outlet):
    Outlet.objects.create(code="LMA", name="Outlet lama", is_active=False)
    for hari, bahan, di_gudang, di_outlet in ((11, 0, 0, 0), (6, 100_000, 80_000, 0), (5, 240_000, 80_000, 0), (3, 240_000, 48_000, 32_000), (0, 240_000, 48_000, 24_000)):
        n = nilai(owner_client, hari)
        assert (n["all_goods"], n["in_store"], n["in_outlets"], n["total"]) == (bahan, di_gudang, di_outlet, bahan + di_gudang + di_outlet), hari
    assert n["total"] == Item.objects.aggregate(n=Sum("value"))["n"] and n["columns"] == ["Gudang", "Gerobak Sudirman"]
    r = owner_client.get(reverse("stok_nilai"), {"dari": lalu(5), "sampai": HARI})
    assert f"Nilai stok di akhir {HARI:%d/%m/%Y} Rp312.000 Di awal rentang Rp180.000 Bahan Rp240.000" in teks(r)
    assert baris(r.content.decode()) == ["Kopi 240.000 2.000 g 120.000 / kg"]
    assert "Es Kopi 72.000 9 botol 48.000 6 botol 24.000 3 botol" in teks(r)


def test_nilai_stok_satu_outlet_dan_kosong(owner_client, usaha, outlet):
    n = nilai(owner_client, outlet=outlet.pk)
    assert (n["total"], n["in_outlets"], n["goods"], n["columns"]) == (24_000, 24_000, [], ["Gerobak Sudirman"])
    assert "Botol di gudang" not in teks(owner_client.get(reverse("stok_nilai"), {"outlet": outlet.pk}))
    assert "Belum ada stok yang tercatat" in teks(owner_client.get(reverse("stok_nilai"), {"dari": lalu(40), "sampai": lalu(30)}))
    assert owner_client.get(reverse("stok_nilai"), {"outlet": uuid.uuid4()}).status_code == 404


def test_pembelian_dibatalkan_sesudah_isinya_terpakai(owner_client, catat):
    """1.000 g dibeli Rp100.000, 400 g tumpah, lalu pembeliannya dibatalkan: stoknya −400 g dan nilainya 0, bukan −40.000."""
    kopi, doc = Item.objects.create(name="Kopi"), catat("PURCHASE", 3)
    warehouse.purchase(doc, [(kopi, 1000, 100_000)])
    warehouse.waste(catat("WASTE", 2), [(kopi, 400)])
    warehouse.cancel(doc, doc.actor)
    kopi.refresh_from_db()
    n = nilai(owner_client)
    assert [(c["qty"], c["value"]) for c in n["goods"]] == [(-400, 0)] == [(kopi.qty, kopi.value)] and n["total"] == 0


def test_harga_salah_yang_terlanjur_terpakai(owner_client, catat):
    """1.000 g Rp10.000, lalu 1.000 g yang salah ketik Rp1.000.000. 900 g tumpah senilai 454.500, baru yang salah dibatalkan hari ini."""
    kopi, salah = Item.objects.create(name="Kopi"), catat("PURCHASE", 4)
    warehouse.purchase(catat("PURCHASE", 5), [(kopi, 1000, 10_000)])
    warehouse.purchase(salah, [(kopi, 1000, 1_000_000)])
    warehouse.waste(catat("WASTE", 3), [(kopi, 900)])
    warehouse.cancel(salah, salah.actor)
    for hari, harap in ((4, (10_000, "10.000 / kg", 10_000, "kg")), (1, (-444_500, "-", "-", "-")), (0, (1_000, "10.000 / kg", 10_000, "kg"))):
        saring = {"dari": lalu(30), "sampai": lalu(hari)}
        lembar = load_workbook(io.BytesIO(owner_client.get(reverse("stok_excel"), saring).content))["Nilai bahan"]
        cell, = nilai(owner_client, hari)["goods"]
        assert (cell["value"], cell["price"], lembar["D2"].value, lembar["E2"].value) == harap, hari
    assert "batalkan juga semua catatan racik, kirim, dan rusak yang memakainya" in teks(owner_client.get(reverse("stok_nilai")))
    assert "baru benar lagi di baris Koreksi HPP" in teks(owner_client.get(reverse("bahan_kartu", args=[kopi.pk])))


@pytest.mark.parametrize("beli_dulu", [True, False])
def test_saran_di_halaman_membetulkan_semua_tanggal(owner_client, es, outlet, catat, beli_dulu):
    """Pembelian salah harga sudah diracik, dikirim, dan tumpah. Semuanya dibatalkan lalu dicatat ulang: nilainya benar di tanggal mana pun."""
    kopi = Item.objects.create(name="Kopi")
    resep = Recipe.objects.create(product=es, yield_qty=10)
    RecipeLine.objects.create(recipe=resep, item=kopi, qty=100)

    def tulis(harga):
        beli, racik, kirim, rusak = catat("PURCHASE", 5), catat("COOK", 4, product=es, planned=50), catat("SEND", 3, outlet), catat("WASTE", 3)
        warehouse.purchase(beli, [(kopi, 1000, harga)])
        warehouse.cook(racik, resep, 50)
        warehouse.move(kirim, [(es, 20)])
        warehouse.waste(rusak, [(kopi, 100)])
        return [beli, racik, kirim, rusak]

    salah = tulis(1_000_000)
    for doc in salah if beli_dulu else reversed(salah):
        warehouse.cancel(doc, doc.actor)
    tulis(10_000)
    per_tanggal = [nilai(owner_client, hari) for hari in (5, 4, 3, 0)]
    assert [(n["all_goods"], n["in_store"], n["in_outlets"]) for n in per_tanggal] == [(10_000, 0, 0), (5_000, 5_000, 0), (4_000, 3_000, 2_000), (4_000, 3_000, 2_000)]


def test_stok_usaha_lain_tidak_ikut(owner_client, usaha):
    with tenant_context(Tenant.objects.create(name="Lain").pk):
        ledger.receive(Item.objects.create(name="RAHASIA").pk, Kind.OPENING, 1, 5_000, business_date=lalu(1))
    r = owner_client.get(reverse("stok_nilai"))
    assert r.context["n"]["total"] == 312_000 and "RAHASIA" not in r.content.decode()


def test_stok_minus_dan_koreksinya(owner_client, es, outlet, catat):
    """3 botol pecah sebelum HPP-nya diketahui, lalu 10 botol datang seharga Rp80.000: 24.000 menjadi koreksi HPP."""
    warehouse.waste(catat("WASTE", 4, outlet), [(Item.bottle(es, outlet), 3)])
    gudang = Item.bottle(es)
    ledger.receive(gudang.pk, Kind.OPENING, 10, 80_000, business_date=lalu(2))
    warehouse.move(catat("SEND", 1, outlet), [(es, 10)])
    sebelum, sesudah = nilai(owner_client, 3), nilai(owner_client)
    assert [(c["qty"], c["value"]) for c in sebelum["bottles"][0]["cells"] if c] == [(-3, 0)]
    assert [(c["qty"], c["value"]) for c in sesudah["bottles"][0]["cells"] if c] == [(7, 56_000)] and sesudah["total"] == 56_000


def kartu(client, item, dari=30, sampai=0):
    """[(tanggal mundur berapa hari, kejadian, jumlah, sisa, nilai, nilai sisa, dibatalkan)], lalu sisa awal dan akhir."""
    r = client.get(reverse("bahan_kartu", args=[item.pk]), {"dari": lalu(dari), "sampai": lalu(sampai)})
    c = r.context["card"]
    return [((HARI - x["date"]).days, x["what"], x["qty"], x["left"], x["value"], x["worth"], x["gone"]) for x in c["rows"]], c["first"], c["last"]


def test_kartu_stok_dengan_sisa_berjalan(owner_client, usaha):
    kopi, outlet = usaha["kopi"], usaha["outlet"]
    assert kartu(owner_client, kopi) == ([
        (12, "Stok awal", 5, 0, 700_000, 0, True), (10, "Stok awal", 1000, 1000, 100_000, 100_000, False),
        (5, "Pembelian", 1000, 2000, 140_000, 240_000, False), (5, "Pembelian", 500, 2000, 900_000, 240_000, True)], (0, 0), (2000, 240_000))
    assert kartu(owner_client, kopi, 5, 1)[1:] == ((1000, 100_000), (2000, 240_000)) and kartu(owner_client, kopi, 1) == ([], (2000, 240_000), (2000, 240_000))
    assert kartu(owner_client, outlet) == ([(3, "Kirim ke outlet", 4, 4, 32_000, 32_000, False), (2, "Barang rusak", -1, 3, -8_000, 24_000, False)], (0, 0), (3, 24_000))
    r = owner_client.get(reverse("bahan_kartu", args=[kopi.pk]))
    isi = teks(r)
    assert "Kartu stok Kopi" in isi and "Pembelian Dibatalkan +500 2.000 +900.000 240.000 Pak Owner" in isi
    assert 'name="outlet"' not in r.content.decode()


def test_kartu_stok_urut_tanggal_kejadiannya(owner_client, usaha, catat):
    """Pembelian tujuh hari lalu yang baru dicatat sekarang tampil di tanggalnya, dan sisa sesudahnya ikut bergeser."""
    warehouse.purchase(catat("PURCHASE", 7), [(usaha["kopi"], 100, 12_000)])
    rows = kartu(owner_client, usaha["kopi"], 11)[0]
    assert [(hari, sisa) for hari, _, _, sisa, *_ in rows] == [(10, 1000), (7, 1100), (5, 2100), (5, 2100)]


def test_kartu_stok_meringkas_penjualan_dan_hitungan(owner_client, owner, tctx, usaha, outlet, catat):
    """Dua penjualan dan satu yang di-void di hari yang sama, lalu dihitung: sisa 2 dihitung 3."""
    botol, hari = usaha["outlet"], lalu(1)
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=hari)
    for qty, void in ((1, False), (2, False), (1, True)):
        sale = make_sale(shift, 18_000 * qty)
        entri = ledger.issue(botol.pk, Kind.SALE, qty, sale=sale, actor=owner, business_date=hari)
        if void:
            ledger.cancel(entri, sale=sale, actor=owner, business_date=hari)
        if qty == 2:
            warehouse.count(catat("COUNT", 0, outlet), [(botol, 1, None)])
    assert kartu(owner_client, botol, 1) == ([(1, "Penjualan sehari", -3, 0, -24_000, 0, False), (0, "Hitung stok", 1, 1, 8_000, 8_000, False)], (3, 24_000), (1, 8_000))
    assert "Hitung stok Dihitung 1 +1 1 +8.000 8.000" in teks(owner_client.get(reverse("bahan_kartu", args=[botol.pk])))


def test_kartu_stok_barang_yang_tidak_ada_atau_filter_salah(owner_client, usaha):
    assert owner_client.get(reverse("bahan_kartu", args=[uuid.uuid4()])).status_code == 404
    r = owner_client.get(reverse("bahan_kartu", args=[usaha["kopi"].pk]), {"dari": HARI, "sampai": lalu(3)})
    assert "harus sebelum" in teks(r) and "card" not in r.context


def test_laporan_pembelian(owner_client, usaha, catat):
    """Kopi dibeli Rp140.000, Rp130.000 dan Rp180.000 per kg. Es Kopi dibeli jadi untuk stok botol di gudang."""
    kopi = usaha["kopi"]
    warehouse.purchase(catat("PURCHASE", 4, supplier="toko jaya"), [(kopi, 2000, 260_000), (usaha["gudang"], 2, 15_000)])
    warehouse.purchase(catat("PURCHASE", 3), [(kopi, 500, 90_000)])
    warehouse.purchase(catat("PURCHASE", 31, supplier="Bulan lalu"), [(kopi, 1, 1)])
    r = owner_client.get(reverse("stok_beli"), {"dari": lalu(30), "sampai": HARI})
    assert [x for tabel in r.content.decode().split("<h3>")[1:] for x in baris(tabel)] == [
        "Kopi 490.000 3.500 g 3 140.000 / kg 130.000 / kg 180.000 / kg 180.000 / kg",
        "Es Kopi (Gudang) 15.000 2 pcs 1 7.500 / pcs 7.500 / pcs 7.500 / pcs 7.500 / pcs",
        "toko jaya 415.000 2 275.000", "Tanpa nama 90.000 1 90.000"]
    assert "Total belanja Rp505.000 Belum dibayar Rp365.000" in teks(r)
    kosong = owner_client.get(reverse("stok_beli"), {"dari": lalu(60), "sampai": lalu(50)})
    assert "Belum ada pembelian di rentang ini." in teks(kosong) and baris(kosong.content.decode()) == []


def test_laporan_racik(owner_client, usaha, es, catat):
    """Resep 10 botol memakai 100 g kopi seharga Rp120/g. Racik 10 jadi 8 (HPP 1.500), lalu racik 20 jadi 20 (HPP 1.200)."""
    resep = Recipe.objects.create(product=es, yield_qty=10)
    RecipeLine.objects.create(recipe=resep, item=usaha["kopi"], qty=100)
    for hari, takaran, jadi in ((2, 10, 8), (1, 20, 20), (1, 10, 1)):
        doc = catat("COOK", hari, product=es, planned=takaran)
        warehouse.cook(doc, resep, jadi)
    warehouse.cancel(doc, doc.actor)
    r = owner_client.get(reverse("stok_racik"), {"dari": lalu(30), "sampai": HARI})
    assert baris(r.content.decode()) == ["Es Kopi 2 30 28 93% 1.286 1.200 1.500 1.200"]
    assert "Belum ada racik di rentang ini." in teks(owner_client.get(reverse("stok_racik"), {"dari": HARI, "sampai": HARI}))


def test_pindah_laporan_membawa_tanggalnya(owner_client, usaha, outlet):
    html = owner_client.get(reverse("stok_beli"), {"dari": lalu(9), "sampai": lalu(2), "outlet": outlet.pk}).content.decode()
    assert f'href="/stok/laporan/?dari={lalu(9)}&amp;sampai={lalu(2)}&amp;outlet={outlet.pk}"' in html and 'name="outlet"' not in html
    for name in ("stok_beli", "stok_racik", "stok_rusak"):
        r = owner_client.get(reverse(name), {"dari": HARI, "sampai": lalu(2)})
        assert "harus sebelum" in teks(r) and "ada" not in teks(r).split("Tampilkan")[1].split()


def test_rusak_dan_selisih_sama_dengan_laba_rugi(owner_client, usaha, outlet, catat):
    """Di outlet: 1 botol pecah (dari fixture) dan dihitung lebih 2. Di gudang: 100 g kopi tumpah, 50 g hilang, 6 botol cocok."""
    kopi = usaha["kopi"]
    warehouse.waste(catat("WASTE", 1), [(kopi, 100)])
    batal = catat("WASTE", 1)
    warehouse.waste(batal, [(kopi, 700)])
    warehouse.cancel(batal, batal.actor)
    warehouse.count(catat("COUNT"), [(kopi, 1850, None), (usaha["gudang"], 6, None)])
    warehouse.count(catat("COUNT", 0, outlet), [(usaha["outlet"], 5, None)])
    saring = {"dari": lalu(30), "sampai": HARI}
    r = owner_client.get(reverse("stok_rusak"), saring)
    per_lokasi, per_barang = (baris(tabel) for tabel in r.content.decode().split("<h3>")[1:])
    assert per_lokasi == ["Gudang -18.000 -12.000 -6.000", "Gerobak Sudirman 8.000 -8.000 16.000"]
    assert per_barang == ["Kopi -18.000 -12.000 -100 g -6.000 -50 g", "Es Kopi (Gerobak Sudirman) 8.000 -8.000 -1 pcs 16.000 2 pcs"]
    assert "Pengaruh ke laba -Rp10.000 Barang rusak -Rp20.000 Selisih hitung stok Rp10.000" in teks(r)

    def laba(**lain):
        rows = owner_client.get(reverse("keuangan"), saring | lain).context["p"]["rows"]
        return next(row["cells"][0] for row in rows if row["label"] == "Rusak dan selisih stok")
    satu = owner_client.get(reverse("stok_rusak"), saring | {"outlet": outlet.pk}).context["d"]
    assert (laba(), laba(outlet=outlet.pk)) == (-10_000, 8_000) == (r.context["d"]["total"]["value"], satu["total"]["value"])
    kosong = teks(owner_client.get(reverse("stok_rusak"), {"dari": lalu(30), "sampai": lalu(20)}))
    assert "Tidak ada barang rusak atau selisih di rentang ini." in kosong
