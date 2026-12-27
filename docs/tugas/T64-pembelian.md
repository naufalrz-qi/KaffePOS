# T64: Owner mencatat pembelian

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: T63

## Tujuan

Owner mencatat pembelian beberapa barang sekaligus. Stok dan HPP langsung naik, pembelian yang belum dibayar ditandai, dan salah catat bisa dibatalkan.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/DESAIN-TEKNIS.md`: §7.6
- `backend/stock/warehouse.py`, `backend/stock/ledger.py`, dan `RowsForm` di `backend/stock/forms.py`

## Boleh diubah

- `backend/stock/warehouse.py` (ubah)
- `backend/stock/forms.py` (ubah)
- `backend/stock/models.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/pembelian_list.html` (baru)
- `backend/stock/templates/stock/pembelian_form.html` (baru)
- `backend/stock/templates/stock/catatan.html` (baru)
- `backend/stock/templates/stock/bahan_stok.html` (ubah)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Jumlah masuk = jumlah kemasan × isi per kemasan. Total harga untuk seluruh jumlah itu. Ketiganya wajib diisi bersama.
- Yang bisa dibeli: bahan aktif, dan menu aktif yang tidak punya resep. Menu masuk sebagai botol di gudang.
- Tanggal: hari ini sampai 90 hari yang lalu.
- `Sudah dibayar` dicentang berarti dibayar pada tanggal pembelian. Tanggal bayar bisa diubah di halaman catatan, antara tanggal pembelian dan hari ini, dan perubahannya masuk audit log.
- `DocCreate.post` memegang `StockBook.lock()` sebelum isian diperiksa. ID catatan dibuat saat form dibuka. Karena itu tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan, dan yang kedua mendapat pesan `Catatan ini sudah tersimpan sebelumnya.`
- Catatan tidak bisa diubah. Salah catat dibatalkan lewat `warehouse.cancel`, lalu dicatat ulang. Catatan yang batal tidak bisa dibayar. `DocDetail.post` memegang kunci yang sama sebelum catatannya dibaca, supaya berlaku juga saat dua orang menekan tombolnya bersamaan.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T64-pembelian.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/warehouse.py`**: `purchase`.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index 952e1c5..8827ef3 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -2,7 +2,20 @@
 from django.utils import timezone
 
 from . import ledger
-from .models import StockBook, StockDoc
+from .models import StockBook, StockDoc, StockEntry
+
+Kind = StockEntry.Kind
+
+
+def _origin(doc):
+    return {"doc": doc, "actor": doc.actor, "business_date": doc.business_date}
+
+
+def purchase(doc, lines):
+    """`lines`: (barang, jumlah, total harga)."""
+    doc.save(force_insert=True)
+    for item, qty, value in lines:
+        ledger.receive(item.pk, Kind.PURCHASE, qty, value, **_origin(doc))
 
 
 def cancel(doc, actor):
```

**`backend/stock/forms.py`**: `DocForm` (dasar semua catatan gudang), `PurchaseForm`, `PaidForm`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 04ec845..6a02a04 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -1,12 +1,23 @@
 """Form stok yang punya satu baris isian per barang."""
+import uuid
+from datetime import timedelta
+
 from django import forms
+from django.utils import timezone
 
+from catalog.models import Product
 from core.audit import rupiah
 from dashboard.forms import NumberField
 
-from .models import Item
+from . import warehouse
+from .models import Item, StockDoc
 
 MAX_BOTTLES = 10**5
+MAX_BACKDATE = 90  # hari
+
+
+def date_input():
+    return forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
 
 
 class RowsForm(forms.Form):
@@ -28,7 +39,7 @@ class RowsForm(forms.Form):
     @property
     def main(self):
         """Isian di atas daftar barang."""
-        return [self[name] for name in self.base_fields]
+        return [self[name] for name in self.fields if name in self.base_fields]
 
     @property
     def rows(self):
@@ -67,3 +78,59 @@ class RecipeForm(RowsForm):
         """Isi resep untuk audit log."""
         return ", ".join([f"{rupiah(self.cleaned_data['yield_qty'])} botol",
                           *(f"{item} {rupiah(values['qty'])} {item.unit}" for item, values in self.filled)])
+
+
+class DocForm(RowsForm):
+    """Dasar form catatan gudang. ID catatannya dibuat saat form dibuka, jadi tombol Simpan yang tertekan dua kali
+    tetap menghasilkan satu catatan."""
+    id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid7)
+    business_date = forms.DateField(label="Tanggal", initial=timezone.localdate, widget=date_input())
+    note = forms.CharField(label="Catatan", max_length=200, required=False)
+
+    def clean_business_date(self):
+        date, today = self.cleaned_data["business_date"], timezone.localdate()
+        if not today - timedelta(MAX_BACKDATE) <= date <= today:
+            raise forms.ValidationError(f"Isi hari ini, atau paling lama {MAX_BACKDATE} hari yang lalu.")
+        return date
+
+    def doc(self, actor):
+        data = self.cleaned_data
+        return StockDoc(id=data["id"], business_date=data["business_date"], note=data["note"], actor=actor)
+
+
+class PurchaseForm(DocForm):
+    empty = "Isi minimal satu barang yang dibeli."
+    supplier = forms.CharField(label="Beli di", max_length=60, required=False)
+    paid = forms.BooleanField(label="Sudah dibayar", required=False, initial=True)
+    field_order = ["id", "business_date", "supplier", "paid", "note"]
+
+    def __init__(self, *args, **kwargs):
+        super().__init__(*args, **kwargs)
+        menus = Product.objects.filter(is_active=True, recipe=None).defer("photo").order_by("name")  # dibeli jadi, tanpa racik
+        for thing in [*Item.ingredients.filter(is_active=True), *menus]:
+            unit = getattr(thing, "unit", Item.Unit.PCS)
+            self.add_row(thing, f"{thing} ({unit})" if isinstance(thing, Item) else f"{thing} (menu, {unit})",
+                         packs=NumberField(label="Jumlah kemasan", min_value=1, max_value=10**5),
+                         size=NumberField(label=f"Isi per kemasan ({unit})", min_value=1, max_value=10**6),
+                         value=NumberField(label="Total harga (Rp)", min_value=1, max_value=10**11))
+
+    def save(self, actor):
+        doc = self.doc(actor)
+        doc.kind, doc.supplier = StockDoc.Kind.PURCHASE, self.cleaned_data["supplier"]
+        doc.paid_on = doc.business_date if self.cleaned_data["paid"] else None
+        warehouse.purchase(doc, [(thing if isinstance(thing, Item) else Item.bottle(thing), row["packs"] * row["size"], row["value"])
+                                 for thing, row in self.filled])
+
+
+class PaidForm(forms.Form):
+    paid_on = forms.DateField(label="Dibayar tanggal", required=False, widget=date_input(), help_text="Kosongkan kalau belum dibayar.")
+
+    def __init__(self, *args, doc, **kwargs):
+        super().__init__(*args, initial={"paid_on": doc.paid_on}, **kwargs)
+        self.doc = doc
+
+    def clean_paid_on(self):
+        date = self.cleaned_data["paid_on"]
+        if date and not self.doc.business_date <= date <= timezone.localdate():
+            raise forms.ValidationError("Isi tanggal antara hari pembelian dan hari ini.")
+        return date
```

**`backend/stock/models.py`**: `StockEntry.price_label`.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index c2baa73..b5e2c6d 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -1,5 +1,6 @@
 """Barang dan buku stok (docs/DESAIN-TEKNIS.md §4 dan §7.6). Jumlah dan nilai hanya diubah lewat stock/ledger.py."""
 import uuid
+from decimal import Decimal
 
 from django.conf import settings
 from django.core.exceptions import ValidationError
@@ -150,6 +151,11 @@ class StockEntry(TenantScoped):
     class Meta:
         constraints = [models.UniqueConstraint(fields=["tenant", "ref"], name="uniq_stock_ref_per_tenant")]
 
+    @property
+    def price_label(self):
+        """Harga per satuan di kejadian ini. Hanya untuk entri yang jumlahnya bukan 0."""
+        return self.item.price_label(Decimal(self.value) / self.qty)
+
 
 class Recipe(TenantScoped):
     """Takaran sekali racik. Hanya acuan: racik yang sudah dicatat tidak berubah kalau resepnya diubah."""
```

**`backend/stock/views.py`**: `DocList`, `DocCreate`, `DocDetail`, dan halaman pembelian.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 3b4992d..1ccfb11 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -1,21 +1,21 @@
 """Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
 from django import forms
 from django.contrib import messages
-from django.db.models import Prefetch, Q
+from django.db.models import F, Prefetch, Q, Sum
 from django.shortcuts import get_object_or_404, redirect
 from django.urls import reverse_lazy
 from django.utils.functional import cached_property
 from django.views.generic import FormView, ListView, TemplateView, View
 
 from catalog.models import Product
-from core.audit import record
+from core.audit import form_changes, record
 from core.models import AuditLog, Outlet
 from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
 
-from . import ledger
-from .forms import RecipeForm
-from .models import Item, Recipe, RecipeLine, StockBook, StockEntry
+from . import ledger, warehouse
+from .forms import PaidForm, RecipeForm
+from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
 
@@ -23,7 +23,7 @@ Kind = StockEntry.Kind
 class StockPage(OwnerRequired):
     """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
     tab = "bahan_list"
-    tabs = [("bahan_list", "Bahan"), ("resep_list", "Resep"), ("botol_list", "Botol")]
+    tabs = [("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"), ("botol_list", "Botol")]
 
 
 class ItemList(StockPage, ListView):
@@ -156,3 +156,59 @@ class RecipeEdit(StockPage, FormView):
             RecipeLine.objects.create(recipe=recipe, item=item, qty=values["qty"])
         record(AuditLog.Action.UPDATE, self.product, f"Resep {self.product}: {form.summary()}", actor=self.request.user)
         return super().form_valid(form)
+
+
+def docs():
+    """Catatan gudang. `masuk` dan `nilai` = jumlah dan nilai barang yang masuk di catatan itu."""
+    incoming = Q(entries__kind=F("kind"), entries__qty__gt=0)
+    return StockDoc.objects.select_related("actor", "product", "outlet").defer("product__photo", "outlet__qris_image").annotate(
+        masuk=Sum("entries__qty", filter=incoming), nilai=Sum("entries__value", filter=incoming))
+
+
+class DocList(StockPage, ListView):
+    kinds = ()
+
+    def get_queryset(self):
+        # ponytail: 100 catatan terakhir saja, tambah halaman kalau ada yang butuh lebih
+        return docs().filter(kind__in=self.kinds).order_by("-business_date", "-at")[:100]
+
+
+class DocCreate(StockPage, FormView):
+    def post(self, request, *args, **kwargs):
+        StockBook.lock()  # sebelum isian diperiksa, supaya yang diperiksa masih benar saat ditulis
+        return super().post(request, *args, **kwargs)
+
+    def form_valid(self, form):
+        pk = form.cleaned_data["id"]
+        if StockDoc.objects.filter(pk=pk).exists():
+            messages.info(self.request, "Catatan ini sudah tersimpan sebelumnya. Kalau isinya salah, batalkan lalu catat ulang.")
+        else:
+            form.save(self.request.user)
+        return redirect("catatan", pk=pk)
+
+
+class DocDetail(StockPage, TemplateView):
+    template_name = "stock/catatan.html"
+    TABS = {StockDoc.Kind.PURCHASE: "pembelian_list"}
+
+    def get_context_data(self, pk, **kwargs):
+        doc = get_object_or_404(docs(), pk=pk)
+        self.tab = self.TABS[doc.kind]
+        entries = doc.entries.exclude(kind__in=ledger.DERIVED).select_related("item__product", "item__outlet").defer(
+            "item__product__photo", "item__outlet__qris_image").order_by("pk")
+        return super().get_context_data(**{"doc": doc, "entries": entries, "form": PaidForm(doc=doc)} | kwargs)
+
+    def post(self, request, pk):
+        StockBook.lock()  # sebelum catatannya dibaca, supaya yang baru saja dibatalkan orang lain tidak ikut terbayar
+        doc = get_object_or_404(StockDoc, pk=pk)
+        if "cancel" in request.POST:
+            warehouse.cancel(doc, request.user)
+        elif "pay" in request.POST and doc.kind == StockDoc.Kind.PURCHASE and not doc.cancelled_at:
+            form = PaidForm(request.POST, doc=doc)
+            if not form.is_valid():
+                return self.render_to_response(self.get_context_data(pk=pk, form=form))
+            if form.has_changed():
+                StockDoc.objects.filter(pk=pk).update(paid_on=form.cleaned_data["paid_on"])
+                record(AuditLog.Action.UPDATE, doc, f"Pembelian {doc.business_date:%d/%m/%Y} {doc.supplier}".strip() + f" — {form_changes(form)}",
+                       actor=request.user)
+        return redirect("catatan", pk=pk)
```

**`backend/stock/urls.py`**: alamat baru.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index 46e9435..c0626cc 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -3,11 +3,19 @@ from django.urls import path
 from dashboard.crud import crud
 
 from . import views
-from .models import Item
+from .forms import PurchaseForm
+from .models import Item, StockDoc
+
+Kind = StockDoc.Kind
 
 urlpatterns = [
     path("bahan/", views.ItemList.as_view(), name="bahan_list"),
     path("bahan/<uuid:pk>/stok/", views.ItemStock.as_view(), name="bahan_stok"),
+    path("pembelian/", views.DocList.as_view(kinds=[Kind.PURCHASE], tab="pembelian_list", template_name="stock/pembelian_list.html"),
+         name="pembelian_list"),
+    path("pembelian/baru/", views.DocCreate.as_view(form_class=PurchaseForm, tab="pembelian_list", template_name="stock/pembelian_form.html"),
+         name="pembelian_create"),
+    path("catatan/<uuid:pk>/", views.DocDetail.as_view(), name="catatan"),
     path("resep/", views.RecipeList.as_view(), name="resep_list"),
     path("resep/<uuid:pk>/", views.RecipeEdit.as_view(), name="resep"),
     path("botol/", views.BottleList.as_view(), name="botol_list"),
```

**`backend/stock/templates/stock/pembelian_list.html`**: daftar pembelian.

```diff
diff --git a/backend/stock/templates/stock/pembelian_list.html b/backend/stock/templates/stock/pembelian_list.html
new file mode 100644
index 0000000..0dcb2c9
--- /dev/null
+++ b/backend/stock/templates/stock/pembelian_list.html
@@ -0,0 +1,10 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Pembelian</h2>
+<p><a href="{% url 'pembelian_create' %}" role="button">Catat pembelian</a></p>
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th>Beli di</th><th class="angka">Total</th></tr></thead><tbody>
+{% for d in object_list %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td>
+<td>{{ d.supplier|default:"-" }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% elif not d.paid_on %} <mark>Belum dibayar</mark>{% endif %}</td><td class="angka">{{ d.nilai|rupiah }}</td></tr>
+{% empty %}<tr><td colspan="3">Belum ada pembelian.</td></tr>{% endfor %}
+</tbody></table></div>
+{% endblock %}
```

**`backend/stock/templates/stock/pembelian_form.html`**: form pembelian.

```diff
diff --git a/backend/stock/templates/stock/pembelian_form.html b/backend/stock/templates/stock/pembelian_form.html
new file mode 100644
index 0000000..0fc5eef
--- /dev/null
+++ b/backend/stock/templates/stock/pembelian_form.html
@@ -0,0 +1,11 @@
+{% extends "stock/base.html" %}
+{% block isi %}
+<h2>Catat pembelian</h2>
+<form method="post">{% csrf_token %}{% include "stock/_isian.html" %}
+<h4>Yang dibeli</h4>
+<p><small>Buka hanya barang yang dibeli. Contoh: 3 karung isi 1.000 g seharga Rp540.000 diisi 3, 1.000, dan 540.000.</small></p>
+{% for label, isian in form.rows %}<details{% for f in isian %}{% if f.value %} open{% endif %}{% endfor %}><summary>{{ label }}</summary>
+<div class="isian">{% for f in isian %}<label>{{ f.label }}{{ f }}{{ f.errors }}</label>{% endfor %}</div></details>
+{% empty %}<p>Belum ada bahan. <a href="{% url 'bahan_create' %}">Tambah bahan</a> dulu.</p>{% endfor %}
+<button type="submit">Simpan pembelian</button></form>
+{% endblock %}
```

**`backend/stock/templates/stock/catatan.html`**: isi satu catatan, pembayaran, dan tombol batal.

```diff
diff --git a/backend/stock/templates/stock/catatan.html b/backend/stock/templates/stock/catatan.html
new file mode 100644
index 0000000..c7cd818
--- /dev/null
+++ b/backend/stock/templates/stock/catatan.html
@@ -0,0 +1,20 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>{{ doc.get_kind_display }} {{ doc.business_date|date:"d/m/Y" }}</h2>
+{% if doc.cancelled_at %}<p><mark class="info">Dibatalkan {{ doc.cancelled_at|date:"d/m/Y H:i" }}</mark></p>{% endif %}
+<p>
+{% if doc.kind == "PURCHASE" %}Total: <strong>{{ doc.nilai|rupiah }}</strong><br>{% endif %}
+{% if doc.supplier %}Beli di: <strong>{{ doc.supplier }}</strong><br>{% endif %}
+{% if doc.note %}Catatan: <strong>{{ doc.note }}</strong><br>{% endif %}
+Dicatat oleh {{ doc.actor.display_name }}, {{ doc.at|date:"d/m/Y H:i" }}
+</p>
+<div class="overflow-auto"><table><thead><tr><th>Barang</th><th class="angka">Jumlah</th><th class="angka">Nilai</th><th class="angka">Per satuan</th></tr></thead><tbody>
+{% for e in entries %}<tr><td><a href="{% url 'bahan_stok' e.item_id %}">{{ e.item }}</a>{% if e.item.qty < 0 %} <mark class="bahaya">Stok minus</mark>{% endif %}</td>
+<td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty|rupiah }} {{ e.item.unit }}</td><td class="angka">{% if e.value > 0 %}+{% endif %}{{ e.value|rupiah }}</td><td class="angka">{{ e.price_label }}</td></tr>{% endfor %}
+</tbody></table></div>
+{% if not doc.cancelled_at %}
+{% if doc.kind == "PURCHASE" %}<form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit" name="pay" value="1">Simpan pembayaran</button></form>{% endif %}
+<p><small>Salah catat? Batalkan, lalu catat ulang. Kalau barangnya sudah dipakai di catatan lain, catatan itu perlu dibatalkan dan dicatat ulang juga supaya HPP-nya ikut benar.</small></p>
+<form method="post" onsubmit="return confirm('Batalkan catatan ini? Stoknya kembali seperti sebelum dicatat.')">{% csrf_token %}<button name="cancel" value="1" class="secondary">Batalkan catatan</button></form>
+{% endif %}
+{% endblock %}
```

**`backend/stock/templates/stock/bahan_stok.html`**: riwayat menaut ke catatannya.

```diff
diff --git a/backend/stock/templates/stock/bahan_stok.html b/backend/stock/templates/stock/bahan_stok.html
index 3420179..b73471b 100644
--- a/backend/stock/templates/stock/bahan_stok.html
+++ b/backend/stock/templates/stock/bahan_stok.html
@@ -7,7 +7,7 @@
 <form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit" name="opening" value="1">Simpan stok awal</button></form>{% endif %}
 <h4>Riwayat stok</h4>
 <div class="overflow-auto"><table><thead><tr><th>Waktu (WIB)</th><th>Kejadian</th><th class="angka">Jumlah ({{ item.unit }})</th><th class="angka">Nilai</th><th>Oleh</th></tr></thead><tbody>
-{% for e in entries %}<tr><td>{{ e.at|date:"d/m/y H:i" }}</td><td>{{ e.get_kind_display }}</td>
+{% for e in entries %}<tr><td>{{ e.at|date:"d/m/y H:i" }}</td><td>{% if e.doc_id %}<a href="{% url 'catatan' e.doc_id %}">{{ e.get_kind_display }}</a>{% else %}{{ e.get_kind_display }}{% endif %}</td>
 <td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty|rupiah }}</td><td class="angka">{% if e.value > 0 %}+{% endif %}{{ e.value|rupiah }}</td><td>{{ e.actor.display_name|default:"-" }}</td></tr>
 {% empty %}<tr><td colspan="5">Belum ada gerakan stok.</td></tr>{% endfor %}
 </tbody></table></div>
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: daftar barang yang bisa dibuka dan ditutup.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index c150562..3830418 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -60,6 +60,7 @@
   form[method=post] { max-width: 640px }
   button[type=submit], details summary[role=button] { width: fit-content } form { margin-bottom: 16px } .grid > form { margin-bottom: 0 }
   [role=search] > [type=search] { border-radius: 999px 0 0 999px !important }
+  form details { margin: 0; border-bottom: 1px solid #cbd5e1 } form details > summary { padding: 12px 0; line-height: 1.5 } form details:last-of-type { margin-bottom: 24px } form details .isian { align-items: flex-start }
   .helptext { margin-bottom: 6px; color: #475569; font-size: .875rem }
   .errorlist { margin-bottom: 6px; padding: 0; color: #991b1b } .errorlist li { color: inherit; list-style: none }
   [type=checkbox] { flex: none; width: 24px; height: 24px; margin: 0; border-radius: 6px }
```

**`backend/tests/test_stock_pages.py`**: test pembelian.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 4816ad3..9ca9ab2 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -1,13 +1,16 @@
 """Halaman Stok di dashboard (docs/RENCANA-STOK-KEUANGAN.md bagian 4)."""
 import re
+import uuid
+from datetime import timedelta
 
 import pytest
 from django.urls import reverse
+from django.utils import timezone
 
 from catalog.models import Category, Product
 from core.models import AuditLog
 from stock import ledger
-from stock.models import Item, Recipe, StockEntry
+from stock.models import Item, Recipe, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
 
@@ -175,3 +178,92 @@ def test_resep_salah_ditolak(owner_client, dapur, es):
         r = owner_client.post(url, isi)
         assert r.status_code == 200 and pesan in r.content.decode()
     assert not Recipe.objects.exists()
+
+
+def teks(client, url):
+    """Isi halaman tanpa menu dan tanpa tag."""
+    return " ".join(re.sub(r"<[^>]+>", " ", client.get(url).content.decode().split("<main")[1]).split())
+
+
+def beli(*isian, **lain):
+    """Isian form pembelian. `isian`: (barang, jumlah kemasan, isi per kemasan, total harga)."""
+    data = {"id": uuid.uuid4(), "business_date": timezone.localdate(), "paid": "on"} | lain
+    for barang, *angka in isian:
+        data |= {f"{nama}_{barang.pk.hex}": n for nama, n in zip(("packs", "size", "value"), angka)}
+    return data
+
+
+def test_pembelian_menambah_stok_dan_hpp(owner_client, owner, kopi):
+    susu = Item.objects.create(name="Susu", unit="ml")
+    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
+    kemarin = timezone.localdate() - timedelta(1)
+    data = beli((kopi, 3, "1.000", "630.000"), (susu, 2, 12_000, 432_000), supplier="Toko Biji", note="Nota 17", business_date=kemarin)
+    r = owner_client.post(reverse("pembelian_create"), data)
+    doc = StockDoc.objects.get()
+    assert r.url == reverse("catatan", args=[doc.pk]) and (doc.pk, doc.paid_on, doc.actor) == (data["id"], kemarin, owner)
+    kopi.refresh_from_db()
+    assert (kopi.qty, kopi.value, kopi.unit_cost) == (4000, 810_000, 202.5)
+    assert set(doc.entries.values_list("business_date", "actor")) == {(kemarin, owner.pk)}
+    isi = teks(owner_client, r.url)
+    assert "Total: 1.062.000 Beli di: Toko Biji Catatan: Nota 17 Dicatat oleh Pak Owner" in isi
+    assert "Kopi +3.000 g +630.000 210.000 / kg Susu +24.000 ml +432.000 18.000 / liter" in isi
+    assert baris(owner_client, "Toko Biji", "pembelian_list") == f"{kemarin:%d/%m/%Y} Toko Biji 1.062.000"
+    assert f'href="{r.url}">Pembelian</a>' in owner_client.get(reverse("bahan_stok", args=[kopi.pk])).content.decode()
+    r = owner_client.post(reverse("pembelian_create"), data, follow=True)  # tombol tertekan dua kali
+    assert "sudah tersimpan sebelumnya" in r.content.decode() and StockDoc.objects.count() == 1 and kopi.entries.count() == 2
+
+
+def test_pembelian_yang_belum_dibayar(owner_client, kopi):
+    data = beli((kopi, 1, 1000, 180_000), supplier="Toko Biji")
+    del data["paid"]
+    url = owner_client.post(reverse("pembelian_create"), data).url
+    assert "Belum dibayar" in baris(owner_client, "Toko Biji", "pembelian_list")
+    hari = timezone.localdate()
+    r = owner_client.post(url, {"pay": 1, "paid_on": hari + timedelta(1)})
+    assert r.status_code == 200 and "Isi tanggal antara hari pembelian dan hari ini." in r.content.decode()
+    owner_client.post(url, {"pay": 1, "paid_on": hari})
+    assert StockDoc.objects.get().paid_on == hari and "Belum dibayar" not in baris(owner_client, "Toko Biji", "pembelian_list")
+    log = AuditLog.objects.get()
+    assert log.detail == f"Pembelian {hari:%d/%m/%Y} Toko Biji — Dibayar tanggal: - → {hari}"
+    owner_client.post(url, {"pay": 1, "paid_on": hari})
+    assert AuditLog.objects.count() == 1  # tidak ada yang berubah
+    owner_client.post(url, {"pay": 1, "paid_on": ""})
+    assert StockDoc.objects.get().paid_on is None
+
+
+def test_pembelian_dibatalkan(owner_client, kopi):
+    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
+    url = owner_client.post(reverse("pembelian_create"), beli((kopi, 1, 1000, 1_800_000), supplier="Toko Biji")).url
+    for _ in range(2):
+        owner_client.post(url, {"cancel": 1})
+    kopi.refresh_from_db()
+    assert (kopi.qty, kopi.value, kopi.unit_cost) == (1000, 180_000, 180) and kopi.entries.count() == 3
+    isi = teks(owner_client, url)
+    assert "Dibatalkan" in isi and "Batalkan catatan" not in isi and "Simpan pembayaran" not in isi and "Kopi +1.000 g" in isi
+    assert "Dibatalkan" in baris(owner_client, "Toko Biji", "pembelian_list")
+    owner_client.post(url, {"pay": 1, "paid_on": ""})
+    assert StockDoc.objects.get().paid_on  # catatan yang batal tidak bisa diubah lagi
+
+
+def test_menu_yang_dibeli_jadi(owner_client, dapur, es):
+    air = Product.objects.create(category=es.category, name="Air Mineral", price=5000)
+    owner_client.post(reverse("resep", args=[es.pk]), dapur | {"yield_qty": 20})
+    Item.objects.create(name="Sirup lama", is_active=False)
+    html = owner_client.get(reverse("pembelian_create")).content.decode()
+    assert "Air Mineral (menu, pcs)" in html and "Kopi (g)" in html and "Es Kopi Susu" not in html and "Sirup lama" not in html
+    url = owner_client.post(reverse("pembelian_create"), beli((air, 2, 24, 96_000))).url
+    assert "Air Mineral (Gudang) +48 pcs +96.000 2.000 / pcs" in teks(owner_client, url)
+    assert baris(owner_client, "Air Mineral", "botol_list") == "Air Mineral 48 2.000 / pcs 5.000"
+
+
+@pytest.mark.parametrize("isian, lain, pesan", [
+    ((), {}, "Isi minimal satu barang yang dibeli."), ((3, 1000, ""), {}, "Isi juga yang ini, atau kosongkan semuanya."),
+    ((0, 1000, 180_000), {}, "lebih besar"), ((1, "1.5", 180_000), {}, "Isi dengan bilangan bulat"), ((1, 1000, 10**12), {}, "lebih kecil"),
+    ((1, 1000, 180_000), {"business_date": timezone.localdate() + timedelta(1)}, "paling lama 90 hari yang lalu"),
+    ((1, 1000, 180_000), {"business_date": timezone.localdate() - timedelta(91)}, "paling lama 90 hari yang lalu"),
+    ((1, 1000, 180_000), {"business_date": "0001-01-01"}, "paling lama 90 hari yang lalu"), ((1, 1000, 180_000), {"id": "bukan-id"}, "UUID"),
+    ((1, 1000, 180_000), {"supplier": "x" * 61}, "paling banyak 60 karakter")])
+def test_pembelian_salah_ditolak(owner_client, kopi, isian, lain, pesan):
+    r = owner_client.post(reverse("pembelian_create"), beli(*([(kopi, *isian)] if isian else []), **lain))
+    assert r.status_code == 200 and pesan in r.content.decode() and 'class="errorlist' in r.content.decode()
+    assert not StockDoc.objects.exists() and not kopi.entries.exists()
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 32b3e56..651aafc 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -66,7 +66,8 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
-                                  "/botol/", "/botol/{id}/", "/resep/", "/resep/{id}/"]
+                                  "/botol/", "/botol/{id}/", "/resep/", "/resep/{id}/",
+                                  "/pembelian/", "/pembelian/baru/", "/catatan/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
     manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index bd39d7c..c879ed7 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -30,7 +30,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("resep_list", "Stok"),
+    ("botol_list", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -68,7 +68,7 @@ def kolom_angka(html):
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
     ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}),
-    ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
+    ("pembelian_list", {"Total"}), ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
     ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
 def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halaman, angka):
     kopi = Category.objects.create(name="Kopi", sort=1000)
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 61d5138..528d69b 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -10,11 +10,12 @@ from core.models import AuditLog, Device, Outlet, Tenant, User, token_hash
 from core.pins import check_pin
 from core.tenancy import tenant_context
 from loyalty.models import Member, StampRule
-from stock.models import Item
+from stock.models import Item, StockDoc
 from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
-              "member_list", "stamp", "bahan_list", "botol_list", "resep_list"]
+              "member_list", "stamp", "bahan_list", "botol_list", "resep_list",
+              "pembelian_list", "pembelian_create"]
 
 
 @pytest.fixture
@@ -61,6 +62,15 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert "RAHASIA" not in client.get(reverse("resep", args=[two_tenants["a"]["objects"]["produk"].pk])).content.decode()
 
 
+def test_catatan_gudang_usaha_lain_tidak_bisa_dibuka(client, two_tenants):
+    with tenant_context(two_tenants["b"]["device"].tenant_id):
+        doc = StockDoc.objects.create(kind="PURCHASE", business_date=timezone.localdate(), supplier="RAHASIA Toko")
+    client.force_login(two_tenants["owner_a"])
+    assert "RAHASIA" not in client.get(reverse("pembelian_list")).content.decode()
+    url = reverse("catatan", args=[doc.pk])
+    assert client.get(url).status_code == client.post(url, {"cancel": 1}).status_code == 404
+
+
 def test_api_snapshot_never_contains_other_tenant(client, two_tenants):
     device = two_tenants["a"]["device"]
     device.token_hash, device.activated_at = token_hash("token-a"), timezone.now()
```

**`docs/DESAIN-TEKNIS.md`**: §7.6 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index ca004eb..a0c63ff 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -477,6 +477,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Batal**: entri kebalikan dengan nilai yang sama. Lalu `qty`, `value`, dan `unit_cost` dihitung ulang dari semua entri yang masih berlaku, menurut urutannya, seolah-olah entri yang dibatalkan tidak pernah ada. Entri lama tidak diubah, jadi bedanya menjadi COST_FIX. Entri CANCEL dan COST_FIX sendiri tidak bisa dibatalkan. Karena itu nilai stok tidak pernah melebihi total harga barang masuk yang masih berlaku.
 - **Botol jadi** memakai tabel dan rumus yang sama dengan bahan, satu baris per menu dan lokasi. Karena itu HPP botol bisa berbeda di tiap lokasi.
 - **Catatan gudang** (`StockDoc`, kode: `stock/warehouse.py`) mengumpulkan beberapa entri dari satu kejadian. Racik, kirim, dan retur hanya memindahkan nilai: jumlah `value` entrinya selalu 0. Membatalkan catatan membatalkan semua entrinya.
+- ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
@@ -491,6 +492,8 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/laporan/…` | Penjualan (termasuk pajak terkumpul & omzet sebelum pajak), produk & modifier, kategori, metode bayar, staf, shift, void & diskon; ekspor `.xlsx` |
 | `/transaksi/`, `/transaksi/<id>/` | Cari no struk, filter, hanya yang perlu ditinjau; detail transaksi; void oleh owner (§7.5) |
 | `/bahan/`, `/bahan/<id>/stok/` | Stok bahan, stok awal, dan riwayatnya (§7.6); hanya owner |
+| `/pembelian/`, `/pembelian/baru/` | Pembelian bahan dan menu yang dibeli jadi, termasuk yang belum dibayar; hanya owner |
+| `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner |
 | `/resep/`, `/resep/<id produk>/` | Takaran sekali racik dan perkiraan HPP per menu; perubahannya masuk audit log; hanya owner |
 | `/botol/`, `/botol/<id produk>/` | Stok botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Stok 1.000 g @180, beli 3 × 1.000 g seharga 630.000 | Stok 4.000 g bernilai 810.000, HPP 202,5 |
| Isian yang sama dikirim dua kali | Satu catatan |
| Tidak dicentang `Sudah dibayar` | Tanda `Belum dibayar` di daftar |
| Pembelian dibatalkan | Stok, nilai, dan HPP kembali seperti sebelum dicatat |
| Total harga dikosongkan (salah) | Ditolak: `Isi juga yang ini, atau kosongkan semuanya.` |
| Tanggal besok, 91 hari lalu, atau `0001-01-01` (salah) | Ditolak: `Isi hari ini, atau paling lama 90 hari yang lalu.` |
| Membuka catatan usaha lain (salah) | 404 |

## Kriteria selesai

- [ ] Isian yang ditolak tidak menyimpan catatan maupun entri.
- [ ] Entri memakai tanggal dan pencatat dari catatannya.
- [ ] Tidak ada migration.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `141 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
