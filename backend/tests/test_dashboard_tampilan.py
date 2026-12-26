"""Tampilan dashboard: gaya, menu, dan tabel (docs/RENCANA-UI.md, Paket 4)."""
import re

import pytest
from django.urls import reverse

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
