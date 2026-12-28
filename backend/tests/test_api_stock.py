"""Stok outlet lewat API HP: sisa botol, barang rusak, dan hitung botol (docs/DESAIN-TEKNIS.md §5 dan §7.6)."""
import uuid
from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from catalog.models import Product
from core.models import Device, Outlet, token_hash
from sales.models import Shift
from stock import ledger, warehouse
from stock.models import Item, StockDoc, StockEntry
from tests.test_api_push import NOW, kasir, push  # noqa: F401
from tests.test_stock_sale import botol, dikunci_dulu, es, hitung, isi, jual, selisih, shift  # noqa: F401

Kind = StockEntry.Kind


def sisa(client, auth, versi=0):
    """`stock` di balasan GET /sync/master."""
    return client.get(f"/api/v1/sync/master?version={versi}", **auth).json()["stock"]


def test_sisa_botol_hanya_untuk_outlet_hp_itu(client, auth, es, botol, outlet):  # noqa: F811
    lain = Outlet.objects.create(code="OUT02", name="Outlet Lain")
    ledger.receive(Item.bottle(es, lain).pk, Kind.SEND, 7, 7_000)
    ledger.receive(Item.bottle(Product.objects.create(category=es.category, name="Hanya di sana", price=1), lain).pk, Kind.SEND, 3, 3_000)
    ledger.receive(Item.bottle(es).pk, Kind.COOK, 90, 90_000)  # di gudang
    for nama, berubah in [("Nonaktif", {"is_active": False}), ("Tanpa stok", {"track_stock": False})]:
        menu = Product.objects.create(category=es.category, name=nama, price=1)
        ledger.receive(Item.bottle(menu, outlet).pk, Kind.SEND, 5, 5_000)
        Product.objects.filter(pk=menu.pk).update(**berubah)
    Item.bottle(Product.objects.create(category=es.category, name="Belum pernah dikirim", price=1), outlet)
    body = client.get("/api/v1/sync/master?version=0", **auth).json()
    assert body["stock"] == {str(es.pk): 20} and "stock" not in body["snapshot"]


def test_penjualan_mengubah_sisa_tanpa_unduh_ulang_menu(client, auth, kasir, shift, es, botol):  # noqa: F811
    versi = push(client, auth)[1]["master_version"]
    hasil, body = push(client, auth, jual(shift, kasir, (es, 23))[1])
    assert hasil == ["ok"] and body["stock"] == {str(es.pk): -3}  # minus tetap dikirim apa adanya
    assert body["master_version"] == versi
    assert sisa(client, auth, versi) == {str(es.pk): -3}


def rusak(shift, kasir, *botol, **lain):  # noqa: F811
    """Event barang rusak. `botol`: (menu, jumlah)."""
    return ("stock.wasted", {"id": str(uuid.uuid4()), "shift_id": str(shift), "staff_id": str(kasir.pk), "at": NOW, "note": "Tumpah",
                             "lines": [{"product_id": str(getattr(m, "pk", m)), "qty": qty} for m, qty in botol]} | lain)


def test_barang_rusak_dari_hp(client, auth, kasir, shift, es, botol, manager_client):  # noqa: F811
    event = rusak(shift, kasir, (es, 2))
    hasil, body = push(client, auth, event, event)
    assert hasil == ["ok", "duplicate"] and body["stock"] == {str(es.pk): 18} and isi(botol) == (18, 144_000)
    doc = StockDoc.objects.get()
    assert (doc.kind, doc.note, doc.actor, doc.outlet, doc.business_date.isoformat(), doc.at.isoformat()) == (
        "WASTE", "Tumpah", kasir, botol.outlet, "2026-11-19", "2026-11-19T03:00:00+00:00")
    halaman = manager_client.get(reverse("catatan", args=[doc.pk])).content.decode()
    assert "Dicatat oleh Andi" in halaman and "Tumpah" in halaman


def test_barang_rusak_yang_terlambat_sampai_tidak_mengubah_hasil_hitung(client, auth, kasir, shift, es, botol):  # noqa: F811
    doc = hitung(botol, 17)  # 2 tumpah dan 1 hilang, tetapi yang tumpah belum terkirim
    push(client, auth, rusak(shift, kasir, (es, 2)))
    assert isi(botol) == (17, 136_000) and selisih(doc) == (-1, -8_000)
    push(client, auth, rusak(shift, kasir, (es, 4), at=timezone.now().isoformat()))  # tumpah sesudah dihitung
    assert isi(botol) == (13, 104_000) and selisih(doc) == (-1, -8_000)


def test_jam_hp_yang_terlalu_cepat(client, auth, kasir, shift, es, botol):  # noqa: F811
    push(client, auth, rusak(shift, kasir, (es, 1), at=(timezone.now() + timedelta(hours=3)).isoformat()))
    assert StockDoc.objects.get().at <= timezone.now()


def test_barang_rusak_menu_tanpa_stok_dilewati(client, auth, kasir, shift, es, botol):  # noqa: F811
    air = Product.objects.create(category=es.category, name="Air", price=1, track_stock=False)
    assert push(client, auth, rusak(shift, kasir, (air, 3), (uuid.uuid4(), 1)))[0] == ["ok"] and not StockDoc.objects.exists()
    assert push(client, auth, rusak(shift, kasir, (air, 3), (es, 1)))[0] == ["ok"] and isi(botol) == (19, 152_000)
    assert not Item.objects.filter(product=air).exists()


@pytest.mark.parametrize("lain, alasan", [
    ({"lines": []}, "invalid_payload: lines"), ({"note": ""}, "invalid_payload: note"),
    ({"note": "   "}, "invalid_payload: note"), ({"staff_id": str(uuid.uuid4())}, "unknown_staff"),
    ({"lines": [{"product_id": str(uuid.uuid4()), "qty": 0}]}, "invalid_payload: lines.0.qty"),
    ({"lines": [{"product_id": str(uuid.uuid4()), "qty": 100_001}]}, "invalid_payload: lines.0.qty")])
def test_barang_rusak_salah_ditolak(client, auth, kasir, shift, es, botol, lain, alasan):  # noqa: F811
    hasil, body = push(client, auth, rusak(shift, kasir, (es, 1), **lain))
    assert (hasil, body["results"][0]["reason"]) == (["rejected"], alasan) and isi(botol) == (20, 160_000)


def test_barang_rusak_shift_belum_sampai_atau_milik_hp_lain(client, auth, kasir, shift, es, botol, outlet):  # noqa: F811
    assert push(client, auth, rusak(uuid.uuid4(), kasir, (es, 1)))[1]["results"][0]["reason"] == "shift_unknown"
    lain = Shift.objects.create(id=uuid.uuid4(), outlet=outlet, device=Device.objects.create(outlet=outlet, name="HP 2"), staff=kasir,
                                opened_at=timezone.now(), opening_cash=0, business_date=timezone.localdate())
    assert push(client, auth, rusak(lain.pk, kasir, (es, 1)))[1]["results"][0]["reason"] == "forbidden"
    assert isi(botol) == (20, 160_000)


def test_barang_rusak_yang_melewati_batas_tidak_dikirim_terus(client, auth, kasir, shift, es, botol, monkeypatch):  # noqa: F811
    monkeypatch.setattr(ledger, "LIMIT", 100_000)
    hasil, body = push(client, auth, rusak(shift, kasir, (es, 1)))
    assert hasil == ["rejected"] and body["results"][0]["reason"].startswith("stock_refused: Angkanya terlalu besar")
    assert isi(botol) == (20, 160_000) and not StockDoc.objects.exists()


def dihitung(shift, kasir, *botol, **lain):  # noqa: F811
    """Event hitung botol. `botol`: (menu, hasil hitung)."""
    return "stock.counted", rusak(shift, kasir, *botol, **{"at": timezone.now().isoformat(), "note": "Tutup shift"} | lain)[1]


def test_hitung_botol_dari_hp(client, auth, kasir, shift, es, botol, manager_client):  # noqa: F811
    event = dihitung(shift, kasir, (es, 18))
    hasil, body = push(client, auth, event, event)
    assert hasil == ["ok", "duplicate"] and body["stock"] == {str(es.pk): 18} and isi(botol) == (18, 144_000)
    doc = StockDoc.objects.get()
    assert (doc.kind, doc.note, doc.actor, doc.outlet, doc.business_date.isoformat()) == ("COUNT", "Tutup shift", kasir, botol.outlet, "2026-11-19")
    assert selisih(doc) == (-2, -16_000) and doc.entries.get().counted == 18
    assert "Dicatat oleh Andi" in manager_client.get(reverse("catatan", args=[doc.pk])).content.decode()
    assert push(client, auth, dihitung(shift, kasir, (es, 0)))[0] == ["ok"] and isi(botol) == (0, 0)  # habis


@pytest.mark.parametrize("lain", [{"lines": []}, {"lines": [{"product_id": str(uuid.uuid4()), "qty": -1}]}, {"at": "kemarin"},
                                  {"lines": [{"product_id": str(uuid.uuid4()), "qty": 100_001}]}])
def test_hitungan_salah_ditolak(client, auth, kasir, shift, es, botol, lain):  # noqa: F811
    assert push(client, auth, dihitung(shift, kasir, (es, 1), **lain))[0] == ["rejected"] and isi(botol) == (20, 160_000)


@pytest.fixture
def jam(botol, shift):  # noqa: F811
    """jam(n) = n jam sesudah HP menghitung. HP itu offline, dan hitungannya baru terkirim sekarang, 10 jam kemudian. `botol` sudah ada sejak sebelumnya."""
    malam = timezone.now() - timedelta(hours=10)
    StockEntry.objects.update(at=malam - timedelta(hours=5))
    Shift.objects.update(business_date=timezone.localdate(malam))
    return lambda n: malam + timedelta(hours=n)


def catat(jenis, simpan, outlet, jam, *baris, tanggal=None):
    """Catatan gudang dari dashboard pada `jam`."""
    doc = StockDoc(kind=jenis, business_date=tanggal or timezone.localdate(jam), at=jam, outlet=outlet)
    simpan(doc, list(baris))
    return doc


def test_hitungan_yang_terlambat_tidak_menelan_kejadian_sesudahnya(client, auth, kasir, shift, es, botol, outlet, jam):  # noqa: F811
    ledger.receive(Item.bottle(es).pk, Kind.COOK, 90, 720_000)
    batal = catat("SEND", warehouse.move, outlet, jam(-3), (es, 6))  # salah catat, dibatalkan sesudah HP menghitung
    lama, lama_event = jual(shift, kasir, (es, 2), created_at=jam(-2).isoformat())
    push(client, auth, lama_event, jual(shift, kasir, (es, 1), created_at=jam(-1).isoformat())[1], jual(shift, kasir, (es, 3), created_at=jam(1).isoformat())[1])
    warehouse.cancel(batal, kasir)
    catat("SEND", warehouse.move, outlet, jam(2), (es, 10))
    catat("WASTE", warehouse.waste, outlet, jam(3), (botol, 1))
    push(client, auth, ("sale.voided", {"sale_id": str(lama), "staff_id": str(kasir.pk), "voided_at": jam(4).isoformat(), "reason": "batal"}))
    assert isi(botol)[0] == 25  # 20 - 2 - 1 - 3 + 10 - 1 + 2
    push(client, auth, dihitung(shift, kasir, (es, 15), at=jam(0).isoformat()))
    assert isi(botol)[0] == 23  # 15 dihitung, lalu - 3 terjual + 10 dikirim - 1 rusak + 2 di-void
    doc = StockDoc.objects.get(kind="COUNT")
    assert selisih(doc)[0] == -2 and doc.at == jam(0)  # saat dihitung tercatat 17, jadi yang hilang 2


@pytest.mark.parametrize("mundur", [0, 1])  # shift dibuka hari ini, atau kemarin dan belum ditutup
def test_catatan_susulan_bertanggal_sebelum_hitungan_sudah_ikut_terhitung(client, auth, kasir, shift, es, botol, outlet, jam, mundur):  # noqa: F811
    Shift.objects.update(business_date=timezone.localdate(jam(0)) - timedelta(days=mundur))
    ledger.receive(Item.bottle(es).pk, Kind.COOK, 90, 720_000)
    kiriman = catat("SEND", warehouse.move, outlet, jam(6), (es, 5), tanggal=timezone.localdate(jam(0)) - timedelta(days=1))
    push(client, auth, dihitung(shift, kasir, (es, 25), at=jam(0).isoformat()))
    assert isi(botol)[0] == 25 and selisih(StockDoc.objects.get(kind="COUNT"))[0] == 0
    assert warehouse.recounted(kiriman) == ["Es Kopi Susu"]


@pytest.fixture
def hp2(outlet, kasir, jam):  # noqa: F811
    """(auth, shift) HP kedua di outlet yang sama. Shift-nya dibuka sehari sebelum HP pertama menghitung, dan belum ditutup."""
    token = "token-uji-hp-2"
    hp = Device.objects.create(outlet=outlet, name="HP 2", token_hash=token_hash(token), activated_at=timezone.now())
    kemarin = Shift.objects.create(id=uuid.uuid4(), outlet=outlet, device=hp, staff=kasir, opened_at=jam(-24), opening_cash=0,
                                   business_date=timezone.localdate(jam(0)) - timedelta(days=1))
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}, kemarin.pk


def test_barang_rusak_dari_shift_kemarin_sesudah_dihitung(client, auth, kasir, shift, es, botol, jam, hp2):  # noqa: F811
    auth2, kemarin = hp2
    assert push(client, auth2, rusak(kemarin, kasir, (es, 2), at=jam(1).isoformat()))[0] == ["ok"] and isi(botol)[0] == 18
    assert push(client, auth, dihitung(shift, kasir, (es, 20), at=jam(0).isoformat()))[0] == ["ok"]
    assert isi(botol)[0] == 18 and selisih(StockDoc.objects.get(kind="COUNT"))[0] == 0  # tumpahnya sesudah dihitung
    tumpah = StockDoc.objects.get(kind="WASTE")
    assert tumpah.device.name == "HP 2" and not warehouse.recounted(tumpah)
    assert warehouse.cancel(tumpah, kasir) and isi(botol)[0] == 20


def test_dua_hitungan_dari_shift_yang_tanggalnya_berbeda(client, auth, kasir, shift, es, botol, jam, hp2):  # noqa: F811
    auth2, kemarin = hp2
    assert push(client, auth2, dihitung(kemarin, kasir, (es, 12), at=jam(1).isoformat()))[0] == ["ok"]
    assert push(client, auth, dihitung(shift, kasir, (es, 18), at=jam(0).isoformat()))[0] == ["ok"]
    lama, baru = StockDoc.objects.filter(kind="COUNT").order_by("at")
    assert isi(botol)[0] == 12 and (selisih(lama)[0], selisih(baru)[0]) == (-2, -6)
    assert warehouse.recounted(lama) == ["Es Kopi Susu"] and not warehouse.recounted(baru)


def test_hitungan_terlambat_sesudah_hitungan_lain(client, auth, kasir, shift, es, botol, outlet, jam):  # noqa: F811
    pagi = catat("COUNT", warehouse.count, outlet, jam(5), (botol, 12, None))
    assert selisih(pagi) == (-8, -64_000)
    push(client, auth, dihitung(shift, kasir, (es, 18), at=jam(0).isoformat()))
    malam = StockDoc.objects.get(kind="COUNT", at=jam(0))
    assert isi(botol) == (12, 96_000)  # hitungan yang terakhir tetap berlaku
    assert (selisih(malam), selisih(pagi)) == ((-2, -16_000), (-6, -48_000))  # yang hilang malam itu 2, sisanya sesudahnya
    push(client, auth, jual(shift, kasir, (es, 1), created_at=jam(-1).isoformat())[1], jual(shift, kasir, (es, 4), created_at=jam(1).isoformat())[1])
    assert isi(botol) == (12, 96_000) and (selisih(malam)[0], selisih(pagi)[0]) == (-1, -2)  # masing-masing ke hitungan pertama sesudahnya
    assert warehouse.recounted(malam) == ["Es Kopi Susu"] and not warehouse.recounted(pagi)


def test_hitungan_botol_yang_hpp_nya_belum_diketahui(client, auth, kasir, shift, es, botol, outlet):  # noqa: F811
    latte, teh = [Product.objects.create(category=es.category, name=nama, price=1) for nama in ("Latte", "Teh")]
    ledger.receive(Item.bottle(latte).pk, Kind.COOK, 10, 70_000)  # HPP-nya baru diketahui di gudang
    assert push(client, auth, dihitung(shift, kasir, (latte, 3), (teh, 4), (es, 20)))[0] == ["ok"]
    assert isi(Item.bottle(latte, outlet)) == (3, 21_000) and StockEntry.objects.get(counted=3).kind == "OPENING"
    teh = Item.bottle(teh, outlet)
    assert (teh.qty, teh.unit_cost, teh.entries.count()) == (0, None, 0)  # dilewati, supaya HPP-nya tidak menjadi nol


@pytest.mark.parametrize("buat", [rusak, dihitung])
def test_event_stok_mengunci_buku_paling_awal(client, auth, kasir, shift, es, botol, buat):  # noqa: F811
    with CaptureQueriesContext(connection) as q:
        push(client, auth, buat(shift, kasir, (es, 1)))
    assert dikunci_dulu(q.captured_queries, ["stock_stockdoc"])
