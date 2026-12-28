"""Pengeluaran dan laba rugi (docs/DESAIN-TEKNIS.md §7.7)."""
import re

from django.urls import reverse

from core.models import AuditLog
from finance.models import ExpenseCategory


def baris(html):
    """Isi tiap baris tabel terakhir di halaman."""
    return [" ".join(re.sub("<[^>]+>", " ", tr).split()) for tr in re.findall(r"<tr>\s*<td.*?</tr>", html.split("<table>")[-1], re.S)]


def test_kategori_awal_dibuat_sekali(owner_client):
    html = owner_client.get(reverse("biaya_list")).content.decode()
    assert baris(html)[0] == "Bensin dan parkir Ya Ubah" and baris(html)[-1] == "Cicilan pokok Tidak Ubah"
    assert len(baris(html)) == ExpenseCategory.objects.count() == 11
    ExpenseCategory.objects.exclude(name="Gaji").delete()
    owner_client.get(reverse("biaya_list"))
    assert ExpenseCategory.objects.count() == 1  # yang sudah diatur owner tidak ditambah lagi


def test_owner_mengubah_kategori(owner_client):
    gaji = ExpenseCategory.ready().get(name="Gaji")
    r = owner_client.post(reverse("biaya_create"), {"name": "gaji", "in_profit": "on", "is_active": "on"})
    assert "Nama ini sudah dipakai." in r.content.decode() and ExpenseCategory.objects.count() == 11
    owner_client.post(reverse("biaya_create"), {"name": "Iuran pasar", "in_profit": "on", "is_active": "on"})
    owner_client.post(reverse("biaya_update", args=[gaji.pk]), {"name": "Gaji dan bonus", "in_profit": "on"})
    gaji.refresh_from_db()
    assert (gaji.name, gaji.in_profit, gaji.is_active) == ("Gaji dan bonus", True, False)
    assert list(AuditLog.objects.order_by("at").values_list("detail", flat=True)) == [
        "Kategori pengeluaran: Iuran pasar", "Gaji dan bonus — Nama: Gaji → Gaji dan bonus; Aktif: Ya → Tidak"]
    assert baris(owner_client.get(reverse("biaya_list")).content.decode())[-1] == "Gaji dan bonus Nonaktif Ya Ubah"


def test_menu_keuangan_hanya_untuk_owner(manager_client):
    assert "Keuangan" not in manager_client.get("/").content.decode()
