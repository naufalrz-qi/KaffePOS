# T62: Owner melihat stok botol di gudang dan tiap outlet

- Kotak: B
- Fitur: Gudang (Paket 8)
- Bergantung pada: T61

## Tujuan

Menu Stok mendapat baris tab, dengan halaman baru Botol: jumlah botol tiap menu di gudang dan di tiap outlet, HPP, dan harga jual. Stok awal botol diisi dari sana.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `backend/stock/models.py`: `Item.bottle`
- `backend/stock/views.py` dan `backend/stock/templates/stock/bahan_stok.html`: pola halaman yang sudah ada

## Boleh diubah

- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/base.html` (baru)
- `backend/stock/templates/stock/botol_list.html` (baru)
- `backend/stock/templates/stock/bahan_list.html` (ubah)
- `backend/stock/templates/stock/bahan_stok.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Semua halaman stok hanya untuk owner. Manager 403, belum login diarahkan ke login.
- Tab ditentukan `StockPage.tabs`. Kartu berikutnya menambah isinya: Bahan, Pembelian, Resep, Racik, Botol, Kirim.
- `/botol/`: menu aktif, dan menu nonaktif selama botolnya masih ada. Kolom outlet mengikuti aturan yang sama. Stok minus bertanda merah.
- `/botol/<id produk>/` membuat barisnya kalau belum ada, lalu mengarah ke riwayat stoknya di gudang.
- Botol tidak muncul di daftar Bahan dan tidak bisa dibuka lewat form Ubah bahan.
- Stok awal: pesan `Stok awal tidak bisa diisi, karena barang ini sudah punya riwayat stok.` kalau sudah ada riwayat tanpa stok awal.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T62-stok-botol.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/views.py`**: `StockPage` (dasar semua halaman stok), `BottleList`, `BottleOpen`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index c94c7a6..4341a81 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -1,9 +1,12 @@
 """Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
 from django import forms
 from django.contrib import messages
+from django.db.models import Q
 from django.shortcuts import get_object_or_404, redirect
-from django.views.generic import ListView, TemplateView
+from django.views.generic import ListView, TemplateView, View
 
+from catalog.models import Product
+from core.models import Outlet
 from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
 
@@ -13,11 +16,40 @@ from .models import Item, StockEntry
 Kind = StockEntry.Kind
 
 
-class ItemList(OwnerRequired, ListView):
+class StockPage(OwnerRequired):
+    """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
+    tab = "bahan_list"
+    tabs = [("bahan_list", "Bahan"), ("botol_list", "Botol")]
+
+
+class ItemList(StockPage, ListView):
     template_name = "stock/bahan_list.html"
 
     def get_queryset(self):
-        return Item.objects.order_by("-is_active", "name")
+        return Item.ingredients.order_by("-is_active", "name")
+
+
+def bottle_outlets():
+    """Outlet aktif. Yang nonaktif tetap tampil selama botolnya masih ada, supaya bisa diretur."""
+    return Outlet.objects.filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("outlet"))).defer("qris_image")
+
+
+class BottleList(StockPage, TemplateView):
+    template_name = "stock/botol_list.html"
+    tab = "botol_list"
+
+    def get_context_data(self, **kwargs):
+        items, outlets = {(i.product_id, i.outlet_id): i for i in Item.objects.exclude(product=None)}, bottle_outlets()
+        menus = Product.objects.filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("product"))).defer("photo").order_by("name")
+        rows = [(m, items.get((m.pk, None)), [items.get((m.pk, o.pk)) for o in outlets]) for m in menus]
+        return super().get_context_data(outlets=outlets, rows=rows, **kwargs)
+
+
+class BottleOpen(StockPage, View):
+    """Menuju stok satu menu di gudang. Barisnya dibuat kalau belum ada, supaya stok awalnya bisa diisi."""
+
+    def get(self, request, pk):
+        return redirect("bahan_stok", pk=Item.bottle(get_object_or_404(Product, pk=pk)).pk)
 
 
 class OpeningForm(forms.Form):
@@ -30,22 +62,24 @@ class OpeningForm(forms.Form):
         self.fields["qty"].label = f"Jumlah ({item.unit})"
 
 
-class ItemStock(OwnerRequired, TemplateView):
+class ItemStock(StockPage, TemplateView):
     template_name = "stock/bahan_stok.html"
 
     def get_context_data(self, pk, **kwargs):
-        item = get_object_or_404(Item, pk=pk)
+        item = get_object_or_404(Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image"), pk=pk)
+        self.tab = "botol_list" if item.product else "bahan_list"
         # ponytail: 100 entri terakhir saja, tambah halaman kalau ada yang butuh lebih
         entries = item.entries.select_related("actor").order_by("-pk")[:100]
-        return super().get_context_data(**{"item": item, "entries": entries, "blank": ledger.is_blank(item),
+        return super().get_context_data(**{"item": item, "entries": entries, "can_open": ledger.can_open(item),
                                            "opening": ledger.live_opening(item), "form": OpeningForm(item=item)} | kwargs)
 
     def post(self, request, pk):
         item = ledger.lock(get_object_or_404(Item, pk=pk).pk)
         if "opening" in request.POST:
             form = OpeningForm(request.POST, item=item)
-            if not ledger.is_blank(item):
-                messages.error(request, "Stok awal sudah diisi. Batalkan dulu kalau angkanya salah.")
+            if not ledger.can_open(item):
+                messages.error(request, "Stok awal sudah diisi. Batalkan dulu kalau angkanya salah." if ledger.live_opening(item) else
+                               "Stok awal tidak bisa diisi, karena barang ini sudah punya riwayat stok.")
             elif not form.is_valid():
                 return self.render_to_response(self.get_context_data(pk=pk, form=form))
             else:
```

**`backend/stock/urls.py`**: alamat baru.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index e2626c2..0d161c3 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -8,5 +8,7 @@ from .models import Item
 urlpatterns = [
     path("bahan/", views.ItemList.as_view(), name="bahan_list"),
     path("bahan/<uuid:pk>/stok/", views.ItemStock.as_view(), name="bahan_stok"),
-    *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan")[1:],  # daftarnya punya halaman sendiri
+    path("botol/", views.BottleList.as_view(), name="botol_list"),
+    path("botol/<uuid:pk>/", views.BottleOpen.as_view(), name="botol"),
+    *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/stock/templates/stock/base.html`**: baris tab.

```diff
diff --git a/backend/stock/templates/stock/base.html b/backend/stock/templates/stock/base.html
new file mode 100644
index 0000000..5838372
--- /dev/null
+++ b/backend/stock/templates/stock/base.html
@@ -0,0 +1,5 @@
+{% extends "dashboard/base.html" %}
+{% block content %}
+<nav aria-label="Bagian stok"><ul>{% for alamat, label in view.tabs %}<li><a href="{% url alamat %}"{% if alamat == view.tab %} aria-current="page"{% endif %}>{{ label }}</a></li>{% endfor %}</ul></nav>
+{% block isi %}{% endblock %}
+{% endblock %}
```

**`backend/stock/templates/stock/botol_list.html`**: daftar botol.

```diff
diff --git a/backend/stock/templates/stock/botol_list.html b/backend/stock/templates/stock/botol_list.html
new file mode 100644
index 0000000..04eacf2
--- /dev/null
+++ b/backend/stock/templates/stock/botol_list.html
@@ -0,0 +1,12 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Stok botol</h2>
+<p><small>Buka menunya untuk mengisi stok awal di gudang, atau angka di outlet untuk melihat riwayatnya.</small></p>
+<div class="overflow-auto"><table><thead><tr><th>Menu</th><th class="angka">Gudang</th>{% for o in outlets %}<th class="angka">{{ o.name }}</th>{% endfor %}<th class="angka">HPP di gudang</th><th class="angka">Harga jual</th></tr></thead><tbody>
+{% for menu, gudang, lokasi in rows %}<tr><td><a href="{% url 'botol' menu.pk %}">{{ menu.name }}</a>{% if not menu.is_active %} <mark class="info">Nonaktif</mark>{% endif %}{% if gudang.qty < 0 %} <mark class="bahaya">Minus</mark>{% endif %}</td>
+<td class="angka">{% if gudang.qty < 0 %}<mark class="bahaya">{{ gudang.qty|rupiah }}</mark>{% else %}{{ gudang.qty|default:0|rupiah }}{% endif %}</td>
+{% for i in lokasi %}<td class="angka">{% if i %}<a href="{% url 'bahan_stok' i.pk %}">{% if i.qty < 0 %}<mark class="bahaya">{{ i.qty|rupiah }}</mark>{% else %}{{ i.qty|rupiah }}{% endif %}</a>{% else %}0{% endif %}</td>{% endfor %}
+<td class="angka">{{ gudang.cost_label|default:"-" }}</td><td class="angka">{{ menu.price|rupiah }}</td></tr>
+{% empty %}<tr><td colspan="99">Belum ada menu. Tambahkan dulu di Kelola, Produk.</td></tr>{% endfor %}
+</tbody></table></div>
+{% endblock %}
```

**`backend/stock/templates/stock/bahan_list.html`**: memakai baris tab.

```diff
diff --git a/backend/stock/templates/stock/bahan_list.html b/backend/stock/templates/stock/bahan_list.html
index ce7c431..f642bf6 100644
--- a/backend/stock/templates/stock/bahan_list.html
+++ b/backend/stock/templates/stock/bahan_list.html
@@ -1,5 +1,5 @@
-{% extends "dashboard/base.html" %}{% load rupiah %}
-{% block content %}
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
 <h2>Stok bahan</h2>
 <p><a href="{% url 'bahan_create' %}" role="button">Tambah bahan</a></p>
 <div class="overflow-auto"><table><thead><tr><th>Nama</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th><th class="angka">Nilai stok</th><th></th></tr></thead><tbody>
```

**`backend/stock/templates/stock/bahan_stok.html`**: berlaku untuk bahan dan botol.

```diff
diff --git a/backend/stock/templates/stock/bahan_stok.html b/backend/stock/templates/stock/bahan_stok.html
index fcee066..3420179 100644
--- a/backend/stock/templates/stock/bahan_stok.html
+++ b/backend/stock/templates/stock/bahan_stok.html
@@ -1,10 +1,9 @@
-{% extends "dashboard/base.html" %}{% load rupiah %}
-{% block content %}
-<h2>{{ item.name }}</h2>
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>{{ item }}</h2>
 {% if item.qty < 0 %}<p><mark class="bahaya">Stok minus: ada barang masuk yang belum dicatat.</mark></p>{% elif item.is_low %}<p><mark>Menipis: di bawah {{ item.min_qty|rupiah }} {{ item.unit }}.</mark></p>{% endif %}
 <p>Stok: <strong>{{ item.qty|rupiah }} {{ item.unit }}</strong><br>Harga rata-rata: <strong>{{ item.cost_label }}</strong><br>Nilai stok: <strong>{{ item.value|rupiah }}</strong></p>
-<p><a href="{% url 'bahan_list' %}">Semua bahan</a></p>
-{% if blank %}<h4>Stok awal</h4>
+{% if can_open %}<h4>Stok awal</h4>
 <form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit" name="opening" value="1">Simpan stok awal</button></form>{% endif %}
 <h4>Riwayat stok</h4>
 <div class="overflow-auto"><table><thead><tr><th>Waktu (WIB)</th><th>Kejadian</th><th class="angka">Jumlah ({{ item.unit }})</th><th class="angka">Nilai</th><th>Oleh</th></tr></thead><tbody>
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok menyala di semua halaman stok, termasuk yang dibuat kartu berikutnya.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index 3b92d3e..b6c5dea 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -4,7 +4,7 @@
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 {% if request.user.role == "OWNER" %}
-<a href="{% url 'bahan_list' %}"{% if bagian|slice:":5" == "bahan" %} aria-current="page"{% endif %}>Stok</a>
+<a href="{% url 'bahan_list' %}"{% if bagian in "bahan bahan_stok botol resep pembelian racik kirim retur catatan" %} aria-current="page"{% endif %}>Stok</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/test_stock_pages.py`**: empat test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 61b7d17..3e1db40 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -4,6 +4,7 @@ import re
 import pytest
 from django.urls import reverse
 
+from catalog.models import Category, Product
 from core.models import AuditLog
 from stock import ledger
 from stock.models import Item, StockEntry
@@ -16,9 +17,14 @@ def kopi(tctx):
     return Item.objects.create(name="Kopi", min_qty=500)
 
 
-def baris(client, nama):
-    """Teks satu baris di daftar bahan."""
-    html = client.get(reverse("bahan_list")).content.decode()
+@pytest.fixture
+def es(tctx):
+    return Product.objects.create(category=Category.objects.create(name="Minuman"), name="Es Kopi Susu", price=18_000)
+
+
+def baris(client, nama, halaman="bahan_list"):
+    """Teks satu baris di daftar bahan, atau di halaman stok lain."""
+    html = client.get(reverse(halaman)).content.decode()
     tr = next(tr for tr in re.findall(r"<tr>.*?</tr>", html, re.S) if nama in tr)
     return " ".join(re.sub(r"<[^>]+>", " ", tr).split())
 
@@ -89,3 +95,43 @@ def test_stok_awal_salah_ditolak(owner_client, kopi, salah):
     r = owner_client.post(reverse("bahan_stok", args=[kopi.pk]), {"opening": 1, "qty": 1000, "value": 180_000} | salah)
     assert r.status_code == 200 and 'class="errorlist"' in r.content.decode()
     assert not kopi.entries.exists()
+
+
+def test_stok_awal_yang_sebagian_terpakai_bisa_diisi_ulang(owner_client, kopi):
+    url = reverse("bahan_stok", args=[kopi.pk])
+    owner_client.post(url, {"opening": 1, "qty": 1000, "value": "1.800.000"})  # salah ketik, harusnya 180.000
+    ledger.issue(kopi.pk, Kind.USE, 400)
+    owner_client.post(url, {"cancel": 1})
+    assert "Simpan stok awal" in owner_client.get(url).content.decode()
+    owner_client.post(url, {"opening": 1, "qty": 1000, "value": "180.000"})
+    kopi.refresh_from_db()
+    assert (kopi.qty, kopi.value, kopi.unit_cost) == (600, 108_000, 180)
+
+
+def test_stok_awal_ditolak_kalau_sudah_ada_riwayat(owner_client, kopi):
+    ledger.receive(kopi.pk, Kind.PURCHASE, 10, 1000)
+    r = owner_client.post(reverse("bahan_stok", args=[kopi.pk]), {"opening": 1, "qty": 5, "value": 500}, follow=True)
+    assert "sudah punya riwayat stok" in r.content.decode() and "Simpan stok awal" not in r.content.decode()
+    assert kopi.entries.count() == 1
+
+
+def test_stok_botol_per_lokasi(owner_client, kopi, es, outlet):
+    assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu 0 0 - 18.000"
+    r = owner_client.get(reverse("botol", args=[es.pk]), follow=True)
+    html = r.content.decode()
+    assert "<h2>Es Kopi Susu (Gudang)</h2>" in html and 'aria-current="page">Botol</a>' in html
+    owner_client.post(r.redirect_chain[0][0], {"opening": 1, "qty": 20, "value": "159.100"})
+    ledger.issue(Item.bottle(es).pk, Kind.SEND, 12)
+    ledger.receive(Item.bottle(es, outlet).pk, Kind.SEND, 12, 95_460)
+    assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu 8 12 7.955 / pcs 18.000"
+    ledger.issue(Item.bottle(es).pk, Kind.SEND, 9)
+    assert baris(owner_client, "Es Kopi Susu", "botol_list").startswith("Es Kopi Susu Minus -1 12")
+    assert "Es Kopi Susu" not in owner_client.get(reverse("bahan_list")).content.decode()
+    assert owner_client.get(reverse("bahan_update", args=[Item.bottle(es).pk])).status_code == 404  # botol bukan bahan
+
+
+def test_menu_nonaktif_tampil_selama_botolnya_masih_ada(owner_client, es):
+    Product.objects.update(is_active=False)
+    assert "Es Kopi Susu" not in owner_client.get(reverse("botol_list")).content.decode()
+    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 3, 24_000)
+    assert baris(owner_client, "Es Kopi Susu", "botol_list").startswith("Es Kopi Susu Nonaktif 3")
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index f626d2f..8ba7515 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -65,7 +65,8 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
         assert NumberField().clean(ketik) == hasil
 
 
-@pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/"]
+@pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
+                                  "/botol/", "/botol/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
     manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index d1baf66..583d86b 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -30,6 +30,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
+    ("botol_list", "Stok"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -66,7 +67,8 @@ def kolom_angka(html):
 
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
-    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"})])
+    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}),
+    ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
 def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halaman, angka):
     kopi = Category.objects.create(name="Kopi", sort=1000)
     Product.objects.create(category=kopi, name="Biji Kopi 1 kg", price=1250000)
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 6aebd08..23b8e8b 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -14,7 +14,7 @@ from stock.models import Item
 from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
-              "member_list", "stamp", "bahan_list"]
+              "member_list", "stamp", "bahan_list", "botol_list"]
 
 
 @pytest.fixture
@@ -56,6 +56,7 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert client.get(detail).status_code == client.post(detail, {"card": 1}).status_code == 404
     stok = reverse("bahan_stok", args=[two_tenants["b"]["objects"]["bahan"].pk])
     assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
+    assert client.get(reverse("botol", args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404
 
 
 def test_api_snapshot_never_contains_other_tenant(client, two_tenants):
```

**`docs/DESAIN-TEKNIS.md`**: §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index d57399d..14598cd 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -489,6 +489,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/laporan/…` | Penjualan (termasuk pajak terkumpul & omzet sebelum pajak), produk & modifier, kategori, metode bayar, staf, shift, void & diskon; ekspor `.xlsx` |
 | `/transaksi/`, `/transaksi/<id>/` | Cari no struk, filter, hanya yang perlu ditinjau; detail transaksi; void oleh owner (§7.5) |
 | `/bahan/`, `/bahan/<id>/stok/` | Stok bahan, stok awal, dan riwayatnya (§7.6); hanya owner |
+| `/botol/`, `/botol/<id produk>/` | Stok botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
 - Laporan dihitung langsung dari tabel penjualan (GROUP BY `business_date`, outlet, staf, produk). Tabel ringkasan baru ditambah kalau laporan mulai lambat.
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Menu tanpa stok | `Es Kopi Susu 0 0 - 18.000` |
| Stok awal 20 seharga 159.100, 12 dikirim ke gerobak | `Es Kopi Susu 8 12 7.955 / pcs 18.000` |
| 9 lagi keluar dari gudang | Tanda `Minus` dan angka `-1` |
| Menu dinonaktifkan, botolnya tinggal 3 | Tetap tampil dengan tanda `Nonaktif` |
| `/bahan/<id botol>/ubah/` (salah) | 404 |
| Manager membuka `/botol/` (salah) | 403 |

## Kriteria selesai

- [ ] Test baru lulus, dan test lama hanya bertambah isinya.
- [ ] Halaman Bahan tetap sama selain tambahan baris tab.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
git status --porcelain
```

Hasil yang diharapkan: `114 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
