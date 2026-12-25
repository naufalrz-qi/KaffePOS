import json
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.management import call_command
from django.db.models import Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from catalog.models import Category, Product
from core.models import AuditLog, Tenant, User
from core.tenancy import tenant_context
from loyalty import members
from loyalty.models import CardActivation, Member, StampLedger, StampRule
from sales.models import Sale
from sales.shifts import void_sale
from tests.test_api_push import NOW, kasir, push, sale_event, sale_voided, shift_opened  # noqa: F401 (kasir = fixture)

CASES = json.loads((Path(__file__).resolve().parents[2] / "shared" / "phone_cases.json").read_text(encoding="utf-8"))
PHONE = "+6281234567890"


@pytest.mark.parametrize("raw,expected", CASES)
def test_phone_is_normalized(raw, expected):
    assert members.normalize_phone(raw) == expected


@pytest.fixture
def reward(tctx):
    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Tubruk", price=10000)


@pytest.fixture
def rule(reward):
    rule = StampRule.objects.create(version=1, effective_from=parse_datetime("2026-01-01T00:00:00Z"))
    rule.reward_products.set([reward])
    return rule


@pytest.fixture
def shift(client, auth, kasir):  # noqa: F811
    sid = uuid.uuid4()
    push(client, auth, shift_opened(sid, kasir))
    return sid


def registered(phone=PHONE, username="budikopi", token=None, **extra):
    return ("member.registered", {"phone": phone, "username": username, "registered_at": NOW,
                                  "consent_version": "2026-12-25", "activation_token": token or uuid.uuid4().hex, **extra})


def sale(shift, kasir, qty=2, member=None, reward_item=False, created_at=NOW, sale_id=None):  # noqa: F811
    """Penjualan `qty` item 23.000, opsional ditambah 1 item reward Rp0."""
    _, d = sale_event(sale_id or uuid.uuid4(), shift, kasir, receipt=uuid.uuid4().hex[:12])
    d["items"][0]["qty"], total = qty, qty * 23000
    d.update(subtotal=total, total=total, created_at=created_at, member={"phone": PHONE} if member is None else member)
    d["payments"][0]["amount"] = total
    if reward_item:
        d["items"].append({"id": str(uuid.uuid4()), "product_id": str(uuid.uuid4()), "name": "Tubruk", "qty": 1,
                           "unit_price": 0, "is_reward": True, "earns_stamp": True})
    return ("sale.completed", d)


def redeem(client, auth, member, product, sale_id):
    r = client.post("/api/v1/loyalty/redeem", json.dumps({"sale_id": str(sale_id), "member_code": member.code,
                                                          "product_id": str(product.pk)}),
                    content_type="application/json", **auth)
    return r.status_code, r.json()


def balance(member):
    """Saldo, sekaligus memastikan cache-nya sama dengan buku besar (PRD L-03)."""
    member.refresh_from_db()
    assert member.stamp_balance == (member.ledger.aggregate(n=Sum("qty"))["n"] or 0)
    return member.stamp_balance


def give(member, qty):
    from loyalty import stamps
    stamps.post(stamps.lock(member.pk), StampLedger.Kind.ADJUST, qty)


def test_offline_registration_then_sale_earns_stamps_once(client, auth, kasir, shift, rule):
    events = registered(phone="0812-3456-7890"), sale(shift, kasir, qty=2)
    assert push(client, auth, *events)[0] == ["ok", "ok"]
    assert push(client, auth, *events)[0] == ["duplicate", "duplicate"]
    member = Member.objects.get(phone=PHONE)
    row = Sale.objects.get()
    assert (balance(member), row.stamps_earned, row.member, row.member_ref) == (2, 2, member, "")
    assert (member.username, member.consent_version, member.consent_at) == ("budikopi", "2026-12-25", parse_datetime(NOW))


def test_daily_cap_and_void_gives_the_quota_back(client, auth, kasir, shift, rule):
    big = sale(shift, kasir, qty=8)
    push(client, auth, registered(), big, sale(shift, kasir, qty=5))
    member = Member.objects.get()
    assert balance(member) == 10
    push(client, auth, sale_voided(big[1]["sale_id"], kasir))
    assert balance(member) == 2
    push(client, auth, sale(shift, kasir, qty=20))
    assert balance(member) == 10


def test_rule_at_sale_time_is_used_not_at_sync_time(client, auth, kasir, shift, rule):
    StampRule.objects.create(version=2, daily_cap=1, effective_from=parse_datetime("2026-11-20T00:00:00Z"))
    push(client, auth, registered(), sale(shift, kasir, qty=3), sale(shift, kasir, created_at="2025-01-01T00:00:00Z"))
    assert balance(Member.objects.get()) == 3  # aturan versi 1; penjualan sebelum ada aturan tidak dapat stamp


def test_unknown_member_is_flagged_and_phone_is_not_kept(client, auth, kasir, shift, rule):
    push(client, auth, sale(shift, kasir), sale(shift, kasir, member={"code": "ZZZZZZZZ"}))
    assert sorted((s.flags, s.member_ref) for s in Sale.objects.all()) == [
        ("member_unknown", "ZZZZZZZZ"), ("member_unknown", "…7890")]


def test_registering_a_known_phone_merges_and_cannot_steal_an_active_card(client, auth, rule):
    push(client, auth, registered(token="a" * 40))
    member = Member.objects.get()
    push(client, auth, registered(username="lain", token="b" * 40))
    assert Member.objects.get().username == "budikopi"
    assert not CardActivation.objects.filter(revoked_at__isnull=False).exists()  # kartu belum pernah aktif: boleh
    Member.objects.filter(pk=member.pk).update(card_activated_at=timezone.now())
    push(client, auth, registered(token="c" * 40))
    assert CardActivation.objects.get(revoked_at__isnull=False).revoke_reason == "needs_reissue"


def test_bad_registration_is_rejected(client, auth, rule):
    assert push(client, auth, registered(phone="021123"), registered(username=""),
                registered(consent_version=""))[0] == ["rejected"] * 3
    assert not Member.objects.exists()


def test_member_comes_back_with_the_same_card_after_restore(client, auth, rule):
    """Server dipulihkan dari backup lama, lalu HP mengirim ulang pendaftarannya."""
    event = registered()
    push(client, auth, event)
    before = Member.objects.get()
    key = members.card_key(before)
    CardActivation.objects.all().delete()
    before.delete()
    assert push(client, auth, event)[0] == ["ok"]
    assert Member.objects.get().code == before.code and members.member_for_key(key).phone == PHONE


def test_card_issue_revokes_old_cards_and_is_audited(client, auth, kasir, rule):
    push(client, auth, registered())
    member = Member.objects.get()
    key = members.card_key(member)
    event = ("card.issued", {"member_code": member.code, "staff_id": str(kasir.id), "issued_at": NOW,
                             "activation_token": "d" * 40})
    assert push(client, auth, event)[0] == ["ok"] and push(client, auth, event)[0] == ["duplicate"]
    assert members.member_for_key(key) is None
    assert CardActivation.objects.filter(revoked_at=None).count() == 1
    log = AuditLog.objects.get(action="card_issue")
    assert log.actor == kasir and PHONE not in log.detail


def test_redeem_is_atomic_and_idempotent(client, auth, kasir, shift, rule, reward):
    push(client, auth, registered())
    member, sale_id = Member.objects.get(), uuid.uuid4()
    give(member, 9)
    assert redeem(client, auth, member, reward, sale_id)[1]["error"] == "insufficient_stamps"
    give(member, 3)
    assert redeem(client, auth, member, reward, sale_id) == (200, {"ok": True, "stamps_used": 10, "stamp_balance": 2})
    assert redeem(client, auth, member, reward, sale_id) == (200, {"ok": True, "stamps_used": 10, "stamp_balance": 2})
    assert redeem(client, auth, member, reward, uuid.uuid4())[0] == 409
    push(client, auth, sale(shift, kasir, qty=1, reward_item=True, sale_id=sale_id))
    row = Sale.objects.get()
    assert (row.flags, row.stamps_earned, balance(member)) == ("", 1, 3)  # item reward tidak menghasilkan stamp
    void_sale(row, by=kasir, at=timezone.now(), reason="salah")
    assert balance(member) == 12


def test_redeem_rules(client, auth, rule, reward):
    push(client, auth, registered(), registered(phone="081111111111"))
    member, other = Member.objects.get(phone=PHONE), Member.objects.get(phone="+6281111111111")
    give(member, 20)
    give(other, 20)
    not_reward = Product.objects.create(category=reward.category, name="Latte", price=1)
    assert redeem(client, auth, member, not_reward, uuid.uuid4())[1]["error"] == "reward_not_allowed"
    sale_id = uuid.uuid4()
    redeem(client, auth, member, reward, sale_id)
    assert redeem(client, auth, other, reward, sale_id)[0] == 409  # kasir ganti member di transaksi yang sama
    Member.objects.filter(pk=member.pk).update(is_blocked=True)
    assert redeem(client, auth, member, reward, uuid.uuid4())[1]["error"] == "member_blocked"
    assert (balance(member), balance(other)) == (10, 20)


def test_reward_without_redeem_is_flagged_and_redeem_without_reward_is_returned(client, auth, kasir, shift, rule, reward):
    push(client, auth, registered())
    member, sale_id = Member.objects.get(), uuid.uuid4()
    push(client, auth, sale(shift, kasir, qty=1, reward_item=True))
    assert Sale.objects.get().flags == "reward_unverified"
    give(member, 9)
    redeem(client, auth, member, reward, sale_id)
    push(client, auth, sale(shift, kasir, qty=1, sale_id=sale_id))
    assert balance(member) == 11


def test_cancelled_redeem_returns_stamps_but_never_touches_a_real_sale(client, auth, kasir, shift, rule, reward):
    push(client, auth, registered())
    member, dropped, sold = Member.objects.get(), uuid.uuid4(), uuid.uuid4()
    give(member, 20)
    redeem(client, auth, member, reward, dropped)
    redeem(client, auth, member, reward, sold)
    push(client, auth, sale(shift, kasir, qty=1, reward_item=True, sale_id=sold))
    cancel = [("redeem.cancelled", {"sale_id": str(s)}) for s in (dropped, dropped, sold, uuid.uuid4())]
    assert push(client, auth, *cancel)[0] == ["ok"] * 4
    assert balance(member) == 11
    assert redeem(client, auth, member, reward, dropped)[0] == 409


def test_lookup(client, auth, rule):
    push(client, auth, registered())
    member = Member.objects.get()
    give(member, 12)

    def lookup(**body):
        return client.post("/api/v1/members/lookup", json.dumps(body), content_type="application/json", **auth)
    expected = {"found": True, "member": {"code": member.code, "username": "budikopi", "stamp_balance": 12,
                                          "rewards_available": 1, "card_active": False, "blocked": False}}
    assert lookup(phone="0812 3456 7890").json() == expected == lookup(code=member.code.lower()).json()
    assert lookup(phone="081299999999").json() == lookup(phone="ngawur").json() == {"found": False}
    codes = [lookup(code="X").status_code for _ in range(60)]
    assert codes[-1] == 429 and codes[0] == 200


def test_blocked_member_gets_no_stamps(client, auth, kasir, shift, rule):
    push(client, auth, registered())
    Member.objects.update(is_blocked=True)
    push(client, auth, sale(shift, kasir))
    assert balance(Member.objects.get()) == 0 and Sale.objects.get().flags == ""


def test_snapshot_has_rule_only_after_program_started(client, auth, tctx):
    get = lambda: client.get("/api/v1/sync/master?version=0", **auth).json()  # noqa: E731
    first = get()
    assert first["snapshot"]["stamp_rule"] is None and first["snapshot"]["card_base_url"]
    product = Product.objects.create(category=Category.objects.create(name="Kopi"), name="Tubruk", price=1)
    StampRule.objects.create(version=1).reward_products.set([product])
    second = get()
    assert second["version"] > first["version"]
    assert second["snapshot"]["stamp_rule"]["reward_product_ids"] == [str(product.pk)]
    assert "no HP" in second["snapshot"]["stamp_rule"]["terms_summary"]


def test_daily_jobs(client, auth, kasir, shift, rule, reward):
    push(client, auth, registered(), registered(phone="081111111111", username="lama"), registered(phone="082222222222"))
    active, old, orphan = (Member.objects.get(phone=p) for p in (PHONE, "+6281111111111", "+6282222222222"))
    push(client, auth, sale(shift, kasir, member={"code": old.code}))
    for m in (active, old, orphan):
        give(m, 10)
    now = timezone.now()
    Member.objects.filter(pk=active.pk).update(last_activity_at=now - timedelta(days=100))
    Member.objects.filter(pk=old.pk).update(last_activity_at=now - timedelta(days=740))
    redeem(client, auth, orphan, reward, uuid.uuid4())
    call_command("daily_jobs")
    assert (balance(active), balance(orphan)) == (10, 0)  # tanpa expiry_months tidak ada yang hangus; redeem masih baru
    old.refresh_from_db()
    assert (old.username, old.phone, balance(old)) == ("", f"deleted:{old.pk.hex}", 0)
    assert Sale.objects.get().member == old and Sale.objects.get().customer_label == ""
    StampRule.objects.update(expiry_months=3)
    StampLedger.objects.filter(kind="REDEEM").update(at=now - timedelta(days=8))
    call_command("daily_jobs")
    call_command("daily_jobs")
    assert (balance(active), balance(orphan)) == (0, 10)


def test_deleted_member_is_not_revived_by_resend_and_phone_can_join_again(client, auth, rule):
    event = registered()
    push(client, auth, event)
    members.anonymize(Member.objects.get(), "diminta")
    assert push(client, auth, event)[0] == ["duplicate"]
    assert members.find(phone=PHONE) is None
    assert push(client, auth, registered())[0] == ["ok"] and members.find(phone=PHONE)


def test_member_of_other_tenant_is_invisible(client, auth, rule):
    other = Tenant.objects.create(name="Usaha lain")
    with tenant_context(other.id):
        code = Member.objects.create(code="AAAAAAAA", phone=PHONE, username="RAHASIA", consent_at=timezone.now(),
                                     consent_version="x").code
    for body in ({"phone": PHONE}, {"code": code}):
        r = client.post("/api/v1/members/lookup", json.dumps(body), content_type="application/json", **auth)
        assert r.json() == {"found": False}
    assert push(client, auth, registered())[0] == ["ok"]  # no HP yang sama boleh jadi member di dua usaha
