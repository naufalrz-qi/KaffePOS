# backend/tests/test_reports_queries.py
from datetime import date, datetime, timedelta, timezone as tz

import pytest

from core.models import Device, Outlet
from reports import queries as q
from sales.models import Sale
from tests.factories import make_sale, make_shift, make_staff

DAY = date(2026, 11, 19)


@pytest.fixture
def data(tctx, outlet):
    kemang = Outlet.objects.create(code="KMG", name="Kemang", timezone="Asia/Makassar")
    andi, budi = make_staff(tctx, outlet, "Andi"), make_staff(tctx, kemang, "Budi")
    s1, s2 = make_shift(outlet, andi), make_shift(kemang, budi)
    make_sale(s1, 30000, "CASH", hour=8, items=(("Es Kopi Susu", "Kopi", 2),), modifier=("Ukuran", "Large", 5000))
    make_sale(s1, 15000, "QRIS", hour=9, items=(("Americano", "Kopi", 1),), discount=3000)
    make_sale(s2, 12000, "TRANSFER", hour=9, items=(("Teh Lemon", "Non-kopi", 1),))
    make_sale(s2, 99000, "CASH", hour=10, voided=True)
    return {"outlets": [outlet.pk, kemang.pk], "andi": andi}


def test_summary_excludes_voids(data):
    Sale.objects.filter(total=30000).update(tax_total=2727)
    Sale.objects.filter(total=99000).update(tax_total=9000)  # di-void, jadi pajaknya tidak ikut terkumpul
    s = q.summary(q.sales_between(data["outlets"], DAY, DAY))
    assert s == {"omzet": 57000, "pajak": 2727, "sebelum_pajak": 54273, "transaksi": 3, "item": 4, "rata_rata": 19000,
                 "diskon": 3000, "void_jumlah": 1, "void_nilai": 99000, "member": 0, "member_persen": 0}


@pytest.mark.parametrize("fn", ["by_day", "by_outlet", "by_method", "by_staff", "by_hour"])
def test_breakdowns_add_up_to_omzet(data, fn):
    sales = q.sales_between(data["outlets"], DAY, DAY)
    assert sum(r["omzet"] for r in getattr(q, fn)(sales)) == 57000


def test_products_modifiers_and_hours(data):
    sales = q.sales_between(data["outlets"], DAY, DAY)
    assert q.by_product(sales)[0] == {"label": "Es Kopi Susu", "qty": 2, "omzet": 30000}
    assert q.by_modifier(sales) == [{"label": "Ukuran: Large", "qty": 2, "omzet": 10000}]
    hours = {r["label"]: r for r in q.by_hour(sales)}
    assert hours[8]["persen"] == 100 and hours[9]["omzet"] == 27000 and hours[9]["persen"] == 90
    assert 10 not in hours  # jam 10 hanya berisi penjualan void


def test_panjang_batang_terhadap_nilai_terbesar(data):
    rows = [{"qty": 3}, {"qty": 1}, {"qty": 0}]
    assert q.with_share(rows, "qty") is rows and [r["persen"] for r in rows] == [100, 33, 0]
    assert [r["persen"] for r in q.with_share([{"qty": 0}, {"qty": 0}], "qty")] == [0, 0]  # semua gratis: tidak dibagi 0
    assert q.with_share([], "qty") == []


def test_metode_membawa_kodenya(data):
    rows = q.by_method(q.sales_between(data["outlets"], DAY, DAY))
    assert [(r["kode"], r["label"], r["omzet"]) for r in rows] == [
        ("CASH", "Tunai", 30000), ("QRIS", "QRIS", 15000), ("TRANSFER", "Transfer", 12000)]


def test_staff_filter_and_empty_period(data):
    assert q.summary(q.sales_between(data["outlets"], DAY, DAY, staff=data["andi"]))["omzet"] == 45000
    empty = q.summary(q.sales_between(data["outlets"], DAY + timedelta(1), DAY + timedelta(1)))
    assert empty["omzet"] == 0 and empty["rata_rata"] == 0


def test_today_follows_each_outlet_timezone(tctx, outlet, monkeypatch):
    # 2026-11-19 16:30 UTC = 23:30 WIB (masih 19/11) = 00:30 WITA (sudah 20/11)
    monkeypatch.setattr(q, "now", lambda: datetime(2026, 11, 19, 16, 30, tzinfo=tz.utc))
    wita = Outlet.objects.create(code="MKS", name="Makassar", timezone="Asia/Makassar")
    andi, budi = make_staff(tctx, outlet), make_staff(tctx, wita, "Budi")
    make_sale(make_shift(outlet, andi, day=date(2026, 11, 19)), 10000)
    make_sale(make_shift(wita, budi, day=date(2026, 11, 20)), 20000)
    make_sale(make_shift(wita, budi, day=date(2026, 11, 19)), 40000)
    assert q.summary(q.sales_today(Outlet.objects.all()))["omzet"] == 30000


def test_shift_rows_and_stale_warning(tctx, outlet, monkeypatch):
    monkeypatch.setattr(q, "now", lambda: datetime(2026, 11, 21, 3, tzinfo=tz.utc))
    andi = make_staff(tctx, outlet)
    make_shift(outlet, andi, counted=80000, expected=85000)
    stale = make_shift(outlet, andi, closed=False)
    rows = q.shifts_between([outlet.pk], DAY, DAY)
    assert {r["selisih"] for r in rows} == {-5000, None}
    assert q.stale_shifts([outlet.pk]) == [stale]
    Device.objects.update(revoked_at=q.now())  # tidak akan pernah ditutup: berhenti memperingatkan, tetap tampil di laporan
    assert q.stale_shifts([outlet.pk]) == []
    assert [r["dicabut"] for r in q.shifts_between([outlet.pk], DAY, DAY) if r["tutup"] is None] == [True]


def test_shift_lama_urut_dari_yang_paling_lama(tctx, outlet, monkeypatch):
    monkeypatch.setattr(q, "now", lambda: datetime(2026, 11, 30, 3, tzinfo=tz.utc))
    shifts = [make_shift(outlet, make_staff(tctx, outlet, f"Staf{jam}"), closed=False) for jam in range(5)]
    for jam, shift in enumerate(shifts):
        shift.opened_at = datetime(2026, 11, 19, 10 - jam, tzinfo=tz.utc)
        shift.save()
    assert q.stale_shifts([outlet.pk]) == shifts[::-1]


def test_shift_compares_phone_and_server_sales(tctx, outlet):
    """PRD K-30: void di HP tidak dihitung HP, sedangkan void dari dashboard tidak diketahui HP."""
    andi, budi = make_staff(tctx, outlet), make_staff(tctx, outlet, "Budi")
    shift = make_shift(outlet, andi)
    make_sale(shift, 10000)
    make_sale(shift, 7000, voided=True)
    later = make_sale(shift, 5000, voided=True)
    Sale.objects.filter(pk=later.pk).update(voided_on_dashboard=True)

    def row(**reported):
        type(shift).objects.filter(pk=shift.pk).update(closed_by=budi, **reported)
        return q.shifts_between([outlet.pk], DAY, DAY)[0]
    assert row()["cocok"] is None  # app versi lama tidak mengirim angkanya
    ok = row(reported_count=2, reported_total=15000)
    assert (ok["cocok"], ok["staf"], ok["penutup"]) == (True, "Andi", "Budi")
    kurang = row(reported_count=3, reported_total=21000)
    assert (kurang["cocok"], kurang["hp"], kurang["server"]) == (False, (3, 21000), (2, 15000))


def test_device_status_flags_late_sync(tctx, outlet, monkeypatch):
    now = datetime(2026, 11, 21, 3, tzinfo=tz.utc)
    monkeypatch.setattr(q, "now", lambda: now)
    Device.objects.create(outlet=outlet, name="Baru", last_sync_at=now - timedelta(hours=1), activated_at=now)
    Device.objects.create(outlet=outlet, name="Lama", last_sync_at=now - timedelta(hours=30), activated_at=now,
                          pending_count=3)
    rows = {r["nama"]: r for r in q.device_status([outlet.pk])}
    assert rows["Baru"]["telat"] is False and rows["Lama"]["telat"] is True and rows["Lama"]["menunggu"] == 3


def test_voids_and_discounts_lists(data):
    sales = q.sales_between(data["outlets"], DAY, DAY)
    assert [r["nilai"] for r in q.voids(sales)] == [99000]
    assert [r["nilai"] for r in q.discounts(sales)] == [3000]


def test_same_name_staff_and_outlets_stay_separate(tctx, outlet):
    kemang = Outlet.objects.create(code="KMG", name=outlet.name, timezone="Asia/Jakarta")
    a1, a2 = make_staff(tctx, outlet), make_staff(tctx, kemang)
    make_sale(make_shift(outlet, a1), 10000)
    make_sale(make_shift(kemang, a2), 20000)
    sales = q.sales_between([outlet.pk, kemang.pk], DAY, DAY)
    for fn in (q.by_staff, q.by_outlet):
        rows = fn(sales)
        assert len(rows) == 2 and sum(r["omzet"] for r in rows) == q.summary(sales)["omzet"] == 30000


def test_average_rounds_half_up(tctx, outlet):
    shift = make_shift(outlet, make_staff(tctx, outlet))
    make_sale(shift, 2)
    make_sale(shift, 3)
    assert q.summary(q.sales_between([outlet.pk], DAY, DAY))["rata_rata"] == 3  # 2,5 -> 3 (bukan 2)


def test_jam_kosong_di_antara_penjualan_bernilai_nol(tctx, outlet):
    shift = make_shift(outlet, make_staff(tctx, outlet))
    make_sale(shift, 30000, hour=8)
    make_sale(shift, 15000, hour=11)
    make_sale(shift, 99000, hour=13, voided=True)  # void tidak memperpanjang diagram
    sales = q.sales_between([outlet.pk], DAY, DAY)
    assert q.by_hour(sales) == [
        {"label": 8, "omzet": 30000, "transaksi": 1, "persen": 100}, {"label": 9, "omzet": 0, "transaksi": 0, "persen": 0},
        {"label": 10, "omzet": 0, "transaksi": 0, "persen": 0}, {"label": 11, "omzet": 15000, "transaksi": 1, "persen": 50}]
    assert q.by_hour(sales.none()) == []
