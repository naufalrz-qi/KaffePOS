# T79: Manager melihat stok outletnya tanpa harga modal

- Kotak: C
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: T78

## Tujuan

Manager mendapat menu Stok yang hanya berisi jumlah botol di outletnya. Tidak ada HPP, nilai, stok gudang, atau outlet lain.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/DESAIN-TEKNIS.md`: §8.1
- `backend/reports/filters.py`: `allowed_outlets`
- `backend/reports/views.py`: `ReportAccess`

## Boleh diubah

- `backend/stock/views.py` (ubah)
- `backend/stock/templates/stock/base.html` (ubah)
- `backend/stock/templates/stock/botol_list.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/conftest.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Semua halaman stok tetap khusus owner. Yang dibuka untuk manager harus menulis `ReportAccess` di depan `StockPage`.
- Pembatasan outlet hanya lewat `allowed_outlets(user)`, sama dengan laporan. Datanya disaring di query, bukan di template.
- Manager tanpa outlet melihat petunjuk untuk menghubungi owner, bukan daftar kosong.
- Kasir tetap tidak bisa masuk dashboard.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T79-manager-melihat-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/views.py`**: `is_owner`, `visible_tabs`, `bottle_outlets(user)`, dan akses `BottleList`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 29289ef..d451685 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -1,4 +1,5 @@
-"""Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
+"""Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal. Halaman yang juga dibuka manager memakai ReportAccess
+sebelum StockPage: isinya terbatas di outlet manager itu, dan tanpa nilai rupiah."""
 from django import forms
 from django.contrib import messages
 from django.core.exceptions import ValidationError
@@ -11,9 +12,11 @@ from django.views.generic import FormView, ListView, TemplateView, View
 
 from catalog.models import Product
 from core.audit import form_changes, record
-from core.models import AuditLog, Outlet
+from core.models import AuditLog, User
 from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
+from reports.filters import allowed_outlets
+from reports.views import ReportAccess
 
 from . import ledger, warehouse
 from .forms import CookForm, MinimumForm, MoveForm, PaidForm, RecipeForm
@@ -28,6 +31,15 @@ class StockPage(OwnerRequired):
     tab = "bahan_list"
     tabs = [("botol_list", "Stok sekarang"), ("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"),
             ("racik_list", "Racik"), ("kirim_list", "Kirim")]
+    manager_tabs = ["botol_list"]
+
+    @property
+    def is_owner(self):
+        return self.request.user.role == User.Role.OWNER
+
+    @property
+    def visible_tabs(self):
+        return [(name, label) for name, label in self.tabs if self.is_owner or name in self.manager_tabs]
 
 
 class ItemList(StockPage, ListView):
@@ -37,19 +49,22 @@ class ItemList(StockPage, ListView):
         return Item.ingredients.order_by("-is_active", "name")
 
 
-def bottle_outlets():
-    """Outlet aktif. Yang nonaktif tetap tampil selama botolnya masih ada, supaya bisa diretur."""
-    return Outlet.objects.filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("outlet"))).defer("qris_image")
+def bottle_outlets(user):
+    """Outlet aktif yang boleh dilihat `user`. Yang nonaktif tetap tampil selama botolnya masih ada, supaya bisa diretur."""
+    return allowed_outlets(user).filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("outlet"))).defer("qris_image")
 
 
-class BottleList(StockPage, TemplateView):
+class BottleList(ReportAccess, StockPage, TemplateView):
     template_name = "stock/botol_list.html"
     tab = "botol_list"
 
     def get_context_data(self, **kwargs):
-        items, outlets = {(i.product_id, i.outlet_id): i for i in Item.objects.exclude(product=None)}, bottle_outlets()
+        outlets, places = bottle_outlets(self.request.user), Q(outlet__in=allowed_outlets(self.request.user))
+        if self.is_owner:
+            places |= Q(outlet=None)
+        items = {(i.product_id, i.outlet_id): i for i in Item.objects.exclude(product=None).filter(places)}
         rows = []
-        for menu in stocked_menus(also=Item.objects.exclude(qty=0).values("product")):
+        for menu in stocked_menus(also=[i.product_id for i in items.values() if i.qty]):
             gudang, lokasi = items.get((menu.pk, None)), [items.get((menu.pk, o.pk)) for o in outlets]
             known = [i for i in [gudang, *lokasi] if i]
             rows.append({"menu": menu, "gudang": gudang, "lokasi": lokasi, "minus": any(i.qty < 0 for i in known),
@@ -63,7 +78,7 @@ class AtPlace:
 
     @cached_property
     def outlet(self):
-        return get_object_or_404(bottle_outlets(), pk=self.kwargs["pk"]) if "pk" in self.kwargs else None
+        return get_object_or_404(bottle_outlets(self.request.user), pk=self.kwargs["pk"]) if "pk" in self.kwargs else None
 
     @property
     def place(self):
@@ -325,7 +340,7 @@ class MoveList(DocList):
     tab = "kirim_list"
 
     def get_context_data(self, **kwargs):
-        return super().get_context_data(outlets=bottle_outlets(), **kwargs)
+        return super().get_context_data(outlets=bottle_outlets(self.request.user), **kwargs)
 
 
 class MoveCreate(DocCreate):
@@ -336,7 +351,7 @@ class MoveCreate(DocCreate):
 
     @cached_property
     def outlet(self):
-        outlets = bottle_outlets()
+        outlets = bottle_outlets(self.request.user)
         return get_object_or_404(outlets.filter(is_active=True) if self.kind == StockDoc.Kind.SEND else outlets, pk=self.kwargs["pk"])
 
     def get_form_kwargs(self):
```

**`backend/stock/templates/stock/base.html`**: hanya tab yang boleh dibuka.

```diff
diff --git a/backend/stock/templates/stock/base.html b/backend/stock/templates/stock/base.html
index 5838372..5f174c0 100644
--- a/backend/stock/templates/stock/base.html
+++ b/backend/stock/templates/stock/base.html
@@ -1,5 +1,5 @@
 {% extends "dashboard/base.html" %}
 {% block content %}
-<nav aria-label="Bagian stok"><ul>{% for alamat, label in view.tabs %}<li><a href="{% url alamat %}"{% if alamat == view.tab %} aria-current="page"{% endif %}>{{ label }}</a></li>{% endfor %}</ul></nav>
+<nav aria-label="Bagian stok"><ul>{% for alamat, label in view.visible_tabs %}<li><a href="{% url alamat %}"{% if alamat == view.tab %} aria-current="page"{% endif %}>{{ label }}</a></li>{% endfor %}</ul></nav>
 {% block isi %}{% endblock %}
 {% endblock %}
```

**`backend/stock/templates/stock/botol_list.html`**: kolom gudang, HPP, harga, dan tautan hanya untuk owner.

```diff
diff --git a/backend/stock/templates/stock/botol_list.html b/backend/stock/templates/stock/botol_list.html
index 70bc9c3..756e13d 100644
--- a/backend/stock/templates/stock/botol_list.html
+++ b/backend/stock/templates/stock/botol_list.html
@@ -1,20 +1,22 @@
 {% extends "stock/base.html" %}{% load rupiah %}
 {% block isi %}
 <h2>Stok sekarang</h2>
-{% if low %}<h4>Bahan yang perlu ditambah</h4>
+{% if low and view.is_owner %}<h4>Bahan yang perlu ditambah</h4>
 <div class="overflow-auto"><table><thead><tr><th class="barang">Bahan</th><th class="angka">Stok</th><th class="angka">Minimum</th></tr></thead><tbody>
 {% for i in low %}<tr><td class="barang"><a href="{% url 'bahan_stok' i.pk %}">{{ i.name }}</a> {% if i.qty < 0 %}<mark class="bahaya">Minus</mark>{% else %}<mark>Menipis</mark>{% endif %}</td>
 <td class="angka">{{ i.qty|rupiah }} {{ i.unit }}</td><td class="angka">{{ i.min_qty|rupiah }} {{ i.unit }}</td></tr>{% endfor %}
 </tbody></table></div>{% endif %}
-<h4>Botol</h4>
+{% if not outlets and not view.is_owner %}<p>Belum ada outlet yang ditugaskan. Minta owner menambahkan outlet di halaman Staf.</p>
+{% else %}<h4>Botol</h4>
 {% if minus %}<p><mark class="bahaya">Angka minus berarti yang keluar lebih banyak dari yang tercatat masuk. Biasanya ada kiriman atau racikan yang belum dicatat.</mark></p>{% endif %}
-<p><small>Buka menunya untuk mengisi stok awal di gudang, atau angka di outlet untuk melihat riwayatnya.</small></p>
-<div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th><th class="angka">Gudang</th>{% for o in outlets %}<th class="angka">{{ o.name }}</th>{% endfor %}<th class="angka">HPP di gudang</th><th class="angka">Harga jual</th></tr></thead><tbody>
-{% for r in rows %}<tr><td class="barang"><a href="{% url 'botol' r.menu.pk %}">{{ r.menu.name }}</a>{% if not r.menu.is_active %} <mark class="info">Nonaktif</mark>{% elif not r.menu.track_stock %} <mark class="info">Tanpa stok</mark>{% endif %}{% if r.minus %} <mark class="bahaya">Minus</mark>{% endif %}{% if r.low %} <mark>Menipis</mark>{% endif %}</td>
-<td class="angka">{% include "stock/_jumlah.html" with i=r.gudang %}</td>
-{% for i in r.lokasi %}<td class="angka">{% if i %}<a href="{% url 'bahan_stok' i.pk %}">{% include "stock/_jumlah.html" %}</a>{% else %}0{% endif %}</td>{% endfor %}
-<td class="angka">{{ r.gudang.cost_label|default:"-" }}</td><td class="angka">{{ r.menu.price|rupiah }}</td></tr>
-{% empty %}<tr><td colspan="99">Belum ada menu yang pakai stok. Tambahkan dulu di Kelola, Produk.</td></tr>{% endfor %}
+{% if view.is_owner %}<p><small>Buka menunya untuk mengisi stok awal di gudang, atau angka di outlet untuk melihat riwayatnya.</small></p>{% endif %}
+<div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th>{% if view.is_owner %}<th class="angka">Gudang</th>{% endif %}{% for o in outlets %}<th class="angka">{{ o.name }}</th>{% endfor %}{% if view.is_owner %}<th class="angka">HPP di gudang</th><th class="angka">Harga jual</th>{% endif %}</tr></thead><tbody>
+{% for r in rows %}<tr><td class="barang">{% if view.is_owner %}<a href="{% url 'botol' r.menu.pk %}">{{ r.menu.name }}</a>{% else %}{{ r.menu.name }}{% endif %}{% if not r.menu.is_active %} <mark class="info">Nonaktif</mark>{% elif not r.menu.track_stock %} <mark class="info">Tanpa stok</mark>{% endif %}{% if r.minus %} <mark class="bahaya">Minus</mark>{% endif %}{% if r.low %} <mark>Menipis</mark>{% endif %}</td>
+{% if view.is_owner %}<td class="angka">{% include "stock/_jumlah.html" with i=r.gudang %}</td>{% endif %}
+{% for i in r.lokasi %}<td class="angka">{% if i and view.is_owner %}<a href="{% url 'bahan_stok' i.pk %}">{% include "stock/_jumlah.html" %}</a>{% else %}{% include "stock/_jumlah.html" %}{% endif %}</td>{% endfor %}
+{% if view.is_owner %}<td class="angka">{{ r.gudang.cost_label|default:"-" }}</td><td class="angka">{{ r.menu.price|rupiah }}</td>{% endif %}</tr>
+{% empty %}<tr><td colspan="99">Belum ada menu yang pakai stok.{% if view.is_owner %} Tambahkan dulu di Kelola, Produk.{% endif %}</td></tr>{% endfor %}
 </tbody></table></div>
-<p>Atur stok minimum: <a href="{% url 'minimum' %}">Gudang</a>{% for o in outlets %}, <a href="{% url 'minimum' o.pk %}">{{ o.name }}</a>{% endfor %}</p>
+{% if view.is_owner %}<p>Atur stok minimum: <a href="{% url 'minimum' %}">Gudang</a>{% for o in outlets %}, <a href="{% url 'minimum' o.pk %}">{{ o.name }}</a>{% endfor %}</p>{% endif %}
+{% endif %}
 {% endblock %}
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok tampil untuk manager.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index 3e37403..ac0a834 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -3,8 +3,8 @@
 <a href="{% url 'home' %}"{% if bagian == "home" %} aria-current="page"{% endif %}>Beranda</a>
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
-{% if request.user.role == "OWNER" %}
 <a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur catatan" %} aria-current="page"{% endif %}>Stok</a>
+{% if request.user.role == "OWNER" %}
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/conftest.py`**: fixture `manager_client`.

```diff
diff --git a/backend/tests/conftest.py b/backend/tests/conftest.py
index 2886159..400d41e 100644
--- a/backend/tests/conftest.py
+++ b/backend/tests/conftest.py
@@ -3,6 +3,7 @@ from django.utils import timezone
 
 from core.models import Device, Outlet, Tenant, User, token_hash
 from core.tenancy import tenant_context
+from tests.factories import make_staff
 
 
 @pytest.fixture
@@ -46,3 +47,10 @@ def owner(tctx):
 def owner_client(client, owner):
     client.force_login(owner)
     return client
+
+
+@pytest.fixture
+def manager_client(client, tctx, outlet):
+    """Manager Gerobak Sudirman. Client-nya sama dengan `owner_client`, jadi jangan dipakai bersamaan."""
+    client.force_login(make_staff(tctx, outlet, "Sari", User.Role.MANAGER))
+    return client
```

**`backend/tests/test_dashboard_crud.py`**: `/botol/` tidak lagi ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index d976992..b0908cf 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -66,7 +66,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
-                                  "/botol/", "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
+                                  "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
                                   "/pembelian/", "/pembelian/baru/", "/catatan/{id}/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
```

**`backend/tests/test_stock_pages.py`**: satu test baru, dan urutan tabnya.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 868f37d..74381b3 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -8,7 +8,7 @@ from django.urls import reverse
 from django.utils import timezone
 
 from catalog.models import Category, ModifierGroup, ModifierOption, Product
-from core.models import AuditLog, Outlet
+from core.models import AuditLog, Outlet, User
 from stock import ledger
 from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry
 from tests.factories import make_sale, make_shift
@@ -571,3 +571,24 @@ def test_riwayat_meringkas_penjualan_per_hari(owner_client, owner, es, outlet):
     assert isi[0] == "20/11/26 Penjualan sehari 0 0 -" and isi[3] == "19/11/26 Penjualan sehari -5 -40.000 -"
     assert [re.sub(r"^\S+ \S+ ", "", i) for i in (isi[1], isi[2], isi[4])] == [
         "Retur ke gudang -1 -8.000 Pak Owner", "Retur ke gudang -1 -8.000 Pak Owner", "Kirim ke outlet +20 +160.000 Pak Owner"]
+
+
+def test_manager_melihat_stok_outletnya_tanpa_harga_modal(manager_client, kopi, es, outlet):
+    lain = Outlet.objects.create(code="TKO01", name="Toko Kemang")
+    habis = Product.objects.create(category=es.category, name="Menu lama", price=9_000, is_active=False)
+    for tujuan, qty in ((None, 77), (outlet, 4), (lain, 66)):
+        ledger.receive(Item.bottle(es, tujuan).pk, Kind.SEND, qty, qty * 7_955)
+    ledger.receive(Item.bottle(habis, lain).pk, Kind.SEND, 5, 5)
+    Item.objects.filter(pk=Item.bottle(es, outlet).pk).update(min_qty=5)
+    html = manager_client.get(reverse("botol_list")).content.decode()
+    assert baris(manager_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Menipis 4"
+    isi = html.split("<main")[1]
+    assert "Gerobak Sudirman" in isi and re.findall("<a [^>]*>([^<]+)</a>", isi) == ["Stok sekarang"]
+    for rahasia in ("Toko Kemang", "Gudang", "77", "66", "7.955", "18.000", "HPP", "Kopi Menipis", "Menu lama"):
+        assert rahasia not in isi, rahasia
+    assert html.split("<main")[0].count(">Stok</a>") == 2
+    ledger.issue(Item.bottle(es).pk, Kind.USE, 99)  # stok gudang yang minus juga tidak bocor lewat tandanya
+    assert baris(manager_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Menipis 4"
+    User.objects.get(display_name="Sari").outlets.clear()
+    isi = teks(manager_client, reverse("botol_list"))
+    assert "Belum ada outlet yang ditugaskan" in isi and "Es Kopi Susu" not in isi
```

**`docs/DESAIN-TEKNIS.md`**: §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 62b639c..b9993cd 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -506,7 +506,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner |
 | `/resep/`, `/resep/<id produk>/` | Takaran sekali racik dan perkiraan HPP per menu; perubahannya masuk audit log; hanya owner |
 | `/racik/`, `/racik/baru/<id produk>/` | Racik satu menu menurut resep, hasil yang jadi, dan HPP per botol; hanya owner |
-| `/botol/`, `/botol/<id produk>/` | Stok sekarang: bahan yang menipis atau minus, lalu botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner |
+| `/botol/`, `/botol/<id produk>/` | Stok sekarang: bahan yang menipis atau minus, lalu botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner. Manager hanya melihat jumlah botol di outletnya, tanpa nilai rupiah |
 | `/botol/minimum/`, `/botol/minimum/<id outlet>/` | Stok minimum botol di gudang atau satu outlet; perubahannya masuk audit log; hanya owner |
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Manager Gerobak Sudirman membuka `/botol/` | `Es Kopi Susu 12`, tanpa kolom Gudang, HPP, dan Harga jual |
| Outlet lain punya botol | Tidak tampil, juga tanda minusnya |
| Manager membuka `/bahan/`, `/pembelian/`, `/resep/`, `/racik/`, `/kirim/` (salah) | 403 |
| Manager membuka riwayat botol outletnya (salah) | 403, karena berisi nilai rupiah |
| Owner membuka `/botol/` | Sama seperti sebelumnya |

## Kriteria selesai

- [ ] Test baru lulus, dan halaman stok selain `/botol/` tetap 403 untuk manager.
- [ ] Tidak ada angka rupiah di halaman manager.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
git status --porcelain
```

Hasil yang diharapkan: `185 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
