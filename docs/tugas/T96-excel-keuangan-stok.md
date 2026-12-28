# T96: Unduh Excel untuk Keuangan dan Stok

- Kotak: C
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: T95

## Tujuan

Semua halaman Keuangan dan laporan stok bisa diunduh ke Excel, dengan filter yang sama dan angka yang bisa dijumlah.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `docs/DESAIN-TEKNIS.md`: §7.6 dan §7.7
- `docs/DESAIN-TEKNIS.md`: §7.8
- `backend/reports/excel.py`: seluruhnya

## Boleh diubah

- `backend/reports/excel.py` (ubah)
- `backend/reports/views.py` (ubah)
- `backend/reports/templates/reports/_filter.html` (ubah)
- `backend/finance/excel.py` (baru)
- `backend/finance/views.py` (ubah)
- `backend/finance/urls.py` (ubah)
- `backend/stock/excel.py` (baru)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/tests/test_excel_uang_stok.py` (baru)
- `backend/tests/test_finance.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alamat: `/keuangan/excel/`, `/stok/laporan/excel/`, dan `/bahan/<id>/kartu/excel/`. Hanya owner. Filter salah: 400 `Filter tidak valid`.
- File Keuangan: Ringkasan, Laba rugi, Arus kas, Margin menu, Margin kategori, Pengeluaran, Kas keluar, dan Belum dibayar.
- File Stok: Ringkasan, Nilai botol, Nilai bahan, Beli per barang, Beli per pemasok, Pembelian, Racik per menu, Racik, dan Rusak dan selisih.
- Dengan satu outlet, lembar milik gudang dan Umum tidak ikut: Belum dibayar, Nilai bahan, serta semua lembar Beli, Pembelian, dan Racik.
- Isinya diambil dari fungsi yang sama dengan halamannya, tanpa batas 200 baris.
- Teks yang berawalan `=`, `+`, `-`, atau `@` tetap teks, juga di kepala kolom. Jangan dilonggarkan: nama outlet dan catatan kasir bisa berisi rumus.
- Lembar dan isi file Laporan yang lama tidak berubah.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T96-excel-keuangan-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/reports/excel.py`**: `workbook()` untuk file baru. `_sheet()` sekarang juga melindungi kepala kolom, membuang karakter kendali yang membuat unduhan gagal, dan tidak lagi melambat kalau barisnya banyak.

```diff
diff --git a/backend/reports/excel.py b/backend/reports/excel.py
index 537f2bf..495ec1d 100644
--- a/backend/reports/excel.py
+++ b/backend/reports/excel.py
@@ -3,6 +3,7 @@ import io
 
 from django.utils import timezone
 from openpyxl import Workbook
+from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
 from openpyxl.styles import Font
 
 from . import queries as q
@@ -14,14 +15,13 @@ RUPIAH = "#,##0"
 
 def _sheet(wb, title, header, rows, money_cols=(), money_rows=()):
     ws = wb.create_sheet(title)
-    ws.append(header)
+    for row in [header, *rows]:
+        ws.append([ILLEGAL_CHARACTERS_RE.sub("", value) if isinstance(value, str) else value for value in row])  # karakter kendali membuat openpyxl berhenti
+    for cell in (cell for row in ws.iter_rows() for cell in row):  # cegah formula injection: teks berawalan = + - @ tetap teks
+        if isinstance(cell.value, str) and cell.value[:1] in ("=", "+", "-", "@"):
+            cell.data_type = "s"
     for cell in ws[1]:
         cell.font = Font(bold=True)
-    for row in rows:
-        ws.append(list(row))
-        for cell in ws[ws.max_row]:  # cegah formula injection: teks berawalan = + - @ tetap teks
-            if isinstance(cell.value, str) and cell.value[:1] in ("=", "+", "-", "@"):
-                cell.data_type = "s"
     for col in money_cols:
         for (cell,) in ws.iter_rows(min_row=2, min_col=col, max_col=col):
             cell.number_format = RUPIAH
@@ -36,6 +36,25 @@ def _naive(dt):
     return timezone.localtime(dt).replace(tzinfo=None) if dt else None
 
 
+def workbook(usaha, form, notes, sheets):
+    """File .xlsx untuk halaman dengan filter tanggal: lembar Ringkasan berisi `notes`, lalu `sheets`: (judul, [kepala kolom], baris)."""
+    dari, sampai, outlet = (form.cleaned_data.get(name) for name in ("dari", "sampai", "outlet"))
+    head = [("Laporan", usaha), ("Periode", f"{dari:%d/%m/%Y} – {sampai:%d/%m/%Y}")]
+    if "outlet" in form.fields:
+        head.append(("Outlet", outlet.name if outlet else "Semua outlet"))
+    wb = Workbook()
+    wb.remove(wb.active)
+    for title, header, rows in [("Ringkasan", ["Keterangan", "Nilai"], [*head, *notes]), *sheets]:
+        _sheet(wb, title, header, rows)
+        for row in wb[title].iter_rows(min_row=2):
+            for cell in row:
+                if isinstance(cell.value, int):
+                    cell.number_format = RUPIAH
+    out = io.BytesIO()
+    wb.save(out)
+    return out.getvalue()
+
+
 def build_workbook(outlet_ids, dari, sampai, staff=None, judul=""):
     sales = q.sales_between(outlet_ids, dari, sampai, staff)
     s = q.summary(sales)
```

**`backend/reports/views.py`**: `download()`, `PeriodExcel`, dan alamat unduhan di `PeriodPage`.

```diff
diff --git a/backend/reports/views.py b/backend/reports/views.py
index 45efe9d..0a88ed5 100644
--- a/backend/reports/views.py
+++ b/backend/reports/views.py
@@ -5,6 +5,7 @@ from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
 from django.core.exceptions import PermissionDenied
 from django.http import HttpResponse
 from django.shortcuts import redirect
+from django.urls import reverse
 from django.utils import timezone
 from django.utils.dateparse import parse_date
 from django.views import View
@@ -16,7 +17,7 @@ from sales.models import Sale
 from sales.shifts import void_sale
 
 from . import queries as q
-from .excel import build_workbook
+from .excel import build_workbook, workbook
 from .filters import PeriodFilter, ReportFilter, TransactionFilter, allowed_outlets, default_dates, presets
 
 TABS = [("laporan", "Penjualan"), ("laporan_produk", "Produk"), ("laporan_shift", "Shift"),
@@ -36,9 +37,32 @@ def _filter(request, form_cls=ReportFilter):
     return data, form_cls(data, user=request.user)
 
 
+def download(body, name, form):
+    response = HttpResponse(body, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
+    response["Content-Disposition"] = f'attachment; filename="{name}-{form.cleaned_data["dari"]}_{form.cleaned_data["sampai"]}.xlsx"'
+    return response
+
+
+class PeriodExcel(View):
+    """Unduhan Excel untuk halaman dengan filter tanggal."""
+    filter_class = PeriodFilter
+    file_name = "laporan"
+
+    def get(self, request, **kwargs):
+        form = _filter(request, self.filter_class)[1]
+        if not form.is_valid():
+            return HttpResponse("Filter tidak valid", status=400)
+        return download(workbook(request.user.tenant.name, form, *self.content(form, **form.cleaned_data)), self.file_name, form)
+
+    def content(self, form, **choices):
+        """(baris tambahan di lembar Ringkasan, lembar-lembar lainnya)"""
+        raise NotImplementedError
+
+
 class PeriodPage(TemplateView):
     """Halaman dengan filter tanggal dan outlet. Tanpa pilihan, yang tampil bulan ini."""
     filter_class = PeriodFilter
+    excel = None  # alamat unduhan Excel-nya
 
     def get_context_data(self, **kwargs):
         today, data = timezone.localdate(), self.request.GET.copy()
@@ -46,7 +70,7 @@ class PeriodPage(TemplateView):
         data.setdefault("sampai", today.isoformat())
         last = today.replace(day=1) - timedelta(1)
         form = self.filter_class(data, self.request.user)
-        context = super().get_context_data(form=form, query=data.urlencode(), **kwargs,
+        context = super().get_context_data(form=form, query=data.urlencode(), excel=self.excel, **kwargs,
                                            presets=[*presets(today), ("Bulan lalu", last.replace(day=1), last)])
         return context | (self.figures(form, **form.cleaned_data) if form.is_valid() else {})
 
@@ -76,7 +100,7 @@ class Laporan(ReportAccess, TemplateView):
     def get_context_data(self, **kwargs):
         ctx = super().get_context_data(**kwargs)
         data, form = _filter(self.request)
-        ctx.update(form=form, tab=self.tab, tabs=TABS, presets=presets(timezone.localdate()),
+        ctx.update(form=form, tab=self.tab, tabs=TABS, presets=presets(timezone.localdate()), excel=reverse("laporan_excel"),
                    query=data.urlencode(), has_outlets=form.allowed.exists())
         if form.is_valid() and ctx["has_outlets"]:
             c = form.cleaned_data
@@ -101,9 +125,7 @@ class Excel(ReportAccess, View):
             return HttpResponse("Filter tidak valid", status=400)
         c = form.cleaned_data
         body = build_workbook(form.outlet_ids, c["dari"], c["sampai"], c["staf"], judul=request.user.tenant.name)
-        response = HttpResponse(body, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
-        response["Content-Disposition"] = f'attachment; filename="laporan-{c["dari"]}_{c["sampai"]}.xlsx"'
-        return response
+        return download(body, "laporan", form)
 
 
 class Transaksi(ReportAccess, ListView):
```

**`backend/reports/templates/reports/_filter.html`**: tombol Unduh Excel tampil di halaman yang punya alamat unduhan.

```diff
diff --git a/backend/reports/templates/reports/_filter.html b/backend/reports/templates/reports/_filter.html
index be65461..4e5ef87 100644
--- a/backend/reports/templates/reports/_filter.html
+++ b/backend/reports/templates/reports/_filter.html
@@ -9,6 +9,6 @@
     {% if form.struk %}<label>No struk <small>(semua tanggal)</small> {{ form.struk }}</label>
     <label>{{ form.tinjau }} {{ form.tinjau.label }}</label>{% endif %}
     {% if form.belum %}<label>{{ form.belum }} {{ form.belum.label }}</label>{% endif %}
-    <div class="aksi"><button type="submit">Tampilkan</button>{% if form.staf and not form.struk %} <a role="button" class="secondary" href="{% url 'laporan_excel' %}?{{ query }}">Unduh Excel</a>{% endif %}</div>
+    <div class="aksi"><button type="submit">Tampilkan</button>{% if excel %} <a role="button" class="secondary" href="{{ excel }}?{{ query }}">Unduh Excel</a>{% endif %}</div>
   </div>
 </form>
```

**`backend/finance/excel.py`**: isi file Keuangan.

```diff
diff --git a/backend/finance/excel.py b/backend/finance/excel.py
new file mode 100644
index 0000000..c36dc63
--- /dev/null
+++ b/backend/finance/excel.py
@@ -0,0 +1,38 @@
+"""Isi unduhan Excel halaman Keuangan. Angkanya diambil dari queries.py, sama dengan yang tampil di halamannya."""
+from sales.models import CashMovement
+
+from . import queries as q
+from .models import Expense
+
+
+def _table(report):
+    return ["Keterangan", *report["columns"]], [(row["label"], *row["cells"]) for row in report["rows"]]
+
+
+def _margin(rows):
+    return [(r["label"], r["qty"], r["net"], r["cost"], r["gross"], r["margin"], r["missing"]) for r in rows]
+
+
+def content(form, dari, sampai, outlet):
+    """(baris tambahan di lembar Ringkasan, lembar-lembar lainnya)"""
+    days, ids, general = (dari, sampai), form.outlet_ids, not outlet
+    profit, cash, margins = q.profit(form.chosen, *days, general), q.cashflow(form.chosen, *days, general), q.margins(ids, *days)
+    paid = Expense.objects.filter(business_date__range=days, **({"outlet": outlet} if outlet else {})).select_related(
+        "category", "outlet", "actor").defer("outlet__qris_image").order_by("business_date", "at")
+    taken = CashMovement.objects.filter(direction=CashMovement.Direction.OUT, shift__business_date__range=days, shift__outlet__in=ids).select_related(
+        "shift__outlet", "staff", "category").defer("shift__outlet__qris_image").order_by("shift__business_date", "at")
+    notes = [("Laba bersih", profit["net"]), ("Arus bersih", cash["net"]), ("Item terjual tanpa HPP", profit["missing"]),
+             ("Kas keluar yang belum dipilih jenisnya", profit["unsorted"]["n"]), ("Nilai kas keluar yang belum dipilih jenisnya", profit["unsorted"]["total"] or 0)]
+    header = ["Terjual", "Penjualan bersih", "HPP", "Laba kotor", "Margin", "Terjual tanpa HPP"]
+    sheets = [("Laba rugi", *_table(profit)), ("Arus kas", *_table(cash)),
+              ("Margin menu", ["Menu", *header], _margin(margins["menus"])), ("Margin kategori", ["Kategori", *header], _margin(margins["categories"])),
+              ("Pengeluaran", ["Tanggal", "Kategori", "Outlet", "Jumlah", "Catatan", "Dicatat oleh", "Masuk laba rugi", "Dibatalkan"],
+               [(e.business_date, e.category.name, e.outlet.name if e.outlet else "Umum", e.amount, e.note, e.actor.display_name,
+                 "Ya" if e.category.in_profit else "Tidak", "Ya" if e.cancelled_at else "") for e in paid]),
+              ("Kas keluar", ["Tanggal", "Outlet", "Staf", "Jumlah", "Catatan", "Jenis"],
+               [(m.shift.business_date, m.shift.outlet.name, m.staff.display_name, m.amount, m.note, m.purpose_label) for m in taken])]
+    if general:
+        debts = list(q.unpaid())
+        notes.append(("Pembelian belum dibayar sampai sekarang", sum(doc.total for doc in debts)))
+        sheets.append(("Belum dibayar", ["Tanggal", "Beli di", "Total"], [(d.business_date, d.supplier, d.total) for d in debts]))
+    return notes, sheets
```

**`backend/finance/views.py`**: `FinanceExcel`.

```diff
diff --git a/backend/finance/views.py b/backend/finance/views.py
index 6cf7621..bf9a003 100644
--- a/backend/finance/views.py
+++ b/backend/finance/views.py
@@ -11,10 +11,11 @@ from django.views.generic import FormView, ListView, View
 from core.audit import record
 from core.models import AuditLog
 from dashboard.views import OwnerRequired
-from reports.views import PeriodPage
+from reports.views import PeriodExcel, PeriodPage
 from sales.models import CashMovement
 
 from . import queries as q
+from .excel import content
 from .forms import CashOutFilter, CashOutForm, ExpenseForm
 from .models import Expense, ExpenseCategory
 
@@ -28,7 +29,14 @@ class FinancePage(OwnerRequired):
 
 
 class FilteredPage(FinancePage, PeriodPage):
-    pass
+    excel = reverse_lazy("keuangan_excel")
+
+
+class FinanceExcel(OwnerRequired, PeriodExcel):
+    file_name = "keuangan"
+
+    def content(self, form, **choices):
+        return content(form, **choices)
 
 
 class Profit(FilteredPage):
```

**`backend/finance/urls.py`**: satu alamat.

```diff
diff --git a/backend/finance/urls.py b/backend/finance/urls.py
index 52b10e3..0513ae9 100644
--- a/backend/finance/urls.py
+++ b/backend/finance/urls.py
@@ -8,6 +8,7 @@ from .models import ExpenseCategory
 urlpatterns = [
     path("keuangan/", views.Profit.as_view(), name="keuangan"),
     path("keuangan/arus-kas/", views.CashFlow.as_view(), name="arus_kas"),
+    path("keuangan/excel/", views.FinanceExcel.as_view(), name="keuangan_excel"),
     path("keuangan/margin/", views.Margin.as_view(), name="margin"),
     path("pengeluaran/", views.ExpenseList.as_view(), name="pengeluaran_list"),
     path("pengeluaran/baru/", views.ExpenseCreate.as_view(), name="pengeluaran_create"),
```

**`backend/stock/excel.py`**: isi file Stok dan kartu stok.

```diff
diff --git a/backend/stock/excel.py b/backend/stock/excel.py
new file mode 100644
index 0000000..4fa3650
--- /dev/null
+++ b/backend/stock/excel.py
@@ -0,0 +1,49 @@
+"""Isi unduhan Excel laporan stok. Angkanya diambil dari reports.py, sama dengan yang tampil di halamannya."""
+from . import reports
+from .models import StockEntry
+
+
+def _per_unit(item, price):
+    """Harga per kg, liter, atau pcs, dan nama satuannya."""
+    size, name = item.BIG_UNIT[item.unit]
+    return round(price * size), name
+
+
+def content(form, dari, sampai, outlet):
+    """(baris tambahan di lembar Ringkasan, lembar-lembar lainnya)"""
+    days, general = (dari, sampai), not outlet
+    worth, damage = reports.worth(form.chosen, *days, general), reports.damage(form.chosen, *days, general)
+    notes = [("Nilai stok di awal periode", worth["before"]), ("Nilai stok di akhir periode", worth["total"]), ("Rusak dan selisih stok", damage["total"]["value"])]
+    sheets = [("Nilai botol", ["Menu", *(f"{name} ({what})" for name in worth["columns"] for what in ("botol", "Rp")), "Total (botol)", "Total (Rp)"],
+               [(r["menu"].name, *(n for c in r["cells"] for n in ((c["qty"], c["value"]) if c else (0, 0))), r["qty"], r["value"]) for r in worth["bottles"]])]
+    if general:
+        buy, header = reports.purchases(*days), ["Tanggal", "Beli di", "Barang", "Jumlah", "Satuan", "Total", "Dibayar", "Dicatat oleh"]
+        lines = StockEntry.objects.filter(kind=StockEntry.Kind.PURCHASE, doc__cancelled_at=None, business_date__range=days).select_related(
+            "item__product", "item__outlet", "doc", "actor").defer("item__product__photo", "item__outlet__qris_image").order_by("business_date", "pk")
+        notes += [("Total belanja", buy["total"]), ("Belanja yang belum dibayar", buy["unpaid"])]
+        sheets += [
+            ("Nilai bahan", ["Bahan", "Stok", "Satuan", "Harga rata-rata", "Per", "Nilai"],
+             [(c["name"], c["qty"], c["item"].unit, *(_per_unit(c["item"], c["value"] / c["qty"]) if c["qty"] else ("-", "-")), c["value"]) for c in worth["goods"]]),
+            ("Beli per barang", ["Barang", "Jumlah", "Satuan", "Total", "Berapa kali", "Harga rata-rata", "Termurah", "Termahal", "Terakhir", "Per"],
+             [(r["name"], r["qty"], r["item"].unit, r["value"], r["times"],
+               *(_per_unit(r["item"], price)[0] for price in (r["value"] / r["qty"], min(r["prices"]), max(r["prices"]), r["prices"][-1])),
+               _per_unit(r["item"], 0)[1]) for r in buy["goods"]]),
+            ("Beli per pemasok", ["Beli di", "Total", "Berapa kali", "Belum dibayar"], [(r["name"], r["value"], len(r["docs"]), r["unpaid"]) for r in buy["shops"]]),
+            ("Pembelian", header, [(e.business_date, e.doc.supplier, str(e.item), e.qty, e.item.unit, e.value, e.doc.paid_on or "Belum",
+                                    e.actor.display_name if e.actor else "") for e in lines]),
+            ("Racik per menu", ["Menu", "Berapa kali", "Takaran", "Jadi", "Hasil", "HPP rata-rata", "Termurah", "Termahal", "Terakhir"],
+             [(r["name"], r["times"], r["planned"], r["made"], r["yield"], r["average"], r["low"], r["high"], r["last"]) for r in reports.cooking(*days)]),
+            ("Racik", ["Tanggal", "Menu", "Takaran", "Jadi", "Biaya bahan", "HPP per botol", "Dicatat oleh"],
+             [(d.business_date, d.product.name, d.planned, d.made, d.cost, round(d.cost / d.made), d.actor.display_name if d.actor else "") for d in reports.batches(*days)])]
+    sheets.append(("Rusak dan selisih", ["Barang", "Satuan", "Rusak", "Nilai rusak", "Selisih", "Nilai selisih", "Total"],
+                   [(r["name"], r["item"].unit, r["WASTE_qty"], r["WASTE_value"], r["COUNT_qty"], r["COUNT_value"], r["value"]) for r in damage["goods"]]))
+    return notes, sheets
+
+
+def card(item, dari, sampai):
+    """Sama, untuk kartu stok satu barang."""
+    found = reports.card(item, dari, sampai)
+    rows = [(r["date"], r["what"], r["qty"], r["left"], r["value"], r["worth"], r.get("by", ""), "Ya" if r["gone"] else "") for r in found["rows"]]
+    return [("Barang", str(item)), ("Satuan", item.unit)], [
+        ("Kartu stok", ["Tanggal", "Kejadian", "Jumlah", "Sisa", "Nilai", "Nilai sisa", "Dicatat oleh", "Dibatalkan"],
+         [(dari, "Sisa awal", None, found["first"][0], None, found["first"][1]), *rows, (sampai, "Sisa akhir", None, found["last"][0], None, found["last"][1])])]
```

**`backend/stock/views.py`**: `StockExcel` dan `ItemCardExcel`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index ece3d1d..0155804 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -6,7 +6,7 @@ from django.core.exceptions import PermissionDenied, ValidationError
 from django.db import transaction
 from django.db.models import F, Max, Prefetch, Q, Sum
 from django.shortcuts import get_object_or_404, redirect
-from django.urls import reverse_lazy
+from django.urls import reverse, reverse_lazy
 from django.utils.functional import cached_property
 from django.views.generic import FormView, ListView, TemplateView, View
 
@@ -16,9 +16,9 @@ from core.models import AuditLog, User
 from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
 from reports.filters import DateFilter, allowed_outlets
-from reports.views import PeriodPage, ReportAccess
+from reports.views import PeriodExcel, PeriodPage, ReportAccess
 
-from . import ledger, reports, warehouse
+from . import excel, ledger, reports, warehouse
 from .forms import CookForm, CountForm, MinimumForm, MoveForm, PaidForm, RecipeForm, WasteForm
 from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry, stocked_menus
 
@@ -427,7 +427,7 @@ class WasteCreate(ReportAccess, AtPlace, DocCreate):
 
 class StockReport(StockPage, PeriodPage):
     """Halaman di tab Laporan. `page` adalah tautan yang ditandai di stock/_laporan.html."""
-    tab = "stok_nilai"
+    tab, excel = "stok_nilai", reverse_lazy("stok_excel")
     pages = [("stok_nilai", "Nilai stok"), ("stok_beli", "Pembelian"), ("stok_racik", "Racik"), ("stok_rusak", "Rusak dan selisih")]
 
 
@@ -439,14 +439,20 @@ class ValueReport(StockReport):
         return {"n": reports.worth(form.chosen, dari, sampai, general=not outlet), "sampai": sampai}
 
 
-class ItemCard(StockPage, PeriodPage):
-    template_name = "stock/kartu.html"
-    filter_class = DateFilter
-
+class ItemByID:
     @cached_property
     def item(self):
         return get_object_or_404(Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image"), pk=self.kwargs["pk"])
 
+
+class ItemCard(ItemByID, StockPage, PeriodPage):
+    template_name = "stock/kartu.html"
+    filter_class = DateFilter
+
+    @property
+    def excel(self):
+        return reverse("kartu_excel", args=[self.item.pk])
+
     @property
     def tab(self):
         return "botol_list" if self.item.product else "bahan_list"
@@ -455,6 +461,21 @@ class ItemCard(StockPage, PeriodPage):
         return {"card": reports.card(self.item, dari, sampai)}
 
 
+class ItemCardExcel(ItemByID, OwnerRequired, PeriodExcel):
+    filter_class = DateFilter
+    file_name = "kartu-stok"
+
+    def content(self, form, dari, sampai):
+        return excel.card(self.item, dari, sampai)
+
+
+class StockExcel(OwnerRequired, PeriodExcel):
+    file_name = "stok"
+
+    def content(self, form, **choices):
+        return excel.content(form, **choices)
+
+
 class PurchaseReport(StockReport):
     template_name = "stock/laporan_beli.html"
     page = "stok_beli"
```

**`backend/stock/urls.py`**: dua alamat.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index e1f06f2..d21aee0 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -12,6 +12,7 @@ urlpatterns = [
     path("bahan/", views.ItemList.as_view(), name="bahan_list"),
     path("bahan/<uuid:pk>/stok/", views.ItemStock.as_view(), name="bahan_stok"),
     path("bahan/<uuid:pk>/kartu/", views.ItemCard.as_view(), name="bahan_kartu"),
+    path("bahan/<uuid:pk>/kartu/excel/", views.ItemCardExcel.as_view(), name="kartu_excel"),
     path("pembelian/", views.DocList.as_view(kinds=[Kind.PURCHASE], tab="pembelian_list", template_name="stock/pembelian_list.html"),
          name="pembelian_list"),
     path("pembelian/baru/", views.DocCreate.as_view(form_class=PurchaseForm, tab="pembelian_list", template_name="stock/pembelian_form.html"),
@@ -37,5 +38,6 @@ urlpatterns = [
     path("stok/laporan/pembelian/", views.PurchaseReport.as_view(), name="stok_beli"),
     path("stok/laporan/racik/", views.CookReport.as_view(), name="stok_racik"),
     path("stok/laporan/rusak/", views.DamageReport.as_view(), name="stok_rusak"),
+    path("stok/laporan/excel/", views.StockExcel.as_view(), name="stok_excel"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/tests/test_excel_uang_stok.py`**: lima test yang membandingkan isi file dengan halamannya.

```diff
diff --git a/backend/tests/test_excel_uang_stok.py b/backend/tests/test_excel_uang_stok.py
new file mode 100644
index 0000000..dd79fee
--- /dev/null
+++ b/backend/tests/test_excel_uang_stok.py
@@ -0,0 +1,99 @@
+"""Unduhan Excel Keuangan dan Stok (docs/DESAIN-TEKNIS.md §8.1): isinya harus sama dengan halamannya."""
+import io
+import uuid
+from datetime import datetime
+
+from django.urls import reverse
+from django.utils import timezone
+from openpyxl import load_workbook
+
+from core.models import Outlet
+from finance.models import Expense, ExpenseCategory
+from sales.models import SaleItem
+from stock import warehouse
+from stock.models import Item, Recipe, RecipeLine, StockDoc
+from tests.factories import make_sale
+from tests.test_cashflow import beli
+from tests.test_finance import HARI, ambil  # noqa: F401
+from tests.test_stock_reports import catat, es, lalu, usaha  # noqa: F401
+
+SARING = {"dari": lalu(30), "sampai": HARI}
+
+
+def buka(client, nama, *args, **saring):
+    """{judul lembar: [isi baris]}, tanpa kepala kolomnya."""
+    r = client.get(reverse(nama, args=args), SARING | saring)
+    assert r.status_code == 200 and r["Content-Disposition"].endswith(f'{lalu(30)}_{HARI}.xlsx"')
+    return {ws.title: [row for row in ws.iter_rows(min_row=2, values_only=True)] for ws in load_workbook(io.BytesIO(r.content))}
+
+
+def test_excel_keuangan_sama_dengan_halamannya(owner_client, owner, outlet, ambil):  # noqa: F811
+    keluar = ambil(15_000, "=1+1\x07 es batu")
+    make_sale(keluar.shift, 50_000)
+    SaleItem.objects.update(cost=20_000)
+    kategori = {k.name: k for k in ExpenseCategory.ready()}
+    Expense.objects.create(business_date=HARI, category=kategori["Gaji"], amount=5_000, note="Andi", actor=owner)
+    Expense.objects.create(business_date=HARI, category=kategori["Ambil pribadi"], outlet=outlet, amount=7_000, actor=owner)
+    Expense.objects.create(business_date=lalu(1), category=kategori["Gaji"], amount=600_000, actor=owner, cancelled_at=timezone.now())
+    beli(owner, 30_000, dibayar=None)
+    isi = buka(owner_client, "keuangan_excel")
+    assert list(isi) == ["Ringkasan", "Laba rugi", "Arus kas", "Margin menu", "Margin kategori", "Pengeluaran", "Kas keluar", "Belum dibayar"]
+    for lembar, halaman, kunci in (("Laba rugi", "keuangan", "p"), ("Arus kas", "arus_kas", "k")):
+        assert isi[lembar] == [(b["label"], *b["cells"]) for b in owner_client.get(reverse(halaman), SARING).context[kunci]["rows"]]
+    ringkasan = dict(isi["Ringkasan"])
+    assert ringkasan["Laba bersih"] == isi["Laba rugi"][-1][1] and ringkasan["Arus bersih"] == 38_000 and ringkasan["Outlet"] == "Semua outlet"
+    assert ringkasan["Nilai kas keluar yang belum dipilih jenisnya"] == 15_000 and ringkasan["Pembelian belum dibayar sampai sekarang"] == 30_000
+    tanggal = datetime(HARI.year, HARI.month, HARI.day)
+    assert isi["Kas keluar"] == [(tanggal, "Gerobak Sudirman", "Andi", 15_000, "=1+1 es batu", "Belum dipilih")]
+    assert isi["Pengeluaran"].pop(0)[1:] == ("Gaji", "Umum", 600_000, None, "Pak Owner", "Ya", "Ya")  # yang dibatalkan tetap tertulis, dengan tanda
+    assert sorted(isi["Pengeluaran"]) == [(tanggal, "Ambil pribadi", "Gerobak Sudirman", 7_000, None, "Pak Owner", "Tidak", None),
+                                          (tanggal, "Gaji", "Umum", 5_000, "Andi", "Pak Owner", "Ya", None)]
+    assert [b[1:6] for b in isi["Margin menu"]] == [(1, 50_000, 20_000, 30_000, "60%")] and isi["Belum dibayar"] == [(tanggal, "Toko Jaya", 30_000)]
+    satu = buka(owner_client, "keuangan_excel", outlet=outlet.pk)
+    assert "Belum dibayar" not in satu and dict(satu["Ringkasan"])["Outlet"] == "Gerobak Sudirman" and len(satu["Pengeluaran"]) == 1
+
+
+def test_excel_stok_sama_dengan_halamannya(owner_client, usaha, es, outlet, catat):  # noqa: F811
+    resep = Recipe.objects.create(product=es, yield_qty=10)
+    RecipeLine.objects.create(recipe=resep, item=usaha["kopi"], qty=100)
+    warehouse.cook(catat("COOK", 1, product=es, planned=10), resep, 8)
+    isi = buka(owner_client, "stok_excel")
+    assert list(isi) == ["Ringkasan", "Nilai botol", "Nilai bahan", "Beli per barang", "Beli per pemasok", "Pembelian", "Racik per menu", "Racik", "Rusak dan selisih"]
+    ringkasan = dict(isi["Ringkasan"])
+    assert (ringkasan["Nilai stok di akhir periode"], ringkasan["Rusak dan selisih stok"], ringkasan["Total belanja"]) == (312_000, -8_000, 140_000)
+    assert isi["Nilai bahan"] == [("Kopi", 1900, "g", 120_000, "kg", 228_000)]
+    assert isi["Nilai botol"] == [("Es Kopi", 14, 60_000, 3, 24_000, 17, 84_000)]
+    assert isi["Beli per barang"] == [("Kopi", 1000, "g", 140_000, 1, 140_000, 140_000, 140_000, 140_000, "kg")]
+    assert isi["Beli per pemasok"] == [("Toko Jaya", 140_000, 1, 0)] and [b[1:6] for b in isi["Pembelian"]] == [("Toko Jaya", "Kopi", 1000, "g", 140_000)]
+    assert isi["Racik per menu"] == [("Es Kopi", 1, 10, 8, "80%", 1_500, 1_500, 1_500, 1_500)] and [b[1:] for b in isi["Racik"]] == [("Es Kopi", 10, 8, 12_000, 1_500, "Pak Owner")]
+    assert isi["Rusak dan selisih"] == [("Es Kopi (Gerobak Sudirman)", "pcs", -1, -8_000, 0, 0, -8_000)]
+    assert list(buka(owner_client, "stok_excel", outlet=outlet.pk)) == ["Ringkasan", "Nilai botol", "Rusak dan selisih"]
+
+
+def test_excel_kartu_stok(owner_client, usaha):  # noqa: F811
+    isi = buka(owner_client, "kartu_excel", usaha["outlet"].pk)
+    assert dict(isi["Ringkasan"])["Barang"] == "Es Kopi (Gerobak Sudirman)" and "Outlet" not in dict(isi["Ringkasan"])
+    assert [b[1:6] for b in isi["Kartu stok"]] == [("Sisa awal", None, 0, None, 0), ("Kirim ke outlet", 4, 4, 32_000, 32_000),
+                                                   ("Barang rusak", -1, 3, -8_000, 24_000), ("Sisa akhir", None, 3, None, 24_000)]
+    assert owner_client.get(reverse("kartu_excel", args=[uuid.uuid4()]), SARING).status_code == 404
+
+
+def test_nama_outlet_di_kepala_kolom_tetap_teks(owner_client, outlet):
+    Outlet.objects.create(code="KMG", name="=1+1")
+    r = owner_client.get(reverse("keuangan_excel"), SARING)
+    sel = load_workbook(io.BytesIO(r.content))["Laba rugi"]["C1"]
+    assert (sel.value, sel.data_type, sel.font.bold) == ("=1+1", "s", True)
+
+
+def test_tombol_unduh_dan_unduhan_kosong(owner_client, outlet):
+    kopi = Item.objects.create(name="Kopi")
+    for halaman, alamat in (("keuangan", "/keuangan/excel/"), ("arus_kas", "/keuangan/excel/"), ("stok_rusak", "/stok/laporan/excel/"), ("stok_beli", "/stok/laporan/excel/"),
+                            ("laporan", "/laporan/excel/"), ("bahan_kartu", f"/bahan/{kopi.pk}/kartu/excel/")):
+        args = [kopi.pk] if halaman == "bahan_kartu" else []
+        html = owner_client.get(reverse(halaman, args=args), SARING).content.decode()
+        assert f'href="{alamat}?dari={lalu(30)}&amp;sampai={HARI}">Unduh Excel</a>' in html
+        r = owner_client.get(alamat, SARING)
+        assert r.status_code == 200 and r.content[:2] == b"PK"
+        assert owner_client.get(alamat, {"dari": HARI, "sampai": lalu(1)}).status_code == 400
+    assert owner_client.get("/keuangan/excel/").status_code == 200 and not StockDoc.objects.exists()
+    assert "Unduh Excel" not in owner_client.get(reverse("transaksi")).content.decode()
```

**`backend/tests/test_finance.py`**: halaman Keuangan sekarang punya tombol Unduh Excel.

```diff
diff --git a/backend/tests/test_finance.py b/backend/tests/test_finance.py
index 3158b06..0fee8a9 100644
--- a/backend/tests/test_finance.py
+++ b/backend/tests/test_finance.py
@@ -115,7 +115,7 @@ def test_pengeluaran_disaring_tanggal_dan_outlet(owner_client, owner, outlet):
     assert "Total: Rp4.000.000" in teks(r) and 'aria-current="true">Bulan lalu</a>' in r.content.decode()
     r = owner_client.get(url, {"dari": HARI, "sampai": HARI - timedelta(1)})
     assert "harus sebelum" in teks(r) and "Total:" not in teks(r)
-    assert "Staf" not in r.content.decode().split("<main")[1] and "Unduh Excel" not in teks(r)
+    assert "Staf" not in r.content.decode().split("<main")[1] and "Unduh Excel" in teks(r)
 
 
 def test_daftar_panjang_disebutkan_terpotong(owner_client, owner, monkeypatch):
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 0f1b774..f0e2bc7 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/", "/stok/laporan/pembelian/", "/stok/laporan/racik/", "/stok/laporan/rusak/", "/bahan/{id}/kartu/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/", "/stok/laporan/pembelian/", "/stok/laporan/racik/", "/stok/laporan/rusak/", "/stok/laporan/excel/", "/bahan/{id}/kartu/excel/", "/keuangan/excel/", "/bahan/{id}/kartu/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index d0cf669..b32465f 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -61,7 +61,8 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert client.get(detail).status_code == client.post(detail, {"card": 1}).status_code == 404
     stok = reverse("bahan_stok", args=[two_tenants["b"]["objects"]["bahan"].pk])
     assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
-    assert client.get(reverse("bahan_kartu", args=[two_tenants["b"]["objects"]["bahan"].pk])).status_code == 404
+    for name in ("bahan_kartu", "kartu_excel"):
+        assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["bahan"].pk])).status_code == 404, name
     for name in ("botol", "resep", "racik_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404, name
     for name in ("kirim_create", "retur_create", "minimum", "hitung_create", "rusak_create"):
```

**`docs/DESAIN-TEKNIS.md`**: §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 4a79fc3..0be5c96 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -560,6 +560,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/stok/laporan/` | Nilai stok di akhir satu tanggal, per bahan dan per menu di setiap lokasi (§7.8); hanya owner |
 | `/stok/laporan/pembelian/`, `/stok/laporan/racik/` | Belanja per barang (dengan harga termurah, termahal, dan terakhir) dan per pemasok; hasil racik per menu dibanding takarannya, beserta HPP per botolnya; hanya owner |
 | `/stok/laporan/rusak/` | Barang rusak dan selisih hitung stok, per lokasi dan per barang; hanya owner |
+| `/keuangan/excel/`, `/stok/laporan/excel/`, `/bahan/<id>/kartu/excel/` | Unduhan Excel halaman Keuangan, laporan stok, dan satu kartu stok, dengan filter yang sama; hanya owner |
 | `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
 | `/keuangan/arus-kas/` | Uang masuk per metode bayar, uang keluar, dan pembelian yang belum dibayar sampai sekarang (§7.7); hanya owner |
 | `/keuangan/margin/` | Penjualan bersih, HPP, laba kotor, dan margin per menu dan per kategori; hanya owner |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Unduh dari Laba rugi, 1–28 Desember | `keuangan-2026-12-01_2026-12-28.xlsx` |
| Catatan kas `=1+1` | Tertulis sebagai teks, tidak dihitung |
| Outlet bernama `=1+1` | Kepala kolomnya tetap teks |
| Catatan berisi karakter kendali | File tetap jadi, karakternya dibuang |
| `dari` sesudah `sampai` (salah) | 400 |
| Manager membuka alamatnya (salah) | 403 |

## Kriteria selesai

- [ ] Lima test di `test_excel_uang_stok.py` lulus.
- [ ] Test Excel yang lama lulus tanpa diubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_reports_excel.py tests/test_reports_views.py tests/test_stock_reports.py tests/test_excel_uang_stok.py)
git status --porcelain
```

Hasil yang diharapkan: `244 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
