# T78: Owner melihat stok sekarang dan mengatur stok minimum botol

- Kotak: B
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: T77

## Tujuan

Menu Stok langsung membuka halaman Stok sekarang: bahan yang perlu ditambah, lalu botol di gudang dan tiap outlet. Stok minimum botol diatur per lokasi, dan riwayat botol meringkas penjualan per hari.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `backend/stock/views.py`: `BottleList`, `ItemStock`, `StockPage`
- `backend/stock/forms.py`: `RowsForm`

## Boleh diubah

- `backend/stock/views.py` (ubah)
- `backend/stock/forms.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/botol_list.html` (ubah)
- `backend/stock/templates/stock/_jumlah.html` (baru)
- `backend/stock/templates/stock/bahan_stok.html` (ubah)
- `backend/stock/templates/stock/kirim_form.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `/botol/minimum/` untuk gudang, `/botol/minimum/<id outlet>/` untuk satu outlet. Hanya owner. Perubahannya masuk audit log, satu baris per simpan.
- Kosong atau 0 berarti tidak ditandai. Menipis = stok 0 ke atas dan di bawah minimum. Stok minus hanya bertanda Minus.
- Bahan yang menipis atau minus tampil di atas daftar botol.
- `history(item)`: 100 baris terbaru. Penjualan dan void satu hari menjadi satu baris berisi jumlah dan nilainya.
- `AtPlace.outlet`: outlet dari alamat, atau `None` untuk gudang.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T78-stok-sekarang-dan-minimum.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/views.py`**: `BottleList`, `AtPlace`, `MinimumEdit`, dan `history`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 229095e..29289ef 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -3,7 +3,7 @@ from django import forms
 from django.contrib import messages
 from django.core.exceptions import ValidationError
 from django.db import transaction
-from django.db.models import F, Prefetch, Q, Sum
+from django.db.models import F, Max, Prefetch, Q, Sum
 from django.shortcuts import get_object_or_404, redirect
 from django.urls import reverse_lazy
 from django.utils.functional import cached_property
@@ -16,7 +16,7 @@ from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
 
 from . import ledger, warehouse
-from .forms import CookForm, MoveForm, PaidForm, RecipeForm
+from .forms import CookForm, MinimumForm, MoveForm, PaidForm, RecipeForm
 from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry, stocked_menus
 
 Kind = StockEntry.Kind
@@ -26,8 +26,8 @@ CANCEL_REFUSED = "Belum bisa dibatalkan, karena sisa stoknya menjadi terlalu bes
 class StockPage(OwnerRequired):
     """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
     tab = "bahan_list"
-    tabs = [("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"), ("racik_list", "Racik"),
-            ("botol_list", "Botol"), ("kirim_list", "Kirim")]
+    tabs = [("botol_list", "Stok sekarang"), ("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"),
+            ("racik_list", "Racik"), ("kirim_list", "Kirim")]
 
 
 class ItemList(StockPage, ListView):
@@ -48,9 +48,47 @@ class BottleList(StockPage, TemplateView):
 
     def get_context_data(self, **kwargs):
         items, outlets = {(i.product_id, i.outlet_id): i for i in Item.objects.exclude(product=None)}, bottle_outlets()
-        menus = stocked_menus(also=Item.objects.exclude(qty=0).values("product"))
-        rows = [(m, items.get((m.pk, None)), [items.get((m.pk, o.pk)) for o in outlets]) for m in menus]
-        return super().get_context_data(outlets=outlets, rows=rows, **kwargs)
+        rows = []
+        for menu in stocked_menus(also=Item.objects.exclude(qty=0).values("product")):
+            gudang, lokasi = items.get((menu.pk, None)), [items.get((menu.pk, o.pk)) for o in outlets]
+            known = [i for i in [gudang, *lokasi] if i]
+            rows.append({"menu": menu, "gudang": gudang, "lokasi": lokasi, "minus": any(i.qty < 0 for i in known),
+                         "low": any(0 <= i.qty < i.min_qty for i in known)})
+        low = Item.ingredients.filter(is_active=True, qty__lt=F("min_qty")).order_by("name")
+        return super().get_context_data(outlets=outlets, rows=rows, low=low, minus=any(row["minus"] for row in rows), **kwargs)
+
+
+class AtPlace:
+    """Form untuk satu lokasi. Tanpa ID outlet di alamatnya berarti gudang."""
+
+    @cached_property
+    def outlet(self):
+        return get_object_or_404(bottle_outlets(), pk=self.kwargs["pk"]) if "pk" in self.kwargs else None
+
+    @property
+    def place(self):
+        return self.outlet.name if self.outlet else "Gudang"
+
+    def get_form_kwargs(self):
+        return super().get_form_kwargs() | {"outlet": self.outlet}
+
+
+class MinimumEdit(AtPlace, StockPage, FormView):
+    template_name = "stock/kirim_form.html"
+    form_class = MinimumForm
+    tab = "botol_list"
+    success_url = reverse_lazy("botol_list")
+
+    def get_context_data(self, **kwargs):
+        return super().get_context_data(
+            title=f"Stok minimum {self.place}", judul="Minimum (botol)", kosong="Belum ada menu yang pakai stok.",
+            hint="Menu yang stoknya di bawah angka ini ditandai menipis. Kosongkan kalau tidak perlu ditandai.", **kwargs)
+
+    def form_valid(self, form):
+        changes = form.save()
+        if changes:
+            record(AuditLog.Action.UPDATE, self.outlet, f"Stok minimum {self.place}: {'; '.join(changes)}", actor=self.request.user)
+        return super().form_valid(form)
 
 
 class BottleOpen(StockPage, View):
@@ -70,15 +108,22 @@ class OpeningForm(forms.Form):
         self.fields["qty"].label = f"Jumlah ({item.unit})"
 
 
+def history(item):
+    """Riwayat terbaru dulu. Penjualan diringkas per hari, supaya kiriman dan catatan lain tidak tenggelam."""
+    # ponytail: 100 baris terakhir saja, tambah halaman kalau ada yang butuh lebih
+    rows = [(e.pk, e) for e in item.entries.filter(sale=None).select_related("actor").order_by("-pk")[:100]]
+    days = item.entries.exclude(sale=None).values("business_date").annotate(qty=Sum("qty"), value=Sum("value"), last=Max("pk"))
+    rows += [(day["last"], day) for day in days.order_by("-last")[:100]]
+    return [row for _, row in sorted(rows, key=lambda r: r[0], reverse=True)[:100]]
+
+
 class ItemStock(StockPage, TemplateView):
     template_name = "stock/bahan_stok.html"
 
     def get_context_data(self, pk, **kwargs):
         item = get_object_or_404(Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image"), pk=pk)
         self.tab = "botol_list" if item.product else "bahan_list"
-        # ponytail: 100 entri terakhir saja, tambah halaman kalau ada yang butuh lebih
-        entries = item.entries.select_related("actor").order_by("-pk")[:100]
-        return super().get_context_data(**{"item": item, "entries": entries, "can_open": ledger.can_open(item),
+        return super().get_context_data(**{"item": item, "entries": history(item), "can_open": ledger.can_open(item),
                                            "opening": ledger.live_opening(item), "form": OpeningForm(item=item)} | kwargs)
 
     def post(self, request, pk):
```

**`backend/stock/forms.py`**: `MinimumForm`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 95caf6a..0eb388f 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -106,6 +106,30 @@ class RecipeForm(RowsForm):
                           *(f"{item} {rupiah(values['qty'])} {item.unit}" for item, values in self.filled)])
 
 
+class MinimumForm(RowsForm):
+    empty = ""
+
+    def __init__(self, *args, outlet, **kwargs):
+        super().__init__(*args, **kwargs)
+        self.outlet = outlet
+        self.saved = {item.product_id: item.min_qty for item in Item.objects.exclude(product=None).filter(outlet=outlet)}
+        for menu in stocked_menus():
+            self.add_row(menu, menu.name, min=NumberField(label="Stok minimum", min_value=0, max_value=MAX_BOTTLES,
+                                                          initial=self.saved.get(menu.pk) or None))
+
+    def save(self):
+        """Simpan yang berubah saja. Mengembalikan teks perubahannya untuk audit log."""
+        wanted, changes = {menu: values["min"] for menu, values in self.filled}, []
+        for menu in self.things:
+            old, new = self.saved.get(menu.pk, 0), wanted.get(menu, 0)
+            if old != new:
+                item = Item.bottle(menu, self.outlet)
+                item.min_qty = new
+                item.save()
+                changes.append(f"{menu} {rupiah(old)} → {rupiah(new)}")
+        return changes
+
+
 class DocForm(RowsForm):
     """Dasar form catatan gudang. ID catatannya dibuat saat form dibuka, jadi tombol Simpan yang tertekan dua kali
     tetap menghasilkan satu catatan."""
```

**`backend/stock/urls.py`**: alamat stok minimum.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index 55e96d3..1975b64 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -21,6 +21,8 @@ urlpatterns = [
     path("racik/", views.CookList.as_view(), name="racik_list"),
     path("racik/baru/<uuid:pk>/", views.CookCreate.as_view(), name="racik_create"),
     path("botol/", views.BottleList.as_view(), name="botol_list"),
+    path("botol/minimum/", views.MinimumEdit.as_view(), name="minimum"),
+    path("botol/minimum/<uuid:pk>/", views.MinimumEdit.as_view(), name="minimum"),
     path("botol/<uuid:pk>/", views.BottleOpen.as_view(), name="botol"),
     path("kirim/", views.MoveList.as_view(), name="kirim_list"),
     path("kirim/baru/<uuid:pk>/", views.MoveCreate.as_view(), name="kirim_create"),
```

**`backend/stock/templates/stock/botol_list.html`**: bahan yang menipis, tanda Menipis, dan tautan stok minimum.

```diff
diff --git a/backend/stock/templates/stock/botol_list.html b/backend/stock/templates/stock/botol_list.html
index 2c71c7b..70bc9c3 100644
--- a/backend/stock/templates/stock/botol_list.html
+++ b/backend/stock/templates/stock/botol_list.html
@@ -1,12 +1,20 @@
 {% extends "stock/base.html" %}{% load rupiah %}
 {% block isi %}
-<h2>Stok botol</h2>
+<h2>Stok sekarang</h2>
+{% if low %}<h4>Bahan yang perlu ditambah</h4>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Bahan</th><th class="angka">Stok</th><th class="angka">Minimum</th></tr></thead><tbody>
+{% for i in low %}<tr><td class="barang"><a href="{% url 'bahan_stok' i.pk %}">{{ i.name }}</a> {% if i.qty < 0 %}<mark class="bahaya">Minus</mark>{% else %}<mark>Menipis</mark>{% endif %}</td>
+<td class="angka">{{ i.qty|rupiah }} {{ i.unit }}</td><td class="angka">{{ i.min_qty|rupiah }} {{ i.unit }}</td></tr>{% endfor %}
+</tbody></table></div>{% endif %}
+<h4>Botol</h4>
+{% if minus %}<p><mark class="bahaya">Angka minus berarti yang keluar lebih banyak dari yang tercatat masuk. Biasanya ada kiriman atau racikan yang belum dicatat.</mark></p>{% endif %}
 <p><small>Buka menunya untuk mengisi stok awal di gudang, atau angka di outlet untuk melihat riwayatnya.</small></p>
 <div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th><th class="angka">Gudang</th>{% for o in outlets %}<th class="angka">{{ o.name }}</th>{% endfor %}<th class="angka">HPP di gudang</th><th class="angka">Harga jual</th></tr></thead><tbody>
-{% for menu, gudang, lokasi in rows %}<tr><td class="barang"><a href="{% url 'botol' menu.pk %}">{{ menu.name }}</a>{% if not menu.is_active %} <mark class="info">Nonaktif</mark>{% elif not menu.track_stock %} <mark class="info">Tanpa stok</mark>{% endif %}{% if gudang.qty < 0 %} <mark class="bahaya">Minus</mark>{% endif %}</td>
-<td class="angka">{% if gudang.qty < 0 %}<mark class="bahaya">{{ gudang.qty|rupiah }}</mark>{% else %}{{ gudang.qty|default:0|rupiah }}{% endif %}</td>
-{% for i in lokasi %}<td class="angka">{% if i %}<a href="{% url 'bahan_stok' i.pk %}">{% if i.qty < 0 %}<mark class="bahaya">{{ i.qty|rupiah }}</mark>{% else %}{{ i.qty|rupiah }}{% endif %}</a>{% else %}0{% endif %}</td>{% endfor %}
-<td class="angka">{{ gudang.cost_label|default:"-" }}</td><td class="angka">{{ menu.price|rupiah }}</td></tr>
-{% empty %}<tr><td colspan="99">Belum ada menu. Tambahkan dulu di Kelola, Produk.</td></tr>{% endfor %}
+{% for r in rows %}<tr><td class="barang"><a href="{% url 'botol' r.menu.pk %}">{{ r.menu.name }}</a>{% if not r.menu.is_active %} <mark class="info">Nonaktif</mark>{% elif not r.menu.track_stock %} <mark class="info">Tanpa stok</mark>{% endif %}{% if r.minus %} <mark class="bahaya">Minus</mark>{% endif %}{% if r.low %} <mark>Menipis</mark>{% endif %}</td>
+<td class="angka">{% include "stock/_jumlah.html" with i=r.gudang %}</td>
+{% for i in r.lokasi %}<td class="angka">{% if i %}<a href="{% url 'bahan_stok' i.pk %}">{% include "stock/_jumlah.html" %}</a>{% else %}0{% endif %}</td>{% endfor %}
+<td class="angka">{{ r.gudang.cost_label|default:"-" }}</td><td class="angka">{{ r.menu.price|rupiah }}</td></tr>
+{% empty %}<tr><td colspan="99">Belum ada menu yang pakai stok. Tambahkan dulu di Kelola, Produk.</td></tr>{% endfor %}
 </tbody></table></div>
+<p>Atur stok minimum: <a href="{% url 'minimum' %}">Gudang</a>{% for o in outlets %}, <a href="{% url 'minimum' o.pk %}">{{ o.name }}</a>{% endfor %}</p>
 {% endblock %}
```

**`backend/stock/templates/stock/_jumlah.html`**: satu angka stok dengan tandanya.

```diff
diff --git a/backend/stock/templates/stock/_jumlah.html b/backend/stock/templates/stock/_jumlah.html
new file mode 100644
index 0000000..120f8dc
--- /dev/null
+++ b/backend/stock/templates/stock/_jumlah.html
@@ -0,0 +1 @@
+{% load rupiah %}{% if i.qty < 0 %}<mark class="bahaya">{{ i.qty|rupiah }}</mark>{% elif i.is_low %}<mark>{{ i.qty|rupiah }}</mark>{% else %}{{ i.qty|default:0|rupiah }}{% endif %}
\ No newline at end of file
```

**`backend/stock/templates/stock/bahan_stok.html`**: baris penjualan per hari.

```diff
diff --git a/backend/stock/templates/stock/bahan_stok.html b/backend/stock/templates/stock/bahan_stok.html
index b73471b..7c679d6 100644
--- a/backend/stock/templates/stock/bahan_stok.html
+++ b/backend/stock/templates/stock/bahan_stok.html
@@ -7,7 +7,7 @@
 <form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit" name="opening" value="1">Simpan stok awal</button></form>{% endif %}
 <h4>Riwayat stok</h4>
 <div class="overflow-auto"><table><thead><tr><th>Waktu (WIB)</th><th>Kejadian</th><th class="angka">Jumlah ({{ item.unit }})</th><th class="angka">Nilai</th><th>Oleh</th></tr></thead><tbody>
-{% for e in entries %}<tr><td>{{ e.at|date:"d/m/y H:i" }}</td><td>{% if e.doc_id %}<a href="{% url 'catatan' e.doc_id %}">{{ e.get_kind_display }}</a>{% else %}{{ e.get_kind_display }}{% endif %}</td>
+{% for e in entries %}<tr><td>{% if e.kind %}{{ e.at|date:"d/m/y H:i" }}{% else %}{{ e.business_date|date:"d/m/y" }}{% endif %}</td><td>{% if not e.kind %}Penjualan sehari{% elif e.doc_id %}<a href="{% url 'catatan' e.doc_id %}">{{ e.get_kind_display }}</a>{% else %}{{ e.get_kind_display }}{% endif %}</td>
 <td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty|rupiah }}</td><td class="angka">{% if e.value > 0 %}+{% endif %}{{ e.value|rupiah }}</td><td>{{ e.actor.display_name|default:"-" }}</td></tr>
 {% empty %}<tr><td colspan="5">Belum ada gerakan stok.</td></tr>{% endfor %}
 </tbody></table></div>
```

**`backend/stock/templates/stock/kirim_form.html`**: judul kolom dan petunjuk bisa diganti.

```diff
diff --git a/backend/stock/templates/stock/kirim_form.html b/backend/stock/templates/stock/kirim_form.html
index b27bd66..7dd9614 100644
--- a/backend/stock/templates/stock/kirim_form.html
+++ b/backend/stock/templates/stock/kirim_form.html
@@ -1,8 +1,9 @@
 {% extends "stock/base.html" %}
 {% block isi %}
 <h2>{{ title }}</h2>
+{% if hint %}<p><small>{{ hint }}</small></p>{% endif %}
 {% if form.rows %}<form method="post">{% csrf_token %}{% include "stock/_isian.html" %}
-{% include "stock/_baris.html" with judul="Jumlah" %}
+{% include "stock/_baris.html" with judul=judul|default:"Jumlah" %}
 <button type="submit">Simpan</button></form>
-{% else %}{{ form.non_field_errors }}<p>Tidak ada botol yang bisa dipindahkan.</p>{% endif %}
+{% else %}{{ form.non_field_errors }}<p>{{ kosong|default:"Tidak ada botol yang bisa dipindahkan." }}</p>{% endif %}
 {% endblock %}
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok menuju Stok sekarang.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index b6c5dea..3e37403 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -4,7 +4,7 @@
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 {% if request.user.role == "OWNER" %}
-<a href="{% url 'bahan_list' %}"{% if bagian in "bahan bahan_stok botol resep pembelian racik kirim retur catatan" %} aria-current="page"{% endif %}>Stok</a>
+<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur catatan" %} aria-current="page"{% endif %}>Stok</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/test_stock_pages.py`**: tiga test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 36e8cc1..868f37d 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -1,7 +1,7 @@
 """Halaman Stok di dashboard (docs/RENCANA-STOK-KEUANGAN.md bagian 4)."""
 import re
 import uuid
-from datetime import timedelta
+from datetime import date, timedelta
 
 import pytest
 from django.urls import reverse
@@ -11,6 +11,7 @@ from catalog.models import Category, ModifierGroup, ModifierOption, Product
 from core.models import AuditLog, Outlet
 from stock import ledger
 from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry
+from tests.factories import make_sale, make_shift
 
 Kind = StockEntry.Kind
 
@@ -122,7 +123,7 @@ def test_stok_botol_per_lokasi(owner_client, kopi, es, outlet):
     assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu 0 0 - 18.000"
     r = owner_client.get(reverse("botol", args=[es.pk]), follow=True)
     html = r.content.decode()
-    assert "<h2>Es Kopi Susu (Gudang)</h2>" in html and 'aria-current="page">Botol</a>' in html
+    assert "<h2>Es Kopi Susu (Gudang)</h2>" in html and 'aria-current="page">Stok sekarang</a>' in html
     owner_client.post(r.redirect_chain[0][0], {"opening": 1, "qty": 20, "value": "159.100"})
     ledger.issue(Item.bottle(es).pk, Kind.SEND, 12)
     ledger.receive(Item.bottle(es, outlet).pk, Kind.SEND, 12, 95_460)
@@ -525,3 +526,48 @@ def test_hpp_tidak_dikirim_ke_hp(client, auth, es):
     kiriman = client.get("/api/v1/sync/master?version=0", **auth).content.decode()
     assert "Es Kopi Susu" in kiriman and "Large" in kiriman
     assert not any(rahasia in kiriman for rahasia in ("1717", "7373", "cost", "track_stock"))
+
+
+def test_stok_minimum_botol_per_lokasi(owner_client, kopi, es, outlet):
+    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 20, 160_000)
+    ledger.receive(Item.bottle(es, outlet).pk, Kind.SEND, 4, 32_000)
+    alamat, isian = reverse("minimum", args=[outlet.pk]), f"min_{es.pk.hex}"
+    assert "Stok minimum Gerobak Sudirman" in teks(owner_client, alamat) and "Stok minimum Gudang" in teks(owner_client, reverse("minimum"))
+    assert owner_client.post(alamat, {isian: "5"}).url == reverse("botol_list")
+    assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Menipis 20 4 8.000 / pcs 18.000"
+    assert "<mark>4</mark>" in owner_client.get(reverse("botol_list")).content.decode()
+    assert AuditLog.objects.first().detail == "Stok minimum Gerobak Sudirman: Es Kopi Susu 0 → 5"
+    assert f'name="{isian}" value="5"' in owner_client.get(alamat).content.decode()
+    sebelum = AuditLog.objects.count()
+    owner_client.post(alamat, {isian: "5"})  # tidak ada yang berubah
+    assert AuditLog.objects.count() == sebelum
+    assert "min_" in owner_client.post(alamat, {isian: "-1"}).content.decode()  # ditolak, formnya tampil lagi
+    owner_client.post(alamat, {isian: ""})
+    botol = Item.bottle(es, outlet)
+    assert (botol.min_qty, botol.qty, botol.value, Item.bottle(es).min_qty) == (0, 4, 32_000, 0)
+
+
+def test_bahan_yang_menipis_tampil_di_stok_sekarang(owner_client, kopi):
+    Item.objects.create(name="Gula")
+    assert baris(owner_client, "Kopi", "botol_list") == "Kopi Menipis 0 g 500 g"
+    ledger.issue(kopi.pk, Kind.USE, 100)
+    assert baris(owner_client, "Kopi", "botol_list") == "Kopi Minus -100 g 500 g"
+    assert "Gula" not in owner_client.get(reverse("botol_list")).content.decode()
+    ledger.receive(kopi.pk, Kind.PURCHASE, 700, 126_000)
+    assert "Bahan yang perlu ditambah" not in owner_client.get(reverse("botol_list")).content.decode()
+
+
+def test_riwayat_meringkas_penjualan_per_hari(owner_client, owner, es, outlet):
+    botol = Item.bottle(es, outlet)
+    ledger.receive(botol.pk, Kind.SEND, 20, 160_000, actor=owner)
+    for hari, jumlah in ((date(2026, 11, 19), [2, 3]), (date(2026, 11, 20), [4])):
+        shift = make_shift(outlet, owner, day=hari)
+        for qty in jumlah:
+            terakhir = ledger.issue(botol.pk, Kind.SALE, qty, sale=make_sale(shift, 0), business_date=hari)
+        ledger.issue(botol.pk, Kind.RETURN, 1, actor=owner)
+    ledger.cancel(terakhir, sale=terakhir.sale, business_date=terakhir.business_date)  # void: hari itu menjadi 0
+    html = owner_client.get(reverse("bahan_stok", args=[botol.pk])).content.decode()
+    isi = [" ".join(re.sub("<[^>]+>", " ", tr).split()) for tr in re.findall(r"<tr><td>.*?</tr>", html, re.S)]
+    assert isi[0] == "20/11/26 Penjualan sehari 0 0 -" and isi[3] == "19/11/26 Penjualan sehari -5 -40.000 -"
+    assert [re.sub(r"^\S+ \S+ ", "", i) for i in (isi[1], isi[2], isi[4])] == [
+        "Retur ke gudang -1 -8.000 Pak Owner", "Retur ke gudang -1 -8.000 Pak Owner", "Kirim ke outlet +20 +160.000 Pak Owner"]
```

**`backend/tests/test_dashboard_crud.py`**: halaman khusus owner ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index ed2a559..d976992 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -66,7 +66,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
-                                  "/botol/", "/botol/{id}/", "/resep/", "/resep/{id}/",
+                                  "/botol/", "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
                                   "/pembelian/", "/pembelian/baru/", "/catatan/{id}/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 29d2e25..1d474e1 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -30,7 +30,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"),
+    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 4650932..967cee5 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -14,7 +14,7 @@ from stock.models import Item, Recipe, StockDoc
 from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
-              "member_list", "stamp", "bahan_list", "botol_list", "resep_list",
+              "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
               "pembelian_list", "pembelian_create", "racik_list", "kirim_list"]
 
 
@@ -60,7 +60,7 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
     for name in ("botol", "resep", "racik_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404, name
-    for name in ("kirim_create", "retur_create"):
+    for name in ("kirim_create", "retur_create", "minimum"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["outlet"].pk])).status_code == 404, name
         assert "RAHASIA" not in client.get(reverse(name, args=[two_tenants["a"]["objects"]["outlet"].pk])).content.decode()
     assert "RAHASIA" not in client.get(reverse("resep", args=[two_tenants["a"]["objects"]["produk"].pk])).content.decode()
```

**`docs/DESAIN-TEKNIS.md`**: §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 0db92aa..62b639c 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -501,12 +501,13 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/` | Ringkasan hari ini + status device |
 | `/laporan/…` | Penjualan (termasuk pajak terkumpul & omzet sebelum pajak), produk & modifier, kategori, metode bayar, staf, shift, void & diskon; ekspor `.xlsx` |
 | `/transaksi/`, `/transaksi/<id>/` | Cari no struk, filter, hanya yang perlu ditinjau; detail transaksi; void oleh owner (§7.5) |
-| `/bahan/`, `/bahan/<id>/stok/` | Stok bahan, stok awal, dan riwayatnya (§7.6); hanya owner |
+| `/bahan/`, `/bahan/<id>/stok/` | Stok bahan, stok awal, dan riwayatnya (§7.6). Penjualan di riwayat botol diringkas per hari; hanya owner |
 | `/pembelian/`, `/pembelian/baru/` | Pembelian bahan dan menu yang dibeli jadi, termasuk yang belum dibayar; hanya owner |
 | `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner |
 | `/resep/`, `/resep/<id produk>/` | Takaran sekali racik dan perkiraan HPP per menu; perubahannya masuk audit log; hanya owner |
 | `/racik/`, `/racik/baru/<id produk>/` | Racik satu menu menurut resep, hasil yang jadi, dan HPP per botol; hanya owner |
-| `/botol/`, `/botol/<id produk>/` | Stok botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner |
+| `/botol/`, `/botol/<id produk>/` | Stok sekarang: bahan yang menipis atau minus, lalu botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner |
+| `/botol/minimum/`, `/botol/minimum/<id outlet>/` | Stok minimum botol di gudang atau satu outlet; perubahannya masuk audit log; hanya owner |
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Minimum gerobak 10, stoknya 8 | `Es Kopi Susu` bertanda `Menipis`, dan angka 8 ditandai |
| Minimum dikosongkan lagi | Tandanya hilang, audit log mencatat `10 → 0` |
| Minimum `abc` atau -1 (salah) | Ditolak dengan pesan, tidak ada yang tersimpan |
| Kopi 100 g, minimum 5.000 g | Tampil di `Bahan yang perlu ditambah` |
| 3 transaksi hari ini berisi 5 botol, 1 di antaranya di-void (2 botol) | Riwayat menampilkan satu baris Penjualan, -3 |
| Manager membuka `/botol/minimum/` (salah) | 403 |

## Kriteria selesai

- [ ] Tiga test baru lulus.
- [ ] Tautan menu Stok membuka `/botol/`.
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
