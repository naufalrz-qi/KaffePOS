"""Buku stok dan HPP rata-rata (docs/DESAIN-TEKNIS.md §7.6)."""
import random
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db.models import Sum

from catalog.models import Category, Product
from core.models import Tenant
from core.tenancy import tenant_context
from stock import ledger, warehouse
from stock.models import Item, StockBook, StockDoc, StockEntry

Kind = StockEntry.Kind


@pytest.fixture
def kopi(tctx):
    return Item.objects.create(name="Kopi")


@pytest.fixture
def es(tctx):
    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es Kopi Susu", price=18_000)


def beli(item, qty, value, kind=Kind.PURCHASE):
    return ledger.receive(item.pk, kind, qty, value)


def pakai(item, qty):
    return ledger.issue(item.pk, Kind.USE, qty)


def isi(item):
    """(stok, nilai, HPP) sekarang. Sekaligus memastikan buku stok selalu cocok dengan barangnya."""
    item.refresh_from_db()
    buku = item.entries.aggregate(qty=Sum("qty"), value=Sum("value"))
    assert (buku["qty"] or 0, buku["value"] or 0) == (item.qty, item.value)
    return item.qty, item.value, item.unit_cost


def koreksi(item):
    return list(item.entries.filter(kind=Kind.COST_FIX).order_by("pk").values_list("value", flat=True))


def test_barang_keluar_membawa_hpp_rata_rata(kopi):
    beli(kopi, 1000, 180_000, Kind.OPENING)
    assert pakai(kopi, 400).value == -72_000
    assert isi(kopi) == (600, 108_000, 180)
    beli(kopi, 600, 144_000)  # harga naik jadi 240/g
    assert isi(kopi) == (1200, 252_000, 210) and kopi.cost_label == "210.000 / kg"
    assert koreksi(kopi) == []


def test_pecahan_rupiah_tidak_hilang(kopi):
    beli(kopi, 3, 100)
    assert [pakai(kopi, 1).value for _ in range(3)] == [-33, -34, -33]
    assert isi(kopi)[:2] == (0, 0)


def test_stok_minus_dinilai_ulang_saat_barang_masuk(kopi):
    beli(kopi, 10, 80_000)
    assert pakai(kopi, 12).value == -96_000
    assert isi(kopi) == (-2, -16_000, 8000)
    beli(kopi, 20, 180_000)
    assert isi(kopi) == (18, 162_000, 9000) and koreksi(kopi) == [-2000]


def test_barang_keluar_sebelum_harganya_diketahui(kopi):
    assert pakai(kopi, 4).value == 0 and isi(kopi) == (-4, 0, None) and kopi.cost_label == "-"
    beli(kopi, 10, 5000)
    assert isi(kopi) == (6, 3000, 500) and koreksi(kopi) == [-2000]


def test_koreksi_hpp_ikut_tanggal_dan_pencatat_barang_masuk(kopi, owner):
    pakai(kopi, 4)
    ledger.receive(kopi.pk, Kind.PURCHASE, 10, 5000, actor=owner, business_date=date(2026, 1, 5))
    catatan = kopi.entries.order_by("pk").values_list("kind", "actor", "business_date")[1:]
    assert list(catatan) == [(k, owner.pk, date(2026, 1, 5)) for k in (Kind.PURCHASE, Kind.COST_FIX)]


def test_batal_mengembalikan_keadaan_semula(kopi):
    beli(kopi, 100, 1000)
    salah = beli(kopi, 100, 100_000)  # salah ketik, harusnya 1.000
    assert ledger.cancel(salah).value == -100_000
    assert isi(kopi) == (100, 1000, 10) and koreksi(kopi) == []
    assert ledger.cancel(salah) is None and isi(kopi) == (100, 1000, 10)
    keluar = pakai(kopi, 30)
    ledger.cancel(keluar)
    assert isi(kopi) == (100, 1000, 10)


def test_batal_setelah_barangnya_terpakai(kopi):
    beli(kopi, 100, 1000)
    salah = beli(kopi, 100, 10_000)
    assert pakai(kopi, 50).value == -2750  # terlanjur memakai HPP 55
    ledger.cancel(salah)
    assert isi(kopi) == (50, 500, 10) and koreksi(kopi) == [2250]  # biaya bersih 50 unit kembali 500


def test_batal_pemakaian_yang_sempat_membuat_stok_minus(kopi):
    beli(kopi, 10, 1000)
    keluar = pakai(kopi, 15)
    beli(kopi, 5, 1000)
    ledger.cancel(keluar)
    assert isi(kopi)[:2] == (15, 2000)  # sama dengan total uang yang dibayar


def test_batal_pembelian_salah_di_antara_harga_yang_berbeda(kopi):
    beli(kopi, 100, 1000)
    beli(kopi, 100, 10_000)
    salah = beli(kopi, 100, 100_000)
    pakai(kopi, 50)
    ledger.cancel(salah)
    assert isi(kopi) == (150, 8250, 55)  # 200 unit seharga 11.000, terpakai 50


def test_hpp_salah_ketik_tidak_tertinggal(kopi):
    salah, keluar = beli(kopi, 100, 10_000_000), pakai(kopi, 10)
    ledger.cancel(salah)
    ledger.cancel(keluar)
    assert isi(kopi) == (0, 0, None) and ledger.is_blank(kopi)


def test_pembatalan_dan_koreksi_tidak_bisa_dibatalkan(kopi):
    pakai(kopi, 4)
    batal = ledger.cancel(beli(kopi, 10, 5000))
    for entri in (batal, kopi.entries.filter(kind=Kind.COST_FIX).first()):
        with pytest.raises(ValueError):
            ledger.cancel(entri)
    assert isi(kopi) == (-4, 0, None)


def test_batal_satu_satunya_pembelian(kopi):
    ledger.cancel(beli(kopi, 100, 1000, Kind.OPENING))
    assert isi(kopi) == (0, 0, None) and ledger.is_blank(kopi) and ledger.live_opening(kopi) is None
    awal = beli(kopi, 50, 1000, Kind.OPENING)
    assert not ledger.is_blank(kopi) and ledger.live_opening(kopi) == awal


def test_urutan_acak_selalu_cocok(kopi):
    acak, hidup = random.Random(7), []
    for _ in range(80):
        undi = acak.random()
        if undi < 0.4:
            qty = acak.randint(1, 300)
            hidup.append(beli(kopi, qty, qty * acak.choice([10, 12, 100])))
        elif undi < 0.75 or not hidup:
            hidup.append(pakai(kopi, acak.randint(1, 200)))
        else:
            ledger.cancel(hidup.pop(acak.randrange(len(hidup))))
        qty, value, hpp = isi(kopi)
        harga = [Decimal(e.value) / e.qty for e in hidup if e.qty > 0]
        if qty == 0:
            assert value == 0
        elif qty > 0:
            assert min(harga) - 1 <= hpp <= max(harga) + 1
            assert 0 <= value <= sum(e.value for e in hidup if e.qty > 0)  # tidak pernah melebihi uang yang dibayar


def test_stok_usaha_lain_tidak_bisa_disentuh(kopi):
    with tenant_context(Tenant.objects.create(name="Usaha Lain").pk):
        with pytest.raises(Item.DoesNotExist):
            beli(kopi, 1, 1)
    assert isi(kopi) == (0, 0, None)


def test_gerakan_stok_tidak_membuat_hp_mengunduh_ulang_menu(kopi, tctx):
    sebelum = Tenant.objects.get(pk=tctx.pk).master_version
    beli(kopi, 10, 1000)
    assert Tenant.objects.get(pk=tctx.pk).master_version == sebelum


def test_botol_satu_baris_per_menu_dan_lokasi(kopi, es, outlet):
    gudang, gerobak = Item.bottle(es), Item.bottle(es, outlet)
    assert Item.bottle(es) == gudang != gerobak == Item.bottle(es, outlet)
    assert (str(gudang), str(gerobak), gudang.unit) == ("Es Kopi Susu (Gudang)", "Es Kopi Susu (Gerobak Sudirman)", "pcs")
    assert list(Item.ingredients.all()) == [kopi] and Item._default_manager.count() == 3


def test_stok_awal_bisa_diisi_ulang_setelah_dibatalkan(kopi, es):
    assert ledger.can_open(kopi)
    awal = beli(kopi, 1000, 1_800_000, Kind.OPENING)  # salah ketik, harusnya 180.000
    assert not ledger.can_open(kopi)
    pakai(kopi, 400)
    ledger.cancel(awal)
    assert ledger.can_open(kopi)
    beli(kopi, 1000, 180_000, Kind.OPENING)
    assert not ledger.can_open(kopi) and isi(kopi) == (600, 108_000, 180)
    botol = Item.bottle(es)
    beli(botol, 10, 50_000)
    assert not ledger.can_open(botol)  # sudah punya riwayat tanpa stok awal


def test_catatan_dibatalkan_sekaligus_dan_hanya_sekali(kopi, es, owner):
    botol = Item.bottle(es)
    beli(kopi, 1000, 180_000)
    doc = StockDoc.objects.create(kind=StockDoc.Kind.COOK, business_date=date(2026, 12, 1), product=es, planned=20)
    biaya = -ledger.issue(kopi.pk, Kind.USE, 400, doc=doc).value
    ledger.receive(botol.pk, Kind.COOK, 20, biaya, doc=doc)
    assert isi(botol) == (20, 72_000, 3600)
    assert warehouse.cancel(doc, owner) is True and warehouse.cancel(doc, owner) is False
    assert isi(kopi) == (1000, 180_000, 180) and isi(botol) == (0, 0, None)
    doc.refresh_from_db()
    assert doc.cancelled_at and set(doc.entries.filter(kind=Kind.CANCEL).values_list("actor", flat=True)) == {owner.pk}


def test_setiap_perubahan_stok_memegang_kunci_usaha(kopi, tctx):
    assert not StockBook.objects.exists()
    beli(kopi, 10, 1000)
    pakai(kopi, 1)
    kopi.save()
    assert list(StockBook.objects.values_list("pk", "version")) == [(tctx.pk, 3)]


@pytest.mark.parametrize("keluar, masuk, nilai", [
    (0, ledger.LIMIT, 1), (0, 1, ledger.LIMIT), (100, 1, ledger.LIMIT // 50), (1, 1, ledger.LIMIT)])
def test_angka_di_luar_batas_ditolak_tanpa_menyimpan(kopi, keluar, masuk, nilai):
    """Jumlah, nilai, nilai stok yang minus, dan harga saat stoknya tepat menjadi 0."""
    if keluar:
        ledger.issue(kopi.pk, Kind.USE, keluar)
    with pytest.raises(ValidationError, match="terlalu besar"):
        ledger.receive(kopi.pk, Kind.PURCHASE, masuk, nilai)
    kopi.refresh_from_db()
    assert (kopi.qty, kopi.value, kopi.unit_cost, kopi.entries.count()) == (-keluar, 0, None, bool(keluar))


def test_angka_tepat_di_bawah_batas_tersimpan(kopi):
    ledger.receive(kopi.pk, Kind.PURCHASE, 1, ledger.LIMIT - 1)
    kopi.refresh_from_db()
    assert kopi.unit_cost == kopi.value == ledger.LIMIT - 1
