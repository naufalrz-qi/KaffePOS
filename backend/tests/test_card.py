import io
import json
import re
from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone
from PIL import Image

from catalog.models import Category, Product
from core.models import AuditLog, Tenant
from loyalty import members, terms
from loyalty.models import CardActivation, Member, StampLedger, StampRule
from loyalty.stamps import post

TOKEN, HOST = "t" * 43, "card.localhost"
PHONE = "+6281234567890"


@pytest.fixture
def web(tctx, settings):
    settings.CARD_HOST = HOST
    settings.ALLOWED_HOSTS = [HOST, "testserver"]
    return Client(headers={"host": HOST})


@pytest.fixture
def member(tctx):
    rule = StampRule.objects.create(version=1, stamps_per_reward=10, expiry_months=6)
    rule.reward_products.set([Product.objects.create(category=Category.objects.create(name="Kopi"), name="Tubruk", price=1)])
    members.register(phone=PHONE, username="budikopi", at=timezone.now(), consent_version="kasir-1", token=TOKEN)
    return Member.objects.get()


def opened(web):
    """Setujui & buka kartu; hasilnya alamat pribadi kartu itu."""
    r = web.post(f"/a/{TOKEN}", {"setuju": 1})
    assert r.status_code == 302 and r["Location"].startswith("/k/")
    return r["Location"]


def test_card_opens_only_after_customer_agrees(web, member):
    page = web.get(f"/a/{TOKEN}").content.decode()
    assert terms.SUMMARY in page and "Hak kamu" in page and "orang tua atau wali" in page
    web.post(f"/a/{TOKEN}", {})
    member.refresh_from_db()
    assert member.card_activated_at is None
    url = opened(web)
    member.refresh_from_db()
    assert member.self_consent_version == terms.VERSION and member.self_consent_at and member.consent_version == "kasir-1"
    page = web.get(url).content.decode()
    assert "budikopi" in page and member.code in page and "<svg" in page and "10 stamp lagi" in page
    assert PHONE not in page


def test_qr_works_once_but_same_browser_goes_back_to_its_card(web, member):
    url = opened(web)
    assert web.get(url).status_code == 200
    assert web.get(f"/a/{TOKEN}")["Location"] == url and web.get("/")["Location"] == url
    stranger = Client(headers={"host": HOST})
    assert stranger.get(f"/a/{TOKEN}").status_code == 410
    assert stranger.post(f"/a/{TOKEN}", {"setuju": 1}).status_code == 410
    assert "Belum ada kartu" in stranger.get("/").content.decode()


def test_home_screen_icon_opens_card_without_cookies(web, member):
    """iPhone: ikon layar utama tidak membawa cookie Safari (PRD C-07)."""
    url = opened(web)
    icon = Client(headers={"host": HOST})
    manifest = json.loads(icon.get(f"{url}manifest.webmanifest").content)
    assert manifest["start_url"] == url and manifest["display"] == "standalone"
    assert "budikopi" in icon.get(manifest["start_url"]).content.decode()
    assert icon.get("/")["Location"] == url
    image = icon.get(manifest["icons"][0]["src"])
    assert Image.open(io.BytesIO(image.content)).size == (192, 192)


def test_new_card_kills_the_old_one(web, member):
    url = opened(web)
    members.issue_card(member, "n" * 43, CardActivation.Source.POS)
    assert web.get(url).status_code == 410 and web.get(f"{url}riwayat/").status_code == 410
    assert web.post(f"{url}hapus/").status_code == 410
    assert web.post(f"/a/{'n' * 43}", {"setuju": 1}).status_code == 302


def test_unknown_expired_and_forged_links(web, member):
    r = web.get("/a/belum-sync")
    assert r.status_code == 404 and "sedang diproses" in r.content.decode() and 'http-equiv="refresh"' in r.content.decode()
    CardActivation.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    assert web.post(f"/a/{TOKEN}", {"setuju": 1}).status_code == 410
    for key in (f"{member.pk.hex}.1", f"{member.pk.hex}.1:palsu", "x"):
        assert web.get(f"/k/{key}/").status_code == 410


def test_progress_reward_expiry_and_history(web, member):
    url = opened(web)
    post(member, StampLedger.Kind.ADJUST, 13, reason="alasan internal")
    page = web.get(url).content.decode()
    assert "3 dari 10 stamp" in page and "7 stamp lagi" in page and "1 menu gratis siap ditukar" in page
    assert "Tubruk" in page and "Stamp hangus" in page and page.count('<li class="on">') == 3
    history = web.get(f"{url}riwayat/").content.decode()
    assert "+13" in history and "alasan internal" not in history
    Member.objects.update(stamp_balance=-2)
    assert "0 dari 10 stamp" in web.get(url).content.decode() and "-2 stamp" in web.get(url).content.decode()


def test_customer_can_delete_their_data(web, member):
    url = opened(web)
    web.get(url)
    assert web.get(f"{url}hapus/").status_code == 200
    r = web.post(f"{url}hapus/")
    assert "sudah dihapus" in r.content.decode() and r["Clear-Site-Data"] == '"storage"'
    member.refresh_from_db()
    assert member.username == "" and PHONE not in member.phone and member.anonymized_at
    assert web.get(url).status_code == 410 and AuditLog.objects.get().action == "member_delete"


def test_customer_can_refuse(web, member):
    assert "sudah dihapus" in web.post(f"/a/{TOKEN}", {"tolak": 1}).content.decode()
    assert not Member.objects.filter(anonymized_at=None).exists()


def test_hosts_are_separate(web, client, member):
    for path in ("/login/", "/transaksi/", "/api/v1/sync/master"):
        assert web.get(path).status_code == 404, path
    for path in (f"/a/{TOKEN}", "/sw.js", "/privasi/"):
        assert client.get(path).status_code == 404, path
    assert web.get("/sw.js")["Content-Type"].startswith("text/javascript")
    assert "Kopi Uji" in web.get("/privasi/").content.decode()


def test_username_is_escaped_and_ink_is_readable(web, member):
    Member.objects.update(username="<script>x")
    Tenant.objects.update(primary_color="#ffee00")
    page = web.get(opened(web)).content.decode()
    assert "<script>x" not in page and "--ink: #000" in page


@pytest.mark.parametrize("warna, tulisan", [("#6f4e37", "#fff"), ("#e11d48", "#fff"), ("#000000", "#fff"), ("#f97316", "#000"),
                                            ("#16A34A", "#000"), ("#0ea5e9", "#000"), ("#ffffff", "#000")])
def test_tulisan_kartu_terbaca_di_warna_usaha(web, member, warna, tulisan):
    Tenant.objects.update(primary_color=warna)
    assert f"--brand: {warna}; --ink: {tulisan};" in web.get(opened(web)).content.decode()


def test_layar_pembuka_sewarna_dengan_halaman(web, member):
    url = opened(web)
    latar = re.search(r"body { margin: 0; background: (#\w+);", web.get(url).content.decode())[1]
    assert json.loads(web.get(f"{url}manifest.webmanifest").content)["background_color"] == latar


def test_petunjuk_pasang_terbuka_hanya_setelah_aktivasi(web, member):
    url = opened(web)
    assert '<details class="box install" open>' in web.get(url).content.decode()
    Member.objects.update(card_activated_at=timezone.now() - timedelta(minutes=16))
    page = web.get(url).content.decode()
    assert '<details class="box install"><summary>Simpan kartu di layar utama</summary>' in page
    assert "jangan dibagikan" in page.split("<details")[0]


@pytest.mark.parametrize("per, isi", [(10, 9), (50, 49), (1, 0)])
def test_stamp_muncul_berurutan_paling_lama_400_ms(web, member, per, isi):
    StampRule.objects.update(stamps_per_reward=per)
    url = opened(web)
    Member.objects.update(stamp_balance=isi)
    page = web.get(url).content.decode()
    jeda = [int(n) for n in re.findall(r"animation-delay: (\d+)ms", page)]
    assert len(jeda) == isi == page.count('<li class="on">') and jeda == sorted(set(jeda))
    assert max(jeda, default=0) + 200 <= 400 and "stamp .2s" in page


def test_reward_tanpa_pilihan_menu(web, member):
    url = opened(web)
    Member.objects.update(stamp_balance=13)
    Product.objects.update(is_active=False)
    page = web.get(url).content.decode()
    assert "1 menu gratis tersimpan" in page and "belum bisa ditukar" in page
    assert "siap ditukar!" not in page and "Pilihannya:" not in page


def test_no_hp_tidak_ada_di_halaman_mana_pun(web, member):
    jawaban = [web.get(f"/a/{TOKEN}")]
    url = opened(web)
    post(member, StampLedger.Kind.ADJUST, 1, reason=PHONE)
    jawaban += [web.get(f"{url}{p}") for p in ("", "riwayat/", "hapus/", "manifest.webmanifest")]
    jawaban += [web.get("/", follow=True), web.get("/privasi/")]
    for r in jawaban:
        assert r.status_code == 200 and PHONE[3:] not in f"{r.content.decode()}{r.headers}{r.cookies}"


@pytest.mark.parametrize("halaman", ["", "riwayat/", "hapus/", "manifest.webmanifest"])
def test_kunci_kartu_tidak_membuka_kartu_member_lain(web, member, halaman):
    members.register(phone="+6289876543210", username="sitikopi", at=timezone.now(), consent_version="kasir-1", token="s" * 43)
    siti = Member.objects.get(username="sitikopi")
    palsu = opened(web).replace(member.pk.hex, siti.pk.hex) + halaman
    assert siti.pk.hex in palsu
    for r in (web.get(palsu), web.post(palsu)):
        assert r.status_code == 410 and "sitikopi" not in r.content.decode()
    siti.refresh_from_db()
    assert siti.anonymized_at is None


def test_menu_di_kategori_nonaktif_tidak_ditawarkan(web, member):
    url = opened(web)
    Member.objects.update(stamp_balance=13)
    assert "1 menu gratis siap ditukar!" in web.get(url).content.decode()
    Category.objects.update(is_active=False)
    page = web.get(url).content.decode()
    assert "1 menu gratis tersimpan" in page and "Pilihannya:" not in page
