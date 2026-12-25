import json
import uuid

import pytest
import sentry_sdk
from sentry_sdk.transport import Transport

from api.push import HANDLERS
from core import crash
from core.models import Outlet

PRIVATE = "Budi 0812345"  # di sini, jauh dari kode yang gagal: laporan memuat baris kode di sekitarnya


class Outgoing(Transport):
    """Menampung isi paket yang akan dikirim ke Sentry."""

    def __init__(self):
        super().__init__()
        self.sent = []

    def capture_envelope(self, envelope):
        if envelope.get_event():
            self.sent.append(envelope.serialize().decode())


@pytest.fixture
def outgoing():
    transport = Outgoing()
    crash.start("https://uji@localhost/1", transport=transport)
    yield transport
    sentry_sdk.init()  # test lain tidak ikut melapor


def test_report_from_the_api_has_no_sales_data(outgoing, client, auth, monkeypatch):
    def broken(device, data):
        note = data["note"]
        raise ValueError(f"catatan {note}")

    monkeypatch.setitem(HANDLERS, "cash.moved", broken)
    event = {"id": str(uuid.uuid4()), "type": "cash.moved", "data": {"note": PRIVATE}}
    r = client.post(f"/api/v1/sync/push?hp={PRIVATE}", json.dumps({"events": [event]}), "application/json", **auth)
    assert r.json()["results"][0]["status"] == "retry"
    [report] = outgoing.sent
    assert "ValueError" in report and "push.py" in report and "gagal disimpan" in report
    assert not [secret for secret in (PRIVATE[-7:], auth["HTTP_AUTHORIZATION"].split()[1]) if secret in report]


def test_rejected_event_is_reported_without_its_content(outgoing, client, auth):
    event = {"id": str(uuid.uuid4()), "type": "cash.moved", "data": {"note": PRIVATE}}
    r = client.post("/api/v1/sync/push", json.dumps({"events": [event]}), "application/json", **auth)
    assert r.json()["results"][0]["reason"] == "invalid_payload: id"
    [report] = outgoing.sent
    assert "ditolak" in report and PRIVATE[-7:] not in report


def test_report_from_the_dashboard_has_no_user_or_form_data(outgoing, owner_client, owner, monkeypatch):
    def broken(self, *args, **kwargs):
        raise RuntimeError(f"outlet {self.name}")

    monkeypatch.setattr(Outlet, "save", broken)
    owner_client.raise_request_exception = False
    form = {"code": "TK1", "name": PRIVATE, "type": "MOBILE", "timezone": "Asia/Jakarta", "tax_rate_bp": 1000,
            "rounding_unit": 0, "is_active": "on"}
    assert owner_client.post(f"/outlet/baru/?hp={PRIVATE}", form).status_code == 500
    [report] = outgoing.sent
    assert "RuntimeError" in report and "crud.py" in report
    assert not [secret for secret in (PRIVATE[-7:], owner.display_name, str(owner.id)) if secret in report]


def test_report_from_the_card_page_has_no_card_key(outgoing, client, settings, monkeypatch):
    def broken(key):
        raise RuntimeError("rusak")

    settings.CARD_HOST = "testserver"
    monkeypatch.setattr("card.views.members.member_for_key", broken)
    client.raise_request_exception = False
    assert client.get("/k/kunci-rahasia-kartu/").status_code == 500
    [report] = outgoing.sent
    assert "RuntimeError" in report and "kunci-rahasia" not in report
