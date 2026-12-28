# T92: Nilai stok di akhir satu tanggal

- Kotak: C
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: T91

## Tujuan

Owner tahu berapa uang yang tertahan dalam bentuk bahan dan botol, di akhir tanggal mana pun: per bahan, dan per menu di setiap lokasi.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `docs/DESAIN-TEKNIS.md`: §7.6 dan §7.7
- `backend/stock/ledger.py`: `cancel()`
- `backend/stock/models.py`: `StockEntry` dan `StockDoc`

## Boleh diubah

- `backend/stock/reports.py` (baru)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/laporan_nilai.html` (baru)
- `backend/reports/filters.py` (ubah)
- `backend/reports/views.py` (ubah)
- `backend/finance/forms.py` (ubah)
- `backend/finance/views.py` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_stock_reports.py` (baru)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alamat: `/stok/laporan/`. Hanya owner. Tab Laporan tidak tampil untuk manager.
- Nilai di akhir satu tanggal = jumlah `value` di buku stok sampai tanggal bisnis itu, tanpa yang dibatalkan. Aturannya ada di satu tempat, `live()`:
  - isi catatan gudang yang dibatalkan dan entri pembatalnya dibuang, tetapi COST_FIX-nya tetap dihitung, sama dengan laba rugi;
  - stok awal yang dibatalkan dari halaman barangnya juga dibuang, beserta pembatalnya;
  - penjualan yang di-void tidak perlu dibuang, karena pembatalnya bertanggal sama.
- Nilai di hari ini selalu sama dengan jumlah nilai stok di halaman Stok sekarang dan Bahan.
- Memilih satu outlet hanya menampilkan botol di outlet itu. Outlet nonaktif tampil hanya kalau masih ada stoknya.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T92-nilai-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/reports.py`**: `live()`, dasar semua laporan stok, dan `worth()`.

```diff
diff --git a/backend/stock/reports.py b/backend/stock/reports.py
new file mode 100644
index 0000000..3a23d75
--- /dev/null
+++ b/backend/stock/reports.py
@@ -0,0 +1,60 @@
+"""Laporan stok (docs/DESAIN-TEKNIS.md §7.8), dihitung langsung dari buku stok. Tanggalnya selalu tanggal bisnis."""
+from decimal import Decimal
+
+from django.db.models import Q, Sum
+
+from .models import Item, StockEntry
+
+Kind = StockEntry.Kind
+GONE = Q(doc__cancelled_at__isnull=False) & ~Q(kind=Kind.COST_FIX)  # isi catatan yang dibatalkan, beserta entri pembatalnya
+
+
+def cancelled_openings():
+    """ID stok awal yang dibatalkan dari halaman barangnya. Stok awal dari hitung stok ikut catatannya."""
+    refs = StockEntry.objects.filter(kind=Kind.CANCEL, doc=None, sale=None).values_list("ref", flat=True)
+    return [int(ref.removeprefix("CANCEL:")) for ref in refs]
+
+
+def live():
+    """Buku stok seolah-olah yang dibatalkan tidak pernah ada, sama dengan cara laba rugi menghitungnya. Penjualan yang di-void tetap di sini,
+    karena entri batalnya bertanggal sama dan saling meniadakan. Jumlah semuanya selalu sama dengan stok sekarang."""
+    return StockEntry.objects.exclude(GONE).exclude(kind=Kind.CANCEL, doc=None, sale=None).exclude(pk__in=cancelled_openings())
+
+
+def at(outlets, general):
+    """Barang di `outlets`, dan yang di gudang kalau `general`."""
+    found = Q(item__outlet__in=[outlet.pk for outlet in outlets])
+    return found | Q(item__outlet=None) if general else found
+
+
+def balances(outlets, day, general):
+    """[(barang, stok, nilai)] di akhir `day`. Yang stok dan nilainya nol tidak ikut."""
+    sums = live().filter(at(outlets, general), business_date__lte=day).order_by().values_list("item").annotate(qty=Sum("qty"), value=Sum("value"))
+    items = {item.pk: item for item in Item.objects.select_related("product").defer("product__photo")}
+    return [(items[pk], qty, value) for pk, qty, value in sums if qty or value]
+
+
+def price(item, qty, value):
+    """Harga rata-rata per satuan yang biasa dipakai saat belanja, atau '-' kalau stoknya nol."""
+    return item.price_label(Decimal(value) / qty) if qty else "-"
+
+
+def worth(outlets, dari, sampai, general):
+    """Nilai stok di akhir `sampai`: per bahan, dan per menu di setiap lokasi."""
+    goods, menus = [], {}
+    for item, qty, value in balances(outlets, sampai, general):
+        cell = {"item": item, "name": item.product or item.name, "qty": qty, "value": value, "price": price(item, qty, value)}
+        if item.product is None:
+            goods.append(cell)
+        else:
+            menus.setdefault(item.product, {})[item.outlet_id] = cell
+    held = {place for places in menus.values() for place in places}
+    columns = [*([(None, "Gudang")] if general else []), *((o.pk, o.name) for o in outlets if o.is_active or o.pk in held)]
+    bottles = [{"menu": menu, "cells": [places.get(key) for key, _ in columns], "qty": sum(c["qty"] for c in places.values()),
+                "value": sum(c["value"] for c in places.values())} for menu, places in menus.items()]
+    in_store = sum(places[None]["value"] for places in menus.values() if None in places)
+    all_goods, all_bottles = sum(cell["value"] for cell in goods), sum(row["value"] for row in bottles)
+    before = live().filter(at(outlets, general), business_date__lt=dari).aggregate(n=Sum("value"))["n"] or 0
+    return {"columns": [name for _, name in columns], "goods": sorted(goods, key=lambda cell: cell["name"].lower()),
+            "bottles": sorted(bottles, key=lambda row: row["menu"].name.lower()), "all_goods": all_goods, "in_store": in_store,
+            "in_outlets": all_bottles - in_store, "total": all_goods + all_bottles, "before": before}
```

**`backend/stock/views.py`**: `ValueReport` dan tab Laporan.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index f6c9f16..c38f8b6 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -16,9 +16,9 @@ from core.models import AuditLog, User
 from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
 from reports.filters import allowed_outlets
-from reports.views import ReportAccess
+from reports.views import PeriodPage, ReportAccess
 
-from . import ledger, warehouse
+from . import ledger, reports, warehouse
 from .forms import CookForm, CountForm, MinimumForm, MoveForm, PaidForm, RecipeForm, WasteForm
 from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry, stocked_menus
 
@@ -33,7 +33,7 @@ class StockPage(OwnerRequired):
     """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
     tab = "bahan_list"
     tabs = [("botol_list", "Stok sekarang"), ("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"),
-            ("racik_list", "Racik"), ("kirim_list", "Kirim"), ("hitung_list", "Hitung dan rusak")]
+            ("racik_list", "Racik"), ("kirim_list", "Kirim"), ("hitung_list", "Hitung dan rusak"), ("stok_nilai", "Laporan")]
     manager_tabs = ["botol_list", "hitung_list"]
 
     @property
@@ -423,3 +423,11 @@ class WasteCreate(ReportAccess, AtPlace, DocCreate):
 
     def get_context_data(self, **kwargs):
         return super().get_context_data(title=f"Barang rusak {self.place}", kosong="Belum ada barang di sini.", **kwargs)
+
+
+class ValueReport(StockPage, PeriodPage):
+    template_name = "stock/laporan_nilai.html"
+    tab = "stok_nilai"
+
+    def figures(self, form, dari, sampai, outlet):
+        return {"n": reports.worth(form.chosen, dari, sampai, general=not outlet), "sampai": sampai}
```

**`backend/stock/urls.py`**: satu alamat.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index 3888cbe..c5c0e44 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -32,5 +32,6 @@ urlpatterns = [
     path("hitung/baru/<uuid:pk>/", views.CountCreate.as_view(), name="hitung_create"),
     path("rusak/baru/", views.WasteCreate.as_view(), name="rusak_create"),
     path("rusak/baru/<uuid:pk>/", views.WasteCreate.as_view(), name="rusak_create"),
+    path("stok/laporan/", views.ValueReport.as_view(), name="stok_nilai"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/stock/templates/stock/laporan_nilai.html`**: halamannya.

```diff
diff --git a/backend/stock/templates/stock/laporan_nilai.html b/backend/stock/templates/stock/laporan_nilai.html
new file mode 100644
index 0000000..7912c5d
--- /dev/null
+++ b/backend/stock/templates/stock/laporan_nilai.html
@@ -0,0 +1,26 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Nilai stok</h2>
+{% include "reports/_filter.html" %}
+{% if n %}
+<article>
+  <dl class="ringkas">
+    <div><dt>Nilai stok di akhir {{ sampai|date:"d/m/Y" }}</dt><dd>{{ n.total|uang }}</dd><dd><small>Di awal rentang {{ n.before|uang }}</small></dd></div>
+    {% if not form.outlet.value %}<div><dt>Bahan</dt><dd>{{ n.all_goods|uang }}</dd></div>
+    <div><dt>Botol di gudang</dt><dd>{{ n.in_store|uang }}</dd></div>{% endif %}
+    <div><dt>Botol di outlet</dt><dd>{{ n.in_outlets|uang }}</dd></div>
+  </dl>
+</article>
+{% if not n.goods and not n.bottles %}<p>Belum ada stok yang tercatat sampai tanggal ini.</p>{% endif %}
+{% if n.bottles %}<h3>Botol</h3>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th><th class="angka">Total</th>{% for nama in n.columns %}<th class="angka">{{ nama }}</th>{% endfor %}</tr></thead><tbody>
+{% for r in n.bottles %}<tr><td class="barang">{{ r.menu.name }}</td><td class="angka">{{ r.value|rupiah }}<br><small>{{ r.qty|rupiah }} botol</small></td>
+{% for c in r.cells %}<td class="angka">{% if c %}<a href="{% url 'bahan_stok' c.item.pk %}">{{ c.value|rupiah }}</a><br><small>{{ c.qty|rupiah }} botol</small>{% else %}-{% endif %}</td>{% endfor %}</tr>
+{% endfor %}</tbody></table></div>{% endif %}
+{% if n.goods %}<h3>Bahan</h3>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Nama</th><th class="angka">Nilai</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th></tr></thead><tbody>
+{% for c in n.goods %}<tr><td class="barang"><a href="{% url 'bahan_stok' c.item.pk %}">{{ c.name }}</a></td><td class="angka">{{ c.value|rupiah }}</td><td class="angka">{{ c.qty|rupiah }} {{ c.item.unit }}</td><td class="angka">{{ c.price }}</td></tr>
+{% endfor %}</tbody></table></div>{% endif %}
+<p><small>Yang dibatalkan dianggap tidak pernah ada. Catatan atau data HP yang terlambat masuk mengikuti tanggal kejadiannya, jadi nilai di tanggal lalu masih bisa berubah.</small></p>
+{% endif %}
+{% endblock %}
```

**`backend/reports/filters.py`**: `PeriodFilter`, dipindah dari `finance/forms.py`.

```diff
diff --git a/backend/reports/filters.py b/backend/reports/filters.py
index 2a678c5..551e0f3 100644
--- a/backend/reports/filters.py
+++ b/backend/reports/filters.py
@@ -59,6 +59,20 @@ class ReportFilter(forms.Form):
         return [chosen.pk] if chosen else list(self.allowed.values_list("pk", flat=True))
 
 
+class PeriodFilter(ReportFilter):
+    """Filter tanpa pilihan staf, untuk angka yang bukan milik satu staf."""
+
+    def __init__(self, data, user):
+        super().__init__(data, user)
+        del self.fields["staf"]
+
+    @property
+    def chosen(self):
+        """Outlet yang dipilih, atau semuanya."""
+        outlet = self.cleaned_data["outlet"]
+        return [outlet] if outlet else list(self.allowed.defer("qris_image"))
+
+
 class TransactionFilter(ReportFilter):
     struk = forms.CharField(label="No struk", required=False, widget=forms.SearchInput)
     tinjau = forms.BooleanField(label="Hanya yang perlu ditinjau", required=False)
```

**`backend/reports/views.py`**: `PeriodPage`, dipindah dari `finance/views.py`, supaya bisa dipakai halaman stok.

```diff
diff --git a/backend/reports/views.py b/backend/reports/views.py
index e3a8cad..45efe9d 100644
--- a/backend/reports/views.py
+++ b/backend/reports/views.py
@@ -17,7 +17,7 @@ from sales.shifts import void_sale
 
 from . import queries as q
 from .excel import build_workbook
-from .filters import ReportFilter, TransactionFilter, allowed_outlets, default_dates, presets
+from .filters import PeriodFilter, ReportFilter, TransactionFilter, allowed_outlets, default_dates, presets
 
 TABS = [("laporan", "Penjualan"), ("laporan_produk", "Produk"), ("laporan_shift", "Shift"),
         ("laporan_void", "Void & diskon")]
@@ -36,6 +36,25 @@ def _filter(request, form_cls=ReportFilter):
     return data, form_cls(data, user=request.user)
 
 
+class PeriodPage(TemplateView):
+    """Halaman dengan filter tanggal dan outlet. Tanpa pilihan, yang tampil bulan ini."""
+    filter_class = PeriodFilter
+
+    def get_context_data(self, **kwargs):
+        today, data = timezone.localdate(), self.request.GET.copy()
+        data.setdefault("dari", today.replace(day=1).isoformat())
+        data.setdefault("sampai", today.isoformat())
+        last = today.replace(day=1) - timedelta(1)
+        form = self.filter_class(data, self.request.user)
+        context = super().get_context_data(form=form, query=data.urlencode(), **kwargs,
+                                           presets=[*presets(today), ("Bulan lalu", last.replace(day=1), last)])
+        return context | (self.figures(form, **form.cleaned_data) if form.is_valid() else {})
+
+    def figures(self, form, **choices):
+        """Isi halaman untuk filter yang sah."""
+        raise NotImplementedError
+
+
 class Beranda(ReportAccess, TemplateView):
     template_name = "reports/beranda.html"
 
```

**`backend/finance/forms.py`**: `FinanceFilter` pindah menjadi `PeriodFilter`.

```diff
diff --git a/backend/finance/forms.py b/backend/finance/forms.py
index 3a53321..8886a67 100644
--- a/backend/finance/forms.py
+++ b/backend/finance/forms.py
@@ -9,26 +9,12 @@ from core.audit import record, rupiah
 from core.models import AuditLog, Outlet
 from core.tenancy import current_tenant_id
 from dashboard.forms import NumberField
-from reports.filters import MAX_DAYS, ReportFilter
+from reports.filters import MAX_DAYS, PeriodFilter
 from sales.models import CashMovement
 
 from .models import Expense, ExpenseCategory
 
 
-class FinanceFilter(ReportFilter):
-    """Filter laporan tanpa pilihan staf, karena pengeluaran dan laba bukan milik satu staf."""
-
-    def __init__(self, data, user):
-        super().__init__(data, user)
-        del self.fields["staf"]
-
-    @property
-    def chosen(self):
-        """Outlet yang dipilih, atau semuanya."""
-        outlet = self.cleaned_data["outlet"]
-        return [outlet] if outlet else list(self.allowed.defer("qris_image"))
-
-
 class ExpenseForm(forms.Form):
     """ID-nya dibuat saat form dibuka, jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan."""
     id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid7)
@@ -61,7 +47,7 @@ class ExpenseForm(forms.Form):
         return Expense.objects.get_or_create(pk=data.pop("id"), defaults=data | {"actor": actor})[1]
 
 
-class CashOutFilter(FinanceFilter):
+class CashOutFilter(PeriodFilter):
     belum = forms.BooleanField(label="Hanya yang belum dipilih", required=False)
 
 
```

**`backend/finance/views.py`**: `FilteredPage` memakai `PeriodPage`.

```diff
diff --git a/backend/finance/views.py b/backend/finance/views.py
index 11866f6..6cf7621 100644
--- a/backend/finance/views.py
+++ b/backend/finance/views.py
@@ -1,22 +1,21 @@
 """Halaman keuangan di dashboard. Hanya owner, karena menampilkan harga modal dan laba."""
 import re
-from datetime import timedelta
 
 from django.contrib import messages
 from django.db.models import Q, Sum
 from django.shortcuts import get_object_or_404, redirect
 from django.urls import reverse, reverse_lazy
 from django.utils import timezone
-from django.views.generic import FormView, ListView, TemplateView, View
+from django.views.generic import FormView, ListView, View
 
 from core.audit import record
 from core.models import AuditLog
 from dashboard.views import OwnerRequired
-from reports.filters import presets
+from reports.views import PeriodPage
 from sales.models import CashMovement
 
 from . import queries as q
-from .forms import CashOutFilter, CashOutForm, ExpenseForm, FinanceFilter
+from .forms import CashOutFilter, CashOutForm, ExpenseForm
 from .models import Expense, ExpenseCategory
 
 ROWS = 200  # baris terbanyak di satu halaman
@@ -28,23 +27,8 @@ class FinancePage(OwnerRequired):
     tabs = [("keuangan", "Laba rugi"), ("arus_kas", "Arus kas"), ("margin", "Margin"), ("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]
 
 
-class FilteredPage(FinancePage, TemplateView):
-    """Halaman dengan filter tanggal dan outlet. Tanpa pilihan, yang tampil bulan ini."""
-    filter_class = FinanceFilter
-
-    def get_context_data(self, **kwargs):
-        today, data = timezone.localdate(), self.request.GET.copy()
-        data.setdefault("dari", today.replace(day=1).isoformat())
-        data.setdefault("sampai", today.isoformat())
-        last = today.replace(day=1) - timedelta(1)
-        form = self.filter_class(data, self.request.user)
-        context = super().get_context_data(form=form, query=data.urlencode(), **kwargs,
-                                           presets=[*presets(today), ("Bulan lalu", last.replace(day=1), last)])
-        return context | (self.figures(form, **form.cleaned_data) if form.is_valid() else {})
-
-    def figures(self, form, **choices):
-        """Isi halaman untuk filter yang sah."""
-        raise NotImplementedError
+class FilteredPage(FinancePage, PeriodPage):
+    pass
 
 
 class Profit(FilteredPage):
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok menyala di Laporan.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index 78981d5..87ace5f 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -3,7 +3,7 @@
 <a href="{% url 'home' %}"{% if bagian == "home" %} aria-current="page"{% endif %}>Beranda</a>
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
-<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan" %} aria-current="page"{% endif %}>Stok</a>
+<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan stok_nilai" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
 <a href="{% url 'keuangan' %}"{% if bagian in "keuangan arus_kas margin pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
```

**`backend/tests/test_stock_reports.py`**: lima test, angkanya dihitung tangan.

```diff
diff --git a/backend/tests/test_stock_reports.py b/backend/tests/test_stock_reports.py
new file mode 100644
index 0000000..4889bd3
--- /dev/null
+++ b/backend/tests/test_stock_reports.py
@@ -0,0 +1,105 @@
+"""Laporan stok (docs/DESAIN-TEKNIS.md §7.8). Angka harapannya dihitung tangan."""
+import uuid
+from datetime import timedelta
+
+import pytest
+from django.db.models import Sum
+from django.urls import reverse
+from django.utils import timezone
+
+from catalog.models import Category, Product
+from core.models import Outlet, Tenant
+from core.tenancy import tenant_context
+from stock import ledger, warehouse
+from stock.models import Item, StockDoc, StockEntry
+from tests.test_finance import HARI, baris, teks
+
+Kind = StockEntry.Kind
+
+
+def lalu(hari):
+    return HARI - timedelta(hari)
+
+
+@pytest.fixture
+def catat(owner):
+    """Catatan gudang yang siap ditulis: catat(jenis, berapa hari lalu)."""
+    return lambda jenis, hari=0, outlet=None, **lain: StockDoc(kind=jenis, business_date=lalu(hari), outlet=outlet, actor=owner, **lain)
+
+
+@pytest.fixture
+def es(tctx):
+    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es Kopi", price=18_000)
+
+
+@pytest.fixture
+def usaha(owner, outlet, es, catat):
+    """Kopi: stok awal 1.000 g Rp100.000, lalu beli 1.000 g Rp140.000. Es Kopi: 10 botol Rp80.000 di gudang, 4 dikirim, 1 pecah di outlet.
+    Satu pembelian dan satu stok awal yang salah dibatalkan hari ini."""
+    kopi, gudang = Item.objects.create(name="Kopi", min_qty=1), Item.bottle(es)
+    salah = ledger.receive(kopi.pk, Kind.OPENING, 5, 700_000, business_date=lalu(12))
+    ledger.cancel(salah, actor=owner)
+    ledger.receive(kopi.pk, Kind.OPENING, 1000, 100_000, business_date=lalu(10), actor=owner)
+    ledger.receive(gudang.pk, Kind.OPENING, 10, 80_000, business_date=lalu(10), actor=owner)
+    warehouse.purchase(catat("PURCHASE", 5, supplier="Toko Jaya", paid_on=lalu(5)), [(kopi, 1000, 140_000)])
+    batal = catat("PURCHASE", 5, supplier="Salah ketik")
+    warehouse.purchase(batal, [(kopi, 500, 900_000)])
+    warehouse.cancel(batal, owner)
+    warehouse.move(catat("SEND", 3, outlet), [(es, 4)])
+    warehouse.waste(catat("WASTE", 2, outlet, note="pecah"), [(Item.bottle(es, outlet), 1)])
+    return {"kopi": kopi, "gudang": gudang, "outlet": Item.bottle(es, outlet)}
+
+
+def nilai(client, hari=0, **saring):
+    r = client.get(reverse("stok_nilai"), {"dari": lalu(30), "sampai": lalu(hari)} | saring)
+    assert r.status_code == 200
+    return r.context["n"]
+
+
+def test_nilai_stok_di_akhir_tanggal(owner_client, usaha, outlet):
+    Outlet.objects.create(code="LMA", name="Outlet lama", is_active=False)
+    for hari, bahan, di_gudang, di_outlet in ((11, 0, 0, 0), (6, 100_000, 80_000, 0), (5, 240_000, 80_000, 0), (3, 240_000, 48_000, 32_000), (0, 240_000, 48_000, 24_000)):
+        n = nilai(owner_client, hari)
+        assert (n["all_goods"], n["in_store"], n["in_outlets"], n["total"]) == (bahan, di_gudang, di_outlet, bahan + di_gudang + di_outlet), hari
+    assert n["total"] == Item.objects.aggregate(n=Sum("value"))["n"] and n["columns"] == ["Gudang", "Gerobak Sudirman"]
+    r = owner_client.get(reverse("stok_nilai"), {"dari": lalu(5), "sampai": HARI})
+    assert f"Nilai stok di akhir {HARI:%d/%m/%Y} Rp312.000 Di awal rentang Rp180.000 Bahan Rp240.000" in teks(r)
+    assert baris(r.content.decode()) == ["Kopi 240.000 2.000 g 120.000 / kg"]
+    assert "Es Kopi 72.000 9 botol 48.000 6 botol 24.000 3 botol" in teks(r)
+
+
+def test_nilai_stok_satu_outlet_dan_kosong(owner_client, usaha, outlet):
+    n = nilai(owner_client, outlet=outlet.pk)
+    assert (n["total"], n["in_outlets"], n["goods"], n["columns"]) == (24_000, 24_000, [], ["Gerobak Sudirman"])
+    assert "Botol di gudang" not in teks(owner_client.get(reverse("stok_nilai"), {"outlet": outlet.pk}))
+    assert "Belum ada stok yang tercatat" in teks(owner_client.get(reverse("stok_nilai"), {"dari": lalu(40), "sampai": lalu(30)}))
+    assert owner_client.get(reverse("stok_nilai"), {"outlet": uuid.uuid4()}).status_code == 404
+
+
+def test_pembelian_dibatalkan_sesudah_isinya_terpakai(owner_client, catat):
+    """1.000 g dibeli Rp100.000, 400 g tumpah, lalu pembeliannya dibatalkan: stoknya −400 g dan nilainya 0, bukan −40.000."""
+    kopi, doc = Item.objects.create(name="Kopi"), catat("PURCHASE", 3)
+    warehouse.purchase(doc, [(kopi, 1000, 100_000)])
+    warehouse.waste(catat("WASTE", 2), [(kopi, 400)])
+    warehouse.cancel(doc, doc.actor)
+    kopi.refresh_from_db()
+    n = nilai(owner_client)
+    assert [(c["qty"], c["value"]) for c in n["goods"]] == [(-400, 0)] == [(kopi.qty, kopi.value)] and n["total"] == 0
+
+
+def test_stok_usaha_lain_tidak_ikut(owner_client, usaha):
+    with tenant_context(Tenant.objects.create(name="Lain").pk):
+        ledger.receive(Item.objects.create(name="RAHASIA").pk, Kind.OPENING, 1, 5_000, business_date=lalu(1))
+    r = owner_client.get(reverse("stok_nilai"))
+    assert r.context["n"]["total"] == 312_000 and "RAHASIA" not in r.content.decode()
+
+
+def test_stok_minus_dan_koreksinya(owner_client, es, outlet, catat):
+    """3 botol pecah sebelum HPP-nya diketahui, lalu 10 botol datang seharga Rp80.000: 24.000 menjadi koreksi HPP."""
+    warehouse.waste(catat("WASTE", 4, outlet), [(Item.bottle(es, outlet), 3)])
+    gudang = Item.bottle(es)
+    ledger.receive(gudang.pk, Kind.OPENING, 10, 80_000, business_date=lalu(2))
+    warehouse.move(catat("SEND", 1, outlet), [(es, 10)])
+    sebelum, sesudah = nilai(owner_client, 3), nilai(owner_client)
+    assert [(c["qty"], c["value"]) for c in sebelum["bottles"][0]["cells"] if c] == [(-3, 0)]
+    assert [(c["qty"], c["value"]) for c in sesudah["bottles"][0]["cells"] if c] == [(7, 56_000)] and sesudah["total"] == 56_000
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 1acf350..2784f6e 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 04ca86d..dd5ab14 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -30,7 +30,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"),
+    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"), ("stok_nilai", "Stok"),
     ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"), ("margin", "Keuangan"), ("arus_kas", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 1d26226..0e81bfa 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -17,7 +17,7 @@ from tests.factories import make_sale, make_shift, make_staff
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
               "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
-              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin", "arus_kas"]
+              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin", "arus_kas", "stok_nilai"]
 
 
 @pytest.fixture
```

**`docs/DESAIN-TEKNIS.md`**: §2, §7.8 yang baru, dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 348d227..bd68531 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -53,7 +53,7 @@ KaffePOS/
 │  ├─ catalog/               Category, Product, ModifierGroup, ModifierOption
 │  ├─ sales/                 Shift, CashMovement, Sale, SaleItem, SaleItemModifier, Payment, totals.py, shifts.py (kas & void)
 │  ├─ reports/               beranda, laporan, transaksi, Excel, audit log
-│  ├─ stock/                 buku stok, pembelian, resep, racik, kirim, hitung stok, barang rusak
+│  ├─ stock/                 buku stok, pembelian, resep, racik, kirim, hitung stok, barang rusak, laporan stok
 │  ├─ finance/               pengeluaran, jenis kas keluar, laba rugi, arus kas, margin
 │  ├─ loyalty/               Member, CardActivation, StampRule, StampLedger, stamps.py, members.py, daily_jobs
 │  ├─ api/                   Django Ninja: device, sync, members, loyalty
@@ -527,6 +527,12 @@ Kode: `finance/queries.py`. Tidak ada tabel ringkasan: angkanya selalu dihitung
 - Hubungan keduanya: `arus bersih − laba bersih = pajak − pengeluaran di luar laba rugi − pembelian dibayar + HPP + rusak + selisih stok + koreksi`, dengan empat biaya terakhir dihitung positif.
 - Pemeriksaan silang: selama tidak ada HPP manual dan tambahan HPP modifier, `HPP + rusak + selisih + koreksi = stok awal + pembelian − nilai stok sekarang`.
 
+### 7.8 Laporan stok
+Kode: `stock/reports.py`. Semuanya dihitung langsung dari buku stok, tanpa tabel ringkasan, dan tanggalnya selalu tanggal bisnis.
+
+- **Yang dibatalkan dianggap tidak pernah ada**, sama dengan laba rugi. `live()` membuang isi catatan yang dibatalkan beserta entri pembatalnya, tetapi tetap memakai COST_FIX-nya. Dua entri yang dibuang itu saling meniadakan, jadi jumlah semua entri di `live()` tetap sama dengan stok sekarang.
+- **Nilai stok** di akhir satu tanggal = jumlah `value` entri `live()` sampai tanggal itu. Karena itu, di rentang mana pun, `nilai awal + stok awal yang diisi + pembelian − HPP − rusak − selisih − koreksi = nilai akhir`, selama tidak ada HPP manual dan tambahan HPP modifier.
+
 ## 8. Web
 
 ### 8.1 Dashboard (`app.<domain>`)
@@ -547,6 +553,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
+| `/stok/laporan/` | Nilai stok di akhir satu tanggal, per bahan dan per menu di setiap lokasi (§7.8); hanya owner |
 | `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
 | `/keuangan/arus-kas/` | Uang masuk per metode bayar, uang keluar, dan pembelian yang belum dibayar sampai sekarang (§7.7); hanya owner |
 | `/keuangan/margin/` | Penjualan bersih, HPP, laba kotor, dan margin per menu dan per kategori; hanya owner |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Kopi: stok awal Rp100.000 sepuluh hari lalu, beli Rp140.000 lima hari lalu | Nilai bahan enam hari lalu 100.000, lima hari lalu 240.000 |
| Pembelian Rp900.000 lima hari lalu, dibatalkan hari ini | Tidak pernah terlihat di tanggal mana pun |
| 4 botol dikirim ke outlet | Total tidak berubah, 32.000 pindah dari gudang ke outlet |
| 3 botol pecah sebelum HPP-nya diketahui | Stok −3 dengan nilai 0. Biayanya masuk saat barang berikutnya datang |
| `outlet` milik usaha lain (salah) | 404 |

## Kriteria selesai

- [ ] Lima test di `test_stock_reports.py` lulus.
- [ ] Halaman Keuangan tidak berubah: semua test lamanya lulus tanpa diubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_cashflow.py tests/test_reports_views.py tests/test_stock_reports.py)
git status --porcelain
```

Hasil yang diharapkan: `221 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
