"""Unduhan Excel Keuangan dan Stok (docs/DESAIN-TEKNIS.md §8.1): isinya harus sama dengan halamannya."""
import io
import uuid
from datetime import datetime

from django.urls import reverse
from django.utils import timezone
from openpyxl import load_workbook

from core.models import Outlet
from finance.models import Expense, ExpenseCategory
from sales.models import SaleItem
from stock import warehouse
from stock.models import Item, Recipe, RecipeLine, StockDoc
from tests.factories import make_sale
from tests.test_cashflow import beli
from tests.test_finance import HARI, ambil  # noqa: F401
from tests.test_stock_reports import catat, es, lalu, usaha  # noqa: F401

SARING = {"dari": lalu(30), "sampai": HARI}


def buka(client, nama, *args, **saring):
    """{judul lembar: [isi baris]}, tanpa kepala kolomnya."""
    r = client.get(reverse(nama, args=args), SARING | saring)
    assert r.status_code == 200 and r["Content-Disposition"].endswith(f'{lalu(30)}_{HARI}.xlsx"')
    return {ws.title: [row for row in ws.iter_rows(min_row=2, values_only=True)] for ws in load_workbook(io.BytesIO(r.content))}


def test_excel_keuangan_sama_dengan_halamannya(owner_client, owner, outlet, ambil):  # noqa: F811
    keluar = ambil(15_000, "=1+1\x07 es batu")
    make_sale(keluar.shift, 50_000)
    SaleItem.objects.update(cost=20_000)
    kategori = {k.name: k for k in ExpenseCategory.ready()}
    Expense.objects.create(business_date=HARI, category=kategori["Gaji"], amount=5_000, note="Andi", actor=owner)
    Expense.objects.create(business_date=HARI, category=kategori["Ambil pribadi"], outlet=outlet, amount=7_000, actor=owner)
    Expense.objects.create(business_date=lalu(1), category=kategori["Gaji"], amount=600_000, actor=owner, cancelled_at=timezone.now())
    beli(owner, 30_000, dibayar=None)
    isi = buka(owner_client, "keuangan_excel")
    assert list(isi) == ["Ringkasan", "Laba rugi", "Arus kas", "Margin menu", "Margin kategori", "Pengeluaran", "Kas keluar", "Belum dibayar"]
    for lembar, halaman, kunci in (("Laba rugi", "keuangan", "p"), ("Arus kas", "arus_kas", "k")):
        assert isi[lembar] == [(b["label"], *b["cells"]) for b in owner_client.get(reverse(halaman), SARING).context[kunci]["rows"]]
    ringkasan = dict(isi["Ringkasan"])
    assert ringkasan["Laba bersih"] == isi["Laba rugi"][-1][1] and ringkasan["Arus bersih"] == 38_000 and ringkasan["Outlet"] == "Semua outlet"
    assert ringkasan["Nilai kas keluar yang belum dipilih jenisnya"] == 15_000 and ringkasan["Pembelian belum dibayar sampai sekarang"] == 30_000
    tanggal = datetime(HARI.year, HARI.month, HARI.day)
    assert isi["Kas keluar"] == [(tanggal, "Gerobak Sudirman", "Andi", 15_000, "=1+1 es batu", "Belum dipilih")]
    assert isi["Pengeluaran"].pop(0)[1:] == ("Gaji", "Umum", 600_000, None, "Pak Owner", "Ya", "Ya")  # yang dibatalkan tetap tertulis, dengan tanda
    assert sorted(isi["Pengeluaran"]) == [(tanggal, "Ambil pribadi", "Gerobak Sudirman", 7_000, None, "Pak Owner", "Tidak", None),
                                          (tanggal, "Gaji", "Umum", 5_000, "Andi", "Pak Owner", "Ya", None)]
    assert [b[1:6] for b in isi["Margin menu"]] == [(1, 50_000, 20_000, 30_000, "60%")] and isi["Belum dibayar"] == [(tanggal, "Toko Jaya", 30_000)]
    satu = buka(owner_client, "keuangan_excel", outlet=outlet.pk)
    assert "Belum dibayar" not in satu and dict(satu["Ringkasan"])["Outlet"] == "Gerobak Sudirman" and len(satu["Pengeluaran"]) == 1


def test_excel_stok_sama_dengan_halamannya(owner_client, usaha, es, outlet, catat):  # noqa: F811
    resep = Recipe.objects.create(product=es, yield_qty=10)
    RecipeLine.objects.create(recipe=resep, item=usaha["kopi"], qty=100)
    warehouse.cook(catat("COOK", 1, product=es, planned=10), resep, 8)
    isi = buka(owner_client, "stok_excel")
    assert list(isi) == ["Ringkasan", "Nilai botol", "Nilai bahan", "Beli per barang", "Beli per pemasok", "Pembelian", "Racik per menu", "Racik", "Rusak dan selisih"]
    ringkasan = dict(isi["Ringkasan"])
    assert (ringkasan["Nilai stok di akhir periode"], ringkasan["Rusak dan selisih stok"], ringkasan["Total belanja"]) == (312_000, -8_000, 140_000)
    assert isi["Nilai bahan"] == [("Kopi", 1900, "g", 120_000, "kg", 228_000)]
    assert isi["Nilai botol"] == [("Es Kopi", 14, 60_000, 3, 24_000, 17, 84_000)]
    assert isi["Beli per barang"] == [("Kopi", 1000, "g", 140_000, 1, 140_000, 140_000, 140_000, 140_000, "kg")]
    assert isi["Beli per pemasok"] == [("Toko Jaya", 140_000, 1, 0)] and [b[1:6] for b in isi["Pembelian"]] == [("Toko Jaya", "Kopi", 1000, "g", 140_000)]
    assert isi["Racik per menu"] == [("Es Kopi", 1, 10, 8, "80%", 1_500, 1_500, 1_500, 1_500)] and [b[1:] for b in isi["Racik"]] == [("Es Kopi", 10, 8, 12_000, 1_500, "Pak Owner")]
    assert isi["Rusak dan selisih"] == [("Es Kopi (Gerobak Sudirman)", "pcs", -1, -8_000, 0, 0, -8_000)]
    assert list(buka(owner_client, "stok_excel", outlet=outlet.pk)) == ["Ringkasan", "Nilai botol", "Rusak dan selisih"]


def test_excel_kartu_stok(owner_client, usaha):  # noqa: F811
    isi = buka(owner_client, "kartu_excel", usaha["outlet"].pk)
    assert dict(isi["Ringkasan"])["Barang"] == "Es Kopi (Gerobak Sudirman)" and "Outlet" not in dict(isi["Ringkasan"])
    assert [b[1:6] for b in isi["Kartu stok"]] == [("Sisa awal", None, 0, None, 0), ("Kirim ke outlet", 4, 4, 32_000, 32_000),
                                                   ("Barang rusak", -1, 3, -8_000, 24_000), ("Sisa akhir", None, 3, None, 24_000)]
    assert owner_client.get(reverse("kartu_excel", args=[uuid.uuid4()]), SARING).status_code == 404


def test_nama_outlet_di_kepala_kolom_tetap_teks(owner_client, outlet):
    Outlet.objects.create(code="KMG", name="=1+1")
    r = owner_client.get(reverse("keuangan_excel"), SARING)
    sel = load_workbook(io.BytesIO(r.content))["Laba rugi"]["C1"]
    assert (sel.value, sel.data_type, sel.font.bold) == ("=1+1", "s", True)


def test_tombol_unduh_dan_unduhan_kosong(owner_client, outlet):
    kopi = Item.objects.create(name="Kopi")
    for halaman, alamat in (("keuangan", "/keuangan/excel/"), ("arus_kas", "/keuangan/excel/"), ("stok_rusak", "/stok/laporan/excel/"), ("stok_beli", "/stok/laporan/excel/"),
                            ("laporan", "/laporan/excel/"), ("bahan_kartu", f"/bahan/{kopi.pk}/kartu/excel/")):
        args = [kopi.pk] if halaman == "bahan_kartu" else []
        html = owner_client.get(reverse(halaman, args=args), SARING).content.decode()
        assert f'href="{alamat}?dari={lalu(30)}&amp;sampai={HARI}">Unduh Excel</a>' in html
        r = owner_client.get(alamat, SARING)
        assert r.status_code == 200 and r.content[:2] == b"PK"
        assert owner_client.get(alamat, {"dari": HARI, "sampai": lalu(1)}).status_code == 400
    assert owner_client.get("/keuangan/excel/").status_code == 200 and not StockDoc.objects.exists()
    assert "Unduh Excel" not in owner_client.get(reverse("transaksi")).content.decode()
