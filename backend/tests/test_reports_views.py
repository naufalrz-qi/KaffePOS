import io
import re

import pytest
from django.utils import timezone
from openpyxl import load_workbook

from core.models import AuditLog, Device, Outlet, User
from tests.factories import make_sale, make_shift, make_staff

Q = "?dari=2026-11-19&sampai=2026-11-19"


@pytest.fixture
def toko(tctx, outlet):
    kemang = Outlet.objects.create(code="KMG", name="Kemang")
    make_sale(make_shift(outlet, make_staff(tctx, outlet, "Andi")), 30000)
    make_sale(make_shift(kemang, make_staff(tctx, kemang, "Budi")), 77000)
    return kemang


@pytest.fixture
def manager_client(client, tctx, outlet):
    m = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
                                 role=User.Role.MANAGER, display_name="Mgr")
    m.outlets.add(outlet)
    client.force_login(m)
    return client


@pytest.mark.parametrize("path", ["/laporan/", "/laporan/produk/", "/laporan/shift/", "/laporan/void-diskon/"])
def test_owner_tabs_load_with_all_outlets_in_filter(owner_client, toko, path):
    r = owner_client.get(path + Q)
    assert r.status_code == 200 and "Kemang" in r.content.decode()  # pilihan outlet di filter


def test_owner_report_totals(owner_client, toko):
    html = owner_client.get("/laporan/" + Q).content.decode()
    assert "107.000" in html  # 30.000 + 77.000


def test_manager_only_sees_own_outlet(manager_client, toko):
    html = manager_client.get("/laporan/" + Q).content.decode()
    assert "30.000" in html and "77.000" not in html and "Kemang" not in html
    assert manager_client.get(f"/laporan/{Q}&outlet={toko.pk}").status_code == 404
    assert manager_client.get("/audit/").status_code == 403
    assert "Kelola" not in manager_client.get("/").content.decode()


@pytest.mark.parametrize("path", ["/laporan/produk/", "/laporan/shift/", "/laporan/void-diskon/"])
def test_tab_laporan_manager_hanya_memuat_outletnya(manager_client, tctx, outlet, path):
    kemang = Outlet.objects.create(code="KMG", name="Kemang")
    for o, nama in ((outlet, "Andi"), (kemang, "Budi")):
        shift = make_shift(o, make_staff(tctx, o, nama))
        make_sale(shift, 30000, discount=1000, items=((f"Kopi {nama}", "Kopi", 1),))
    isi = manager_client.get(path + Q).content.decode().split('class="ringkas"')[1]  # di bawah pilihan staf
    assert "Andi" in isi and "Budi" not in isi and "Kemang" not in isi


def test_angka_tab_shift(owner_client, tctx, outlet):
    make_shift(outlet, make_staff(tctx, outlet, "Andi"), opening=100000, counted=180000, expected=185000)
    html = owner_client.get("/laporan/shift/" + Q).content.decode()
    assert re.findall(r'<td class="angka">(?:<mark>)?(-?[\d.]+)', html) == ["100.000", "185.000", "180.000", "-5.000"]


def test_beranda_manager_hanya_memuat_outletnya(manager_client, tctx, outlet):
    kemang, hari = Outlet.objects.create(code="KMG", name="Kemang"), timezone.localdate()
    make_sale(make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=hari, closed=False), 31000, hour=8)
    make_sale(make_shift(kemang, make_staff(tctx, kemang, "Budi"), day=hari, closed=False), 77000, hour=20)
    Device.objects.update(activated_at=timezone.now())  # kedua shift sudah lama terbuka, kedua HP belum pernah sync
    html = manager_client.get("/").content.decode()
    assert "<dt>Omzet hari ini</dt><dd>Rp31.000</dd>" in html and "20:00" not in html
    assert html.count("terbuka lebih dari 24 jam") == html.count("belum sync lebih dari 24 jam") == 1
    assert "Kemang" not in html and "Budi" not in html


def test_manager_without_outlet_gets_message(client, tctx, toko):
    m = User.objects.create_user(username="m2", password="rahasia-123", tenant=tctx,
                                 role=User.Role.MANAGER, display_name="M2")
    client.force_login(m)
    assert "Belum ada outlet yang ditugaskan" in client.get("/").content.decode()


def test_bad_filter_shows_error_without_numbers(owner_client, toko):
    html = owner_client.get("/laporan/?dari=2026-11-21&sampai=2026-11-01").content.decode()
    assert "harus sebelum" in html and "107.000" not in html


def test_excel_download(owner_client, toko):
    r = owner_client.get("/laporan/excel/" + Q)
    assert r["Content-Type"].startswith("application/vnd.openxmlformats")
    assert "laporan-2026-11-19_2026-11-19.xlsx" in r["Content-Disposition"]
    assert load_workbook(io.BytesIO(r.content))["Ringkasan"]["B4"].value == 107000


def test_home_shows_greeting_and_device_section(owner_client, toko):
    html = owner_client.get("/").content.decode()
    assert "Pak Owner" in html and "Per outlet" in html


def test_audit_page_lists_entries_owner_only(owner_client, tctx, owner):
    AuditLog.objects.create(action="update", actor=owner, detail="Harga: 18.000 → 20.000")
    html = owner_client.get("/audit/").content.decode()
    assert "18.000 → 20.000" in html and "Ubah data" in html


def test_audit_filters_by_action_and_wib_date(owner_client, tctx, owner):
    from datetime import datetime, timezone as tz
    for detail, action, hour in (("log-kemarin", "update", 16), ("log-hari-ini", "create", 17)):
        AuditLog.objects.create(action=action, actor=owner, detail=detail,
                                at=datetime(2026, 11, 18, hour, 30, tzinfo=tz.utc))
    html = owner_client.get("/audit/?dari=2026-11-19&sampai=2026-11-19").content.decode()
    assert "log-hari-ini" in html and "log-kemarin" not in html  # 17:30 UTC = 00:30 WIB tgl 19
    html = owner_client.get("/audit/?aksi=update").content.decode()
    assert "log-kemarin" in html and "log-hari-ini" not in html


def test_manager_excel_scoped_to_own_outlet(manager_client, toko):
    assert manager_client.get(f"/laporan/excel/{Q}&outlet={toko.pk}").status_code == 404
    r = manager_client.get("/laporan/excel/" + Q)
    assert load_workbook(io.BytesIO(r.content))["Ringkasan"]["B4"].value == 30000


@pytest.mark.parametrize("q", ["dari=2026-02-30", "sampai=9999-12-31"])
def test_audit_bad_dates_do_not_crash(owner_client, q):
    assert owner_client.get("/audit/?" + q).status_code == 200


def test_invalid_staf_shows_error_without_numbers(owner_client, toko):
    html = owner_client.get("/laporan/" + Q + "&staf=abc").content.decode()
    assert "errorlist" in html and "107.000" not in html
