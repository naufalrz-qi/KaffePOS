import re

import pytest
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import AuditLog, User
from loyalty.models import CardActivation, Member, StampRule

PHONE = "+6281234567890"


@pytest.fixture
def member(tctx):
    return Member.objects.create(code="ABCD1234", username="budikopi", phone=PHONE, stamp_balance=0,
                                 consent_at=timezone.now(), consent_version="x", card_activated_at=timezone.now())


@pytest.fixture
def product(tctx):
    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Tubruk", price=10000)


def test_every_rule_change_is_a_new_version(owner_client, product):
    data = {"stamps_per_reward": 8, "daily_cap": 5, "expiry_months": "", "reward_products": [str(product.pk)]}
    assert "belum dimulai" in owner_client.get("/stamp/").content.decode()
    owner_client.post("/stamp/", data)
    owner_client.post("/stamp/", data)  # tidak ada yang berubah: tidak ada versi baru
    owner_client.post("/stamp/", data | {"stamps_per_reward": 12})
    assert list(StampRule.objects.order_by("version").values_list("version", "stamps_per_reward")) == [(1, 8), (2, 12)]
    assert all(list(r.reward_products.all()) == [product] for r in StampRule.objects.all())
    assert "8 → 12" in AuditLog.objects.get(action="update").detail
    for bad in ({"reward_products": []}, {"stamps_per_reward": 0}, {"stamps_per_reward": 51}):
        assert owner_client.post("/stamp/", data | bad).status_code == 200
    assert StampRule.objects.count() == 2


def test_search_by_phone_username_code_and_last_digits(owner_client, member):
    for term in ("0812-3456-7890", "BUDI", "abcd1234", "7890"):
        assert "budikopi" in owner_client.post("/member/", {"cari": term}).content.decode(), term
    for term in ("081299999999", "siti", "%"):
        assert "budikopi" not in owner_client.post("/member/", {"cari": term}).content.decode(), term


def test_adjust_needs_reason_and_cannot_go_below_zero(owner_client, owner, member):
    url = reverse("member_detail", args=[member.pk])
    for bad in ({"qty": 5, "reason": ""}, {"qty": 0, "reason": "x"}, {"qty": -1, "reason": "x"}):
        assert owner_client.post(url, {"adjust": 1, **bad}).status_code == 200
    assert not member.ledger.exists()
    assert owner_client.post(url, {"adjust": 1, "qty": 5, "reason": "kartu kertas lama"}).status_code == 302
    owner_client.post(url, {"adjust": 1, "qty": -2, "reason": "salah hitung"})
    member.refresh_from_db()
    assert member.stamp_balance == 3 and member.ledger.first().actor == owner
    logs = AuditLog.objects.filter(action="stamp_adjust").values_list("detail", flat=True)
    assert set(logs) == {"ABCD1234: +5 stamp — kartu kertas lama", "ABCD1234: -2 stamp — salah hitung"}
    assert "salah hitung" in owner_client.get(url).content.decode()


def test_new_card_block_and_delete(owner_client, member):
    url = reverse("member_detail", args=[member.pk])
    page = owner_client.post(url, {"card": 1}).content.decode()
    token = re.search(r"/a/([\w-]{43})", page).group(1)
    row = CardActivation.objects.get()
    assert "<svg" in page and token not in row.token_hash and row.source == "DASHBOARD"
    owner_client.post(url, {"block": 1})
    member.refresh_from_db()
    assert member.is_blocked and member.card_epoch == 2
    owner_client.post(url, {"delete": 1})
    member.refresh_from_db()
    assert member.username == "" and PHONE not in member.phone
    page = owner_client.get(url).content.decode()
    assert "Member dihapus" in page and "budikopi" not in page
    assert owner_client.post(url, {"adjust": 1, "qty": 5, "reason": "x"}).status_code == 404
    details = " ".join(AuditLog.objects.values_list("detail", flat=True))
    assert "budikopi" not in details and PHONE not in details  # audit log tidak bisa dihapus, jadi tanpa data pribadi
    assert set(AuditLog.objects.values_list("action", flat=True)) == {"card_issue", "member_block", "member_delete"}


def test_negative_balance_is_shown_for_review(owner_client, member):
    assert "Tinjau" not in owner_client.get("/member/").content.decode()
    Member.objects.update(stamp_balance=-3)
    assert "Tinjau" in owner_client.get("/member/").content.decode()
    assert "-3" in owner_client.get("/member/?minus=1").content.decode()


def test_manager_cannot_open_member_pages(client, tctx, member):
    client.force_login(User.objects.create_user(username="m", password="rahasia-123", tenant=tctx,
                                                role=User.Role.MANAGER, display_name="M"))
    for path in ("/stamp/", "/member/", f"/member/{member.pk}/"):
        assert client.get(path).status_code == 403


def simpan(client, url, **ubah):
    """Kirim ulang form yang sedang tampil, seperti owner menekan Simpan. Balasannya halaman daftar."""
    form = client.get(url).context["form"]
    data = {n: form[n].value() for n in form.fields} | ubah
    jawaban = client.post(url, {k: v for k, v in data.items() if v is not None and v is not False}, follow=True)
    assert jawaban.redirect_chain, jawaban.context["form"].errors
    return jawaban.content.decode()


def test_owner_diperingatkan_saat_menu_reward_terakhir_dinonaktifkan(owner_client, tctx, outlet, product):
    kosong = "Tidak ada menu reward yang aktif"
    lain = Product.objects.create(category=product.category, name="Latte", price=20000)
    produk, kategori = (reverse(f"{n}_update", args=[o.pk]) for n, o in (("produk", product), ("kategori", product.category)))
    assert kosong not in simpan(owner_client, produk, is_active=False)  # program stamp belum dimulai
    StampRule.objects.create(version=1).reward_products.set([product, lain])
    assert kosong not in owner_client.get("/").content.decode()  # masih ada Latte
    Product.objects.filter(pk=lain.pk).update(is_active=False)
    assert kosong not in simpan(owner_client, produk, is_active=True)
    assert kosong in simpan(owner_client, produk, is_active=False)
    assert kosong in owner_client.get("/").content.decode()
    assert kosong not in simpan(owner_client, produk, is_active=True)
    assert kosong in simpan(owner_client, kategori, is_active=False)
    manajer = User.objects.create_user(username="manajer", password="rahasia-123", tenant=tctx, role=User.Role.MANAGER)
    manajer.outlets.add(outlet)
    owner_client.force_login(manajer)
    assert kosong not in owner_client.get("/").content.decode()  # hanya owner yang bisa membereskannya
