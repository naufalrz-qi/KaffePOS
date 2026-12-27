"""Penjualan dari HP menggerakkan stok botol outlet (docs/DESAIN-TEKNIS.md §7.6)."""
import uuid

import pytest
from django.db import DatabaseError, connection
from django.db.models import Sum
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, ModifierGroup, ModifierOption, Product
from core.models import Tenant
from core.tenancy import tenant_context
from sales.models import Sale, SaleItem
from sales.shifts import void_sale
from stock import ledger, warehouse
from stock.models import Item, StockDoc, StockEntry
from tests.test_api_push import kasir, push, sale_event, sale_voided, shift_closed, shift_opened  # noqa: F401

Kind = StockEntry.Kind


@pytest.fixture
def es(tctx):
    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es Kopi Susu", price=18_000)


@pytest.fixture
def botol(es, outlet):
    """20 botol di outlet, HPP Rp8.000."""
    item = Item.bottle(es, outlet)
    ledger.receive(item.pk, Kind.SEND, 20, 160_000)
    return item


@pytest.fixture
def shift(client, auth, kasir):  # noqa: F811
    pk = uuid.uuid4()
    push(client, auth, shift_opened(pk, kasir))
    return pk


def jual(shift, kasir, *isi, **lain):  # noqa: F811
    """Event penjualan. `isi`: (menu, qty) atau (menu, qty, [opsi modifier])."""
    pk = uuid.uuid4()
    jenis, data = sale_event(pk, shift, kasir, receipt=f"R-{pk.hex[:8]}")
    contoh = data["items"][0]
    data["items"] = [contoh | {"id": str(uuid.uuid4()), "product_id": str(getattr(menu, "pk", menu)), "qty": qty, "modifiers": [
        {"option_id": str(opsi.pk), "group_name": "x", "name": opsi.name, "price_delta": 0} for opsi in (sisa[0] if sisa else [])]}
        for menu, qty, *sisa in isi]
    total = data["payments"][0]["amount"] = 18_000 * sum(i[1] for i in isi)
    data |= {"member": None, "subtotal": total, "total": total}
    return pk, (jenis, data | lain)


def isi(item):
    """(stok, nilai) sekarang. Sekaligus memastikan buku stoknya cocok."""
    item.refresh_from_db()
    buku = item.entries.aggregate(qty=Sum("qty"), value=Sum("value"))
    assert (buku["qty"], buku["value"]) == (item.qty, item.value)
    return item.qty, item.value


def hpp(sale):
    return sorted(SaleItem.objects.filter(sale=sale).values_list("qty", "cost"))


def test_penjualan_mengurangi_stok_outlet_dan_menyimpan_hpp(client, auth, kasir, shift, es, botol):  # noqa: F811
    besar = ModifierOption.objects.create(group=ModifierGroup.objects.create(name="Ukuran"), name="Large", cost=1_500)
    polos = ModifierOption.objects.create(group=besar.group, name="Regular")
    gudang = Item.bottle(es)
    ledger.receive(gudang.pk, Kind.OPENING, 5, 50_000)
    pk, event = jual(shift, kasir, (es, 2, [besar, polos]), (es, 3))
    assert push(client, auth, event)[0] == ["ok"] and push(client, auth, event)[0] == ["duplicate"]
    assert isi(botol) == (15, 120_000) and isi(gudang) == (5, 50_000)
    assert hpp(pk) == [(2, 19_000), (3, 24_000)]  # 2 x (8.000 + 1.500), dan 3 x 8.000
    entri = StockEntry.objects.filter(kind=Kind.SALE)
    assert {(e.sale_id, e.actor, e.business_date.isoformat()) for e in entri} == {(pk, kasir, "2026-11-19")}
    ledger.receive(botol.pk, Kind.SEND, 15, 240_000)  # harga naik tidak mengubah HPP transaksi lama
    assert hpp(pk) == [(2, 19_000), (3, 24_000)]


def test_menu_gratis_tetap_mengurangi_stok(client, auth, kasir, shift, es, botol):  # noqa: F811
    pk, (jenis, data) = jual(shift, kasir, (es, 1))
    data["items"][0] |= {"unit_price": 0, "is_reward": True}
    assert push(client, auth, (jenis, data))[0] == ["ok"]
    assert isi(botol) == (19, 152_000) and hpp(pk) == [(1, 8_000)]


def test_terjual_sebelum_kirimannya_dicatat(client, auth, kasir, shift, es, outlet):  # noqa: F811
    pk, event = jual(shift, kasir, (es, 12))
    assert push(client, auth, event)[0] == ["ok"]
    botol = Item.bottle(es, outlet)
    assert isi(botol) == (-12, 0) and hpp(pk) == [(12, None)]
    ledger.receive(botol.pk, Kind.SEND, 50, 400_000)
    assert isi(botol) == (38, 304_000)  # 12 botol yang sudah terjual masuk koreksi HPP
    assert botol.entries.get(kind=Kind.COST_FIX).value == -96_000


def test_menu_tanpa_stok_memakai_hpp_manual(client, auth, kasir, shift, es):  # noqa: F811
    besar = ModifierOption.objects.create(group=ModifierGroup.objects.create(name="Ukuran"), name="Large", cost=1_500)
    air = Product.objects.create(category=es.category, name="Air", price=5_000, track_stock=False, cost=2_500)
    teh = Product.objects.create(category=es.category, name="Teh", price=5_000, track_stock=False)
    with tenant_context(Tenant.objects.create(name="Lain").pk):
        lain = Product.objects.create(category=Category.objects.create(name="Lain"), name="Lain", price=1, track_stock=False, cost=9)
    pk, event = jual(shift, kasir, (air, 1), (air, 2, [besar]), (teh, 3, [besar]), (lain, 4), (uuid.uuid4(), 5))
    assert push(client, auth, event)[0] == ["ok"]
    assert hpp(pk) == [(1, 2_500), (2, 8_000), (3, None), (4, None), (5, None)]
    assert not StockEntry.objects.exists() and Sale.objects.get(pk=pk).flags == ""


def test_penjualan_tetap_diterima_walaupun_stoknya_gagal(client, auth, kasir, shift, es, botol, outlet):  # noqa: F811
    mahal = Product.objects.create(category=es.category, name="Mahal", price=1)
    ledger.receive(Item.bottle(mahal, outlet).pk, Kind.SEND, 1, 10**11)
    gagal, event = jual(shift, kasir, (es, 1), (mahal, 100))  # nilainya 10^13, melewati LIMIT
    sehat, lanjut = jual(shift, kasir, (es, 2))
    assert push(client, auth, event, lanjut)[0] == ["ok", "ok"]
    sale = Sale.objects.get(pk=gagal)
    assert (sale.flag_labels, sale.total) == (["Stok tidak ikut berubah"], 101 * 18_000)
    assert hpp(gagal) == [(1, None), (100, None)] and hpp(sehat) == [(2, 16_000)]
    assert isi(botol) == (18, 144_000)  # satu transaksi berubah seluruhnya atau tidak sama sekali
    sale.add_flags("unknown_approver", "stock_failed")
    assert sale.flags == "stock_failed,unknown_approver"


def test_stok_yang_gagal_di_tengah_tidak_berubah_separuh(client, auth, kasir, shift, es, botol, outlet, monkeypatch):  # noqa: F811
    asli, dipanggil = ledger.issue, []

    def issue(*args, **kwargs):
        dipanggil.append(args)
        if len(dipanggil) == 2:
            raise RuntimeError("uji")
        return asli(*args, **kwargs)
    monkeypatch.setattr(ledger, "issue", issue)
    pk, event = jual(shift, kasir, (es, 1), (es, 3))
    assert push(client, auth, event)[0] == ["ok"] and Sale.objects.get(pk=pk).flags == "stock_failed"
    assert isi(botol) == (20, 160_000) and {cost for _, cost in hpp(pk)} == {None}


@pytest.mark.django_db(transaction=True)
def test_deadlock_di_stok_menggagalkan_seluruh_push(client, auth, kasir, shift, es, botol, monkeypatch):  # noqa: F811
    """Penjualannya sendiri sudah ikut dibatalkan database, jadi HP harus mengirim ulang."""
    def deadlock(*args, **kwargs):
        connection.cursor().execute("ROLLBACK")  # yang dilakukan SQL Server ke korban deadlock
        raise DatabaseError("deadlock")
    monkeypatch.setattr(ledger, "issue", deadlock)
    pk, event = jual(shift, kasir, (es, 1))
    with pytest.raises(DatabaseError, match="deadlock"):
        push(client, auth, event)
    assert not Sale.objects.filter(pk=pk).exists()


def dikunci_dulu(queries, jangan):
    """Buku stok dikunci sebelum query yang memuat semua kata di `jangan`."""
    sql = [q["sql"] for q in queries]
    kunci = next(i for i, s in enumerate(sql) if "stock_stockbook" in s)
    return not any(all(kata in s for kata in jangan) for s in sql[:kunci]) and any(all(kata in s for kata in jangan) for s in sql)


def test_push_mengunci_buku_stok_paling_awal(client, auth, kasir, shift, es, botol):  # noqa: F811
    with CaptureQueriesContext(connection) as q:
        push(client, auth, jual(shift, kasir, (es, 1))[1])
    assert dikunci_dulu(q.captured_queries, ["sales_"])


def test_void_mengembalikan_botol_dengan_nilai_semula(client, auth, kasir, shift, es, botol):  # noqa: F811
    pk, event = jual(shift, kasir, (es, 2), (es, 3))
    push(client, auth, event, jual(shift, kasir, (es, 1))[1])
    ledger.receive(botol.pk, Kind.SEND, 14, 224_000)  # harga naik sesudah terjual
    assert push(client, auth, sale_voided(pk, kasir), sale_voided(pk, kasir))[0] == ["ok", "duplicate"]
    # Seolah tidak pernah terjual: 20 @8.000, terjual 1, lalu masuk 14 seharga 224.000
    assert isi(botol) == (33, 376_000)
    batal = StockEntry.objects.filter(kind=Kind.CANCEL)
    assert sorted((e.qty, e.value) for e in batal) == [(2, 16_000), (3, 24_000)]
    assert {(e.sale_id, e.actor, e.business_date.isoformat()) for e in batal} == {(pk, kasir, "2026-11-19")}
    assert Sale.objects.get(pk=pk).flags == ""


def test_void_dari_dashboard_mengembalikan_stok(owner_client, owner, auth, kasir, shift, es, botol):  # noqa: F811
    pk, event = jual(shift, kasir, (es, 2))
    push(owner_client, auth, event, shift_closed(shift, kasir, counted=0))
    lama = Sale.objects.get(pk=pk)
    assert isi(botol) == (18, 144_000)
    for _ in range(2):
        assert owner_client.post(reverse("transaksi_detail", args=[pk]), {"alasan": "salah input"}).status_code == 302
    assert isi(botol) == (20, 160_000) and StockEntry.objects.get(kind=Kind.CANCEL).actor == owner
    # Transaksi dari sebelum fitur stok dipasang tidak punya entri, jadi tidak ada yang dikembalikan
    lama.pk, lama.status = uuid.uuid4(), Sale.Status.COMPLETED
    lama.save(force_insert=True)
    assert void_sale(lama, by=owner, at=timezone.now(), reason="x") and isi(botol) == (20, 160_000)


def test_void_mengunci_buku_stok_lebih_dulu(owner_client, auth, kasir, shift, es, botol):  # noqa: F811
    (satu, a), (dua, b) = jual(shift, kasir, (es, 1)), jual(shift, kasir, (es, 1))
    push(owner_client, auth, a, b, shift_closed(shift, kasir, counted=0))
    with CaptureQueriesContext(connection) as q:
        push(owner_client, auth, sale_voided(satu, kasir))
    assert dikunci_dulu(q.captured_queries, ["sales_"])
    with CaptureQueriesContext(connection) as q:
        owner_client.post(reverse("transaksi_detail", args=[dua]), {"alasan": "salah input"})
    assert dikunci_dulu(q.captured_queries, ["UPDATE [sales_sale]"]) and isi(botol) == (20, 160_000)


def test_void_tetap_diterima_walaupun_stoknya_gagal(client, auth, kasir, shift, es, botol, monkeypatch):  # noqa: F811
    pk, event = jual(shift, kasir, (es, 2))
    push(client, auth, event)
    monkeypatch.setattr(ledger, "LIMIT", 150_000)  # nilai sesudah dikembalikan menjadi 160.000
    assert push(client, auth, sale_voided(pk, kasir))[0] == ["ok"]
    sale = Sale.objects.get(pk=pk)
    assert (sale.status, sale.flags) == (Sale.Status.VOIDED, "stock_failed") and isi(botol) == (18, 144_000)


def hitung(item, jumlah, guess=None):
    """Hitung stok sekarang. Waktu transaksi di test ini 19 November, jadi yang dikirim sesudahnya selalu terlambat."""
    doc = StockDoc(kind="COUNT", business_date=timezone.localdate(), outlet=item.outlet)
    warehouse.count(doc, [(item, jumlah, guess)])
    return doc


def selisih(doc):
    """(jumlah, nilai) selisih satu hitungan, tanpa koreksi HPP."""
    return tuple(doc.entries.exclude(kind__in=ledger.DERIVED).aggregate(q=Sum("qty"), v=Sum("value")).values())


def test_penjualan_yang_terlambat_sampai_tidak_mengubah_hasil_hitung(client, auth, kasir, shift, es, botol):  # noqa: F811
    lama = hitung(botol, 17)  # 3 botol terjual, tetapi HP-nya belum mengirim
    baru = hitung(botol, 17)
    assert (selisih(lama), selisih(baru)) == ((-3, -24_000), (0, 0))
    pk, event = jual(shift, kasir, (es, 2))
    assert push(client, auth, event)[0] == ["ok"]
    assert isi(botol) == (17, 136_000) and hpp(pk) == [(2, 16_000)]
    assert (selisih(lama), selisih(baru)) == ((-1, -8_000), (0, 0))  # yang hilang ternyata hanya 1
    push(client, auth, jual(shift, kasir, (es, 4), created_at=timezone.now().isoformat())[1])  # terjual sesudah dihitung
    assert isi(botol) == (13, 104_000) and selisih(lama) == (-1, -8_000)


def test_hitungan_yang_batal_tidak_ikut_dibetulkan(client, auth, kasir, shift, es, botol):  # noqa: F811
    doc = hitung(botol, 17)
    warehouse.cancel(doc, kasir)
    push(client, auth, jual(shift, kasir, (es, 2))[1])
    assert isi(botol) == (18, 144_000) and doc.entries.count() == 2


def test_void_yang_terlambat_sampai_tidak_mengubah_hasil_hitung(client, auth, kasir, shift, es, botol):  # noqa: F811
    pk, event = jual(shift, kasir, (es, 2))
    push(client, auth, event)
    doc = hitung(botol, 20)  # sudah di-void di HP dan botolnya kembali, tetapi belum terkirim
    assert selisih(doc) == (2, 16_000)
    assert push(client, auth, sale_voided(pk, kasir))[0] == ["ok"]
    assert isi(botol) == (20, 160_000) and selisih(doc) == (0, 0)
    pk, event = jual(shift, kasir, (es, 5))  # penjualan dan void-nya sama-sama terlambat
    assert push(client, auth, event, sale_voided(pk, kasir))[0] == ["ok", "ok"]
    assert isi(botol) == (20, 160_000) and selisih(doc) == (0, 0)


def test_void_sesudah_dihitung_menambah_stok(owner_client, owner, auth, kasir, shift, es, botol):  # noqa: F811
    pk, event = jual(shift, kasir, (es, 2))
    push(owner_client, auth, event, shift_closed(shift, kasir, counted=0))
    doc = hitung(botol, 18)
    owner_client.post(reverse("transaksi_detail", args=[pk]), {"alasan": "salah input"})
    assert isi(botol) == (20, 160_000) and selisih(doc) == (0, 0)


def test_penjualan_terlambat_sesudah_stok_awal(client, auth, kasir, shift, es, outlet):  # noqa: F811
    botol = Item.bottle(es, outlet)
    doc = hitung(botol, 30, guess=8_000)
    pk, event = jual(shift, kasir, (es, 2))
    push(client, auth, event)
    assert isi(botol) == (30, 240_000) and hpp(pk) == [(2, 16_000)]
    assert set(doc.entries.values_list("kind", flat=True)) == {"OPENING"}  # bukan selisih yang menguntungkan


def test_penjualan_terlambat_tanpa_hpp_tetap_minus(client, auth, kasir, shift, es, outlet):  # noqa: F811
    botol = Item.bottle(es, outlet)
    hitung(botol, 0)
    push(client, auth, jual(shift, kasir, (es, 2))[1])
    assert isi(botol) == (-2, 0) and botol.unit_cost is None  # kirimannya belum dicatat
