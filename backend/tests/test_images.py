"""Logo usaha (PRD A-01) dan foto produk (M-03): dikecilkan di server, sampai ke HP lewat snapshot & endpoint foto."""
import base64
import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from catalog.models import Category, Product
from core.models import AuditLog, Tenant

USAHA = {"name": "Kopi Uji", "primary_color": "#aa3300", "contact": "0812-0000-0000", "payment_methods": ["CASH"]}


def picture(size, fmt="JPEG", color="red", mode="RGB", **save):
    out = io.BytesIO()
    Image.new(mode, size, color).save(out, fmt, **save)
    return SimpleUploadedFile("gambar", out.getvalue())


def opened(data):
    return Image.open(io.BytesIO(data))


def test_logo_color_and_contact_reach_the_phone(client, owner_client, tctx, auth):
    logo = picture((2000, 500), "PNG", (0, 0, 0, 0), "RGBA")
    assert owner_client.post("/usaha/", USAHA | {"logo": logo}).status_code == 302
    business = client.get("/api/v1/sync/master?version=0", **auth).json()["snapshot"]["business"]
    assert (business["contact"], business["color"]) == ("0812-0000-0000", "#aa3300")
    image = opened(base64.b64decode(business["logo"]))
    assert (image.format, image.size, image.mode) == ("PNG", (384, 96), "RGBA")  # selebar kertas 58 mm, tetap transparan
    assert "Logo diubah" in AuditLog.objects.get().detail


def test_logo_is_kept_shown_and_removable(owner_client, tctx):
    owner_client.post("/usaha/", USAHA | {"logo": picture((100, 100), "PNG")})
    owner_client.post("/usaha/", USAHA)  # simpan tanpa memilih file: logo lama tetap
    assert Tenant.objects.get().logo and "data:image/png;base64," in owner_client.get("/usaha/").content.decode()
    owner_client.post("/usaha/", USAHA | {"logo-clear": "on"})
    assert Tenant.objects.get().logo is None


@pytest.fixture
def product(tctx):
    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es Kopi Susu", price=18000)


def save_photo(owner_client, product, **extra):
    return owner_client.post(f"/produk/{product.pk}/", {"category": product.category_id, "name": product.name,
                                                        "price": 18000, "sort": 0, "is_active": "on"} | extra)


def test_product_photo_reaches_the_phone_and_changes_hash(client, owner_client, auth, product):
    def snapshot():
        return client.get("/api/v1/sync/master?version=0", **auth).json()["snapshot"]["products"][0]["photo"]
    url = f"/api/v1/products/{product.pk}/photo"
    assert snapshot() is None and client.get(url, **auth).status_code == 404

    exif = Image.Exif()
    exif[0x0112] = 6  # foto portrait dari kamera HP: pikselnya rebah, arahnya ada di EXIF
    assert save_photo(owner_client, product, photo=picture((3000, 2000), exif=exif)).status_code == 302
    r = client.get(url, **auth)
    photo = opened(r.content)
    assert r["Content-Type"] == "image/jpeg" and photo.size == (320, 480) and not photo.getexif()

    first = snapshot()
    save_photo(owner_client, product)
    assert snapshot() == first and len(first) == 16
    save_photo(owner_client, product, photo=picture((10, 10), color="blue"))
    assert snapshot() not in (None, first)
    assert client.get(url).status_code == 401


@pytest.mark.parametrize("data", [b"bukan gambar", b"\x89PNG\r\n\x1a\n" + b"\x00" * 64,
                                  picture((600, 600)).read()[:400]], ids=["teks", "png palsu", "jpg terpotong"])
def test_broken_upload_shows_an_error(owner_client, product, data):
    r = save_photo(owner_client, product, photo=SimpleUploadedFile("x.jpg", data))
    assert r.status_code == 200 and "Gambar tidak terbaca" in r.content.decode()
    assert not Product.objects.get().photo
