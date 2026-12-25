"""Daftar & detail transaksi, dan void oleh owner setelah shift ditutup (PRD W-07)."""
import pytest
from django.utils import timezone

from core.models import AuditLog, Outlet, User
from sales.models import Sale, Shift
from tests.factories import make_sale, make_shift, make_staff
from tests.test_reports_views import Q, manager_client  # noqa: F401  (fixture)


@pytest.fixture
def shift(tctx, outlet):
    return make_shift(outlet, make_staff(tctx, outlet), opening=100000, counted=150000, expected=150000)


def test_list_filters_by_date_receipt_and_review_flag(owner_client, shift):
    make_sale(shift, 30000)
    odd = make_sale(shift, 20000)
    Sale.objects.filter(pk=odd.pk).update(flags="total_mismatch,unknown_approver,unknown_approver", receipt_no="GRB01-1-0099")

    def rows(query):
        html = owner_client.get("/transaksi/" + query).content.decode()
        return html.count("<td><a href="), html
    assert rows("")[0] == 0  # default hari ini, datanya 19 November
    assert rows(Q)[0] == 2
    n, html = rows(Q + "&tinjau=on")
    assert n == 1 and "Total tidak cocok" in html and html.count("Penyetuju tidak dikenal") == 1
    assert rows("?struk=grb01-1-00")[0] == 1  # tanpa tanggal, huruf kecil juga ketemu
    assert rows("?struk=tidak-ada")[0] == 0
    assert "harus sebelum" in rows("?dari=2026-11-21&sampai=2026-11-01")[1]


def test_owner_voids_after_shift_closed(owner_client, owner, shift):
    sale, other = make_sale(shift, 30000), make_sale(shift, 20000)
    url = f"/transaksi/{sale.pk}/"
    assert "Void transaksi" in owner_client.get(url).content.decode()
    r = owner_client.post(url, {"alasan": "   "})
    assert r.status_code == 200 and "errorlist" in r.content.decode()
    assert Sale.objects.get(pk=sale.pk).status == "COMPLETED"  # alasan wajib

    assert owner_client.post(url, {"alasan": "salah menu"}).status_code == 302
    owner_client.post(url, {"alasan": "klik dua kali"})
    sale.refresh_from_db()
    assert (sale.status, sale.voided_by, sale.void_reason, sale.voided_on_dashboard) == ("VOIDED", owner, "salah menu", True)
    assert Shift.objects.get().expected_cash == 120000  # modal 100.000 + tunai 20.000; selisih ikut berubah
    log = AuditLog.objects.get(action="void")
    assert log.actor == owner and log.device is None and "salah menu" in log.detail
    html = owner_client.get(url).content.decode()
    assert "dari dashboard" in html and "Void transaksi" not in html
    assert Sale.objects.get(pk=other.pk).status == "COMPLETED"


def test_running_shift_is_voided_on_the_phone_unless_device_revoked(owner_client, tctx, outlet):
    sale = make_sale(make_shift(outlet, make_staff(tctx, outlet), closed=False), 30000)
    url = f"/transaksi/{sale.pk}/"
    owner_client.post(url, {"alasan": "dari kantor"})
    assert Sale.objects.get().status == "COMPLETED" and "masih berjalan" in owner_client.get(url).content.decode()
    sale.device.revoked_at = timezone.now()  # HP hilang: shift-nya tidak akan pernah ditutup
    sale.device.save()
    owner_client.post(url, {"alasan": "HP hilang"})
    assert Sale.objects.get().status == "VOIDED"


def test_manager_sees_own_outlet_and_cannot_void(manager_client, tctx, outlet, shift):  # noqa: F811
    kemang = Outlet.objects.create(code="KMG", name="Kemang")
    mine = make_sale(shift, 30000)
    other = make_sale(make_shift(kemang, make_staff(tctx, kemang)), 77000)
    html = manager_client.get("/transaksi/" + Q).content.decode()
    assert mine.receipt_no in html and other.receipt_no not in html
    assert "Belum ada data" in manager_client.get(f"/transaksi/?struk={other.receipt_no}").content.decode()
    assert manager_client.get(f"/transaksi/{other.pk}/").status_code == 404
    assert "Void transaksi" not in manager_client.get(f"/transaksi/{mine.pk}/").content.decode()
    assert manager_client.post(f"/transaksi/{mine.pk}/", {"alasan": "coba"}).status_code == 403
    assert Sale.objects.get(pk=mine.pk).status == "COMPLETED"


def test_cashier_cannot_open_transactions(client, tctx, outlet, shift):
    client.force_login(User.objects.create_user(username="kasir", tenant=tctx, display_name="Kasir"))
    assert client.get("/transaksi/").status_code == 403


def test_detail_shows_items_tax_and_payment(owner_client, shift):
    sale = make_sale(shift, 30000, modifier=("Ukuran", "Large", 5000), discount=2000)
    Sale.objects.filter(pk=sale.pk).update(tax_enabled=True, tax_inclusive=True, tax_total=2727, discount_reason="teman")
    html = owner_client.get(f"/transaksi/{sale.pk}/").content.decode()
    for text in ("Es Kopi Susu", "Large +5.000", "2.727", "sudah termasuk", "teman", "Tunai", sale.receipt_no):
        assert text in html, text
