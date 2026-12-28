import uuid

import pytest
from django.core.exceptions import ValidationError

from catalog.models import Category, ModifierGroup, ModifierOption, Product
from core.models import Outlet, Tenant, User
from core.tenancy import tenant_context
from dashboard.forms import NumberField


def test_owner_creates_outlet_and_duplicate_code_is_rejected(owner_client):
    data = {"code": "GRB02", "name": "Gerobak Kuningan", "type": "MOBILE", "timezone": "Asia/Jakarta",
            "tax_rate_bp": 1000, "rounding_unit": 0}
    assert owner_client.post("/outlet/baru/", data).status_code == 302
    r = owner_client.post("/outlet/baru/", data)
    assert r.status_code == 200 and "Kode sudah dipakai" in r.content.decode()
    assert Outlet.objects.filter(code="GRB02").count() == 1


def test_product_form_only_offers_own_categories(owner_client, tctx):
    Category.objects.create(name="Kopi")
    other = Tenant.objects.create(name="Usaha Lain")
    with tenant_context(other.id):
        Category.objects.create(name="Kategori Rahasia")
    html = owner_client.get("/produk/baru/").content.decode()
    assert "Kopi" in html and "Kategori Rahasia" not in html


def test_owner_creates_product_with_modifier_group(owner_client, tctx):
    kopi = Category.objects.create(name="Kopi")
    size = ModifierGroup.objects.create(name="Ukuran", required=True)
    r = owner_client.post("/produk/baru/", {"category": kopi.pk, "name": "Es Kopi Susu", "price": 18000,
                                            "earns_stamp": "on", "modifier_groups": [size.pk],
                                            "sort": 1, "is_active": "on"})
    assert r.status_code == 302
    assert list(Product.objects.get(name="Es Kopi Susu").modifier_groups.all()) == [size]
    assert "Es Kopi Susu" in owner_client.get("/produk/").content.decode()


def test_angka_boleh_diketik_dengan_titik_ribuan(owner_client, tctx):
    kopi, ukuran = Category.objects.create(name="Kopi"), ModifierGroup.objects.create(name="Ukuran")
    produk = {"category": kopi.pk, "name": "Es Kopi Susu", "price": "18.000", "sort": 1, "is_active": "on"}
    owner_client.post("/produk/baru/", produk)
    owner_client.post("/opsi/baru/", {"group": ukuran.pk, "name": "Large", "price_delta": "5.000", "sort": 1, "is_active": "on"})
    owner_client.post("/outlet/baru/", {"code": "GRB02", "name": "Gerobak", "type": "MOBILE", "timezone": "Asia/Jakarta",
                                        "tax_rate_bp": "1.000", "rounding_unit": 0})
    es = Product.objects.get()
    assert (es.price, ModifierOption.objects.get().price_delta, Outlet.objects.get(code="GRB02").tax_rate_bp) == (18_000, 5000, 1000)
    html = owner_client.get(f"/produk/{es.pk}/").content.decode()
    assert 'name="price" value="18.000" inputmode="numeric"' in html
    r = owner_client.post(f"/produk/{es.pk}/", produk | {"price": "18.00"})
    assert "Isi dengan bilangan bulat, misalnya 18000 atau 18.000." in r.content.decode()
    es.refresh_from_db()
    assert es.price == 18_000


@pytest.mark.parametrize("ketik, hasil", [("18000", 18_000), (" 1.250.000 ", 1_250_000), ("-5.000", -5000), ("0", 0),
                                          *((salah, None) for salah in ("1.5", "18.00", "1.0", "1000.000", "1.0000", "0.500", "1..000", "18,000", "1,5", "1e3"))])
def test_angka_yang_meragukan_ditolak(ketik, hasil):
    if hasil is None:
        with pytest.raises(ValidationError):
            NumberField().clean(ketik)
    else:
        assert NumberField().clean(ketik) == hasil


@pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                  "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/", "/stok/laporan/pembelian/", "/stok/laporan/racik/", "/stok/laporan/rusak/", "/stok/laporan/excel/", "/bahan/{id}/kartu/excel/", "/keuangan/excel/", "/bahan/{id}/kartu/",
                                  "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                         + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
def test_manager_cannot_open_master_data_pages(client, tctx, path):
    manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
                                       role=User.Role.MANAGER, display_name="Mgr")
    client.force_login(manager)
    url = path.format(id=uuid.uuid4())  # hak akses diperiksa sebelum datanya dicari
    assert client.get(url).status_code == 403 and client.post(url).status_code == 403


def test_text_limit_counts_emoji_like_the_database(owner_client, tctx):
    data = {"name": "x" * 59 + "\U0001F600", "sort": 1, "is_active": "on"}  # 60 karakter, 61 unit di nvarchar(60)
    r = owner_client.post("/kategori/baru/", data)
    assert r.status_code == 200 and "paling banyak 60 karakter" in r.content.decode()
    assert owner_client.post("/kategori/baru/", data | {"name": data["name"][1:]}).status_code == 302
