"""Halaman Stok di dashboard (docs/RENCANA-STOK-KEUANGAN.md bagian 4)."""
import re

import pytest
from django.urls import reverse

from core.models import AuditLog
from stock import ledger
from stock.models import Item, StockEntry

Kind = StockEntry.Kind


@pytest.fixture
def kopi(tctx):
    return Item.objects.create(name="Kopi", min_qty=500)


def baris(client, nama):
    """Teks satu baris di daftar bahan."""
    html = client.get(reverse("bahan_list")).content.decode()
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


def test_daftar_menandai_menipis_minus_dan_nonaktif(owner_client, kopi):
    ledger.receive(kopi.pk, Kind.OPENING, 1200, 216_000)
    assert baris(owner_client, "Kopi") == "Kopi 1.200 g 180.000 / kg 216.000 Ubah"
    ledger.issue(kopi.pk, Kind.USE, 701)
    assert baris(owner_client, "Kopi").startswith("Kopi Menipis 499 g")
    ledger.issue(kopi.pk, Kind.USE, 500)
    assert baris(owner_client, "Kopi").startswith("Kopi -1 g")
    assert '<mark class="bahaya">-1 g</mark>' in owner_client.get(reverse("bahan_list")).content.decode()
    Item.objects.create(name="Sirup lama", is_active=False)
    assert baris(owner_client, "Sirup lama") == "Sirup lama Nonaktif 0 g - 0 Ubah"
