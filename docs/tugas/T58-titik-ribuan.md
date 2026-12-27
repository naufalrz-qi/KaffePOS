# T58: Angka boleh diketik dengan titik ribuan

- Kotak: B
- Fitur: Buku stok (Paket 7)
- Bergantung pada: T57

## Tujuan

Temuan Gerbang A2. Mengetik `18.000` di form dashboard sekarang tersimpan sebagai 18 tanpa pesan apa pun. Setelah kartu ini, `18.000` dan `18000` sama-sama tersimpan 18.000, dan angka yang meragukan ditolak.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: Catatan, temuan A2
- `backend/dashboard/crud.py`: `get_form_class`
- `backend/core/audit.py`: `rupiah`

## Boleh diubah

- `backend/dashboard/forms.py` (ubah)
- `backend/dashboard/crud.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Diterima: angka tanpa titik, atau dengan titik tepat di setiap tiga angka dari belakang (`1.250.000`). Spasi di ujung dibuang.
- Ditolak: `1.5`, `18.00`, `1000.000`, `0.500`, `18,000`, `1,5`. Pesannya: `Isi dengan bilangan bulat, misalnya 18000 atau 18.000.`
- Angka yang sudah tersimpan ditampilkan dengan titik ribuan, sama seperti di halaman lain.
- Kolomnya menjadi kotak teks dengan keyboard angka di HP (`inputmode="numeric"`). `type="number"` tidak bisa dipakai, karena browser menganggap `18.000` sebagai 18.
- Batas terkecil dan terbesar tetap diperiksa server seperti sebelumnya.
- Form koreksi stamp dan program stamp tidak berubah. Angkanya kecil, dan koreksi stamp dibatasi 100.
- Tidak ada JavaScript, paket, atau migration.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T58-titik-ribuan.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/forms.py`**: `NumberField` baru, dipakai juga oleh tarif pajak outlet.

```diff
diff --git a/backend/dashboard/forms.py b/backend/dashboard/forms.py
index 7feb689..8803d7a 100644
--- a/backend/dashboard/forms.py
+++ b/backend/dashboard/forms.py
@@ -1,3 +1,4 @@
+import re
 from hashlib import sha256
 
 from django import forms
@@ -6,6 +7,7 @@ from django.contrib.auth.password_validation import validate_password
 from django.core.cache import cache
 from django.db.models import Q
 
+from core.audit import rupiah
 from core.models import PAYMENT_METHODS, Outlet, Tenant, User
 from core.pins import make_pin
 from core.ratelimit import client_ip, hit
@@ -16,6 +18,22 @@ from .images import ImageUpload
 LOGIN_LIMIT, LOGIN_WINDOW = 5, 15 * 60
 
 
+class NumberField(forms.IntegerField):
+    """Bilangan bulat yang boleh diketik 18000 atau 18.000. IntegerField biasa diam-diam membaca 18.000 sebagai 18."""
+    widget = forms.TextInput(attrs={"inputmode": "numeric"})
+    default_error_messages = {"invalid": "Isi dengan bilangan bulat, misalnya 18000 atau 18.000."}
+
+    def to_python(self, value):
+        if isinstance(value, str) and "." in value:
+            if not re.fullmatch(r"-?[1-9]\d{0,2}(\.\d{3})+", value.strip()):
+                raise forms.ValidationError(self.error_messages["invalid"], code="invalid")
+            value = value.replace(".", "")
+        return super().to_python(value)
+
+    def prepare_value(self, value):
+        return rupiah(value) if isinstance(value, int) else value
+
+
 class LoginForm(AuthenticationForm):
     username = UsernameField(label="Username atau email", widget=forms.TextInput(attrs={"autofocus": True}))
 
@@ -121,6 +139,7 @@ class OutletForm(forms.ModelForm):
         model = Outlet
         fields = ["code", "name", "type", "timezone", "tax_enabled", "tax_rate_bp", "tax_inclusive",
                   "rounding_unit", "void_needs_manager", "receipt_header", "receipt_footer", "is_active"]
+        field_classes = {"tax_rate_bp": NumberField}
 
     def __init__(self, *args, **kwargs):
         super().__init__(*args, **kwargs)
```

**`backend/dashboard/crud.py`**: semua kolom angka di form data master memakai `NumberField`.

```diff
diff --git a/backend/dashboard/crud.py b/backend/dashboard/crud.py
index 3ae1d23..69b20e2 100644
--- a/backend/dashboard/crud.py
+++ b/backend/dashboard/crud.py
@@ -8,6 +8,7 @@ from django.views.generic import CreateView, ListView, UpdateView
 from core.audit import form_changes, record
 from core.models import AuditLog
 
+from .forms import NumberField
 from .views import OwnerRequired
 
 
@@ -26,6 +27,8 @@ def crud(model_cls, form_fields, columns, prefix, title, manager="objects", form
 
     blobs = [f.name for f in model_cls._meta.fields if isinstance(f, BinaryField)]
 
+    numbers = {f.name: NumberField for f in model_cls._meta.fields if isinstance(f, IntegerField)}
+
     class List(OwnerRequired, ListView):
         template_name = "dashboard/list.html"
 
@@ -51,7 +54,9 @@ def crud(model_cls, form_fields, columns, prefix, title, manager="objects", form
 
         def get_form_class(self):
             # Dirakit per request, karena pilihan field relasi (FK/M2M) mengikuti tenant yang aktif
-            return modelform_factory(model_cls, form_cls or ModelForm, form_fields) if form_fields else form_cls
+            if not form_fields:
+                return form_cls
+            return modelform_factory(model_cls, form_cls or ModelForm, form_fields, field_classes=numbers)
 
         def get_queryset(self):
             return scoped()
```

**`backend/stock/views.py`**: jumlah dan total harga stok awal memakai `NumberField`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 2f24bdb..c94c7a6 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -4,6 +4,7 @@ from django.contrib import messages
 from django.shortcuts import get_object_or_404, redirect
 from django.views.generic import ListView, TemplateView
 
+from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
 
 from . import ledger
@@ -20,9 +21,9 @@ class ItemList(OwnerRequired, ListView):
 
 
 class OpeningForm(forms.Form):
-    qty = forms.IntegerField(min_value=1, max_value=10**9)
-    value = forms.IntegerField(label="Total harga (Rp)", min_value=1, max_value=10**11,
-                               help_text="Harga untuk seluruh jumlah di atas, bukan per satuan.")
+    qty = NumberField(min_value=1, max_value=10**9)
+    value = NumberField(label="Total harga (Rp)", min_value=1, max_value=10**11,
+                        help_text="Harga untuk seluruh jumlah di atas, bukan per satuan.")
 
     def __init__(self, *args, item, **kwargs):
         super().__init__(*args, **kwargs)
```

**`backend/tests/test_dashboard_crud.py`**: test produk, opsi modifier, outlet, dan daftar angka yang meragukan.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index f677207..f626d2f 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -1,10 +1,12 @@
 import uuid
 
 import pytest
+from django.core.exceptions import ValidationError
 
-from catalog.models import Category, ModifierGroup, Product
+from catalog.models import Category, ModifierGroup, ModifierOption, Product
 from core.models import Outlet, Tenant, User
 from core.tenancy import tenant_context
+from dashboard.forms import NumberField
 
 
 def test_owner_creates_outlet_and_duplicate_code_is_rejected(owner_client):
@@ -36,6 +38,33 @@ def test_owner_creates_product_with_modifier_group(owner_client, tctx):
     assert "Es Kopi Susu" in owner_client.get("/produk/").content.decode()
 
 
+def test_angka_boleh_diketik_dengan_titik_ribuan(owner_client, tctx):
+    kopi, ukuran = Category.objects.create(name="Kopi"), ModifierGroup.objects.create(name="Ukuran")
+    produk = {"category": kopi.pk, "name": "Es Kopi Susu", "price": "18.000", "sort": 1, "is_active": "on"}
+    owner_client.post("/produk/baru/", produk)
+    owner_client.post("/opsi/baru/", {"group": ukuran.pk, "name": "Large", "price_delta": "5.000", "sort": 1, "is_active": "on"})
+    owner_client.post("/outlet/baru/", {"code": "GRB02", "name": "Gerobak", "type": "MOBILE", "timezone": "Asia/Jakarta",
+                                        "tax_rate_bp": "1.000", "rounding_unit": 0})
+    es = Product.objects.get()
+    assert (es.price, ModifierOption.objects.get().price_delta, Outlet.objects.get(code="GRB02").tax_rate_bp) == (18_000, 5000, 1000)
+    html = owner_client.get(f"/produk/{es.pk}/").content.decode()
+    assert 'name="price" value="18.000" inputmode="numeric"' in html
+    r = owner_client.post(f"/produk/{es.pk}/", produk | {"price": "18.00"})
+    assert "Isi dengan bilangan bulat, misalnya 18000 atau 18.000." in r.content.decode()
+    es.refresh_from_db()
+    assert es.price == 18_000
+
+
+@pytest.mark.parametrize("ketik, hasil", [("18000", 18_000), (" 1.250.000 ", 1_250_000), ("-5.000", -5000), ("0", 0),
+                                          *((salah, None) for salah in ("1.5", "18.00", "1.0", "1000.000", "1.0000", "0.500", "1..000", "18,000", "1,5", "1e3"))])
+def test_angka_yang_meragukan_ditolak(ketik, hasil):
+    if hasil is None:
+        with pytest.raises(ValidationError):
+            NumberField().clean(ketik)
+    else:
+        assert NumberField().clean(ketik) == hasil
+
+
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_stock_pages.py`**: stok awal diketik dengan titik ribuan.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index e5ecdd3..bc1a68e 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -68,7 +68,7 @@ def test_daftar_menandai_menipis_minus_dan_nonaktif(owner_client, kopi):
 def test_stok_awal_diisi_sekali_dan_bisa_dibatalkan(owner_client, owner, kopi):
     url = reverse("bahan_stok", args=[kopi.pk])
     assert "Simpan stok awal" in owner_client.get(url).content.decode()
-    assert owner_client.post(url, {"opening": 1, "qty": 1000, "value": 180_000}).url == url
+    assert owner_client.post(url, {"opening": 1, "qty": "1.000", "value": "180.000"}).url == url
     html = owner_client.get(url).content.decode()
     assert "Simpan stok awal" not in html and "180.000 / kg" in html and "Pak Owner" in html
     assert html.count('aria-current="page">Stok</a>') == 2
@@ -84,7 +84,7 @@ def test_stok_awal_diisi_sekali_dan_bisa_dibatalkan(owner_client, owner, kopi):
     assert "Simpan stok awal" in html and "Batalkan stok awal" not in html and "Dibatalkan" in html
 
 
-@pytest.mark.parametrize("salah", [{"qty": 0}, {"qty": -5}, {"qty": ""}, {"qty": "1,5"}, {"value": 0}, {"value": 10**12}])
+@pytest.mark.parametrize("salah", [{"qty": 0}, {"qty": -5}, {"qty": ""}, {"qty": "1,5"}, {"qty": "1.5"}, {"value": 0}, {"value": 10**12}])
 def test_stok_awal_salah_ditolak(owner_client, kopi, salah):
     r = owner_client.post(reverse("bahan_stok", args=[kopi.pk]), {"opening": 1, "qty": 1000, "value": 180_000} | salah)
     assert r.status_code == 200 and 'class="errorlist"' in r.content.decode()
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Harga produk `18.000` | Tersimpan 18.000, dan form Ubah menampilkan `18.000` |
| Tambahan harga modifier `5.000` | Tersimpan 5.000 |
| Tarif pajak `1.000` | Tersimpan 1.000 (10%), bukan 1 |
| Stok awal `1.000` seharga `180.000` | Stok `1.000 g`, harga rata-rata `180.000 / kg` |
| Harga produk `18.00` (salah) | Ditolak dengan pesan, dan harga lama tetap 18.000 |

## Kriteria selesai

- [ ] Test untuk produk, opsi modifier, outlet, dan stok awal lulus.
- [ ] Tidak ada kolom harga, tarif pajak, atau stok di dashboard yang masih memakai `IntegerField` bawaan.
- [ ] Test lama hanya bertambah isinya, tidak ada yang dilonggarkan.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_crud.py tests/test_stock_pages.py tests/test_audit.py tests/test_dashboard_tampilan.py)
git status --porcelain
```

Hasil yang diharapkan: `112 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
