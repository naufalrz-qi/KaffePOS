"""Pengeluaran dan laba rugi (docs/DESAIN-TEKNIS.md §7.7)."""
import re
import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import AuditLog, Outlet, Tenant
from core.tenancy import tenant_context
from finance.models import Expense, ExpenseCategory
from finance.queries import _share
from sales.models import CashMovement, Sale, SaleItem
from stock import ledger, warehouse
from stock.models import Item, StockDoc, StockEntry
from tests.factories import make_sale, make_shift, make_staff
from tests.test_api_push import cash_moved, kasir, push, shift_opened  # noqa: F401

HARI = timezone.localdate()


def baris(html):
    """Isi tiap baris tabel terakhir di halaman."""
    return [" ".join(re.sub("<[^>]+>", " ", tr).split()) for tr in re.findall(r"<tr>\s*<td.*?</tr>", html.split("<table>")[-1], re.S)]


def test_kategori_awal_dibuat_sekali(owner_client):
    html = owner_client.get(reverse("biaya_list")).content.decode()
    assert baris(html)[0] == "Bensin dan parkir Ya Ya Ubah" and baris(html)[-1] == "Cicilan pokok Tidak Tidak Ubah"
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
    assert baris(owner_client.get(reverse("biaya_list")).content.decode())[-1] == "Gaji dan bonus Nonaktif Ya Tidak Ubah"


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


def test_form_mengingatkan_biaya_yang_bisa_terhitung_dua_kali(owner_client):
    isi = teks(owner_client.get(reverse("pengeluaran_create")))
    assert "Beli bahan dicatat di Pembelian" in isi and "HPP manual dicatat di sini dengan kategori yang tidak masuk laba rugi" in isi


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
    assert "Staf" not in r.content.decode().split("<main")[1] and "Unduh Excel" in teks(r)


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
    assert html.count('class="tempat"') == 4  # judul dan tiga baris: tanpa lebar minimum, nama outlet patah per huruf di HP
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


def test_kasir_memilih_jenisnya_di_hp(client, auth, kasir, tctx):  # noqa: F811
    lain = Tenant.objects.create(name="Usaha lain")
    with tenant_context(lain.pk):
        asing = ExpenseCategory.ready().first()
    es = ExpenseCategory.ready().get(name="Lain-lain")
    ExpenseCategory.objects.filter(pk=es.pk).update(is_active=False)  # dimatikan owner saat HP-nya offline
    shift = uuid.uuid4()
    push(client, auth, shift_opened(shift, kasir))

    def catat(arah="OUT", **jenis):
        event, data = cash_moved(shift, kasir, direction=arah)
        assert push(client, auth, (event, data | jenis))[0] == ["ok"]  # apa pun jenisnya, uangnya sudah keluar
        move = CashMovement.objects.get(pk=data["id"])
        return move.purpose, move.category

    assert catat(purpose="EXPENSE", category_id=str(es.pk)) == ("EXPENSE", es)
    assert catat(purpose="DEPOSIT", category_id=str(es.pk)) == ("DEPOSIT", None) and catat(purpose="PURCHASE") == ("PURCHASE", None)
    gaji = ExpenseCategory.objects.get(name="Gaji")  # bukan untuk kasir, mis. dari HP yang daftarnya masih lama
    for salah in ({"purpose": "EXPENSE"}, {"purpose": "EXPENSE", "category_id": str(asing.pk)}, {"purpose": "EXPENSE", "category_id": str(gaji.pk)}, {"purpose": "NGAWUR"}, {"purpose": None}):
        assert catat(**salah) == ("", None)
    assert catat("IN", purpose="EXPENSE", category_id=str(es.pk)) == ("", None)


@pytest.mark.parametrize("jenis", [
    {"purpose": "EXPENSE", "category_id": ""}, {"purpose": "EXPENSE", "category_id": "lain-lain"},
    {"purpose": "EXPENSE", "category_id": 7}, {"purpose": 7}, {"purpose": ["EXPENSE"]},
])
def test_jenis_yang_rusak_tidak_menolak_kasnya(client, auth, kasir, jenis):  # noqa: F811
    shift = uuid.uuid4()
    event, data = cash_moved(shift, kasir)
    assert push(client, auth, shift_opened(shift, kasir), (event, data | jenis))[0] == ["ok", "ok"]
    move = CashMovement.objects.get()
    assert (move.purpose, move.category) == ("", None)


def test_kategori_dikirim_ke_hp(owner_client, auth, tctx):
    kirim = lambda versi=0: owner_client.get(f"/api/v1/sync/master?version={versi}", **auth).json()  # noqa: E731
    nama = [k["name"] for k in kirim()["snapshot"]["expense_categories"]]
    assert nama == ["Bensin dan parkir", "Lain-lain", "Listrik, air, dan gas", "Perbaikan", "Perlengkapan"]  # tanpa gaji, sewa, dan promosi
    versi = kirim()["version"]
    assert kirim(versi)["changed"] is False
    ubah = lambda nama, **isi: owner_client.post(reverse("biaya_update", args=[ExpenseCategory.objects.get(name=nama).pk]), {"name": nama, "in_profit": "on"} | isi)  # noqa: E731
    ubah("Perbaikan", for_cashier="on"), ubah("Promosi", for_cashier="on", is_active="on")  # yang satu dinonaktifkan, yang satu dibuka untuk kasir
    assert [k["name"] for k in kirim(versi)["snapshot"]["expense_categories"]] == ["Bensin dan parkir", "Lain-lain", "Listrik, air, dan gas", "Perlengkapan", "Promosi"]


def test_kas_keluar_usaha_lain_tidak_tersentuh(owner_client, ambil):
    punya = ambil(15_000)
    lain = Tenant.objects.create(name="Usaha lain")
    CashMovement.objects.filter(pk=punya.pk).update(tenant=lain)
    owner_client.post(reverse("kas_keluar"), {f"jenis_{punya.pk.hex}": "DEPOSIT", f"initial-jenis_{punya.pk.hex}": ""})
    assert CashMovement.all_tenants.get(pk=punya.pk).purpose == "" and "es batu" not in teks(owner_client.get(reverse("kas_keluar")))


def jual(shift, total, hpp, **lain):
    """Transaksi satu item dengan HPP `hpp`. None = belum diketahui."""
    sale = make_sale(shift, total, **lain)
    sale.items.update(cost=hpp)
    return sale


def laba(client, **saring):
    """{judul baris: isi kolomnya} di halaman Laba rugi, dan judul kolomnya di kunci ''."""
    r = client.get(reverse("keuangan"), saring)
    assert r.status_code == 200
    rows = {row["label"]: row["cells"] for row in r.context["p"]["rows"]}
    return rows | {"": r.context["p"]["columns"]}


def test_laba_rugi_dari_semua_sumber(owner_client, owner, tctx, outlet, ambil):
    """Angka harapannya dihitung tangan."""
    kemang = Outlet.objects.create(code="KMG", name="Kemang")
    Outlet.objects.create(code="LMA", name="Outlet lama", is_active=False)
    andi = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=HARI, counted=95_000, expected=100_000)
    budi = make_shift(kemang, make_staff(tctx, kemang, "Budi"), day=HARI, closed=False, counted=1, expected=100_000)
    Sale.objects.filter(pk=jual(andi, 110_000, 40_000).pk).update(tax_total=10_000)
    jual(andi, 50_000, 20_000, voided=True)
    jual(budi, 50_000, 30_000)
    es = Item.bottle(Product.objects.create(category=Category.objects.create(name="K"), name="Es", price=1), outlet)
    gudang = Item.bottle(es.product)
    for barang in (es, gudang):
        ledger.receive(barang.pk, "OPENING", 10, 80_000)
    catat = lambda jenis, tempat: StockDoc(kind=jenis, business_date=HARI, outlet=tempat, actor=owner)  # noqa: E731
    warehouse.waste(catat("WASTE", outlet), [(es, 1)])
    warehouse.count(catat("COUNT", outlet), [(es, 7, None)])  # tercatat 9
    warehouse.waste(catat("WASTE", None), [(gudang, 1)])
    salah = catat("WASTE", outlet)
    warehouse.waste(salah, [(es, 5)])
    warehouse.cancel(salah, owner)
    StockEntry.objects.create(item=es, business_date=HARI, kind="COST_FIX", qty=0, value=-500, ref="uji")
    kategori = {k.name: k for k in ExpenseCategory.ready()}
    for nama, tempat, jumlah in (("Gaji", None, 20_000), ("Bensin dan parkir", outlet, 3_000), ("Beli alat", outlet, 900_000)):
        Expense.objects.create(business_date=HARI, category=kategori[nama], outlet=tempat, amount=jumlah, actor=owner)
    Expense.objects.create(business_date=HARI, category=kategori["Gaji"], amount=70_000, actor=owner, cancelled_at=timezone.now())
    ambil(2_000, dari=andi, purpose="EXPENSE", category=kategori["Bensin dan parkir"])
    ambil(400_000, dari=andi, purpose="EXPENSE", category=kategori["Ambil pribadi"])
    ambil(500_000, dari=andi, purpose="DEPOSIT"), ambil(600_000, dari=andi, purpose="PURCHASE")
    assert laba(owner_client) == {
        "": ["Total", "Gerobak Sudirman", "Kemang", "Umum"],
        "Penjualan bersih": [150_000, 100_000, 50_000, 0], "HPP terjual": [-70_000, -40_000, -30_000, 0],
        "Laba kotor": [80_000, 60_000, 20_000, 0], "Margin kotor": ["53%", "60%", "40%", "-"],
        "Rusak dan selisih stok": [-32_000, -24_000, 0, -8_000], "Koreksi HPP": [-500, -500, 0, 0], "Selisih kas shift": [-5_000, -5_000, 0, 0],
        "Bensin dan parkir": [-5_000, -5_000, 0, 0], "Gaji": [-20_000, 0, 0, -20_000],
        "Laba bersih": [17_500, 25_500, 20_000, -28_000]}
    html = owner_client.get(reverse("keuangan")).content.decode()
    assert "<dt>Laba bersih</dt><dd>Rp17.500</dd>" in html and "<dt>Pengeluaran</dt><dd>Rp25.000</dd>" in html and 'class="peringatan"' not in html
    satu = laba(owner_client, outlet=outlet.pk)
    assert satu[""] == ["Gerobak Sudirman"] and satu["Laba bersih"] == [25_500] and "Gaji" not in satu


def test_stok_awal_dari_hitungan_bukan_keuntungan(owner_client, owner, outlet):
    es = Item.bottle(Product.objects.create(category=Category.objects.create(name="K"), name="Es", price=1), outlet)
    warehouse.count(StockDoc(kind="COUNT", business_date=HARI, outlet=outlet, actor=owner), [(es, 30, 8_000)])
    assert laba(owner_client)["Rusak dan selisih stok"] == [0, 0, 0]


def test_peringatan_laba_rugi(owner_client, owner, tctx, outlet, ambil):
    shift = make_shift(outlet, make_staff(tctx, outlet, "Budi"), day=HARI)
    jual(shift, 36_000, None, items=(("Es Kopi Susu", "Kopi", 2),))
    SaleItem.objects.filter(sale=jual(shift, 0, 7_955)).update(is_reward=True)
    jual(shift, 10_000, 4_000)
    ambil(15_000), ambil(20_000), ambil(9_000, arah="IN")
    r = owner_client.get(reverse("keuangan"))
    assert "2 kas keluar (Rp35.000) belum dipilih jenisnya" in teks(r) and "2 item terjual tanpa HPP" in teks(r)
    assert "termasuk menu gratis Rp7.955" in teks(r) and laba(owner_client)["Laba bersih"] == [34_045, 34_045, 0]
    Expense.objects.create(business_date=HARI, category=ExpenseCategory.ready().get(name="Gaji"), amount=36_000, actor=owner)
    assert "Laba bersih -Rp1.955" in teks(owner_client.get(reverse("keuangan")))
    tautan = re.search(r'href="([^"]+belum=on)"', r.content.decode())[1].replace("&amp;", "&")
    assert f"dari={HARI.replace(day=1)}&sampai={HARI}" in tautan and len(owner_client.get(tautan).context["kinds"].rows) == 2


def test_laba_rugi_kosong_dan_filter_salah(owner_client, tctx, outlet):
    assert laba(owner_client)["Laba bersih"] == [0, 0, 0] and laba(owner_client)["Margin kotor"] == ["-", "-", "-"]
    tutup = Outlet.objects.create(code="LMA", name="Outlet lama", is_active=False)
    assert "Outlet lama" not in laba(owner_client)[""] and laba(owner_client, outlet=tutup.pk)["Laba bersih"] == [0]
    jual(make_shift(tutup, make_staff(tctx, tutup, "Budi"), day=HARI), 10_000, 10_000)
    assert "Outlet lama" in laba(owner_client)[""]  # labanya nol, tetapi ada penjualannya
    r = owner_client.get(reverse("keuangan"), {"dari": HARI, "sampai": HARI - timedelta(1)})
    assert "harus sebelum" in teks(r) and "Laba bersih" not in teks(r)
    assert owner_client.get(reverse("keuangan"), {"outlet": uuid.uuid4()}).status_code == 404


def untung(client, **saring):
    """Isi halaman Margin: {menu: (terjual, penjualan bersih, HPP, laba kotor, margin, tanpa HPP)}, kategori, dan totalnya."""
    m = client.get(reverse("margin"), saring).context["m"]
    angka = lambda r: tuple(r[k] for k in ("qty", "net", "cost", "gross", "margin", "missing"))  # noqa: E731
    return {r["label"]: angka(r) for r in m["menus"]}, {r["label"]: angka(r) for r in m["categories"]}, angka(m["total"])


def test_margin_membagi_diskon_dan_pajak_ke_menunya(owner_client, tctx, outlet):
    """Angka harapannya dihitung tangan."""
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=HARI)
    sale = make_sale(shift, 25_001, items=(("Es Kopi", "Kopi", 2), ("Teh", "Non Kopi", 1), ("Roti", "Makanan", 1)))
    Sale.objects.filter(pk=sale.pk).update(tax_total=2_001)  # bersihnya 23.000 untuk item seharga 46.000 sebelum diskon
    for nama, baris_total, hpp, gratis in (("Es Kopi", 36_000, 16_000, False), ("Teh", 10_000, None, False), ("Roti", 0, 3_000, True)):
        sale.items.filter(name=nama).update(line_total=baris_total, cost=hpp, is_reward=gratis)
    jual(shift, 10_000, 4_000, items=(("Teh", "Non Kopi", 1),))
    jual(shift, 99_000, 1_000, voided=True)
    menu, kategori, total = untung(owner_client)
    assert menu == {"Es Kopi": (2, 18_000, 16_000, 2_000, "11%", 0), "Teh": (2, 15_000, 4_000, 11_000, "73%", 1), "Roti": (1, 0, 3_000, -3_000, "-", 0)}
    assert list(menu) == ["Teh", "Es Kopi", "Roti"] and kategori["Non Kopi"] == menu["Teh"] and list(kategori) == ["Non Kopi", "Kopi", "Makanan"]
    assert total == (5, 33_000, 23_000, 10_000, "30%", 1) and laba(owner_client)["Laba kotor"][0] == 10_000
    r = owner_client.get(reverse("margin"))
    assert "Teh 1 tanpa HPP 11.000 73% 15.000 4.000 2" in teks(r) and 'class="peringatan"' in r.content.decode()


@pytest.mark.parametrize("bersih, bobot, hasil", [
    (100, [1, 1, 1], [33, 33, 34]), (-100, [1, 1, 1], [-34, -33, -33]), (7, [0, 0], [3, 4]), (0, [5, 5], [0, 0]), (10, [0, 3], [0, 10])])
def test_pembagian_selalu_tepat(bersih, bobot, hasil):
    assert list(_share(bersih, bobot)) == hasil


def test_margin_disaring_outlet_dan_kosong(owner_client, tctx, outlet):
    kemang = Outlet.objects.create(code="KMG", name="Kemang")
    for tempat, menu in ((outlet, "Es Kopi"), (kemang, "Teh")):
        jual(make_shift(tempat, make_staff(tctx, tempat, menu), day=HARI), 10_000, 4_000, items=((menu, "Kopi", 1),))
    assert list(untung(owner_client, outlet=kemang.pk)[0]) == ["Teh"] and untung(owner_client)[2][3] == 12_000
    assert "Belum ada penjualan di tanggal ini." in teks(owner_client.get(reverse("margin"), {"dari": "2020-01-01", "sampai": "2020-01-31"}))
