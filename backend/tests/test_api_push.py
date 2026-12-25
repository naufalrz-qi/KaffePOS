import json
import uuid

import pytest
from django.db import DatabaseError, connection
from django.utils import timezone

from api.push import HANDLERS
from core.models import Device, User
from sales.models import CashMovement, Sale, Shift

NOW = "2026-11-19T03:00:00Z"  # = 10:00 WIB


def push(client, auth, *events, pending_after=0):
    body = {"pending_after": pending_after,
            "events": [{"id": str(uuid.uuid4()), "type": t, "data": d} for t, d in events]}
    r = client.post("/api/v1/sync/push", data=json.dumps(body), content_type="application/json", **auth)
    assert r.status_code == 200, r.content
    return [x["status"] for x in r.json()["results"]], r.json()


@pytest.fixture
def kasir(tctx, outlet):
    user = User.objects.create_user(username="andi", tenant=tctx, display_name="Andi")
    user.outlets.add(outlet)
    return user


def shift_opened(shift_id, kasir, cash=100000):
    return ("shift.opened", {"shift_id": str(shift_id), "staff_id": str(kasir.id),
                             "opened_at": NOW, "opening_cash": cash})


def cash_moved(shift_id, kasir, amount=15000, direction="OUT", move_id=None):
    return ("cash.moved", {"id": str(move_id or uuid.uuid4()), "shift_id": str(shift_id),
                           "staff_id": str(kasir.id), "at": NOW, "direction": direction,
                           "amount": amount, "note": "es batu"})


def shift_closed(shift_id, kasir, counted):
    return ("shift.closed", {"shift_id": str(shift_id), "staff_id": str(kasir.id),
                             "closed_at": NOW, "counted_cash": counted})


def test_shift_open_is_idempotent_and_uses_local_date(client, auth, kasir):
    sid = uuid.uuid4()
    assert push(client, auth, shift_opened(sid, kasir))[0] == ["ok"]
    assert push(client, auth, shift_opened(sid, kasir))[0] == ["duplicate"]
    assert Shift.objects.get(pk=sid).business_date.isoformat() == "2026-11-19"


def test_cash_before_shift_is_retried_then_accepted(client, auth, kasir):
    sid, mid = uuid.uuid4(), uuid.uuid4()
    assert push(client, auth, cash_moved(sid, kasir, move_id=mid))[0] == ["retry"]
    assert push(client, auth, shift_opened(sid, kasir), cash_moved(sid, kasir, move_id=mid))[0] == ["ok", "ok"]
    assert CashMovement.objects.get(pk=mid).amount == 15000


def test_invalid_payload_is_rejected_with_field_name(client, auth, kasir):
    statuses, body = push(client, auth, shift_opened(uuid.uuid4(), kasir, cash=-5))
    assert statuses == ["rejected"] and "opening_cash" in body["results"][0]["reason"]


def test_unknown_event_type_is_rejected(client, auth):
    assert push(client, auth, ("member.teleported", {}))[0] == ["rejected"]


def test_shift_close_computes_expected_cash(client, auth, kasir):
    sid = uuid.uuid4()
    statuses, _ = push(client, auth, shift_opened(sid, kasir, cash=100000), cash_moved(sid, kasir, 15000),
                       shift_closed(sid, kasir, counted=80000))
    assert statuses == ["ok", "ok", "ok"]
    shift = Shift.objects.get(pk=sid)
    assert (shift.expected_cash, shift.counted_cash) == (85000, 80000)
    assert push(client, auth, shift_closed(sid, kasir, counted=80000))[0] == ["duplicate"]


def test_push_updates_device_status(client, auth, device):
    push(client, auth, pending_after=7)
    device.refresh_from_db()
    assert (device.pending_count, device.app_version) == (7, "1.0.0") and device.last_sync_at


def test_more_than_100_events_is_invalid_request(client, auth):
    body = {"events": [{"id": str(uuid.uuid4()), "type": "x", "data": {}} for _ in range(101)]}
    r = client.post("/api/v1/sync/push", data=json.dumps(body), content_type="application/json", **auth)
    assert r.status_code == 400 and r.json()["error"] == "invalid_request"


def sale_event(sale_id, shift_id, kasir, total=46000, receipt="GRB01-1-261119-0001"):
    return ("sale.completed", {
        "sale_id": str(sale_id), "shift_id": str(shift_id), "staff_id": str(kasir.id),
        "receipt_no": receipt, "created_at": NOW, "customer_label": "Budi",
        "member": {"phone": "+6281234567890"},
        "pricing": {"tax_enabled": False, "tax_rate_bp": 0, "tax_inclusive": False, "rounding_unit": 0},
        "items": [{"id": str(uuid.uuid4()), "product_id": str(uuid.uuid4()), "name": "Es Kopi Susu",
                   "category_name": "Kopi", "qty": 2, "unit_price": 18000, "discount": 0,
                   "earns_stamp": True, "is_reward": False, "note": "",
                   "modifiers": [{"option_id": str(uuid.uuid4()), "group_name": "Ukuran",
                                  "name": "Large", "price_delta": 5000}]}],
        "order_discount": 0, "discount_reason": None,
        "subtotal": 46000, "tax_total": 0, "rounding": 0, "total": total,
        "payments": [{"id": str(uuid.uuid4()), "method": "CASH", "amount": 46000,
                      "tendered": 50000, "change": 4000, "reference": None}]})


def sale_voided(sale_id, kasir):
    return ("sale.voided", {"sale_id": str(sale_id), "staff_id": str(kasir.id), "approved_by_id": None,
                            "voided_at": NOW, "reason": "salah input"})


def test_sale_is_stored_once_with_snapshot(client, auth, kasir):
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    assert push(client, auth, shift_opened(sid, kasir), sale_event(sale_id, sid, kasir))[0] == ["ok", "ok"]
    assert push(client, auth, sale_event(sale_id, sid, kasir))[0] == ["duplicate"]
    sale = Sale.objects.get(pk=sale_id)
    assert (sale.total, sale.flags, sale.local_hour, sale.member_ref) == (46000, "member_unknown", 10, "…7890")
    item = sale.items.get()
    assert (item.line_total, item.modifiers.get().name) == (46000, "Large")
    assert sale.payments.get().change_amount == 4000


def test_wrong_total_is_accepted_and_flagged(client, auth, kasir):
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    push(client, auth, shift_opened(sid, kasir), sale_event(sale_id, sid, kasir, total=40000))
    assert Sale.objects.get(pk=sale_id).flags == "total_mismatch,member_unknown"


def test_duplicate_receipt_number_is_flagged(client, auth, kasir):
    sid, first, second = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    push(client, auth, shift_opened(sid, kasir), sale_event(first, sid, kasir), sale_event(second, sid, kasir))
    assert Sale.objects.get(pk=second).flags == "duplicate_receipt_no,member_unknown"


def test_void_is_idempotent_and_excluded_from_expected_cash(client, auth, kasir):
    sid, keep, cancel = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    statuses, _ = push(client, auth, shift_opened(sid, kasir),
                       sale_event(keep, sid, kasir, receipt="R-1"), sale_event(cancel, sid, kasir, receipt="R-2"),
                       sale_voided(cancel, kasir), shift_closed(sid, kasir, counted=146000))
    assert statuses == ["ok"] * 5
    assert Sale.objects.get(pk=cancel).status == Sale.Status.VOIDED
    assert Shift.objects.get(pk=sid).expected_cash == 146000  # modal 100.000 + tunai 46.000
    assert push(client, auth, sale_voided(cancel, kasir))[0] == ["duplicate"]


def test_void_before_sale_is_retried(client, auth, kasir):
    assert push(client, auth, sale_voided(uuid.uuid4(), kasir))[0] == ["retry"]


def test_shift_of_another_device_is_forbidden(client, auth, kasir, outlet):
    other = Device.objects.create(outlet=outlet, name="HP lain")
    sid = uuid.uuid4()
    Shift.objects.create(id=sid, outlet=outlet, device=other, staff=kasir, opened_at=timezone.now(),
                         opening_cash=0, business_date=timezone.localdate())
    statuses, body = push(client, auth, sale_event(uuid.uuid4(), sid, kasir))
    assert statuses == ["rejected"] and body["results"][0]["reason"] == "forbidden"


from core.models import AuditLog  # noqa: E402


def test_discount_is_audited_with_approver_once(client, auth, kasir, tctx):
    manager = User.objects.create_user(username="sari", tenant=tctx, display_name="Bu Sari", role=User.Role.MANAGER)
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    _, ev = sale_event(sale_id, sid, kasir, total=40000)
    ev.update(order_discount=6000, discount_reason="pelanggan tetap", discount_approved_by_id=str(manager.id))
    ev["payments"][0]["amount"] = 40000
    push(client, auth, shift_opened(sid, kasir), ("sale.completed", ev))
    push(client, auth, ("sale.completed", ev))  # kirim ulang
    sale = Sale.objects.get(pk=sale_id)
    assert sale.discount_approved_by == manager
    log = AuditLog.objects.get(action="discount")
    assert log.actor == kasir and "6.000" in log.detail and "Bu Sari" in log.detail


def test_old_app_without_approver_field_still_accepted(client, auth, kasir):
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    statuses, _ = push(client, auth, shift_opened(sid, kasir), sale_event(sale_id, sid, kasir))
    assert statuses == ["ok", "ok"] and Sale.objects.get(pk=sale_id).discount_approved_by is None
    assert not AuditLog.objects.filter(action="discount").exists()


def test_unknown_discount_approver_does_not_reject_sale(client, auth, kasir):
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    _, ev = sale_event(sale_id, sid, kasir)
    ev["discount_approved_by_id"] = str(uuid.uuid4())
    statuses, _ = push(client, auth, shift_opened(sid, kasir), ("sale.completed", ev))
    sale = Sale.objects.get(pk=sale_id)
    assert statuses == ["ok", "ok"] and sale.discount_approved_by is None
    assert "unknown_approver" in sale.flags


def test_unknown_void_approver_does_not_reject_void(client, auth, kasir):
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    push(client, auth, shift_opened(sid, kasir), sale_event(sale_id, sid, kasir))
    kind, ev = sale_voided(sale_id, kasir)
    ev["approved_by_id"] = str(uuid.uuid4())
    statuses, _ = push(client, auth, (kind, ev))
    sale = Sale.objects.get(pk=sale_id)
    assert statuses == ["ok"] and sale.status == Sale.Status.VOIDED and sale.void_approved_by is None
    assert "unknown_approver" in sale.flags


def test_void_is_audited_once(client, auth, kasir):
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    push(client, auth, shift_opened(sid, kasir), sale_event(sale_id, sid, kasir))
    push(client, auth, sale_voided(sale_id, kasir))
    push(client, auth, sale_voided(sale_id, kasir))
    log = AuditLog.objects.get(action="void")
    assert log.actor == kasir and "salah input" in log.detail and log.object_id == str(sale_id)


@pytest.mark.parametrize("label", ["x" * 39 + "\U0001F600", "x" * 41, "\U0001F468\u200D\U0001F469\u200D\U0001F467" * 40],
                         ids=["emoji di tepi", "41 huruf", "emoji gabungan"])
def test_long_text_from_phone_is_clipped_not_rejected(client, auth, kasir, label):
    """HP menghitung satu emoji sebagai 1 karakter, nvarchar(40) menghitungnya 2 unit atau lebih."""
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    _, ev = sale_event(sale_id, sid, kasir)
    ev["customer_label"] = label
    ev["discount_reason"] = ev["items"][0]["note"] = ev["payments"][0]["reference"] = label * 4
    _, void = sale_voided(sale_id, kasir)
    void["reason"] = label * 4
    statuses, _ = push(client, auth, shift_opened(sid, kasir), ("sale.completed", ev), ("sale.voided", void))
    assert statuses == ["ok", "ok", "ok"]
    stored = Sale.objects.get(pk=sale_id).customer_label
    assert label.startswith(stored) and len(stored.encode("utf-16-le")) // 2 in (39, 40)


def test_failed_event_is_retried_and_does_not_block_the_batch(client, auth, kasir, device):
    """Gagal simpan bukan "duplicate" (HP akan menganggapnya terkirim) dan tidak menahan event lain."""
    sid, first, clash, broken, last = (uuid.uuid4() for _ in range(5))
    events = {pk: sale_event(pk, sid, kasir, receipt=f"R-{n}") for n, pk in enumerate((first, clash, broken, last))}
    events[clash][1]["payments"][0]["id"] = events[first][1]["payments"][0]["id"]  # bentrok primary key
    events[broken][1]["items"][0]["qty"] = 3_000_000_000  # di luar kolom int
    statuses, _ = push(client, auth, shift_opened(sid, kasir), *events.values())
    assert statuses == ["ok", "ok", "retry", "retry", "ok"]
    assert set(Sale.objects.values_list("pk", flat=True)) == {first, last}
    device.refresh_from_db()
    assert device.pending_count == 2  # yang harus dikirim ulang tetap terlihat di dashboard


def test_shift_close_records_closer_and_phone_totals(client, auth, kasir, tctx):
    budi = User.objects.create_user(username="budi", tenant=tctx, display_name="Budi")
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    kind, ev = shift_closed(sid, budi, counted=146000)
    push(client, auth, shift_opened(sid, kasir), sale_event(sale_id, sid, kasir),
         (kind, ev | {"sales_count": 1, "sales_total": 46000}))
    shift = Shift.objects.get(pk=sid)
    assert (shift.staff, shift.closed_by, shift.reported_count, shift.reported_total) == (kasir, budi, 1, 46000)


def test_events_after_close_recount_expected_cash(client, auth, kasir):
    """Event yang sempat gagal bisa baru diterima setelah shift ditutup; kas seharusnya harus ikut berubah."""
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    push(client, auth, shift_opened(sid, kasir, cash=100000), shift_closed(sid, kasir, counted=146000))

    def after(event):
        assert push(client, auth, event)[0] == ["ok"]
        return Shift.objects.get(pk=sid).expected_cash
    assert after(sale_event(sale_id, sid, kasir)) == 146000
    assert after(cash_moved(sid, kasir, 15000)) == 131000
    assert after(sale_voided(sale_id, kasir)) == 85000


@pytest.mark.parametrize("sent, stored", [
    ({"duration_s": 24, "online": False}, (24, False)),
    ({}, (None, None)),  # app versi lama
    ({"duration_s": -90, "online": True}, (None, True)),  # jam HP dimundurkan di tengah transaksi
    ({"duration_s": 10**12, "online": None}, (None, None)),
])
def test_pilot_metrics_never_reject_a_sale(client, auth, kasir, sent, stored):
    sid, sale_id = uuid.uuid4(), uuid.uuid4()
    kind, ev = sale_event(sale_id, sid, kasir)
    assert push(client, auth, shift_opened(sid, kasir), (kind, ev | sent))[0] == ["ok", "ok"]
    assert Sale.objects.values_list("duration_s", "online").get() == stored


@pytest.mark.django_db(transaction=True)
def test_aborted_transaction_fails_the_whole_push(client, auth, kasir, monkeypatch):
    """Deadlock membatalkan semua event di push itu, jadi tidak boleh ada yang dijawab "ok"."""
    def deadlock(device, data):
        connection.cursor().execute("ROLLBACK")  # yang dilakukan SQL Server ke korban deadlock
        raise DatabaseError("deadlock")
    monkeypatch.setitem(HANDLERS, "uji.deadlock", deadlock)
    sid = uuid.uuid4()
    with pytest.raises(DatabaseError, match="deadlock"):
        push(client, auth, shift_opened(sid, kasir), ("uji.deadlock", {}))
    assert not Shift.objects.filter(pk=sid).exists()
