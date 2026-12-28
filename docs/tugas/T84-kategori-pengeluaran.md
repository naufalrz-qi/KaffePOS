# T84: Owner mengatur kategori pengeluaran

- Kotak: B
- Fitur: Keuangan (Paket 10)
- Bergantung pada: -

## Tujuan

Owner punya menu Keuangan. Isinya baru satu halaman: daftar kategori pengeluaran, masing-masing dengan tanda ikut laba rugi atau tidak. Kartu berikutnya memakainya.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `backend/dashboard/crud.py`: `crud()`
- `backend/stock/templates/stock/base.html`: pola tab

## Boleh diubah

- `backend/finance/__init__.py` (baru)
- `backend/finance/models.py` (baru)
- `backend/finance/migrations/__init__.py` (baru)
- `backend/finance/migrations/0001_kategori_pengeluaran.py` (baru)
- `backend/finance/views.py` (baru)
- `backend/finance/urls.py` (baru)
- `backend/finance/templates/finance/base.html` (baru)
- `backend/finance/templates/finance/biaya_list.html` (baru)
- `backend/kaffepos/settings.py` (ubah)
- `backend/kaffepos/urls.py` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_finance.py` (baru)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `ExpenseCategory`: `name` (paling panjang 40, unik per usaha), `in_profit` (`Masuk laba rugi`, bawaannya menyala), `is_active`.
- `ExpenseCategory.ready()` mengembalikan kategori usaha ini. Kalau belum ada satu pun, ia membuat 11 kategori awal dengan ID tetap, supaya dua permintaan bersamaan tidak membuatnya dua kali. Sesudah itu daftarnya sepenuhnya milik owner.
- Alamat: `/biaya/`, `/biaya/baru/`, `/biaya/<id>/`. Hanya owner; manager mendapat 403. Tambah dan ubah masuk audit log lewat `crud()`.
- Kategori tidak bisa dihapus, hanya dinonaktifkan.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T84-kategori-pengeluaran.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/finance/__init__.py`**: kosong.

```diff
diff --git a/backend/finance/__init__.py b/backend/finance/__init__.py
new file mode 100644
index 0000000..e69de29
```

**`backend/finance/models.py`**: `ExpenseCategory`, beserta daftar awalnya.

```diff
diff --git a/backend/finance/models.py b/backend/finance/models.py
new file mode 100644
index 0000000..1094930
--- /dev/null
+++ b/backend/finance/models.py
@@ -0,0 +1,37 @@
+"""Pengeluaran usaha (docs/DESAIN-TEKNIS.md §4 dan §7.7). Hanya owner yang melihatnya."""
+import uuid
+
+from django.core.exceptions import ValidationError
+from django.db import models
+
+from core.tenancy import TenantScoped, current_tenant_id
+
+
+class ExpenseCategory(TenantScoped):
+    # (nama, masuk laba rugi). Dipakai sekali, saat usaha ini belum punya kategori sama sekali
+    DEFAULTS = [("Gaji", True), ("Sewa tempat", True), ("Listrik, air, dan gas", True), ("Bensin dan parkir", True), ("Perlengkapan", True),
+                ("Perbaikan", True), ("Promosi", True), ("Lain-lain", True), ("Ambil pribadi", False), ("Cicilan pokok", False), ("Beli alat", False)]
+
+    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
+    name = models.CharField("Nama", max_length=40)
+    in_profit = models.BooleanField("Masuk laba rugi", default=True,
+                                    help_text="Matikan untuk uang keluar yang bukan biaya usaha, misalnya ambil pribadi atau cicilan pokok.")
+    is_active = models.BooleanField("Aktif", default=True, help_text="Yang nonaktif tidak bisa dipilih lagi. Catatan lamanya tetap dihitung.")
+
+    class Meta:
+        ordering = ["name"]
+
+    def __str__(self):
+        return self.name
+
+    def clean(self):
+        if ExpenseCategory.objects.filter(name=self.name).exclude(pk=self.pk).exists():
+            raise ValidationError({"name": "Nama ini sudah dipakai."})
+
+    @classmethod
+    def ready(cls):
+        """Kategori usaha ini. Yang belum punya dibuatkan daftar awalnya, dengan ID tetap supaya tidak bisa kembar."""
+        if not cls.objects.exists():
+            for name, in_profit in cls.DEFAULTS:
+                cls.objects.get_or_create(pk=uuid.uuid5(current_tenant_id(), name), defaults={"name": name, "in_profit": in_profit})
+        return cls.objects.all()
```

**`backend/finance/migrations/__init__.py`**: kosong.

```diff
diff --git a/backend/finance/migrations/__init__.py b/backend/finance/migrations/__init__.py
new file mode 100644
index 0000000..e69de29
```

**`backend/finance/migrations/0001_kategori_pengeluaran.py`**: dibuat oleh `makemigrations`.

```diff
diff --git a/backend/finance/migrations/0001_kategori_pengeluaran.py b/backend/finance/migrations/0001_kategori_pengeluaran.py
new file mode 100644
index 0000000..5989ba2
--- /dev/null
+++ b/backend/finance/migrations/0001_kategori_pengeluaran.py
@@ -0,0 +1,28 @@
+import django.db.models.deletion
+import uuid
+from django.db import migrations, models
+
+
+class Migration(migrations.Migration):
+
+    initial = True
+
+    dependencies = [
+        ('core', '0007_aksi_audit_member'),
+    ]
+
+    operations = [
+        migrations.CreateModel(
+            name='ExpenseCategory',
+            fields=[
+                ('id', models.UUIDField(default=uuid.uuid7, editable=False, primary_key=True, serialize=False)),
+                ('name', models.CharField(max_length=40, verbose_name='Nama')),
+                ('in_profit', models.BooleanField(default=True, help_text='Matikan untuk uang keluar yang bukan biaya usaha, misalnya ambil pribadi atau cicilan pokok.', verbose_name='Masuk laba rugi')),
+                ('is_active', models.BooleanField(default=True, help_text='Yang nonaktif tidak bisa dipilih lagi. Catatan lamanya tetap dihitung.', verbose_name='Aktif')),
+                ('tenant', models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.tenant')),
+            ],
+            options={
+                'ordering': ['name'],
+            },
+        ),
+    ]
```

**`backend/finance/views.py`**: `FinancePage`, dasar semua halaman Keuangan, dan `CategoryList`.

```diff
diff --git a/backend/finance/views.py b/backend/finance/views.py
new file mode 100644
index 0000000..27f95f0
--- /dev/null
+++ b/backend/finance/views.py
@@ -0,0 +1,19 @@
+"""Halaman keuangan di dashboard. Hanya owner, karena menampilkan harga modal dan laba."""
+from django.views.generic import ListView
+
+from dashboard.views import OwnerRequired
+
+from .models import ExpenseCategory
+
+
+class FinancePage(OwnerRequired):
+    """Halaman di menu Keuangan. `tab` adalah tautan yang ditandai di finance/base.html."""
+    tab = "biaya_list"
+    tabs = [("biaya_list", "Kategori")]
+
+
+class CategoryList(FinancePage, ListView):
+    template_name = "finance/biaya_list.html"
+
+    def get_queryset(self):
+        return ExpenseCategory.ready().order_by("-is_active", "-in_profit", "name")
```

**`backend/finance/urls.py`**: tiga alamat.

```diff
diff --git a/backend/finance/urls.py b/backend/finance/urls.py
new file mode 100644
index 0000000..4d31257
--- /dev/null
+++ b/backend/finance/urls.py
@@ -0,0 +1,11 @@
+from django.urls import path
+
+from dashboard.crud import crud
+
+from . import views
+from .models import ExpenseCategory
+
+urlpatterns = [
+    path("biaya/", views.CategoryList.as_view(), name="biaya_list"),
+    *crud(ExpenseCategory, ["name", "in_profit", "is_active"], [], "biaya", "Kategori pengeluaran")[1:],  # daftarnya punya halaman sendiri
+]
```

**`backend/finance/templates/finance/base.html`**: tab di menu Keuangan.

```diff
diff --git a/backend/finance/templates/finance/base.html b/backend/finance/templates/finance/base.html
new file mode 100644
index 0000000..429c839
--- /dev/null
+++ b/backend/finance/templates/finance/base.html
@@ -0,0 +1,5 @@
+{% extends "dashboard/base.html" %}
+{% block content %}
+<nav aria-label="Bagian keuangan"><ul>{% for alamat, label in view.tabs %}<li><a href="{% url alamat %}"{% if alamat == view.tab %} aria-current="page"{% endif %}>{{ label }}</a></li>{% endfor %}</ul></nav>
+{% block isi %}{% endblock %}
+{% endblock %}
```

**`backend/finance/templates/finance/biaya_list.html`**: daftar kategori.

```diff
diff --git a/backend/finance/templates/finance/biaya_list.html b/backend/finance/templates/finance/biaya_list.html
new file mode 100644
index 0000000..6d8949d
--- /dev/null
+++ b/backend/finance/templates/finance/biaya_list.html
@@ -0,0 +1,8 @@
+{% extends "finance/base.html" %}
+{% block isi %}
+<h2>Kategori pengeluaran</h2>
+<p><a href="{% url 'biaya_create' %}" role="button">Tambah</a></p>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Nama</th><th>Masuk laba rugi</th><th></th></tr></thead><tbody>
+{% for k in object_list %}<tr><td class="barang">{{ k.name }}{% if not k.is_active %} <mark class="info">Nonaktif</mark>{% endif %}</td><td>{{ k.in_profit|yesno:"Ya,Tidak" }}</td><td><a href="{% url 'biaya_update' k.pk %}">Ubah</a></td></tr>{% endfor %}
+</tbody></table></div>
+{% endblock %}
```

**`backend/kaffepos/settings.py`**: app `finance`.

```diff
diff --git a/backend/kaffepos/settings.py b/backend/kaffepos/settings.py
index 38d9ef0..91debcb 100644
--- a/backend/kaffepos/settings.py
+++ b/backend/kaffepos/settings.py
@@ -48,6 +48,7 @@ INSTALLED_APPS = [
     "reports",
     "loyalty",
     "stock",
+    "finance",
     "card",
 ]
 
```

**`backend/kaffepos/urls.py`**: alamat `finance`.

```diff
diff --git a/backend/kaffepos/urls.py b/backend/kaffepos/urls.py
index ff7118c..519637f 100644
--- a/backend/kaffepos/urls.py
+++ b/backend/kaffepos/urls.py
@@ -8,4 +8,5 @@ urlpatterns = [
     path("", include("dashboard.urls")),
     path("", include("loyalty.urls")),
     path("", include("stock.urls")),
+    path("", include("finance.urls")),
 ]
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Keuangan, hanya untuk owner.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index 646d206..fc022fd 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -5,6 +5,7 @@
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 <a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
+<a href="{% url 'biaya_list' %}"{% if bagian in "biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/test_finance.py`**: tiga test.

```diff
diff --git a/backend/tests/test_finance.py b/backend/tests/test_finance.py
new file mode 100644
index 0000000..84cc496
--- /dev/null
+++ b/backend/tests/test_finance.py
@@ -0,0 +1,38 @@
+"""Pengeluaran dan laba rugi (docs/DESAIN-TEKNIS.md §7.7)."""
+import re
+
+from django.urls import reverse
+
+from core.models import AuditLog
+from finance.models import ExpenseCategory
+
+
+def baris(html):
+    """Isi tiap baris tabel terakhir di halaman."""
+    return [" ".join(re.sub("<[^>]+>", " ", tr).split()) for tr in re.findall(r"<tr>\s*<td.*?</tr>", html.split("<table>")[-1], re.S)]
+
+
+def test_kategori_awal_dibuat_sekali(owner_client):
+    html = owner_client.get(reverse("biaya_list")).content.decode()
+    assert baris(html)[0] == "Bensin dan parkir Ya Ubah" and baris(html)[-1] == "Cicilan pokok Tidak Ubah"
+    assert len(baris(html)) == ExpenseCategory.objects.count() == 11
+    ExpenseCategory.objects.exclude(name="Gaji").delete()
+    owner_client.get(reverse("biaya_list"))
+    assert ExpenseCategory.objects.count() == 1  # yang sudah diatur owner tidak ditambah lagi
+
+
+def test_owner_mengubah_kategori(owner_client):
+    gaji = ExpenseCategory.ready().get(name="Gaji")
+    r = owner_client.post(reverse("biaya_create"), {"name": "gaji", "in_profit": "on", "is_active": "on"})
+    assert "Nama ini sudah dipakai." in r.content.decode() and ExpenseCategory.objects.count() == 11
+    owner_client.post(reverse("biaya_create"), {"name": "Iuran pasar", "in_profit": "on", "is_active": "on"})
+    owner_client.post(reverse("biaya_update", args=[gaji.pk]), {"name": "Gaji dan bonus", "in_profit": "on"})
+    gaji.refresh_from_db()
+    assert (gaji.name, gaji.in_profit, gaji.is_active) == ("Gaji dan bonus", True, False)
+    assert list(AuditLog.objects.order_by("at").values_list("detail", flat=True)) == [
+        "Kategori pengeluaran: Iuran pasar", "Gaji dan bonus — Nama: Gaji → Gaji dan bonus; Aktif: Ya → Tidak"]
+    assert baris(owner_client.get(reverse("biaya_list")).content.decode())[-1] == "Gaji dan bonus Nonaktif Ya Ubah"
+
+
+def test_menu_keuangan_hanya_untuk_owner(manager_client):
+    assert "Keuangan" not in manager_client.get("/").content.decode()
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 8212a89..af36244 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -69,7 +69,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
                                   "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
-                         + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
+                         + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
     manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
                                        role=User.Role.MANAGER, display_name="Mgr")
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 9f27db9..ad91e58 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -31,6 +31,7 @@ def menu(client, url):
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
     ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"),
+    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -38,7 +39,7 @@ def test_menu_menandai_halaman_yang_dibuka(owner_client, halaman, label):
     html = menu(owner_client, reverse(halaman))
     # Menu ada dua: sebaris untuk layar lebar, dan di dalam tombol Menu untuk HP
     assert re.findall(r'aria-current="page">([^<]+)</a>', html) == [label, label]
-    kelola = label not in ("Beranda", "Transaksi", "Laporan", "Stok")
+    kelola = label not in ("Beranda", "Transaksi", "Laporan", "Stok", "Keuangan")
     assert html.count('<summary aria-current="true">Kelola</summary>') == (2 if kelola else 0)
 
 
@@ -67,7 +68,7 @@ def kolom_angka(html):
 
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
-    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}),
+    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}), ("biaya_list", set()),
     ("pembelian_list", {"Total"}), ("racik_list", {"Takaran", "Jadi", "HPP per botol"}), ("kirim_list", {"Botol", "Nilai"}),
     ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
     ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index d8dfb74..78cc3be 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -9,13 +9,14 @@ from catalog.models import Category, ModifierGroup, ModifierOption, Product
 from core.models import AuditLog, Device, Outlet, Tenant, User, token_hash
 from core.pins import check_pin
 from core.tenancy import tenant_context
+from finance.models import ExpenseCategory
 from loyalty.models import Member, StampRule
 from stock.models import Item, Recipe, StockDoc
 from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
-              "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create"]
+              "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list"]
 
 
 @pytest.fixture
@@ -33,13 +34,14 @@ def two_tenants(db):
             staff = User.objects.create_user(username=f"{key}-kasir", tenant=tenant, display_name=f"{label} Kasir")
             staff.outlets.add(outlet)
             item = Item.objects.create(name=f"{label} Bahan")
+            biaya = ExpenseCategory.objects.create(name=f"{label} Biaya")
             Recipe.objects.create(product=product, yield_qty=1).lines.create(tenant=tenant, item=item, qty=1)
             device = Device.objects.create(outlet=outlet, name=f"{label} HP")
             member = Member.objects.create(code=f"{key.upper() * 8}", phone=f"+62811111111{len(made)}", username=f"{label} member",
                                            consent_at=timezone.now(), consent_version="x", stamp_balance=-1)
             StampRule.objects.create(version=1).reward_products.set([product])
         made[key] = {"device": device, "member": member, "objects": {"outlet": outlet, "kategori": category, "modifier": group,
-                                                   "opsi": option, "produk": product, "staf": staff, "bahan": item}}
+                                                   "opsi": option, "produk": product, "staf": staff, "bahan": item, "biaya": biaya}}
     made["owner_a"] = User.objects.create_user(username="owner-a", password="rahasia-123", tenant=made["a"]["device"].tenant,
                                                role=User.Role.OWNER, display_name="Owner Alpha")
     return made
```

**`docs/DESAIN-TEKNIS.md`**: §2, §4, dan §8.1. Baris `stock/` di §2 terlewat sejak Paket 7, jadi ditambahkan sekalian.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 3ff6bdd..63f02a6 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -53,6 +53,8 @@ KaffePOS/
 │  ├─ catalog/               Category, Product, ModifierGroup, ModifierOption
 │  ├─ sales/                 Shift, CashMovement, Sale, SaleItem, SaleItemModifier, Payment, totals.py, shifts.py (kas & void)
 │  ├─ reports/               beranda, laporan, transaksi, Excel, audit log
+│  ├─ stock/                 buku stok, pembelian, resep, racik, kirim, hitung stok, barang rusak
+│  ├─ finance/               pengeluaran, jenis kas keluar, laba rugi, margin
 │  ├─ loyalty/               Member, CardActivation, StampRule, StampLedger, stamps.py, members.py, daily_jobs
 │  ├─ api/                   Django Ninja: device, sync, members, loyalty
 │  ├─ dashboard/             view & template owner/manager
@@ -172,6 +174,14 @@ KaffePOS/
 - ID botol = UUIDv5 dari `product_id` dan `outlet_id`, jadi satu menu di satu lokasi hanya bisa punya satu baris tanpa unique pada kolom NULL.
 - `ref`: `"CANCEL:{id entri}"` membuat satu entri hanya bisa dibatalkan sekali; UUID acak untuk yang lain.
 
+**finance** (hanya owner)
+
+| Tabel | Kolom utama | Kunci / index |
+|---|---|---|
+| `finance_expensecategory` | name, in_profit (mati = hanya masuk arus kas), is_active | — |
+
+Kategori awal dibuat saat halaman Keuangan pertama kali dibuka, dengan ID = UUIDv5 dari ID usaha dan namanya.
+
 Ditambah tabel bawaan Django: session, cache (`DatabaseCache`), auth/permission, dan migrasi.
 
 Gambar (QRIS, logo, foto produk) disimpan di database, bukan di disk, jadi satu backup sudah mencakup semuanya dan server web tidak butuh volume media. Daftar & laporan memakai `defer()` supaya kolom gambar tidak ikut terbaca.
@@ -515,6 +525,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
+| `/biaya/`, `/biaya/baru/`, `/biaya/<id>/` | Kategori pengeluaran, dan mana yang masuk laba rugi; perubahannya masuk audit log; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
 - Laporan dihitung langsung dari tabel penjualan (GROUP BY `business_date`, outlet, staf, produk). Tabel ringkasan baru ditambah kalau laporan mulai lambat.
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Usaha baru membuka `/biaya/` | 11 kategori: delapan masuk laba rugi; `Ambil pribadi`, `Beli alat`, dan `Cicilan pokok` tidak |
| Tambah `Iuran pasar` | Tersimpan, audit log `Kategori pengeluaran: Iuran pasar` |
| Tambah `gaji` saat `Gaji` sudah ada (salah) | Ditolak: `Nama ini sudah dipakai.` |
| `Gaji` dinonaktifkan | Tampil paling bawah dengan tanda `Nonaktif` |
| Manager membuka `/biaya/` (salah) | 403, dan menu Keuangan tidak tampil |

## Kriteria selesai

- [ ] Tiga test baru di `test_finance.py` lulus, dan test lama tidak dilonggarkan.
- [ ] Migration hanya membuat satu tabel.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `134 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
- `makemigrations --check` melaporkan perubahan.
