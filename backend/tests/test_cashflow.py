"""Arus kas dan pembelian yang belum dibayar (docs/DESAIN-TEKNIS.md §7.7)."""
import uuid
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from core.models import Outlet, Tenant
from core.tenancy import tenant_context
from finance import views
from finance.models import Expense, ExpenseCategory
from sales.models import Payment, Sale
from stock import warehouse
from stock.models import Item, StockDoc
from tests.factories import make_sale, make_shift, make_staff
from tests.test_finance import HARI, ambil, teks  # noqa: F401


def arus(client, **saring):
    """{judul baris: isi kolomnya} di halaman Arus kas, dan judul kolomnya di kunci ''."""
    r = client.get(reverse("arus_kas"), saring)
    assert r.status_code == 200
    return {row["label"]: row["cells"] for row in r.context["k"]["rows"]} | {"": r.context["k"]["columns"]}


def beli(owner, harga, dibayar=HARI, tanggal=HARI, toko="Toko Jaya", barang="Kopi"):
    doc = StockDoc(kind="PURCHASE", business_date=tanggal, supplier=toko, paid_on=dibayar, actor=owner)
    warehouse.purchase(doc, [(Item.objects.get_or_create(name=barang)[0], 1000, harga)])
    return doc


def test_arus_kas_dari_semua_sumber(owner_client, owner, tctx, outlet, ambil):  # noqa: F811
    """Angka harapannya dihitung tangan."""
    kemang = Outlet.objects.create(code="KMG", name="Kemang")
    Outlet.objects.create(code="LMA", name="Outlet lama", is_active=False)
    andi = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=HARI, counted=95_000, expected=100_000)
    budi = make_shift(kemang, make_staff(tctx, kemang, "Budi"), day=HARI, closed=False, counted=1, expected=100_000)
    campur = make_sale(andi, 110_000)  # termasuk pajak 10.000, dibayar tunai 60.000 dan QRIS 50.000
    Sale.objects.filter(pk=campur.pk).update(tax_total=10_000)
    campur.payments.update(amount=60_000)
    Payment.objects.create(id=uuid.uuid4(), sale=campur, method="QRIS", amount=50_000)
    make_sale(andi, 70_000, voided=True)
    make_sale(budi, 40_000)
    beli(owner, 30_000)
    beli(owner, 25_000, tanggal=HARI - timedelta(40))  # dibeli dulu, dibayar hari ini
    beli(owner, 90_000, dibayar=None), beli(owner, 80_000, dibayar=HARI - timedelta(40), tanggal=HARI - timedelta(40))
    warehouse.cancel(beli(owner, 500_000), owner)
    kategori = {k.name: k for k in ExpenseCategory.ready()}
    for nama, tempat, jumlah in (("Gaji", None, 20_000), ("Bensin dan parkir", outlet, 3_000), ("Ambil pribadi", None, 7_000)):
        Expense.objects.create(business_date=HARI, category=kategori[nama], outlet=tempat, amount=jumlah, actor=owner)
    Expense.objects.create(business_date=HARI, category=kategori["Gaji"], amount=600_000, actor=owner, cancelled_at=timezone.now())
    ambil(2_000, dari=andi, purpose="EXPENSE", category=kategori["Bensin dan parkir"])
    ambil(400_000, dari=andi, purpose="DEPOSIT"), ambil(11_000, dari=andi, purpose="PURCHASE"), ambil(9_000, "receh", "IN", dari=andi)
    assert arus(owner_client) == {
        "": ["Total", "Gerobak Sudirman", "Kemang", "Umum"],
        "Tunai": [100_000, 60_000, 40_000, 0], "QRIS": [50_000, 50_000, 0, 0], "Selisih kas shift": [-5_000, -5_000, 0, 0],
        "Uang masuk": [145_000, 105_000, 40_000, 0],
        "Pembelian dibayar": [-55_000, 0, 0, -55_000], "Ambil pribadi": [-7_000, 0, 0, -7_000],
        "Bensin dan parkir": [-5_000, -5_000, 0, 0], "Gaji": [-20_000, 0, 0, -20_000],
        "Uang keluar": [-87_000, -5_000, 0, -82_000], "Arus bersih": [58_000, 100_000, 40_000, -82_000]}
    isi = teks(owner_client.get(reverse("arus_kas")))
    assert "Arus bersih Rp58.000 Uang masuk Rp145.000 Uang keluar Rp87.000" in isi
    assert "kas masuk Rp9.000 dan setoran ke owner Rp400.000" in isi and "beli bahan Rp11.000 dihitung lewat Pembelian" in isi
    assert "belum dipilih jenisnya" not in isi and "Kasir mengambil" not in isi
    satu = arus(owner_client, outlet=outlet.pk)
    assert satu[""] == ["Gerobak Sudirman"] and satu["Arus bersih"] == [100_000] and "Pembelian dibayar" not in satu and "Gaji" not in satu
    assert "belum dibayar" not in teks(owner_client.get(reverse("arus_kas"), {"outlet": outlet.pk}))


def test_pembelian_belum_dibayar(owner_client, owner, monkeypatch):
    lama = beli(owner, 90_000, dibayar=None, tanggal=HARI - timedelta(400), toko="<b>Toko Jaya")
    beli(owner, 10_000, dibayar=None, toko=""), beli(owner, 70_000)
    warehouse.cancel(beli(owner, 500_000, dibayar=None), owner)
    with tenant_context(Tenant.objects.create(name="Lain").pk):
        beli(None, 33_000, dibayar=None)
    r = owner_client.get(reverse("arus_kas"))
    assert "Total sampai sekarang: Rp100.000" in teks(r) and [(d.supplier, d.total) for d in r.context["debts"]] == [("<b>Toko Jaya", 90_000), ("", 10_000)]
    assert "&lt;b&gt;Toko Jaya" in r.content.decode() and reverse("catatan", args=[lama.pk]) in r.content.decode()
    monkeypatch.setattr(views, "ROWS", 1)
    r = owner_client.get(reverse("arus_kas"))
    assert "Baru 1 pembelian terlama yang tampil." in teks(r) and len(r.context["debts"]) == 1 and "Rp100.000" in teks(r)
    StockDoc.objects.update(paid_on=HARI)
    assert "Semua pembelian sudah dibayar." in teks(owner_client.get(reverse("arus_kas")))


def test_peringatan_arus_kas(owner_client, owner, outlet, ambil):  # noqa: F811
    ambil(15_000), ambil(20_000, purpose="PURCHASE")
    beli(owner, 12_000)
    isi = teks(owner_client.get(reverse("arus_kas")))
    assert "1 kas keluar (Rp15.000) belum dipilih jenisnya" in isi
    assert "Kasir mengambil Rp20.000 untuk beli bahan, tetapi pembelian yang dibayar baru Rp12.000." in isi
    assert "Kasir mengambil" not in teks(owner_client.get(reverse("arus_kas"), {"outlet": outlet.pk}))  # pembelian tidak tampil per outlet
    beli(owner, 8_000)
    assert "Kasir mengambil" not in teks(owner_client.get(reverse("arus_kas")))


def test_yang_dibayar_adalah_harga_belinya(owner_client, owner):
    """300 g kopi tumpah sebelum harganya diketahui, lalu 1.000 g dibeli Rp80.000. Koreksi HPP di catatan pembelian itu bukan uang."""
    kopi = Item.objects.create(name="Kopi")
    warehouse.waste(StockDoc(kind="WASTE", business_date=HARI, actor=owner), [(kopi, 300)])
    beli(owner, 80_000)
    assert kopi.entries.filter(kind="COST_FIX", doc__kind="PURCHASE").exists()
    assert arus(owner_client)["Pembelian dibayar"] == [-80_000]


def test_arus_kas_kosong_dan_filter_salah(owner_client, outlet):
    assert arus(owner_client)["Arus bersih"] == [0, 0, 0]
    r = owner_client.get(reverse("arus_kas"), {"dari": HARI, "sampai": HARI - timedelta(1)})
    assert "harus sebelum" in teks(r) and "k" not in r.context
