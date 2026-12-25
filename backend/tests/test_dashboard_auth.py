from core.models import User


def test_owner_can_log_in(client, owner):
    r = client.post("/login/", {"username": "owner", "password": "rahasia-123"})
    assert r.status_code == 302
    assert "Pak Owner" in client.get("/").content.decode()


def test_owner_can_log_in_with_email_and_shares_the_login_limit(client, owner):
    owner.email = "pemilik@kopi.id"
    owner.save()
    assert "Username atau email" in client.get("/login/").content.decode()
    assert client.post("/login/", {"username": "Pemilik@Kopi.id", "password": "rahasia-123"}).status_code == 302
    client.post("/logout/")
    for name in ("owner", "pemilik@kopi.id", "owner", "PEMILIK@kopi.id", "owner"):
        client.post("/login/", {"username": name, "password": "salah"})
    r = client.post("/login/", {"username": "pemilik@kopi.id", "password": "rahasia-123"})
    assert r.status_code == 200 and "Terlalu banyak percobaan" in r.content.decode()


def test_cashier_cannot_log_in(client, tctx):
    User.objects.create_user(username="kasir", password="rahasia-123", tenant=tctx, display_name="Kasir")
    r = client.post("/login/", {"username": "kasir", "password": "rahasia-123"})
    assert r.status_code == 200 and "tidak punya akses" in r.content.decode()


def test_login_blocked_after_five_failures(client, owner):
    for _ in range(5):
        client.post("/login/", {"username": "owner", "password": "salah"})
    r = client.post("/login/", {"username": "owner", "password": "rahasia-123"})
    assert r.status_code == 200 and "Terlalu banyak percobaan" in r.content.decode()


def test_home_requires_login(client, db):
    assert client.get("/").status_code == 302


def test_login_limit_counts_the_account_not_the_spelling(client, owner):
    # Bagi SQL Server semua ejaan ini akun yang sama, termasuk yang berisi karakter tak terlihat.
    for spelling in ("owner", "OWNER", " owner ", "own\u200Der", "owner\uFEFF"):
        client.post("/login/", {"username": spelling, "password": "salah"})
    r = client.post("/login/", {"username": "Owner", "password": "rahasia-123"})
    assert r.status_code == 200 and "Terlalu banyak percobaan" in r.content.decode()


def test_login_limit_also_counts_unknown_and_very_long_usernames(client, db):
    for _ in range(5):
        client.post("/login/", {"username": "\U0001F600" * 200, "password": "salah"})
    r = client.post("/login/", {"username": "\U0001F600" * 200, "password": "salah"})
    assert "Terlalu banyak percobaan" in r.content.decode()
    r = client.post("/login/", {"username": "orang-lain", "password": "salah"})
    assert "Terlalu banyak percobaan" not in r.content.decode()
