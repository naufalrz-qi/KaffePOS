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
from sales.models import CashMovement
from tests.factories import make_shift, make_staff
from tests.test_api_push import cash_moved, kasir, push, shift_opened  # noqa: F401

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


@pytest.fixture
def ambil(tctx, outlet):
    """Pembuat kas keluar di Gerobak Sudirman, hari ini."""
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=HARI)
    return lambda jumlah, catatan="es batu", arah="OUT", dari=shift, **lain: CashMovement.objects.create(
        id=uuid.uuid4(), shift=dari, staff=dari.staff, at=timezone.now(), direction=arah, amount=jumlah, note=catatan, **lain)


def pilih(client, *isi, **saring):
    """Kirim halaman Kas keluar. `isi`: (kas keluar, jenis saat halaman dibuka, jenis yang dipilih)."""
    data = {k: v for move, dulu, baru in isi for k, v in ((f"jenis_{move.pk.hex}", baru), (f"initial-jenis_{move.pk.hex}", dulu))}
    r = client.post(reverse("kas_keluar") + ("?" + "&".join(f"{k}={v}" for k, v in saring.items()) if saring else ""), data, follow=True)
    [move.refresh_from_db() for move, *_ in isi]
    return teks(r)


def test_owner_memilih_jenis_kas_keluar(owner_client, ambil):
    es, setor, susu = ambil(15_000), ambil(500_000, "titip bos"), ambil(20_000, "")
    ambil(9_000, "tukar receh", "IN")
    lain = str(ExpenseCategory.ready().get(name="Lain-lain").pk)
    html = owner_client.get(reverse("kas_keluar")).content.decode()
    assert "tukar receh" not in html and html.count('<option value="" selected>Belum dipilih</option>') == 3
    assert "3 kas keluar disimpan." in pilih(owner_client, (es, "", lain), (setor, "", "DEPOSIT"), (susu, "", "PURCHASE"))
    assert [(m.purpose, m.category and m.category.name) for m in (es, setor, susu)] == [("EXPENSE", "Lain-lain"), ("DEPOSIT", None), ("PURCHASE", None)]
    tempat = f"Kas keluar {HARI:%d/%m/%Y} Gerobak Sudirman"
    assert sorted(a.detail for a in AuditLog.objects.all()) == [
        f"{tempat} Rp15.000 (es batu): Belum dipilih → Lain-lain", f"{tempat} Rp20.000 (-): Belum dipilih → Beli bahan",
        f"{tempat} Rp500.000 (titip bos): Belum dipilih → Setoran ke owner"]
    pilih(owner_client, (es, lain, "DEPOSIT"), (setor, "DEPOSIT", ""))
    assert (es.purpose, es.category, setor.purpose) == ("DEPOSIT", None, "")
    assert "Tidak ada yang berubah." in pilih(owner_client, (es, "DEPOSIT", "DEPOSIT")) and AuditLog.objects.count() == 5


def test_perubahan_dari_tab_lain_tidak_tertimpa(owner_client, ambil):
    satu, dua = ambil(15_000), ambil(20_000)
    pilih(owner_client, (satu, "", "DEPOSIT"))
    pilih(owner_client, (satu, "", ""), (dua, "", "PURCHASE"))  # tab lama masih menampilkan `satu` belum dipilih
    assert (satu.purpose, dua.purpose) == ("DEPOSIT", "PURCHASE")


@pytest.mark.parametrize("jenis", ["NGAWUR", "EXPENSE", str(uuid.uuid4())])
def test_jenis_yang_salah_ditolak(owner_client, ambil, jenis):
    satu, dua = ambil(15_000), ambil(20_000)
    assert "Masukkan pilihan yang valid" in pilih(owner_client, (satu, "", jenis), (dua, "", "DEPOSIT"))
    assert (satu.purpose, dua.purpose) == ("", "") and not AuditLog.objects.exists()


def test_kategori_nonaktif_hanya_untuk_yang_sudah_memakainya(owner_client, ambil):
    promosi = ExpenseCategory.ready().get(name="Promosi")
    lama, baru = ambil(15_000, purpose="EXPENSE", category=promosi), ambil(20_000)
    ExpenseCategory.objects.filter(pk=promosi.pk).update(is_active=False)
    html = owner_client.get(reverse("kas_keluar")).content.decode()
    assert html.count(">Promosi</option>") == 1
    assert "Masukkan pilihan yang valid" in pilih(owner_client, (baru, "", str(promosi.pk)))
    pilih(owner_client, (lama, str(promosi.pk), str(promosi.pk)), (baru, "", "DEPOSIT"))
    assert (lama.category, baru.purpose) == (promosi, "DEPOSIT")


def test_kas_keluar_disaring(owner_client, tctx, ambil, monkeypatch):
    kemang = Outlet.objects.create(code="KMG", name="Kemang")
    lalu = make_shift(kemang, make_staff(tctx, kemang, "Budi"), day=HARI.replace(day=1) - timedelta(1))
    ambil(15_000), ambil(20_000, "sudah", purpose="DEPOSIT"), ambil(30_000, "bulan lalu", dari=lalu)
    url, isi = reverse("kas_keluar"), lambda r: r.content.decode().split("<tbody>")[-1]  # noqa: E731
    r = owner_client.get(url)
    assert "es batu" in isi(r) and "sudah" in isi(r) and "bulan lalu" not in isi(r)
    assert "sudah" not in isi(owner_client.get(url, {"belum": "on"}))
    r = owner_client.get(url, {"outlet": kemang.pk, "dari": lalu.business_date, "sampai": HARI})
    assert "bulan lalu" in isi(r) and "es batu" not in isi(r)
    assert "Belum ada kas keluar di tanggal ini." in teks(owner_client.get(url, {"outlet": kemang.pk}))
    CashMovement.objects.update(purpose="DEPOSIT")
    assert "sudah dipilih jenisnya" in teks(owner_client.get(url, {"belum": "on"}))
    monkeypatch.setattr("finance.views.ROWS", 1)
    assert "Baru 1 kas keluar terbaru yang tampil." in teks(owner_client.get(url))


def test_kas_dari_hp_belum_punya_jenis(client, auth, kasir):  # noqa: F811
    shift = uuid.uuid4()
    es = cash_moved(shift, kasir)
    assert push(client, auth, shift_opened(shift, kasir), es)[0] == ["ok", "ok"]
    assert (CashMovement.objects.get().purpose, CashMovement.objects.get().category) == ("", None)
    CashMovement.objects.update(purpose="DEPOSIT")
    assert push(client, auth, es)[0] == ["duplicate"] and CashMovement.objects.get().purpose == "DEPOSIT"  # HP mengirim ulang


def test_kas_keluar_usaha_lain_tidak_tersentuh(owner_client, ambil):
    punya = ambil(15_000)
    lain = Tenant.objects.create(name="Usaha lain")
    CashMovement.objects.filter(pk=punya.pk).update(tenant=lain)
    owner_client.post(reverse("kas_keluar"), {f"jenis_{punya.pk.hex}": "DEPOSIT", f"initial-jenis_{punya.pk.hex}": ""})
    assert CashMovement.all_tenants.get(pk=punya.pk).purpose == "" and "es batu" not in teks(owner_client.get(reverse("kas_keluar")))
