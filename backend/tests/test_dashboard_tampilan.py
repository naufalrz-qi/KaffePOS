"""Tampilan dashboard: gaya, menu, dan tabel (docs/RENCANA-UI.md, Paket 4)."""
import re

import pytest
from django.urls import reverse

from catalog.models import Category, Product
from core.models import Device
from tests.factories import make_staff


def test_pico_dikunci_dan_selalu_terang(client, db):
    html = client.get("/login/").content.decode()
    assert '<html lang="id" data-theme="light">' in html
    assert ('/pico@2.1.1/css/pico.blue.min.css" integrity="sha384-pY1aH5nN4z9hXcKYWYs2q6ehemCEbSaOocJJYvhCOLn9dDxuToTCHVNPGS4baLpI"'
            ' crossorigin="anonymous">') in html
    assert "--pico-primary: #0369a1" in html and "{#" not in html


def menu(client, url):
    """Bagian menu saja, tanpa isi halaman."""
    return client.get(url).content.decode().split("<main")[0]


@pytest.mark.parametrize("halaman, label", [
    ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"),
    ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
    ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
    ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
def test_menu_menandai_halaman_yang_dibuka(owner_client, halaman, label):
    html = menu(owner_client, reverse(halaman))
    # Menu ada dua: sebaris untuk layar lebar, dan di dalam tombol Menu untuk HP
    assert re.findall(r'aria-current="page">([^<]+)</a>', html) == [label, label]
    kelola = label not in ("Beranda", "Transaksi", "Laporan")
    assert html.count('<summary aria-current="true">Kelola</summary>') == (2 if kelola else 0)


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
    ("device_list", {"Data menunggu (saat sync terakhir)"})])
def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halaman, angka):
    kopi = Category.objects.create(name="Kopi", sort=1000)
    Product.objects.create(category=kopi, name="Biji Kopi 1 kg", price=1250000)
    Device.objects.create(outlet=outlet, name="HP Kasir 1")
    html = owner_client.get(reverse(halaman)).content.decode()
    assert kolom_angka(html) == angka
    if halaman == "produk_list":
        assert '<td class="angka">1.250.000</td>' in html
