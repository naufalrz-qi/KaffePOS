import json

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, ModifierGroup, ModifierOption, Product
from core.models import AuditLog, Device, Outlet, Tenant, User, token_hash
from core.pins import check_pin
from core.tenancy import tenant_context
from finance.models import ExpenseCategory
from loyalty.models import Member, StampRule
from stock.models import Item, Recipe, StockDoc
from tests.factories import make_sale, make_shift, make_staff

LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
              "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
              "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin", "arus_kas", "stok_nilai", "stok_beli", "stok_racik", "stok_rusak"]


@pytest.fixture
def two_tenants(db):
    """Data lengkap untuk 2 usaha. Semua nama data usaha B mengandung kata RAHASIA."""
    made = {}
    for key, label in (("a", "Alpha"), ("b", "RAHASIA")):
        tenant = Tenant.objects.create(name=f"{label} Kopi")
        with tenant_context(tenant.id):
            outlet = Outlet.objects.create(code=f"{key.upper()}01", name=f"{label} Outlet")
            category = Category.objects.create(name=f"{label} Kategori")
            group = ModifierGroup.objects.create(name=f"{label} Grup")
            option = ModifierOption.objects.create(group=group, name=f"{label} Opsi")
            product = Product.objects.create(category=category, name=f"{label} Produk", price=1000)
            staff = User.objects.create_user(username=f"{key}-kasir", tenant=tenant, display_name=f"{label} Kasir")
            staff.outlets.add(outlet)
            item = Item.objects.create(name=f"{label} Bahan")
            biaya = ExpenseCategory.objects.create(name=f"{label} Biaya")
            Recipe.objects.create(product=product, yield_qty=1).lines.create(tenant=tenant, item=item, qty=1)
            device = Device.objects.create(outlet=outlet, name=f"{label} HP")
            member = Member.objects.create(code=f"{key.upper() * 8}", phone=f"+62811111111{len(made)}", username=f"{label} member",
                                           consent_at=timezone.now(), consent_version="x", stamp_balance=-1)
            StampRule.objects.create(version=1).reward_products.set([product])
        made[key] = {"device": device, "member": member, "objects": {"outlet": outlet, "kategori": category, "modifier": group,
                                                   "opsi": option, "produk": product, "staf": staff, "bahan": item, "biaya": biaya}}
    made["owner_a"] = User.objects.create_user(username="owner-a", password="rahasia-123", tenant=made["a"]["device"].tenant,
                                               role=User.Role.OWNER, display_name="Owner Alpha")
    return made


def test_dashboard_never_shows_other_tenant(client, two_tenants):
    client.force_login(two_tenants["owner_a"])
    for name in LIST_PAGES:
        r = client.get(reverse(name))
        assert r.status_code == 200 and "RAHASIA" not in r.content.decode(), name
    for prefix, obj in two_tenants["b"]["objects"].items():
        assert client.get(reverse(f"{prefix}_update", args=[obj.pk])).status_code == 404, prefix
    assert client.get(reverse("device_detail", args=[two_tenants["b"]["device"].pk])).status_code == 404
    assert "RAHASIA" not in client.post(reverse("member_list"), {"cari": "RAHASIA member"}).content.decode().replace('"RAHASIA member"', "")
    detail = reverse("member_detail", args=[two_tenants["b"]["member"].pk])
    assert client.get(detail).status_code == client.post(detail, {"card": 1}).status_code == 404
    stok = reverse("bahan_stok", args=[two_tenants["b"]["objects"]["bahan"].pk])
    assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
    for name in ("bahan_kartu", "kartu_excel"):
        assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["bahan"].pk])).status_code == 404, name
    for name in ("botol", "resep", "racik_create"):
        assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404, name
    for name in ("kirim_create", "retur_create", "minimum", "hitung_create", "rusak_create"):
        assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["outlet"].pk])).status_code == 404, name
        assert "RAHASIA" not in client.get(reverse(name, args=[two_tenants["a"]["objects"]["outlet"].pk])).content.decode()
    assert "RAHASIA" not in client.get(reverse("resep", args=[two_tenants["a"]["objects"]["produk"].pk])).content.decode()


def test_catatan_gudang_usaha_lain_tidak_bisa_dibuka(client, two_tenants):
    with tenant_context(two_tenants["b"]["device"].tenant_id):
        doc = StockDoc.objects.create(kind="PURCHASE", business_date=timezone.localdate(), supplier="RAHASIA Toko")
    client.force_login(two_tenants["owner_a"])
    assert "RAHASIA" not in client.get(reverse("pembelian_list")).content.decode()
    url = reverse("catatan", args=[doc.pk])
    assert client.get(url).status_code == client.post(url, {"cancel": 1}).status_code == 404


def test_api_snapshot_never_contains_other_tenant(client, two_tenants):
    device = two_tenants["a"]["device"]
    device.token_hash, device.activated_at = token_hash("token-a"), timezone.now()
    device.save()
    body = client.get("/api/v1/sync/master?version=0", HTTP_AUTHORIZATION="Bearer token-a").json()
    assert "Alpha Produk" in json.dumps(body) and "RAHASIA" not in json.dumps(body)
    b = two_tenants["b"]["objects"]["produk"]
    with tenant_context(b.tenant_id):
        b.photo = b"foto usaha lain"
        b.save()
    assert client.get(f"/api/v1/products/{b.pk}/photo", HTTP_AUTHORIZATION="Bearer token-a").status_code == 404


def test_setup_tenant_creates_business_and_owner(db):
    call_command("setup_tenant", name="Kopi Contoh", username="pemilik", pin="123456", password="Kopi-Sore-2026")
    owner = User.objects.get(username="pemilik")
    assert owner.tenant.name == "Kopi Contoh" and owner.role == User.Role.OWNER
    assert owner.check_password("Kopi-Sore-2026") and check_pin("123456", owner.pin_hash)


def test_reports_never_show_other_tenant(client, two_tenants):
    b = two_tenants["b"]
    with tenant_context(b["device"].tenant_id):
        staff = make_staff(b["device"].tenant, b["objects"]["outlet"], "RAHASIA Kasir")
        shift = make_shift(b["objects"]["outlet"], staff, day=timezone.localdate())
        sale = make_sale(shift, 55000, items=(("RAHASIA Latte", "RAHASIA Kat", 1),))
        type(sale).objects.filter(pk=sale.pk).update(receipt_no="RAHASIA-1")
        AuditLog.objects.create(action="update", detail="RAHASIA diubah")
        Device.objects.filter(pk=b["device"].pk).update(activated_at=timezone.now(), last_sync_at=timezone.now())
    paths = ["/", "/laporan/", "/laporan/produk/", "/laporan/shift/", "/laporan/void-diskon/", "/audit/", "/transaksi/",
             "/transaksi/?struk=HASIA-1"]
    client.force_login(two_tenants["owner_a"])
    for path in paths:
        r = client.get(path)
        assert r.status_code == 200 and "RAHASIA" not in r.content.decode(), path
    assert client.get(f"/transaksi/{sale.pk}/").status_code == 404
    assert client.post(f"/transaksi/{sale.pk}/", {"alasan": "coba-coba"}).status_code == 404
    # sanity: data yang sama terlihat oleh owner B
    owner_b = User.objects.create_user(username="owner-b", password="rahasia-123", tenant=b["device"].tenant,
                                       role=User.Role.OWNER, display_name="Owner B")
    client.force_login(owner_b)
    assert "RAHASIA Kasir" in client.get("/laporan/").content.decode()
    client.force_login(two_tenants["owner_a"])
    b_outlet = b["objects"]["outlet"]
    assert client.get(f"/laporan/?outlet={b_outlet.pk}").status_code == 404


def test_isian_barang_usaha_lain_ditolak_tanpa_menyebut_namanya(client, two_tenants):
    with tenant_context(two_tenants["b"]["device"].tenant_id):
        milik_b = [Item.objects.create(name="RAHASIA Bahan"), Product.objects.create(category=Category.objects.create(name="Lain"), name="RAHASIA Menu", price=1)]
    client.force_login(two_tenants["owner_a"])
    for barang in milik_b:
        r = client.post(reverse("pembelian_create"), {f"packs_{barang.pk.hex}": 1})
        assert "Sebagian barang tidak bisa dipilih lagi" in r.content.decode() and "RAHASIA" not in r.content.decode()


def test_id_catatan_usaha_lain_ditolak(client, two_tenants):
    with tenant_context(two_tenants["b"]["device"].tenant_id):
        doc = StockDoc.objects.create(kind="PURCHASE", business_date=timezone.localdate())
    client.force_login(two_tenants["owner_a"])
    r = client.post(reverse("pembelian_create"), {"id": doc.pk, "business_date": timezone.localdate()})
    assert r.status_code == 200 and "ID catatan ini tidak bisa dipakai." in r.content.decode()
