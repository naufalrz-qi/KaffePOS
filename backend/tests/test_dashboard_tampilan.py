"""Tampilan dashboard: gaya, menu, dan tabel (docs/RENCANA-UI.md, Paket 4)."""
import base64
import hashlib
import re
from datetime import timedelta
from html import unescape

import pytest
from django.conf import settings
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.audit import record
from core.models import AuditLog, Device
from loyalty.models import Member
from loyalty.stamps import post
from sales.models import Payment, Sale, Shift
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


def test_huruf_dari_server_sendiri(client, db):
    assert f'url("{reverse("huruf")}")' in client.get("/login/").content.decode()
    font = client.get(reverse("huruf"))  # tanpa login
    assert font.status_code == 200 and font["Content-Type"] == "font/ttf" and "max-age=31536000" in font["Cache-Control"]
    assert hashlib.sha256(font.content).hexdigest() == "89b3fb38aa0d275d7a731d0d817a4f1622b316b4d7fbdedcf02ee9099ff68bc8"


def menu(client, url):
    """Bagian menu saja, tanpa isi halaman."""
    return client.get(url).content.decode().split("<main")[0]


def ditandai(html, nilai):
    """Nama tautan dengan aria-current ini. Ikon di depan namanya dilewati."""
    return [unescape(nama) for nama in re.findall(rf'<a [^>]*aria-current="{nilai}">(?:<svg.*?</svg>)?([^<]+)</a>', html)]


@pytest.mark.parametrize("halaman, label", [
    ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"), ("stok_nilai", "Stok"), ("stok_beli", "Stok"), ("stok_racik", "Stok"), ("stok_rusak", "Stok"),
    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"), ("margin", "Keuangan"), ("arus_kas", "Keuangan"),
    ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
    ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
    ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
def test_menu_menandai_halaman_yang_dibuka(owner_client, halaman, label):
    r = owner_client.get(reverse(halaman))
    html, isi = r.content.decode().split("<main")
    # Menu ada dua: di samping untuk layar lebar, dan di dalam tombol Menu untuk HP
    view = r.context["view"]
    if label in ("Laporan", "Stok", "Keuangan") and halaman != "biaya_create":  # form dari dashboard/crud.py tidak punya halaman anak
        anak = dict(view.visible_tabs)[view.tab]
        assert ditandai(html, "true") == [label, label] and ditandai(html, "page") == [anak, anak]
        baris_tab = isi.split('<nav class="bagian"')[1].split("</nav>")[0]
        assert re.findall(r">([^<]+)</a>", unescape(baris_tab)) == [nama for _, nama in view.visible_tabs] and ditandai(baris_tab, "page") == [anak]
    else:
        assert ditandai(html, "page") == [label, label] and ditandai(html, "true") == []
        assert 'class="anak"' not in html and 'class="bagian"' not in isi
    assert len(re.findall(r"<details[^>]* open>", html)) == (0 if label in ("Beranda", "Transaksi", "Laporan", "Stok", "Keuangan") else 2)


def test_halaman_dashboard_tidak_disimpan_browser(owner_client):
    for halaman in ("/", "/transaksi/", "/keuangan/"):
        assert "no-store" in owner_client.get(halaman)["Cache-Control"]
    assert "immutable" in owner_client.get(reverse("pico"))["Cache-Control"]  # yang ini memang disimpan


def test_menu_manager_tanpa_halaman_owner(manager_client):
    html = menu(manager_client, reverse("botol_list"))
    assert "Keuangan" not in html and "Kelola" not in html
    anak = re.findall(r'<div class="anak">(.*?)</div>', html, re.S)
    assert [re.findall(r">([^<]+)</a>", a) for a in anak] == [["Stok sekarang", "Hitung dan rusak"]] * 2


def test_tautan_anak_membawa_filter(owner_client):
    html = owner_client.get(reverse("arus_kas"), {"dari": "2026-11-01", "sampai": "2026-11-30"}).content.decode()
    # Dua menu dan satu baris tab
    assert html.count(f'href="{reverse("margin")}?dari=2026-11-01&amp;sampai=2026-11-30"') == 3


def test_kartu_stok_menandai_menu_dan_angkanya_rata_kanan(owner_client):
    url = reverse("bahan_kartu", args=[Item.objects.create(name="Kopi").pk])
    html = menu(owner_client, url)
    assert ditandai(html, "true") == ["Stok", "Stok"] and ditandai(html, "page") == ["Bahan", "Bahan"]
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
    ("laporan", {"Transaksi", "Omzet", "Jumlah"}), ("laporan_produk", {"Qty", "Nilai item"}),
    ("laporan_shift", {"Modal", "Kas seharusnya", "Kas fisik", "Selisih"}), ("laporan_void", {"Nilai"}),
    ("transaksi", {"Total"}), ("audit", set())])
def test_angka_laporan_rata_kanan(owner_client, penjualan, halaman, angka):
    html = owner_client.get(reverse(halaman)).content.decode()
    assert kolom_angka(html) == angka and "<td>" in html


def ubin(html, judul):
    """Isi satu ubin beranda sebagai teks, tanpa judulnya."""
    isi = html.split(f"<h4>{judul}</h4>")[1].split("</article>")[0]
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", isi)).split())


def test_ubin_beranda_memuat_nama_dan_angkanya(owner_client, penjualan):
    html = owner_client.get("/").content.decode()
    assert ubin(html, "Produk terlaris") == "Es Kopi Susu 1"
    assert ubin(html, "Per outlet").startswith("Gerobak Sudirman 1 transaksi 18.000 ")
    assert ubin(html, "Metode bayar") == "Tunai 18.000 Rata-rata per transaksi Rp18.000"
    assert re.findall(r"--isi: (\d+)", html) == ["100", "100"]


def test_ubin_beranda_tetap_tampil_tanpa_data(owner_client, outlet):
    html = owner_client.get("/").content.decode()
    assert html.split("<main")[1].count("<article") == 7
    assert ubin(html, "Perlu ditindak") == "Tidak ada. Semua beres."
    assert ubin(html, "Produk terlaris") == ubin(html, "HP kasir").removeprefix("Sync terakhir ") == "Belum ada data."
    assert ubin(html, "Per outlet").startswith("Belum ada data.") and ubin(html, "Metode bayar").startswith("Belum ada data.")


def test_tiap_metode_bayar_punya_warna(owner_client, tctx, outlet):
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate())
    for metode in Payment.Method.values:
        make_sale(shift, 10000, metode)
    html = owner_client.get("/").content.decode()
    for metode in Payment.Method.values:
        kelas = f"m-{metode.lower()}"
        assert html.count(f'class="{kelas}"') == 2 and f".{kelas} {{ background: #" in html  # di batang dan di daftarnya


def test_sync_terakhir_hp_di_beranda(owner_client, outlet):
    kini = timezone.localtime()
    lama = kini - timedelta(days=2)
    for nama, sync, menunggu in (("HP A", kini, 0), ("HP B", lama, 3), ("HP C", None, 0)):
        Device.objects.create(outlet=outlet, name=nama, activated_at=kini, last_sync_at=sync, pending_count=menunggu, app_version="1.2.0")
    ket = "Gerobak Sudirman · versi 1.2.0"
    assert ubin(owner_client.get("/").content.decode(), "HP kasir") == (
        f"Sync terakhir HP A {ket} {kini:%H:%M} HP B {ket} {lama:%d/%m %H:%M} 3 menunggu HP C {ket} Belum pernah")


def test_perlu_ditindak_menautkan_seluruh_barisnya(owner_client, tctx, outlet):
    make_shift(outlet, make_staff(tctx, outlet, "Andi"), closed=False)
    Item.objects.create(name="Kopi", min_qty=500)
    html = owner_client.get("/").content.decode()
    shift, bahan = re.findall(r"<li>(.*?)</li>", html.split('<ul class="tindak">')[1].split("</ul>")[0], re.S)
    assert "Shift Andi" in shift and "<a " not in shift
    assert bahan.startswith(f'<a href="{reverse("bahan_list")}">') and bahan.endswith("</a>") and "1 bahan menipis" in bahan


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
    assert 'class="tindak"' not in html and "<dt>Omzet hari ini</dt><dd>Rp30.000</dd>" in html
    Device.objects.update(last_sync_at=kini - timedelta(hours=30), pending_count=3)
    Shift.objects.update(opened_at=kini - timedelta(hours=25))
    html = owner_client.get("/").content.decode()
    assert html.count('class="tindak"') == 1
    kotak = html.split('<ul class="tindak">')[1].split("</ul>")[0]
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
    assert "harus sebelum" in html and 'aria-current="true"' not in html.split("<main")[1]


def test_ringkasan_laporan(owner_client, penjualan):
    html = owner_client.get(reverse("laporan")).content.decode()
    assert "<dt>Omzet</dt><dd>Rp18.000</dd>" in html and "<dt>Diskon</dt><dd>Rp2.000</dd>" in html
    assert "<dt>Void</dt><dd>Rp20.000</dd><dd><small>1 transaksi</small></dd>" in html


def test_versi_device_ada_di_bawah_namanya(owner_client, outlet):
    Device.objects.create(outlet=outlet, name="HP Kasir", activated_at=timezone.now(), app_version="1.2.0")
    html = owner_client.get("/").content.decode()
    assert f"<span>HP Kasir<small>{outlet.name} · versi 1.2.0</small></span>" in html and "<th>Versi</th>" not in html


def test_empat_angka_beranda(owner_client, tctx, outlet):
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate())
    make_sale(shift, 30000, items=(("Es Kopi Susu", "Kopi", 3),))
    make_sale(shift, 10000)
    html = owner_client.get("/").content.decode()
    assert re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", html) == [
        ("Omzet hari ini", "Rp40.000"), ("Transaksi", "2"), ("Item terjual", "4"), ("Rata-rata per transaksi", "Rp20.000")]
