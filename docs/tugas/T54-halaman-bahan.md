# T54: Owner mengelola daftar bahan di menu Stok

- Kotak: B
- Fitur: Buku stok (Paket 7)
- Bergantung pada: T53

## Tujuan

Owner bisa menambah, mengubah, dan melihat semua bahan beserta stoknya, dengan tanda untuk yang menipis dan minus.

## Wajib dibaca

- `backend/dashboard/crud.py`: halaman tambah dan ubah yang dipakai ulang
- `backend/dashboard/templates/dashboard/_menu.html`
- `backend/loyalty/templates/loyalty/member_list.html`: gaya daftar yang ditiru
- `backend/stock/models.py`

## Boleh diubah

- `backend/stock/views.py` (buat)
- `backend/stock/urls.py` (buat)
- `backend/stock/templates/stock/bahan_list.html` (buat)
- `backend/kaffepos/urls.py` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_stock_pages.py` (buat)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alamat: `/bahan/` (`bahan_list`), `/bahan/baru/` (`bahan_create`), `/bahan/<id>/` (`bahan_update`). Hanya owner; selain itu 403.
- Kolom daftar: Nama, Stok, Harga rata-rata, Nilai stok, Ubah. Yang aktif di atas, lalu urut nama.
- Tanda: `Menipis` (kuning) kalau stok 0 atau lebih tetapi di bawah stok minimum, stok minus berlatar merah, `Nonaktif` (biru) untuk bahan yang dimatikan.
- Pesan: `Nama ini sudah dipakai.` dan `Satuan tidak bisa diubah karena barang ini sudah punya riwayat stok.`
- Bahan tidak bisa dihapus, hanya dinonaktifkan.
- Tidak ada JavaScript, paket, atau file CSS baru.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T54-halaman-bahan.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/views.py`**: `ItemList`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
new file mode 100644
index 0000000..3d37bf8
--- /dev/null
+++ b/backend/stock/views.py
@@ -0,0 +1,13 @@
+"""Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
+from django.views.generic import ListView
+
+from dashboard.views import OwnerRequired
+
+from .models import Item
+
+
+class ItemList(OwnerRequired, ListView):
+    template_name = "stock/bahan_list.html"
+
+    def get_queryset(self):
+        return Item.objects.order_by("-is_active", "name")
```

**`backend/stock/urls.py`**: daftar sendiri, sedangkan tambah dan ubah memakai `crud()`.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
new file mode 100644
index 0000000..51719d0
--- /dev/null
+++ b/backend/stock/urls.py
@@ -0,0 +1,11 @@
+from django.urls import path
+
+from dashboard.crud import crud
+
+from . import views
+from .models import Item
+
+urlpatterns = [
+    path("bahan/", views.ItemList.as_view(), name="bahan_list"),
+    *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan")[1:],  # daftarnya punya halaman sendiri
+]
```

**`backend/stock/templates/stock/bahan_list.html`**: tabel bahan.

```diff
diff --git a/backend/stock/templates/stock/bahan_list.html b/backend/stock/templates/stock/bahan_list.html
new file mode 100644
index 0000000..4debb9e
--- /dev/null
+++ b/backend/stock/templates/stock/bahan_list.html
@@ -0,0 +1,11 @@
+{% extends "dashboard/base.html" %}{% load rupiah %}
+{% block content %}
+<h2>Stok bahan</h2>
+<p><a href="{% url 'bahan_create' %}" role="button">Tambah bahan</a></p>
+<div class="overflow-auto"><table><thead><tr><th>Nama</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th><th class="angka">Nilai stok</th><th></th></tr></thead><tbody>
+{% for b in object_list %}<tr><td>{{ b.name }}{% if not b.is_active %} <mark class="info">Nonaktif</mark>{% elif b.is_low %} <mark>Menipis</mark>{% endif %}</td>
+<td class="angka">{% if b.qty < 0 %}<mark class="bahaya">{{ b.qty|rupiah }} {{ b.unit }}</mark>{% else %}{{ b.qty|rupiah }} {{ b.unit }}{% endif %}</td>
+<td class="angka">{{ b.cost_label }}</td><td class="angka">{{ b.value|rupiah }}</td><td><a href="{% url 'bahan_update' b.pk %}">Ubah</a></td></tr>
+{% empty %}<tr><td colspan="5">Belum ada bahan. Tambahkan yang dipakai di resep, termasuk botol kosong, tutup, dan label.</td></tr>{% endfor %}
+</tbody></table></div>
+{% endblock %}
```

**`backend/kaffepos/urls.py`**: alamat halaman stok.

```diff
diff --git a/backend/kaffepos/urls.py b/backend/kaffepos/urls.py
index c99d3cb..ff7118c 100644
--- a/backend/kaffepos/urls.py
+++ b/backend/kaffepos/urls.py
@@ -7,4 +7,5 @@ urlpatterns = [
     path("", include("reports.urls")),
     path("", include("dashboard.urls")),
     path("", include("loyalty.urls")),
+    path("", include("stock.urls")),
 ]
```

**`backend/dashboard/templates/dashboard/_menu.html`**: tautan Stok, khusus owner.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index a275a88..3b92d3e 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -4,6 +4,7 @@
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 {% if request.user.role == "OWNER" %}
+<a href="{% url 'bahan_list' %}"{% if bagian|slice:":5" == "bahan" %} aria-current="page"{% endif %}>Stok</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: isi menu Kelola dirapatkan ke kanan. Dengan tautan baru, posisi lamanya keluar dari layar 960 px.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 4b80437..ddaa37e 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -89,7 +89,7 @@
     .atas { position: sticky; z-index: 3; top: 0 }
     .sempit { display: none } .lebar { display: flex; flex: 1; align-items: center; justify-content: flex-start; gap: 4px; min-width: 0 }
     .lebar details { position: relative }
-    .lebar .kelola { position: absolute; z-index: 2; top: calc(100% + 8px); left: 0; grid-template-columns: repeat(3, 1fr); width: 480px; padding: 12px; border: 1px solid #cbd5e1; border-radius: 16px; background: #fff }
+    .lebar .kelola { position: absolute; z-index: 2; top: calc(100% + 8px); right: 0; grid-template-columns: repeat(3, 1fr); width: 480px; padding: 12px; border: 1px solid #cbd5e1; border-radius: 16px; background: #fff }
     .atas .lebar .nama { flex: 1; overflow: hidden; padding: 0; text-align: right; text-overflow: ellipsis; white-space: nowrap }
   }
   @media (min-width: 48rem) {
```

**`backend/tests/test_stock_pages.py`**: tiga test halaman.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
new file mode 100644
index 0000000..2a67ba8
--- /dev/null
+++ b/backend/tests/test_stock_pages.py
@@ -0,0 +1,53 @@
+"""Halaman Stok di dashboard (docs/RENCANA-STOK-KEUANGAN.md bagian 4)."""
+import re
+
+import pytest
+from django.urls import reverse
+
+from core.models import AuditLog
+from stock import ledger
+from stock.models import Item, StockEntry
+
+Kind = StockEntry.Kind
+
+
+@pytest.fixture
+def kopi(tctx):
+    return Item.objects.create(name="Kopi", min_qty=500)
+
+
+def baris(client, nama):
+    """Teks satu baris di daftar bahan."""
+    html = client.get(reverse("bahan_list")).content.decode()
+    tr = next(tr for tr in re.findall(r"<tr>.*?</tr>", html, re.S) if nama in tr)
+    return " ".join(re.sub(r"<[^>]+>", " ", tr).split())
+
+
+def test_owner_menambah_dan_mengubah_bahan(owner_client):
+    data = {"name": "Susu UHT", "unit": "ml", "min_qty": 2000, "is_active": "on"}
+    assert owner_client.post(reverse("bahan_create"), data).url == reverse("bahan_list")
+    susu = Item.objects.get(name="Susu UHT")
+    r = owner_client.post(reverse("bahan_create"), data | {"name": "susu uht"})
+    assert r.status_code == 200 and "Nama ini sudah dipakai." in r.content.decode()
+    owner_client.post(reverse("bahan_update", args=[susu.pk]), data | {"min_qty": 3000})
+    assert "Stok minimum: 2.000 → 3.000" in AuditLog.objects.first().detail
+
+
+def test_satuan_terkunci_setelah_ada_riwayat(owner_client, kopi):
+    data = {"name": "Kopi", "unit": "pcs", "min_qty": 0, "is_active": "on"}
+    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
+    r = owner_client.post(reverse("bahan_update", args=[kopi.pk]), data)
+    assert r.status_code == 200 and "Satuan tidak bisa diubah" in r.content.decode()
+    assert owner_client.post(reverse("bahan_update", args=[kopi.pk]), data | {"unit": "g"}).status_code == 302
+
+
+def test_daftar_menandai_menipis_minus_dan_nonaktif(owner_client, kopi):
+    ledger.receive(kopi.pk, Kind.OPENING, 1200, 216_000)
+    assert baris(owner_client, "Kopi") == "Kopi 1.200 g 180.000 / kg 216.000 Ubah"
+    ledger.issue(kopi.pk, Kind.USE, 701)
+    assert baris(owner_client, "Kopi").startswith("Kopi Menipis 499 g")
+    ledger.issue(kopi.pk, Kind.USE, 500)
+    assert baris(owner_client, "Kopi").startswith("Kopi -1 g")
+    assert '<mark class="bahaya">-1 g</mark>' in owner_client.get(reverse("bahan_list")).content.decode()
+    Item.objects.create(name="Sirup lama", is_active=False)
+    assert baris(owner_client, "Sirup lama") == "Sirup lama Nonaktif 0 g - 0 Ubah"
```

**`backend/tests/test_dashboard_tampilan.py`**: menu dan kolom angka.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 4fd818a..d1baf66 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -29,7 +29,7 @@ def menu(client, url):
 
 
 @pytest.mark.parametrize("halaman, label", [
-    ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"),
+    ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -37,7 +37,7 @@ def test_menu_menandai_halaman_yang_dibuka(owner_client, halaman, label):
     html = menu(owner_client, reverse(halaman))
     # Menu ada dua: sebaris untuk layar lebar, dan di dalam tombol Menu untuk HP
     assert re.findall(r'aria-current="page">([^<]+)</a>', html) == [label, label]
-    kelola = label not in ("Beranda", "Transaksi", "Laporan")
+    kelola = label not in ("Beranda", "Transaksi", "Laporan", "Stok")
     assert html.count('<summary aria-current="true">Kelola</summary>') == (2 if kelola else 0)
 
 
@@ -66,7 +66,7 @@ def kolom_angka(html):
 
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
-    ("device_list", {"Data menunggu (saat sync terakhir)"})])
+    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"})])
 def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halaman, angka):
     kopi = Category.objects.create(name="Kopi", sort=1000)
     Product.objects.create(category=kopi, name="Biji Kopi 1 kg", price=1250000)
```

**`backend/tests/test_dashboard_crud.py`**: manager ditolak di halaman bahan.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index b3c7916..f540423 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -37,7 +37,7 @@ def test_owner_creates_product_with_modifier_group(owner_client, tctx):
 
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/"]
-                         + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf") for p in ("", "baru/", "{id}/")])
+                         + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
     manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
                                        role=User.Role.MANAGER, display_name="Mgr")
```

**`backend/tests/test_isolation.py`**: bahan usaha lain tidak terlihat.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index f78ab6c..8fef307 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -10,10 +10,11 @@ from core.models import AuditLog, Device, Outlet, Tenant, User, token_hash
 from core.pins import check_pin
 from core.tenancy import tenant_context
 from loyalty.models import Member, StampRule
+from stock.models import Item
 from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
-              "member_list", "stamp"]
+              "member_list", "stamp", "bahan_list"]
 
 
 @pytest.fixture
@@ -30,12 +31,13 @@ def two_tenants(db):
             product = Product.objects.create(category=category, name=f"{label} Produk", price=1000)
             staff = User.objects.create_user(username=f"{key}-kasir", tenant=tenant, display_name=f"{label} Kasir")
             staff.outlets.add(outlet)
+            item = Item.objects.create(name=f"{label} Bahan")
             device = Device.objects.create(outlet=outlet, name=f"{label} HP")
             member = Member.objects.create(code=f"{key.upper() * 8}", phone=f"+62811111111{len(made)}", username=f"{label} member",
                                            consent_at=timezone.now(), consent_version="x", stamp_balance=-1)
             StampRule.objects.create(version=1).reward_products.set([product])
         made[key] = {"device": device, "member": member, "objects": {"outlet": outlet, "kategori": category, "modifier": group,
-                                                   "opsi": option, "produk": product, "staf": staff}}
+                                                   "opsi": option, "produk": product, "staf": staff, "bahan": item}}
     made["owner_a"] = User.objects.create_user(username="owner-a", password="rahasia-123", tenant=made["a"]["device"].tenant,
                                                role=User.Role.OWNER, display_name="Owner Alpha")
     return made
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Tambah `Susu UHT`, ml, stok minimum 2.000 | Kembali ke daftar, dan bahannya ada |
| Tambah `susu uht` lagi (salah) | Ditolak: `Nama ini sudah dipakai.` |
| Ubah satuan bahan yang sudah punya riwayat (salah) | Ditolak: `Satuan tidak bisa diubah karena barang ini sudah punya riwayat stok.` |
| Stok 499 g dengan minimum 500 | Ditandai `Menipis` |
| Stok -1 g | Berlatar merah, tanpa tanda `Menipis` |
| Manager membuka `/bahan/` (salah) | 403 |

## Kriteria selesai

- [ ] Tiga test di `tests/test_stock_pages.py` lulus.
- [ ] Menu Stok tertandai saat halamannya dibuka, dan hanya tampil untuk owner.
- [ ] Test lama hanya bertambah isinya, tidak ada yang dilonggarkan.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_tampilan.py tests/test_dashboard_crud.py tests/test_isolation.py)
git status --porcelain
```

Hasil yang diharapkan: `81 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
