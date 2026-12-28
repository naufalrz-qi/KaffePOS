"""Tampilan dashboard: gaya, menu, dan tabel (docs/RENCANA-UI.md, Paket 4)."""
import base64
import hashlib
import re
from datetime import timedelta

import pytest
from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.audit import record
from core.models import AuditLog, Device
from loyalty.models import Member
from loyalty.stamps import post
from sales.models import Sale, Shift
from stock.models import Item
from tests.factories import make_sale, make_shift, make_staff


DOMAIN_LAIN = re.compile(r"""<(?:link|script)\b[^>]*\b(?:href|src)\s*=\s*["']?\s*(?:https?:)?//"""
                         r"""|(?:@import|url\()\s*["']?\s*(?:https?:)?//""", re.I)


def test_gaya_dan_script_tidak_dari_domain_lain():
    berkas = [*settings.BASE_DIR.glob("*/templates/**/*.html"), *settings.BASE_DIR.glob("dashboard/*.css")]
    assert len(berkas) > 30
    assert [b.name for b in berkas if DOMAIN_LAIN.search(b.read_text(encoding="utf-8"))] == []


def test_pico_dari_server_sendiri_dan_selalu_terang(client, db):
    html = client.get("/login/").content.decode()
    assert '<html lang="id" data-theme="light">' in html
    assert "--pico-primary: #0369a1" in html and "{#" not in html
    css = client.get(re.search(r'<link rel="stylesheet" href="([^"]+)">', html)[1])  # tanpa login
    assert css.status_code == 200 and css["Content-Type"].startswith("text/css") and "max-age=31536000" in css["Cache-Control"]
    # Hash resmi pico.blue.min.css 2.1.1: isinya tidak berubah sejak diunduh
    assert base64.b64encode(hashlib.sha384(css.content).digest()) == b"pY1aH5nN4z9hXcKYWYs2q6ehemCEbSaOocJJYvhCOLn9dDxuToTCHVNPGS4baLpI"


def menu(client, url):
    """Bagian menu saja, tanpa isi halaman."""
    return client.get(url).content.decode().split("<main")[0]


@pytest.mark.parametrize("halaman, label", [
    ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"), ("stok_nilai", "Stok"), ("stok_beli", "Stok"), ("stok_racik", "Stok"), ("stok_rusak", "Stok"),
    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"), ("margin", "Keuangan"), ("arus_kas", "Keuangan"),
    ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
    ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
    ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
def test_menu_menandai_halaman_yang_dibuka(owner_client, halaman, label):
    html = menu(owner_client, reverse(halaman))
    # Menu ada dua: sebaris untuk layar lebar, dan di dalam tombol Menu untuk HP
    assert re.findall(r'aria-current="page">([^<]+)</a>', html) == [label, label]
    kelola = label not in ("Beranda", "Transaksi", "Laporan", "Stok", "Keuangan")
    assert html.count('<summary aria-current="true">Kelola</summary>') == (2 if kelola else 0)


def test_kartu_stok_menandai_menu_dan_angkanya_rata_kanan(owner_client):
    url = reverse("bahan_kartu", args=[Item.objects.create(name="Kopi").pk])
    assert re.findall(r'aria-current="page">([^<]+)</a>', menu(owner_client, url)) == ["Stok", "Stok"]
    assert kolom_angka(owner_client.get(url).content.decode()) == {"Jumlah (g)", "Sisa", "Nilai", "Nilai sisa"}


def test_menu_tetap_milik_owner_saat_mengubah_kasir(owner_client, tctx, outlet):
    kasir = make_staff(tctx, outlet, "Andi")
    html = menu(owner_client, reverse("staf_update", args=[kasir.pk]))
    assert html.count(">Kelola</summary>") == 2
    assert html.count('<small class="nama">Pak Owner</small>') == 2 and "Andi" not in html


def kolom_angka(html):
    """Judul kolom yang rata kanan. Sekaligus memastikan tiap tabel bisa digulir dan isinya sejajar dengan judulnya."""
    assert html.count("<table") == html.count('<div class="overflow-auto"><table>') > 0
    judul_angka = set()
    for tabel in re.findall(r"<table>.*?</table>", html, re.S):
        judul = re.findall(r"<th( [^>]*)?>(.*?)</th>", tabel)
        for baris in re.findall(r"<tr>\s*<td.*?</tr>", tabel, re.S):
            sel = re.findall(r"<td( [^>]*)?>", baris)
            if "colspan" not in baris:
                assert [a for a, _ in judul] == sel, baris
            elif len(sel) == 2:  # baris jumlah di bawah tabel
                assert sel[1] == ' class="angka"', baris
        judul_angka |= {isi for atribut, isi in judul if atribut == ' class="angka"'}
    return judul_angka


@pytest.mark.parametrize("halaman, angka", [
    ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}), ("biaya_list", set()), ("pengeluaran_list", {"Jumlah"}), ("keuangan", {"Total", "Gerobak Sudirman", "Umum"}), ("arus_kas", {"Total", "Gerobak Sudirman", "Umum"}),
    ("pembelian_list", {"Total"}), ("racik_list", {"Takaran", "Jadi", "HPP per botol"}), ("kirim_list", {"Botol", "Nilai"}),
    ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
    ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halaman, angka):
    kopi = Category.objects.create(name="Kopi", sort=1000)
    Product.objects.create(category=kopi, name="Biji Kopi 1 kg", price=1250000)
    Device.objects.create(outlet=outlet, name="HP Kasir 1")
    html = owner_client.get(reverse(halaman)).content.decode()
    assert kolom_angka(html) == angka
    if halaman == "produk_list":
        assert '<td class="angka">1.250.000</td>' in html


@pytest.fixture
def penjualan(tctx, outlet):
    """Satu transaksi biasa, satu void, dan satu catatan audit, semuanya hari ini."""
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate(), counted=95000, expected=100000)
    make_sale(shift, 18000, discount=2000, modifier=("Ukuran", "Besar", 5000))
    make_sale(shift, 20000, voided=True)
    record(AuditLog.Action.UPDATE, outlet, "Aktif: Ya → Tidak", actor=shift.staff)


@pytest.mark.parametrize("halaman, angka", [
    ("home", {"Transaksi", "Omzet", "Jumlah", "Qty", "Nilai item", "Data menunggu (saat sync terakhir)"}),
    ("laporan", {"Transaksi", "Omzet", "Jumlah"}), ("laporan_produk", {"Qty", "Nilai item"}),
    ("laporan_shift", {"Modal", "Kas seharusnya", "Kas fisik", "Selisih"}), ("laporan_void", {"Nilai"}),
    ("transaksi", {"Total"}), ("audit", set())])
def test_angka_laporan_rata_kanan(owner_client, penjualan, halaman, angka):
    html = owner_client.get(reverse(halaman)).content.decode()
    assert kolom_angka(html) == angka and "<td>" in html


def test_detail_transaksi_rata_kanan_dan_void_merah(owner_client, penjualan):
    normal, batal = Sale.objects.order_by("total")
    html = owner_client.get(reverse("transaksi_detail", args=[normal.pk])).content.decode()
    assert kolom_angka(html) == {"Jumlah"} and 'class="bahaya"' not in html
    struk = " ".join(re.sub(r"<[^>]+>", " ", html.split('<article class="struk">')[1].split("</article>")[0]).split())
    assert struk == ("Item Jumlah Es Kopi Susu 1 × 18.000 Besar +5.000 18.000 Subtotal 20.000 "
                     "Total diskon, termasuk diskon item -2.000 Total 18.000 Tunai 18.000")
    html = owner_client.get(reverse("transaksi_detail", args=[batal.pk])).content.decode()
    assert '<mark class="bahaya">Dibatalkan' in html


def test_member_rata_kanan_dan_yang_bermasalah_merah(owner_client, tctx):
    member = Member.objects.create(code="AB12CD34", phone="+6281234567890", username="budikopi", is_blocked=True,
                                   consent_at=timezone.now(), consent_version="2026-12")
    post(member, "ADJUST", -3, reason="salah hitung")
    html = owner_client.get(reverse("member_list")).content.decode()
    assert kolom_angka(html) == {"Stamp"} and "budikopi" in html
    html = owner_client.get(reverse("member_detail", args=[member.pk])).content.decode()
    assert kolom_angka(html) == {"Stamp"} and '<mark class="bahaya"><strong>-3</strong></mark>' in html
    assert '<mark class="bahaya">Diblokir' in html


@pytest.mark.parametrize("halaman", ["home", "laporan"])
def test_diagram_per_jam_bisa_dibaca_sebagai_teks(owner_client, tctx, outlet, halaman):
    assert "Belum ada penjualan." in owner_client.get(reverse(halaman)).content.decode()
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate())
    make_sale(shift, 30000, hour=8)
    make_sale(shift, 60000, hour=11)
    html = owner_client.get(reverse(halaman)).content.decode()
    assert re.findall(r'<small class="nilai">(.*?)</small>', html) == [
        "08:00 · 1 transaksi · Rp30.000", "09:00 · 0 transaksi · Rp0", "10:00 · 0 transaksi · Rp0", "11:00 · 1 transaksi · Rp60.000"]
    assert re.findall(r"--persen: (\d+)", html) == ["50", "100"]  # jam kosong tidak punya batang
    assert "Paling ramai 11:00 · Rp60.000" in html


def test_peringatan_beranda_satu_kotak_dan_hilang_kalau_kosong(owner_client, tctx, outlet):
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate(), closed=False)
    make_sale(shift, 30000)
    kini = timezone.now()
    Device.objects.update(activated_at=kini, last_sync_at=kini)
    Shift.objects.update(opened_at=kini)
    html = owner_client.get("/").content.decode()
    assert 'class="peringatan"' not in html and "<dt>Omzet hari ini</dt><dd>Rp30.000</dd>" in html
    Device.objects.update(last_sync_at=kini - timedelta(hours=30), pending_count=3)
    Shift.objects.update(opened_at=kini - timedelta(hours=25))
    html = owner_client.get("/").content.decode()
    assert html.count('class="peringatan"') == 1
    kotak = html.split('<div class="peringatan">')[1].split("</div>")[0]
    assert "Shift Andi" in kotak and "ada 3 data menunggu" in kotak


def test_pilihan_cepat_ditandai_dan_membawa_filter(owner_client, tctx, outlet):
    hari = timezone.localdate()
    html = owner_client.get(reverse("laporan")).content.decode()
    assert re.findall(r'aria-current="true">([^<]+)</a>', html) == ["Hari ini"] + (["Bulan ini"] if hari.day == 1 else [])
    assert "Unduh Excel" in html
    kemarin = hari - timedelta(1)
    html = owner_client.get(reverse("transaksi"), {"dari": kemarin, "sampai": kemarin, "outlet": outlet.pk}).content.decode()
    assert re.findall(r'aria-current="true">([^<]+)</a>', html) == ["Kemarin"]
    assert html.count(f"&amp;outlet={outlet.pk}") == 4 and "Unduh Excel" not in html
    html = owner_client.get(reverse("laporan"), {"dari": "2026-11-21", "sampai": "2026-11-01"}).content.decode()
    assert "harus sebelum" in html and 'aria-current="true"' not in html


def test_ringkasan_laporan(owner_client, penjualan):
    html = owner_client.get(reverse("laporan")).content.decode()
    assert "<dt>Omzet</dt><dd>Rp18.000</dd>" in html and "<dt>Diskon</dt><dd>Rp2.000</dd>" in html
    assert "<dt>Void</dt><dd>Rp20.000</dd><dd><small>1 transaksi</small></dd>" in html


def test_versi_device_ada_di_bawah_namanya(owner_client, outlet):
    Device.objects.create(outlet=outlet, name="HP Kasir", activated_at=timezone.now(), app_version="1.2.0")
    html = owner_client.get("/").content.decode()
    assert f"<td>HP Kasir<br><small>{outlet.name} · versi 1.2.0</small></td>" in html and "<th>Versi</th>" not in html


def test_empat_angka_beranda(owner_client, tctx, outlet):
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate())
    make_sale(shift, 30000, items=(("Es Kopi Susu", "Kopi", 3),))
    make_sale(shift, 10000)
    html = owner_client.get("/").content.decode()
    assert re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", html) == [
        ("Omzet hari ini", "Rp40.000"), ("Transaksi", "2"), ("Item terjual", "4"), ("Rata-rata", "Rp20.000")]
