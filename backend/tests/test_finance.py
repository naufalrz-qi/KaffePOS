"""Pengeluaran dan laba rugi (docs/DESAIN-TEKNIS.md §7.7)."""
import re
import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from core.models import AuditLog, Outlet, Tenant
from core.tenancy import tenant_context
from finance.models import Expense, ExpenseCategory

HARI = timezone.localdate()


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


def isian(kategori, jumlah="150.000", **lain):
    return {"id": uuid.uuid4(), "business_date": HARI, "category": ExpenseCategory.ready().get(name=kategori).pk, "outlet": "", "amount": jumlah, "note": ""} | lain


def teks(r):
    return " ".join(re.sub("<[^>]+>", " ", r.content.decode()).split())


def test_owner_mencatat_dan_membatalkan_pengeluaran(owner_client, owner, outlet):
    data = isian("Gaji", "1.500.000", outlet=outlet.pk, note="Andi, Desember")
    for pesan in ("Pengeluaran tersimpan.", "sudah tersimpan sebelumnya"):  # tombol Simpan tertekan dua kali
        assert pesan in teks(owner_client.post(reverse("pengeluaran_create"), data, follow=True))
    owner_client.post(reverse("pengeluaran_create"), isian("Bensin dan parkir"))
    satu = Expense.objects.get(amount=1_500_000)
    assert (satu.pk, satu.business_date, satu.category.name, satu.outlet, satu.note, satu.actor) == (data["id"], HARI, "Gaji", outlet, "Andi, Desember", owner)
    r = owner_client.get(reverse("pengeluaran_list"))
    tanggal = f"{HARI:%d/%m/%Y} Pak Owner"
    assert "Total: Rp1.650.000" in teks(r) and baris(r.content.decode()) == [
        f"Bensin dan parkir 150.000 {tanggal} Umum Batalkan", f"Gaji Andi, Desember 1.500.000 {tanggal} Gerobak Sudirman Batalkan"]
    batal = reverse("pengeluaran_batal", args=[satu.pk]) + f"?outlet={outlet.pk}"
    for _ in range(2):
        r = owner_client.post(batal, follow=True)
    assert "Total: Rp0" in teks(r) and baris(r.content.decode()) == [f"Gaji Andi, Desember Dibatalkan 1.500.000 {tanggal} Gerobak Sudirman"]
    assert [a.detail for a in AuditLog.objects.all()] == [f"Pengeluaran Gaji {HARI:%d/%m/%Y} Rp1.500.000: dibatalkan"]


@pytest.mark.parametrize("ubah, pesan", [
    ({"amount": "0"}, "Pastikan nilai ini lebih besar dari atau sama dengan 1."), ({"amount": "-5000"}, "lebih besar dari atau sama dengan 1"),
    ({"amount": "18.00"}, "Isi dengan bilangan bulat"), ({"amount": "100.000.000.001"}, "lebih kecil dari atau sama dengan 100000000000"),
    ({"amount": ""}, "tidak boleh kosong"), ({"category": ""}, "tidak boleh kosong"), ({"category": uuid.uuid4()}, "Pilihan"), ({"outlet": "abc"}, "bukan UUID"),
    ({"business_date": HARI + timedelta(1)}, "Isi hari ini, atau paling lama 366 hari yang lalu."), ({"business_date": HARI - timedelta(367)}, "paling lama 366 hari"),
    ({"note": "x" * 201}, "201"), ({"id": "abc"}, "UUID")])
def test_isian_yang_salah_ditolak(owner_client, ubah, pesan):
    r = owner_client.post(reverse("pengeluaran_create"), isian("Gaji") | ubah)
    assert r.status_code == 200 and pesan in teks(r) and not Expense.objects.exists()


def test_kategori_nonaktif_tidak_bisa_dipilih(owner_client):
    data = isian("Gaji")
    ExpenseCategory.objects.filter(name="Gaji").update(is_active=False)
    assert "Gaji" not in teks(owner_client.get(reverse("pengeluaran_create")))
    assert owner_client.post(reverse("pengeluaran_create"), data).status_code == 200 and not Expense.objects.exists()


def test_pengeluaran_disaring_tanggal_dan_outlet(owner_client, owner, outlet):
    lain = Outlet.objects.create(code="KMG", name="Kemang")
    gaji = ExpenseCategory.ready().get(name="Gaji")
    awal = HARI.replace(day=1)
    for hari, tempat, jumlah in ((awal, outlet, 1_000), (awal, lain, 20_000), (awal, None, 300_000), (awal - timedelta(1), None, 4_000_000)):
        Expense.objects.create(business_date=hari, category=gaji, outlet=tempat, amount=jumlah, actor=owner)
    url = reverse("pengeluaran_list")
    assert "Total: Rp321.000" in teks(owner_client.get(url))  # tanpa pilihan: bulan ini
    assert "Total: Rp20.000" in teks(owner_client.get(url, {"outlet": lain.pk}))
    lalu = awal - timedelta(1)
    r = owner_client.get(url, {"dari": lalu.replace(day=1), "sampai": lalu})
    assert "Total: Rp4.000.000" in teks(r) and 'aria-current="true">Bulan lalu</a>' in r.content.decode()
    r = owner_client.get(url, {"dari": HARI, "sampai": HARI - timedelta(1)})
    assert "harus sebelum" in teks(r) and "Total:" not in teks(r)
    assert "Staf" not in r.content.decode().split("<main")[1] and "Unduh Excel" not in teks(r)


def test_daftar_panjang_disebutkan_terpotong(owner_client, owner, monkeypatch):
    monkeypatch.setattr("finance.views.ROWS", 2)
    gaji = ExpenseCategory.ready().get(name="Gaji")
    for n in range(3):
        Expense.objects.create(business_date=HARI, category=gaji, amount=1_000, actor=owner)
        r = owner_client.get(reverse("pengeluaran_list"))
        assert ("Baru 2 catatan terbaru yang tampil." in teks(r)) == (n == 2) and len(baris(r.content.decode())) == min(n + 1, 2)
    assert "Total: Rp3.000" in teks(r)  # jumlahnya tetap dari semua catatan


def test_pengeluaran_usaha_lain_tidak_tersentuh(owner_client, owner):
    lain = Tenant.objects.create(name="Usaha lain")
    with tenant_context(lain.pk):
        punya = Expense.objects.create(business_date=HARI, category=ExpenseCategory.objects.create(name="RAHASIA"), amount=77_000, actor=owner)
    assert "RAHASIA" not in teks(owner_client.get(reverse("pengeluaran_list")))
    assert owner_client.post(reverse("pengeluaran_batal", args=[punya.pk])).status_code == 404
    r = owner_client.post(reverse("pengeluaran_create"), isian("Gaji", id=punya.pk))
    assert "ID catatan ini tidak bisa dipakai." in teks(r)
    r = owner_client.post(reverse("pengeluaran_create"), isian("Gaji", category=punya.category_id))
    assert r.status_code == 200 and not Expense.objects.exists() and Expense.all_tenants.get().cancelled_at is None
    owner_client.post(reverse("biaya_create"), {"name": "RAHASIA", "in_profit": "on", "is_active": "on"})
    assert ExpenseCategory.objects.filter(name="RAHASIA").exists()  # nama di usaha lain tidak dianggap kembar
