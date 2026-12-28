# T91: Arus kas per outlet

- Kotak: C
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: T90

## Tujuan

Owner melihat uang yang benar-benar masuk dan keluar di satu rentang tanggal, per outlet dan Umum, beserta pembelian yang belum dibayar. Laba bisa bagus sementara uangnya habis untuk stok; halaman ini yang memperlihatkannya.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `docs/DESAIN-TEKNIS.md`: §7.6 dan §7.7
- `backend/finance/queries.py`: `profit()`
- `backend/sales/models.py`: `CashMovement` dan `Payment`

## Boleh diubah

- `backend/finance/queries.py` (ubah)
- `backend/finance/views.py` (ubah)
- `backend/finance/forms.py` (ubah)
- `backend/finance/urls.py` (ubah)
- `backend/finance/templates/finance/_kolom.html` (baru)
- `backend/finance/templates/finance/laba_rugi.html` (ubah)
- `backend/finance/templates/finance/arus_kas.html` (baru)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_cashflow.py` (baru)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alamat: `/keuangan/arus-kas/`. Hanya owner.
- **Uang masuk** = `Payment.amount` dari transaksi selesai, per metode bayar, termasuk pajak; ditambah selisih kas shift yang sudah ditutup.
- **Uang keluar** = pembelian yang tidak dibatalkan dengan `paid_on` di rentang itu (kolom Umum), ditambah semua kategori pengeluaran, juga yang di luar laba rugi.
- Setoran ke owner dan kas masuk tidak dihitung, tetapi jumlahnya disebutkan. Kas keluar `Beli bahan` juga tidak dihitung, karena uangnya sudah ada di pembelian. Kalau jumlahnya melebihi pembelian yang dibayar, halamannya memperingatkan.
- Kas keluar yang belum dipilih jenisnya belum dihitung, dan jumlahnya disebutkan.
- Memilih satu outlet menyembunyikan pembelian, kolom Umum, dan daftar utang.
- Pembelian belum dibayar memuat semua tanggal, yang paling lama dulu, paling banyak 200 baris. Totalnya tetap dari semua catatan.
- Harus selalu berlaku: `arus bersih − laba bersih = pajak − pengeluaran di luar laba rugi − pembelian dibayar + HPP + rusak + selisih stok + koreksi HPP`.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T91-arus-kas.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/finance/queries.py`**: `cashflow()`, `purchase_total()`, dan `unpaid()`. Potongan `profit()` yang juga dipakai arus kas dipindah menjadi fungsi sendiri, tanpa mengubah hasilnya.

```diff
diff --git a/backend/finance/queries.py b/backend/finance/queries.py
index 474e265..0fd2a51 100644
--- a/backend/finance/queries.py
+++ b/backend/finance/queries.py
@@ -1,13 +1,14 @@
 """Angka keuangan (docs/DESAIN-TEKNIS.md §7.7), dihitung langsung dari transaksi, buku stok, shift, dan pengeluaran."""
 from collections import Counter, defaultdict
+from functools import partial
 from itertools import groupby
 from operator import itemgetter
 
 from django.db.models import Count, F, Q, Sum
 
 from reports.queries import sales_between
-from sales.models import CashMovement, Sale, SaleItem, Shift
-from stock.models import StockEntry
+from sales.models import CashMovement, Payment, Sale, SaleItem, Shift
+from stock.models import StockDoc, StockEntry
 
 from .models import Expense
 
@@ -24,51 +25,118 @@ def percent(part, whole):
     return f"{round(100 * part / whole)}%" if whole > 0 else "-"
 
 
+def _at(ids, general, place):
+    """Yang milik outlet di `ids`, dan yang tanpa outlet kalau `general`."""
+    found = Q(**{f"{place}__in": ids})
+    return found | Q(**{place: None}) if general else found
+
+
+def _moves(ids, days, direction):
+    return CashMovement.objects.filter(shift__outlet__in=ids, shift__business_date__range=days, direction=direction)
+
+
+def _short(ids, days):
+    """Selisih kas shift yang sudah ditutup. Minus = uangnya kurang."""
+    shifts = Shift.objects.filter(outlet__in=ids, business_date__range=days, closed_at__isnull=False)
+    return _sums(shifts, "outlet", F("counted_cash") - F("expected_cash"))
+
+
+def _spent(ids, days, general, **only):
+    """[(nama kategori, {ID outlet: jumlah})], minus. Dari pengeluaran di dashboard, dan kas keluar yang sudah dipilih kategorinya."""
+    paid = Expense.objects.filter(_at(ids, general, "outlet"), business_date__range=days, cancelled_at=None)
+    spent = defaultdict(Counter)
+    for rows, place in ((paid, "outlet"), (_moves(ids, days, CashMovement.Direction.OUT), "shift__outlet")):
+        for name, key, n in rows.exclude(category=None).filter(**only).order_by().values_list("category__name", place).annotate(n=Sum("amount")):
+            spent[name][key] -= n
+    return sorted(spent.items())
+
+
+def _unsorted(moves):
+    return moves.filter(purpose="").aggregate(n=Count("pk"), total=Sum("amount"))
+
+
+def _columns(outlets, parts, general):
+    """[(ID outlet, nama)]. Outlet nonaktif hanya tampil kalau ada angkanya, dan `general` menambah kolom Umum."""
+    return [(o.pk, o.name) for o in outlets if o.is_active or not general or any(part[o.pk] for part in parts)] + ([(None, "Umum")] if general else [])
+
+
+def _line(columns, label, *amounts, strong=False):
+    """Satu baris tabel: jumlah `amounts` di setiap kolom, dengan totalnya di depan kalau kolomnya lebih dari satu."""
+    cells = [sum(part[key] for part in amounts) for key, _ in columns]
+    return {"label": label, "cells": [sum(cells), *cells] if len(cells) > 1 else cells, "strong": strong}
+
+
+def _names(columns):
+    return [*(["Total"] if len(columns) > 1 else []), *(name for _, name in columns)]
+
+
 def profit(outlets, dari, sampai, general=True):
     """Laba rugi. Satu kolom per outlet di `outlets`, dan `general` = tambah kolom Umum: gudang dan pengeluaran tanpa outlet.
     Angka yang mengurangi laba bernilai minus, jadi setiap kolom bisa dijumlahkan dari atas ke bawah."""
     ids, days = [outlet.pk for outlet in outlets], (dari, sampai)
-
-    def at(place):
-        found = Q(**{f"{place}__in": ids})
-        return found | Q(**{place: None}) if general else found
-
     sales = sales_between(ids, dari, sampai).filter(status=Sale.Status.COMPLETED)
     items = SaleItem.objects.filter(sale__in=sales)
-    entries = StockEntry.objects.filter(at("item__outlet"), business_date__range=days)
+    entries = StockEntry.objects.filter(_at(ids, general, "item__outlet"), business_date__range=days)
     # Catatan yang dibatalkan dianggap tidak pernah ada, dan stok awal dari hitungan pertama bukan selisih
     losses = entries.filter(kind__in=[Kind.WASTE, Kind.COUNT], doc__cancelled_at=None)
-    shifts = Shift.objects.filter(outlet__in=ids, business_date__range=days, closed_at__isnull=False)
-    taken = CashMovement.objects.filter(shift__outlet__in=ids, shift__business_date__range=days, direction=CashMovement.Direction.OUT)
-    paid = Expense.objects.filter(at("outlet"), business_date__range=days, cancelled_at=None)
 
     net = _sums(sales, "outlet", F("total") - F("tax_total"))
     cost = _sums(items, "sale__outlet", -F("cost"))
     others = [("Rusak dan selisih stok", _sums(losses, "item__outlet", "value")),
               ("Koreksi HPP", _sums(entries.filter(kind=Kind.COST_FIX), "item__outlet", "value")),
-              ("Selisih kas shift", _sums(shifts, "outlet", F("counted_cash") - F("expected_cash")))]
-    spent = defaultdict(Counter)  # nama kategori → {ID outlet: jumlah}
-    for rows, place in ((paid, "outlet"), (taken, "shift__outlet")):
-        for name, key, n in rows.filter(category__in_profit=True).order_by().values_list("category__name", place).annotate(n=Sum("amount")):
-            spent[name][key] -= n
-    expenses = sorted(spent.items())
+              ("Selisih kas shift", _short(ids, days))]
+    expenses = _spent(ids, days, general, category__in_profit=True)
 
     parts = [net, cost, *(amounts for _, amounts in [*others, *expenses])]
-    columns = [(o.pk, o.name) for o in outlets if o.is_active or not general or any(part[o.pk] for part in parts)] + ([(None, "Umum")] if general else [])
-
-    def line(label, *amounts, strong=False):
-        cells = [sum(part[key] for part in amounts) for key, _ in columns]
-        return {"label": label, "cells": [sum(cells), *cells] if len(cells) > 1 else cells, "strong": strong}
-
+    columns = _columns(outlets, parts, general)
+    line = partial(_line, columns)
     sold, gross = line("Penjualan bersih", net), line("Laba kotor", net, cost, strong=True)
     margin = {"label": "Margin kotor", "cells": [percent(g, n) for g, n in zip(gross["cells"], sold["cells"])], "text": True}
     rows = [sold, line("HPP terjual", cost), gross, margin, *(line(label, amounts) for label, amounts in [*others, *expenses]),
             line("Laba bersih", *parts, strong=True)]
     extra = items.aggregate(missing=Sum("qty", filter=Q(cost=None)), gifts=Sum("cost", filter=Q(is_reward=True)))
-    return {"columns": [*(["Total"] if len(columns) > 1 else []), *(name for _, name in columns)], "rows": rows,
+    return {"columns": _names(columns), "rows": rows,
             "sold": sold["cells"][0], "gross": gross["cells"][0], "margin": margin["cells"][0], "net": rows[-1]["cells"][0],
             "spent": -sum(amounts.total() for _, amounts in expenses), "missing": extra["missing"] or 0, "gifts": extra["gifts"] or 0,
-            "unsorted": taken.filter(purpose="").aggregate(n=Count("pk"), total=Sum("amount"))}
+            "unsorted": _unsorted(_moves(ids, days, CashMovement.Direction.OUT))}
+
+
+def cashflow(outlets, dari, sampai, general=True):
+    """Arus kas: uang yang benar-benar masuk dan keluar. Pembelian dihitung saat dibayar, dan pajak ikut karena uangnya memang diterima.
+    Uang yang hanya berpindah tempat, misalnya setoran ke owner, tidak dihitung."""
+    ids, days = [outlet.pk for outlet in outlets], (dari, sampai)
+    sales = sales_between(ids, dari, sampai).filter(status=Sale.Status.COMPLETED)
+    received = defaultdict(Counter)  # metode bayar → {ID outlet: jumlah}
+    for method, key, n in Payment.objects.filter(sale__in=sales).order_by().values_list("method", "sale__outlet").annotate(n=Sum("amount")):
+        received[method][key] = n
+    incoming = [*((label, received[method]) for method, label in Payment.Method.choices if method in received), ("Selisih kas shift", _short(ids, days))]
+    outgoing, bought, taken = _spent(ids, days, general), 0, _moves(ids, days, CashMovement.Direction.OUT)
+    if general:
+        bought = purchase_total(StockEntry.objects.filter(doc__paid_on__range=days))
+        outgoing = [("Pembelian dibayar", Counter({None: -bought})), *outgoing]
+
+    parts_in, parts_out = [amounts for _, amounts in incoming], [amounts for _, amounts in outgoing]
+    columns = _columns(outlets, [*parts_in, *parts_out], general)
+    line = partial(_line, columns)
+    rows = [*(line(label, amounts) for label, amounts in incoming), line("Uang masuk", *parts_in, strong=True),
+            *(line(label, amounts) for label, amounts in outgoing), line("Uang keluar", *parts_out, strong=True),
+            line("Arus bersih", *parts_in, *parts_out, strong=True)]
+    moved = {purpose: n for purpose, n in taken.order_by().values_list("purpose").annotate(n=Sum("amount"))}
+    for_goods = moved.get(CashMovement.Purpose.PURCHASE, 0)
+    return {"columns": _names(columns), "rows": rows, "net": rows[-1]["cells"][0], "in": rows[len(incoming)]["cells"][0], "out": -rows[-2]["cells"][0],
+            "added": _moves(ids, days, CashMovement.Direction.IN).aggregate(n=Sum("amount"))["n"] or 0, "deposit": moved.get(CashMovement.Purpose.DEPOSIT, 0),
+            "for_goods": for_goods, "bought": bought, "goods_missing": general and for_goods > bought, "unsorted": _unsorted(taken)}
+
+
+def purchase_total(entries):
+    """Total harga pembelian yang tidak dibatalkan di antara `entries`."""
+    return entries.filter(kind=Kind.PURCHASE, doc__cancelled_at=None).aggregate(n=Sum("value"))["n"] or 0
+
+
+def unpaid():
+    """Pembelian yang belum dibayar sampai sekarang, yang paling lama dulu."""
+    return StockDoc.objects.filter(kind=StockDoc.Kind.PURCHASE, paid_on=None, cancelled_at=None).annotate(
+        total=Sum("entries__value", filter=Q(entries__kind=Kind.PURCHASE))).order_by("business_date", "at")
 
 
 def _share(net, weights):
```

**`backend/finance/views.py`**: `CashFlow` dan tab Arus kas.

```diff
diff --git a/backend/finance/views.py b/backend/finance/views.py
index 08fed37..11866f6 100644
--- a/backend/finance/views.py
+++ b/backend/finance/views.py
@@ -25,7 +25,7 @@ ROWS = 200  # baris terbanyak di satu halaman
 class FinancePage(OwnerRequired):
     """Halaman di menu Keuangan. `tab` adalah tautan yang ditandai di finance/base.html."""
     tab = "keuangan"
-    tabs = [("keuangan", "Laba rugi"), ("margin", "Margin"), ("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]
+    tabs = [("keuangan", "Laba rugi"), ("arus_kas", "Arus kas"), ("margin", "Margin"), ("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]
 
 
 class FilteredPage(FinancePage, TemplateView):
@@ -51,7 +51,19 @@ class Profit(FilteredPage):
     template_name = "finance/laba_rugi.html"
 
     def figures(self, form, dari, sampai, outlet):
-        return {"p": q.profit([outlet] if outlet else list(form.allowed.defer("qris_image")), dari, sampai, general=not outlet)}
+        return {"p": q.profit(form.chosen, dari, sampai, general=not outlet)}
+
+
+class CashFlow(FilteredPage):
+    template_name = "finance/arus_kas.html"
+    tab = "arus_kas"
+
+    def figures(self, form, dari, sampai, outlet):
+        found = {"k": q.cashflow(form.chosen, dari, sampai, general=not outlet)}
+        if not outlet:  # pembelian milik gudang, bukan satu outlet
+            debts = list(q.unpaid())
+            found |= {"debts": debts[:ROWS], "debt": sum(doc.total for doc in debts), "more": len(debts) > ROWS}
+        return found
 
 
 class Margin(FilteredPage):
```

**`backend/finance/forms.py`**: `FinanceFilter.chosen`.

```diff
diff --git a/backend/finance/forms.py b/backend/finance/forms.py
index da5d752..3a53321 100644
--- a/backend/finance/forms.py
+++ b/backend/finance/forms.py
@@ -22,6 +22,12 @@ class FinanceFilter(ReportFilter):
         super().__init__(data, user)
         del self.fields["staf"]
 
+    @property
+    def chosen(self):
+        """Outlet yang dipilih, atau semuanya."""
+        outlet = self.cleaned_data["outlet"]
+        return [outlet] if outlet else list(self.allowed.defer("qris_image"))
+
 
 class ExpenseForm(forms.Form):
     """ID-nya dibuat saat form dibuka, jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan."""
```

**`backend/finance/urls.py`**: satu alamat.

```diff
diff --git a/backend/finance/urls.py b/backend/finance/urls.py
index 18caee0..52b10e3 100644
--- a/backend/finance/urls.py
+++ b/backend/finance/urls.py
@@ -7,6 +7,7 @@ from .models import ExpenseCategory
 
 urlpatterns = [
     path("keuangan/", views.Profit.as_view(), name="keuangan"),
+    path("keuangan/arus-kas/", views.CashFlow.as_view(), name="arus_kas"),
     path("keuangan/margin/", views.Margin.as_view(), name="margin"),
     path("pengeluaran/", views.ExpenseList.as_view(), name="pengeluaran_list"),
     path("pengeluaran/baru/", views.ExpenseCreate.as_view(), name="pengeluaran_create"),
```

**`backend/finance/templates/finance/_kolom.html`**: tabel per outlet, dipindah dari `laba_rugi.html`.

```diff
diff --git a/backend/finance/templates/finance/_kolom.html b/backend/finance/templates/finance/_kolom.html
new file mode 100644
index 0000000..ec4cc94
--- /dev/null
+++ b/backend/finance/templates/finance/_kolom.html
@@ -0,0 +1,3 @@
+{% load rupiah %}<div class="overflow-auto"><table><thead><tr><th class="barang"></th>{% for nama in isi.columns %}<th class="angka">{{ nama }}</th>{% endfor %}</tr></thead><tbody>
+{% for r in isi.rows %}<tr><td class="barang">{% if r.strong %}<strong>{{ r.label }}</strong>{% else %}{{ r.label }}{% endif %}</td>{% for n in r.cells %}<td class="angka">{% if r.strong %}<strong>{{ n|rupiah }}</strong>{% elif r.text %}{{ n }}{% else %}{{ n|rupiah }}{% endif %}</td>{% endfor %}</tr>
+{% endfor %}</tbody></table></div>
```

**`backend/finance/templates/finance/laba_rugi.html`**: memakai `_kolom.html`.

```diff
diff --git a/backend/finance/templates/finance/laba_rugi.html b/backend/finance/templates/finance/laba_rugi.html
index 7b196f6..e743238 100644
--- a/backend/finance/templates/finance/laba_rugi.html
+++ b/backend/finance/templates/finance/laba_rugi.html
@@ -15,9 +15,7 @@
     <div><dt>Pengeluaran</dt><dd>{{ p.spent|uang }}</dd></div>
   </dl>
 </article>
-<div class="overflow-auto"><table><thead><tr><th class="barang"></th>{% for nama in p.columns %}<th class="angka">{{ nama }}</th>{% endfor %}</tr></thead><tbody>
-{% for r in p.rows %}<tr><td class="barang">{% if r.strong %}<strong>{{ r.label }}</strong>{% else %}{{ r.label }}{% endif %}</td>{% for n in r.cells %}<td class="angka">{% if r.strong %}<strong>{{ n|rupiah }}</strong>{% elif r.text %}{{ n }}{% else %}{{ n|rupiah }}{% endif %}</td>{% endfor %}</tr>
-{% endfor %}</tbody></table></div>
+{% include "finance/_kolom.html" with isi=p %}
 <p><small>Angka minus mengurangi laba.{% if p.gifts %} HPP terjual termasuk menu gratis Rp{{ p.gifts|rupiah }}.{% endif %} Umum berisi gudang dan pengeluaran yang bukan milik satu outlet. Laba bersih sebelum pajak penghasilan, dan mencakup data sampai sync terakhir tiap HP.</small></p>
 {% endif %}
 {% endblock %}
```

**`backend/finance/templates/finance/arus_kas.html`**: halamannya.

```diff
diff --git a/backend/finance/templates/finance/arus_kas.html b/backend/finance/templates/finance/arus_kas.html
new file mode 100644
index 0000000..c5247df
--- /dev/null
+++ b/backend/finance/templates/finance/arus_kas.html
@@ -0,0 +1,29 @@
+{% extends "finance/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Arus kas</h2>
+{% include "reports/_filter.html" %}
+{% if k %}
+{% if k.unsorted.n or k.goods_missing %}<div class="peringatan">
+  {% if k.unsorted.n %}<p>{{ k.unsorted.n|rupiah }} kas keluar (Rp{{ k.unsorted.total|rupiah }}) belum dipilih jenisnya, jadi belum dihitung di sini. <a href="{% url 'kas_keluar' %}?{{ query }}&amp;belum=on">Pilih jenisnya</a>.</p>{% endif %}
+  {% if k.goods_missing %}<p>Kasir mengambil Rp{{ k.for_goods|rupiah }} untuk beli bahan, tetapi pembelian yang dibayar baru Rp{{ k.bought|rupiah }}. Catat sisanya di <a href="{% url 'pembelian_create' %}">Pembelian</a>, atau isi tanggal bayarnya.</p>{% endif %}
+</div>{% endif %}
+<article>
+  <dl class="ringkas">
+    <div><dt>Arus bersih</dt><dd>{{ k.net|uang }}</dd></div>
+    <div><dt>Uang masuk</dt><dd>{{ k.in|uang }}</dd></div>
+    <div><dt>Uang keluar</dt><dd>{{ k.out|uang }}</dd></div>
+  </dl>
+</article>
+{% include "finance/_kolom.html" with isi=k %}
+<p><small>Pembelian dihitung di tanggal bayarnya. Uang masuk termasuk pajak, karena uangnya diterima lebih dulu.{% if k.added or k.deposit %} Tidak dihitung, karena uangnya hanya berpindah tempat: kas masuk Rp{{ k.added|rupiah }} dan setoran ke owner Rp{{ k.deposit|rupiah }}.{% endif %}{% if k.for_goods %} Kas keluar untuk beli bahan Rp{{ k.for_goods|rupiah }} dihitung lewat Pembelian.{% endif %}</small></p>
+{% if debts is not None %}
+<h3>Pembelian belum dibayar</h3>
+<p>Total sampai sekarang: <strong>Rp{{ debt|rupiah }}</strong></p>
+{% if more %}<p><small>Baru {{ debts|length }} pembelian terlama yang tampil.</small></p>{% endif %}
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="barang">Beli di</th><th class="angka">Total</th></tr></thead><tbody>
+{% for d in debts %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td class="barang">{{ d.supplier|default:"-" }}</td><td class="angka">{{ d.total|rupiah }}</td></tr>
+{% empty %}<tr><td colspan="3">Semua pembelian sudah dibayar.</td></tr>{% endfor %}
+</tbody></table></div>
+{% endif %}
+{% endif %}
+{% endblock %}
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Keuangan menyala di Arus kas.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index b18d66d..78981d5 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -5,7 +5,7 @@
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 <a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
-<a href="{% url 'keuangan' %}"{% if bagian in "keuangan margin pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
+<a href="{% url 'keuangan' %}"{% if bagian in "keuangan arus_kas margin pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/test_cashflow.py`**: lima test, angkanya dihitung tangan.

```diff
diff --git a/backend/tests/test_cashflow.py b/backend/tests/test_cashflow.py
new file mode 100644
index 0000000..42fe3b1
--- /dev/null
+++ b/backend/tests/test_cashflow.py
@@ -0,0 +1,109 @@
+"""Arus kas dan pembelian yang belum dibayar (docs/DESAIN-TEKNIS.md §7.7)."""
+import uuid
+from datetime import timedelta
+
+from django.urls import reverse
+from django.utils import timezone
+
+from core.models import Outlet, Tenant
+from core.tenancy import tenant_context
+from finance import views
+from finance.models import Expense, ExpenseCategory
+from sales.models import Payment, Sale
+from stock import warehouse
+from stock.models import Item, StockDoc
+from tests.factories import make_sale, make_shift, make_staff
+from tests.test_finance import HARI, ambil, teks  # noqa: F401
+
+
+def arus(client, **saring):
+    """{judul baris: isi kolomnya} di halaman Arus kas, dan judul kolomnya di kunci ''."""
+    r = client.get(reverse("arus_kas"), saring)
+    assert r.status_code == 200
+    return {row["label"]: row["cells"] for row in r.context["k"]["rows"]} | {"": r.context["k"]["columns"]}
+
+
+def beli(owner, harga, dibayar=HARI, tanggal=HARI, toko="Toko Jaya", barang="Kopi"):
+    doc = StockDoc(kind="PURCHASE", business_date=tanggal, supplier=toko, paid_on=dibayar, actor=owner)
+    warehouse.purchase(doc, [(Item.objects.get_or_create(name=barang)[0], 1000, harga)])
+    return doc
+
+
+def test_arus_kas_dari_semua_sumber(owner_client, owner, tctx, outlet, ambil):  # noqa: F811
+    """Angka harapannya dihitung tangan."""
+    kemang = Outlet.objects.create(code="KMG", name="Kemang")
+    Outlet.objects.create(code="LMA", name="Outlet lama", is_active=False)
+    andi = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=HARI, counted=95_000, expected=100_000)
+    budi = make_shift(kemang, make_staff(tctx, kemang, "Budi"), day=HARI, closed=False, counted=1, expected=100_000)
+    campur = make_sale(andi, 110_000)  # termasuk pajak 10.000, dibayar tunai 60.000 dan QRIS 50.000
+    Sale.objects.filter(pk=campur.pk).update(tax_total=10_000)
+    campur.payments.update(amount=60_000)
+    Payment.objects.create(id=uuid.uuid4(), sale=campur, method="QRIS", amount=50_000)
+    make_sale(andi, 70_000, voided=True)
+    make_sale(budi, 40_000)
+    beli(owner, 30_000)
+    beli(owner, 25_000, tanggal=HARI - timedelta(40))  # dibeli dulu, dibayar hari ini
+    beli(owner, 90_000, dibayar=None), beli(owner, 80_000, dibayar=HARI - timedelta(40), tanggal=HARI - timedelta(40))
+    warehouse.cancel(beli(owner, 500_000), owner)
+    kategori = {k.name: k for k in ExpenseCategory.ready()}
+    for nama, tempat, jumlah in (("Gaji", None, 20_000), ("Bensin dan parkir", outlet, 3_000), ("Ambil pribadi", None, 7_000)):
+        Expense.objects.create(business_date=HARI, category=kategori[nama], outlet=tempat, amount=jumlah, actor=owner)
+    Expense.objects.create(business_date=HARI, category=kategori["Gaji"], amount=600_000, actor=owner, cancelled_at=timezone.now())
+    ambil(2_000, dari=andi, purpose="EXPENSE", category=kategori["Bensin dan parkir"])
+    ambil(400_000, dari=andi, purpose="DEPOSIT"), ambil(11_000, dari=andi, purpose="PURCHASE"), ambil(9_000, "receh", "IN", dari=andi)
+    assert arus(owner_client) == {
+        "": ["Total", "Gerobak Sudirman", "Kemang", "Umum"],
+        "Tunai": [100_000, 60_000, 40_000, 0], "QRIS": [50_000, 50_000, 0, 0], "Selisih kas shift": [-5_000, -5_000, 0, 0],
+        "Uang masuk": [145_000, 105_000, 40_000, 0],
+        "Pembelian dibayar": [-55_000, 0, 0, -55_000], "Ambil pribadi": [-7_000, 0, 0, -7_000],
+        "Bensin dan parkir": [-5_000, -5_000, 0, 0], "Gaji": [-20_000, 0, 0, -20_000],
+        "Uang keluar": [-87_000, -5_000, 0, -82_000], "Arus bersih": [58_000, 100_000, 40_000, -82_000]}
+    isi = teks(owner_client.get(reverse("arus_kas")))
+    assert "Arus bersih Rp58.000 Uang masuk Rp145.000 Uang keluar Rp87.000" in isi
+    assert "kas masuk Rp9.000 dan setoran ke owner Rp400.000" in isi and "beli bahan Rp11.000 dihitung lewat Pembelian" in isi
+    assert "belum dipilih jenisnya" not in isi and "Kasir mengambil" not in isi
+    satu = arus(owner_client, outlet=outlet.pk)
+    assert satu[""] == ["Gerobak Sudirman"] and satu["Arus bersih"] == [100_000] and "Pembelian dibayar" not in satu and "Gaji" not in satu
+    assert "belum dibayar" not in teks(owner_client.get(reverse("arus_kas"), {"outlet": outlet.pk}))
+
+
+def test_pembelian_belum_dibayar(owner_client, owner, monkeypatch):
+    lama = beli(owner, 90_000, dibayar=None, tanggal=HARI - timedelta(400), toko="<b>Toko Jaya")
+    beli(owner, 10_000, dibayar=None, toko=""), beli(owner, 70_000)
+    warehouse.cancel(beli(owner, 500_000, dibayar=None), owner)
+    with tenant_context(Tenant.objects.create(name="Lain").pk):
+        beli(None, 33_000, dibayar=None)
+    r = owner_client.get(reverse("arus_kas"))
+    assert "Total sampai sekarang: Rp100.000" in teks(r) and [(d.supplier, d.total) for d in r.context["debts"]] == [("<b>Toko Jaya", 90_000), ("", 10_000)]
+    assert "&lt;b&gt;Toko Jaya" in r.content.decode() and reverse("catatan", args=[lama.pk]) in r.content.decode()
+    monkeypatch.setattr(views, "ROWS", 1)
+    r = owner_client.get(reverse("arus_kas"))
+    assert "Baru 1 pembelian terlama yang tampil." in teks(r) and len(r.context["debts"]) == 1 and "Rp100.000" in teks(r)
+    StockDoc.objects.update(paid_on=HARI)
+    assert "Semua pembelian sudah dibayar." in teks(owner_client.get(reverse("arus_kas")))
+
+
+def test_peringatan_arus_kas(owner_client, owner, outlet, ambil):  # noqa: F811
+    ambil(15_000), ambil(20_000, purpose="PURCHASE")
+    beli(owner, 12_000)
+    isi = teks(owner_client.get(reverse("arus_kas")))
+    assert "1 kas keluar (Rp15.000) belum dipilih jenisnya" in isi
+    assert "Kasir mengambil Rp20.000 untuk beli bahan, tetapi pembelian yang dibayar baru Rp12.000." in isi
+    assert "Kasir mengambil" not in teks(owner_client.get(reverse("arus_kas"), {"outlet": outlet.pk}))  # pembelian tidak tampil per outlet
+    beli(owner, 8_000)
+    assert "Kasir mengambil" not in teks(owner_client.get(reverse("arus_kas")))
+
+
+def test_yang_dibayar_adalah_harga_belinya(owner_client, owner):
+    """300 g kopi tumpah sebelum harganya diketahui, lalu 1.000 g dibeli Rp80.000. Koreksi HPP di catatan pembelian itu bukan uang."""
+    kopi = Item.objects.create(name="Kopi")
+    warehouse.waste(StockDoc(kind="WASTE", business_date=HARI, actor=owner), [(kopi, 300)])
+    beli(owner, 80_000)
+    assert kopi.entries.filter(kind="COST_FIX", doc__kind="PURCHASE").exists()
+    assert arus(owner_client)["Pembelian dibayar"] == [-80_000]
+
+
+def test_arus_kas_kosong_dan_filter_salah(owner_client, outlet):
+    assert arus(owner_client)["Arus bersih"] == [0, 0, 0]
+    r = owner_client.get(reverse("arus_kas"), {"dari": HARI, "sampai": HARI - timedelta(1)})
+    assert "harus sebelum" in teks(r) and "k" not in r.context
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 287b9ef..1acf350 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 6e600a1..04ca86d 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -31,7 +31,7 @@ def menu(client, url):
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
     ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"),
-    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"), ("margin", "Keuangan"),
+    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"), ("margin", "Keuangan"), ("arus_kas", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -68,7 +68,7 @@ def kolom_angka(html):
 
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
-    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}), ("biaya_list", set()), ("pengeluaran_list", {"Jumlah"}), ("keuangan", {"Total", "Gerobak Sudirman", "Umum"}),
+    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}), ("biaya_list", set()), ("pengeluaran_list", {"Jumlah"}), ("keuangan", {"Total", "Gerobak Sudirman", "Umum"}), ("arus_kas", {"Total", "Gerobak Sudirman", "Umum"}),
     ("pembelian_list", {"Total"}), ("racik_list", {"Takaran", "Jadi", "HPP per botol"}), ("kirim_list", {"Botol", "Nilai"}),
     ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
     ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 29ed917..1d26226 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -17,7 +17,7 @@ from tests.factories import make_sale, make_shift, make_staff
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
               "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
-              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin"]
+              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin", "arus_kas"]
 
 
 @pytest.fixture
```

**`docs/DESAIN-TEKNIS.md`**: §2, §7.7, dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index cf8b149..348d227 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -54,7 +54,7 @@ KaffePOS/
 │  ├─ sales/                 Shift, CashMovement, Sale, SaleItem, SaleItemModifier, Payment, totals.py, shifts.py (kas & void)
 │  ├─ reports/               beranda, laporan, transaksi, Excel, audit log
 │  ├─ stock/                 buku stok, pembelian, resep, racik, kirim, hitung stok, barang rusak
-│  ├─ finance/               pengeluaran, jenis kas keluar, laba rugi, margin
+│  ├─ finance/               pengeluaran, jenis kas keluar, laba rugi, arus kas, margin
 │  ├─ loyalty/               Member, CardActivation, StampRule, StampLedger, stamps.py, members.py, daily_jobs
 │  ├─ api/                   Django Ninja: device, sync, members, loyalty
 │  ├─ dashboard/             view & template owner/manager
@@ -506,7 +506,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
-### 7.7 Laba rugi
+### 7.7 Laba rugi dan arus kas
 Kode: `finance/queries.py`. Tidak ada tabel ringkasan: angkanya selalu dihitung dari transaksi, buku stok, shift, dan pengeluaran. Jadi void atau pembatalan yang dilakukan belakangan mengubah laba di tanggal aslinya.
 
 | Baris | Asal | Kolom |
@@ -522,6 +522,9 @@ Kode: `finance/queries.py`. Tidak ada tabel ringkasan: angkanya selalu dihitung
 - Setoran ke owner dan beli bahan tidak pernah masuk. Biaya bahan baru muncul sebagai HPP saat botolnya terjual, atau sebagai rusak dan selisih.
 - Kas keluar yang jenisnya belum dipilih tidak dihitung, dan disebutkan jumlahnya.
 - **Margin per menu dan kategori**: penjualan bersih satu transaksi dibagi ke itemnya menurut `line_total`, dengan pecahan Rupiah terbawa ke item berikutnya. Jadi jumlah laba kotor semua menu selalu sama dengan laba kotor di laba rugi. Menu dan kategori memakai nama saat transaksi.
+- **Arus kas** menghitung uang yang benar-benar masuk dan keluar. Masuk: pembayaran transaksi selesai per metode, termasuk pajak, dan selisih kas shift. Keluar: pembelian yang tidak dibatalkan menurut `paid_on`, di kolom Umum, dan semua kategori pengeluaran, juga yang di luar laba rugi.
+- Yang hanya berpindah tempat tidak dihitung di arus kas, tetapi disebutkan jumlahnya: kas masuk dan setoran ke owner. Kas keluar berjenis beli bahan dihitung lewat `paid_on` pembeliannya. Kalau jumlahnya melebihi pembelian yang dibayar di rentang itu, halamannya memperingatkan.
+- Hubungan keduanya: `arus bersih − laba bersih = pajak − pengeluaran di luar laba rugi − pembelian dibayar + HPP + rusak + selisih stok + koreksi`, dengan empat biaya terakhir dihitung positif.
 - Pemeriksaan silang: selama tidak ada HPP manual dan tambahan HPP modifier, `HPP + rusak + selisih + koreksi = stok awal + pembelian − nilai stok sekarang`.
 
 ## 8. Web
@@ -545,6 +548,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
 | `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
+| `/keuangan/arus-kas/` | Uang masuk per metode bayar, uang keluar, dan pembelian yang belum dibayar sampai sekarang (§7.7); hanya owner |
 | `/keuangan/margin/` | Penjualan bersih, HPP, laba kotor, dan margin per menu dan per kategori; hanya owner |
 | `/pengeluaran/`, `/pengeluaran/baru/`, `/pengeluaran/<id>/batal/` | Pengeluaran per tanggal dan outlet. Salah catat dibatalkan, dan pembatalannya masuk audit log; hanya owner |
 | `/kas-keluar/` | Memilih jenis tiap kas keluar dari HP: satu kategori pengeluaran, setoran ke owner, atau beli bahan; perubahannya masuk audit log; hanya owner |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Transaksi Rp110.000 (pajak Rp10.000), tunai Rp60.000 dan QRIS Rp50.000 | Tunai 60.000, QRIS 50.000 |
| Beli kopi Rp25.000 bulan lalu, dibayar hari ini | Pembelian dibayar hari ini −25.000 |
| Beli kopi Rp90.000, belum dibayar | Tidak mengurangi arus kas, tampil di Pembelian belum dibayar |
| Setoran ke owner Rp400.000 | Arus kas tidak berubah, disebutkan di catatan kaki |
| `dari` sesudah `sampai` (salah) | `Tanggal 'dari' harus sebelum 'sampai'.`, tanpa angka |
| Manager membuka alamatnya (salah) | 403 |

## Kriteria selesai

- [ ] Lima test di `test_cashflow.py` lulus.
- [ ] Semua test laba rugi yang lama lulus tanpa diubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_cashflow.py)
git status --porcelain
```

Hasil yang diharapkan: `193 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
