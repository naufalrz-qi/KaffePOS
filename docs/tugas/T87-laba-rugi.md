# T87: Laba rugi per outlet

- Kotak: C
- Fitur: Keuangan (Paket 10)
- Bergantung pada: T86

## Tujuan

Owner melihat penjualan bersih, HPP, kerugian stok, selisih kas, pengeluaran, dan laba bersih, per outlet dan Umum, untuk tanggal yang dipilih.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `docs/DESAIN-TEKNIS.md`: §7.6
- `backend/reports/queries.py`: `sales_between` dan `summary`
- `backend/stock/warehouse.py`: `count`, `waste`, dan `cancel`

## Boleh diubah

- `backend/finance/queries.py` (baru)
- `backend/finance/views.py` (ubah)
- `backend/finance/urls.py` (ubah)
- `backend/finance/templates/finance/laba_rugi.html` (baru)
- `backend/reports/templatetags/rupiah.py` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_finance.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `profit(outlets, dari, sampai, general=True)`. Asal tiap baris ada di tabel §7.7 di diff `docs/DESAIN-TEKNIS.md`. Angka yang mengurangi laba bernilai minus, jadi tiap kolom bisa dijumlahkan dari atas ke bawah.
- Kolom: Total, tiap outlet, lalu Umum. Umum berisi gudang dan pengeluaran tanpa outlet, dan tidak pernah dibagi ke outlet. Kalau satu outlet dipilih, hanya kolom outlet itu yang tampil, tanpa Umum.
- Outlet nonaktif hanya tampil kalau punya angka di tanggal itu.
- Barang rusak dan hitung stok yang dibatalkan dianggap tidak pernah ada. Stok awal dari hitungan pertama bukan keuntungan.
- Setoran ke owner, beli bahan, dan kategori di luar laba rugi tidak pernah masuk.
- Halaman memperingatkan kas keluar yang belum dipilih jenisnya (jumlah, total, dan tautan ke halamannya dengan tanggal yang sama), dan jumlah item terjual tanpa HPP.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T87-laba-rugi.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/finance/queries.py`**: `profit`.

```diff
diff --git a/backend/finance/queries.py b/backend/finance/queries.py
new file mode 100644
index 0000000..32530fc
--- /dev/null
+++ b/backend/finance/queries.py
@@ -0,0 +1,68 @@
+"""Angka keuangan (docs/DESAIN-TEKNIS.md §7.7), dihitung langsung dari transaksi, buku stok, shift, dan pengeluaran."""
+from collections import Counter, defaultdict
+
+from django.db.models import Count, F, Q, Sum
+
+from reports.queries import sales_between
+from sales.models import CashMovement, Sale, SaleItem, Shift
+from stock.models import StockEntry
+
+from .models import Expense
+
+Kind = StockEntry.Kind
+
+
+def _sums(rows, place, value):
+    """{ID outlet: jumlah}. None = Umum."""
+    return Counter({key: n or 0 for key, n in rows.order_by().values_list(place).annotate(n=Sum(value))})
+
+
+def percent(part, whole):
+    return f"{round(100 * part / whole)}%" if whole > 0 else "-"
+
+
+def profit(outlets, dari, sampai, general=True):
+    """Laba rugi. Satu kolom per outlet di `outlets`, dan `general` = tambah kolom Umum: gudang dan pengeluaran tanpa outlet.
+    Angka yang mengurangi laba bernilai minus, jadi setiap kolom bisa dijumlahkan dari atas ke bawah."""
+    ids, days = [outlet.pk for outlet in outlets], (dari, sampai)
+
+    def at(place):
+        found = Q(**{f"{place}__in": ids})
+        return found | Q(**{place: None}) if general else found
+
+    sales = sales_between(ids, dari, sampai).filter(status=Sale.Status.COMPLETED)
+    items = SaleItem.objects.filter(sale__in=sales)
+    entries = StockEntry.objects.filter(at("item__outlet"), business_date__range=days)
+    # Catatan yang dibatalkan dianggap tidak pernah ada, dan stok awal dari hitungan pertama bukan selisih
+    losses = entries.filter(kind__in=[Kind.WASTE, Kind.COUNT], doc__cancelled_at=None)
+    shifts = Shift.objects.filter(outlet__in=ids, business_date__range=days, closed_at__isnull=False)
+    taken = CashMovement.objects.filter(shift__outlet__in=ids, shift__business_date__range=days, direction=CashMovement.Direction.OUT)
+    paid = Expense.objects.filter(at("outlet"), business_date__range=days, cancelled_at=None)
+
+    net = _sums(sales, "outlet", F("total") - F("tax_total"))
+    cost = _sums(items, "sale__outlet", -F("cost"))
+    others = [("Rusak dan selisih stok", _sums(losses, "item__outlet", "value")),
+              ("Koreksi HPP", _sums(entries.filter(kind=Kind.COST_FIX), "item__outlet", "value")),
+              ("Selisih kas shift", _sums(shifts, "outlet", F("counted_cash") - F("expected_cash")))]
+    spent = defaultdict(Counter)  # nama kategori → {ID outlet: jumlah}
+    for rows, place in ((paid, "outlet"), (taken, "shift__outlet")):
+        for name, key, n in rows.filter(category__in_profit=True).order_by().values_list("category__name", place).annotate(n=Sum("amount")):
+            spent[name][key] -= n
+    expenses = sorted(spent.items())
+
+    parts = [net, cost, *(amounts for _, amounts in [*others, *expenses])]
+    columns = [(o.pk, o.name) for o in outlets if o.is_active or not general or any(part[o.pk] for part in parts)] + ([(None, "Umum")] if general else [])
+
+    def line(label, *amounts, strong=False):
+        cells = [sum(part[key] for part in amounts) for key, _ in columns]
+        return {"label": label, "cells": [sum(cells), *cells] if len(cells) > 1 else cells, "strong": strong}
+
+    sold, gross = line("Penjualan bersih", net), line("Laba kotor", net, cost, strong=True)
+    margin = {"label": "Margin kotor", "cells": [percent(g, n) for g, n in zip(gross["cells"], sold["cells"])], "text": True}
+    rows = [sold, line("HPP terjual", cost), gross, margin, *(line(label, amounts) for label, amounts in [*others, *expenses]),
+            line("Laba bersih", *parts, strong=True)]
+    extra = items.aggregate(missing=Sum("qty", filter=Q(cost=None)), gifts=Sum("cost", filter=Q(is_reward=True)))
+    return {"columns": [*(["Total"] if len(columns) > 1 else []), *(name for _, name in columns)], "rows": rows,
+            "sold": sold["cells"][0], "gross": gross["cells"][0], "margin": margin["cells"][0], "net": rows[-1]["cells"][0],
+            "spent": -sum(amounts.total() for _, amounts in expenses), "missing": extra["missing"] or 0, "gifts": extra["gifts"] or 0,
+            "unsorted": taken.filter(purpose="").aggregate(n=Count("pk"), total=Sum("amount"))}
```

**`backend/finance/views.py`**: `Profit`.

```diff
diff --git a/backend/finance/views.py b/backend/finance/views.py
index af5a612..14b915f 100644
--- a/backend/finance/views.py
+++ b/backend/finance/views.py
@@ -15,6 +15,7 @@ from dashboard.views import OwnerRequired
 from reports.filters import presets
 from sales.models import CashMovement
 
+from . import queries as q
 from .forms import CashOutFilter, CashOutForm, ExpenseForm, FinanceFilter
 from .models import Expense, ExpenseCategory
 
@@ -23,8 +24,8 @@ ROWS = 200  # baris terbanyak di satu halaman
 
 class FinancePage(OwnerRequired):
     """Halaman di menu Keuangan. `tab` adalah tautan yang ditandai di finance/base.html."""
-    tab = "pengeluaran_list"
-    tabs = [("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]
+    tab = "keuangan"
+    tabs = [("keuangan", "Laba rugi"), ("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]
 
 
 class FilteredPage(FinancePage, TemplateView):
@@ -46,8 +47,16 @@ class FilteredPage(FinancePage, TemplateView):
         raise NotImplementedError
 
 
+class Profit(FilteredPage):
+    template_name = "finance/laba_rugi.html"
+
+    def figures(self, form, dari, sampai, outlet):
+        return {"p": q.profit([outlet] if outlet else list(form.allowed.defer("qris_image")), dari, sampai, general=not outlet)}
+
+
 class ExpenseList(FilteredPage):
     template_name = "finance/pengeluaran_list.html"
+    tab = "pengeluaran_list"
 
     def figures(self, form, dari, sampai, outlet):
         found = Expense.objects.filter(business_date__range=(dari, sampai))
@@ -59,6 +68,7 @@ class ExpenseList(FilteredPage):
 
 class ExpenseCreate(FinancePage, FormView):
     template_name = "finance/pengeluaran_form.html"
+    tab = "pengeluaran_list"
     form_class = ExpenseForm
     success_url = reverse_lazy("pengeluaran_list")
 
```

**`backend/finance/urls.py`**: `/keuangan/`.

```diff
diff --git a/backend/finance/urls.py b/backend/finance/urls.py
index 6e7c8c3..679a79d 100644
--- a/backend/finance/urls.py
+++ b/backend/finance/urls.py
@@ -6,6 +6,7 @@ from . import views
 from .models import ExpenseCategory
 
 urlpatterns = [
+    path("keuangan/", views.Profit.as_view(), name="keuangan"),
     path("pengeluaran/", views.ExpenseList.as_view(), name="pengeluaran_list"),
     path("pengeluaran/baru/", views.ExpenseCreate.as_view(), name="pengeluaran_create"),
     path("pengeluaran/<uuid:pk>/batal/", views.ExpenseCancel.as_view(), name="pengeluaran_batal"),
```

**`backend/finance/templates/finance/laba_rugi.html`**: ringkasan, peringatan, dan tabelnya.

```diff
diff --git a/backend/finance/templates/finance/laba_rugi.html b/backend/finance/templates/finance/laba_rugi.html
new file mode 100644
index 0000000..7b196f6
--- /dev/null
+++ b/backend/finance/templates/finance/laba_rugi.html
@@ -0,0 +1,23 @@
+{% extends "finance/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Laba rugi</h2>
+{% include "reports/_filter.html" %}
+{% if p %}
+{% if p.unsorted.n or p.missing %}<div class="peringatan">
+  {% if p.unsorted.n %}<p>{{ p.unsorted.n|rupiah }} kas keluar (Rp{{ p.unsorted.total|rupiah }}) belum dipilih jenisnya, jadi belum dihitung di sini. <a href="{% url 'kas_keluar' %}?{{ query }}&amp;belum=on">Pilih jenisnya</a>.</p>{% endif %}
+  {% if p.missing %}<p>{{ p.missing|rupiah }} item terjual tanpa HPP, jadi laba kotornya terlihat lebih besar dari kenyataan.</p>{% endif %}
+</div>{% endif %}
+<article>
+  <dl class="ringkas">
+    <div><dt>Laba bersih</dt><dd>{{ p.net|uang }}</dd></div>
+    <div><dt>Penjualan bersih</dt><dd>{{ p.sold|uang }}</dd></div>
+    <div><dt>Laba kotor</dt><dd>{{ p.gross|uang }}</dd><dd><small>Margin {{ p.margin }}</small></dd></div>
+    <div><dt>Pengeluaran</dt><dd>{{ p.spent|uang }}</dd></div>
+  </dl>
+</article>
+<div class="overflow-auto"><table><thead><tr><th class="barang"></th>{% for nama in p.columns %}<th class="angka">{{ nama }}</th>{% endfor %}</tr></thead><tbody>
+{% for r in p.rows %}<tr><td class="barang">{% if r.strong %}<strong>{{ r.label }}</strong>{% else %}{{ r.label }}{% endif %}</td>{% for n in r.cells %}<td class="angka">{% if r.strong %}<strong>{{ n|rupiah }}</strong>{% elif r.text %}{{ n }}{% else %}{{ n|rupiah }}{% endif %}</td>{% endfor %}</tr>
+{% endfor %}</tbody></table></div>
+<p><small>Angka minus mengurangi laba.{% if p.gifts %} HPP terjual termasuk menu gratis Rp{{ p.gifts|rupiah }}.{% endif %} Umum berisi gudang dan pengeluaran yang bukan milik satu outlet. Laba bersih sebelum pajak penghasilan, dan mencakup data sampai sync terakhir tiap HP.</small></p>
+{% endif %}
+{% endblock %}
```

**`backend/reports/templatetags/rupiah.py`**: filter `uang`, supaya laba minus tertulis `-Rp1.955`.

```diff
diff --git a/backend/reports/templatetags/rupiah.py b/backend/reports/templatetags/rupiah.py
index 9716fa1..6c2fde6 100644
--- a/backend/reports/templatetags/rupiah.py
+++ b/backend/reports/templatetags/rupiah.py
@@ -8,3 +8,9 @@ register = template.Library()
 @register.filter
 def rupiah(value):
     return "-" if value is None else fmt(int(value))
+
+
+@register.filter
+def uang(value):
+    """Rp15.000, atau -Rp15.000 kalau minus."""
+    return f"{'-' if value < 0 else ''}Rp{fmt(abs(value))}"
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Keuangan membuka Laba rugi.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index ece4a5d..e5f61c1 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -5,7 +5,7 @@
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 <a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
-<a href="{% url 'pengeluaran_list' %}"{% if bagian in "pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
+<a href="{% url 'keuangan' %}"{% if bagian in "keuangan pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/test_finance.py`**: test laba rugi, dengan angka yang dihitung tangan.

```diff
diff --git a/backend/tests/test_finance.py b/backend/tests/test_finance.py
index 1ff4287..f27b825 100644
--- a/backend/tests/test_finance.py
+++ b/backend/tests/test_finance.py
@@ -7,11 +7,14 @@ import pytest
 from django.urls import reverse
 from django.utils import timezone
 
+from catalog.models import Category, Product
 from core.models import AuditLog, Outlet, Tenant
 from core.tenancy import tenant_context
 from finance.models import Expense, ExpenseCategory
-from sales.models import CashMovement
-from tests.factories import make_shift, make_staff
+from sales.models import CashMovement, Sale, SaleItem
+from stock import ledger, warehouse
+from stock.models import Item, StockDoc, StockEntry
+from tests.factories import make_sale, make_shift, make_staff
 from tests.test_api_push import cash_moved, kasir, push, shift_opened  # noqa: F401
 
 HARI = timezone.localdate()
@@ -223,3 +226,91 @@ def test_kas_keluar_usaha_lain_tidak_tersentuh(owner_client, ambil):
     CashMovement.objects.filter(pk=punya.pk).update(tenant=lain)
     owner_client.post(reverse("kas_keluar"), {f"jenis_{punya.pk.hex}": "DEPOSIT", f"initial-jenis_{punya.pk.hex}": ""})
     assert CashMovement.all_tenants.get(pk=punya.pk).purpose == "" and "es batu" not in teks(owner_client.get(reverse("kas_keluar")))
+
+
+def jual(shift, total, hpp, **lain):
+    """Transaksi satu item dengan HPP `hpp`. None = belum diketahui."""
+    sale = make_sale(shift, total, **lain)
+    sale.items.update(cost=hpp)
+    return sale
+
+
+def laba(client, **saring):
+    """{judul baris: isi kolomnya} di halaman Laba rugi, dan judul kolomnya di kunci ''."""
+    r = client.get(reverse("keuangan"), saring)
+    assert r.status_code == 200
+    rows = {row["label"]: row["cells"] for row in r.context["p"]["rows"]}
+    return rows | {"": r.context["p"]["columns"]}
+
+
+def test_laba_rugi_dari_semua_sumber(owner_client, owner, tctx, outlet, ambil):
+    """Angka harapannya dihitung tangan."""
+    kemang = Outlet.objects.create(code="KMG", name="Kemang")
+    Outlet.objects.create(code="LMA", name="Outlet lama", is_active=False)
+    andi = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=HARI, counted=95_000, expected=100_000)
+    budi = make_shift(kemang, make_staff(tctx, kemang, "Budi"), day=HARI, closed=False, counted=1, expected=100_000)
+    Sale.objects.filter(pk=jual(andi, 110_000, 40_000).pk).update(tax_total=10_000)
+    jual(andi, 50_000, 20_000, voided=True)
+    jual(budi, 50_000, 30_000)
+    es = Item.bottle(Product.objects.create(category=Category.objects.create(name="K"), name="Es", price=1), outlet)
+    gudang = Item.bottle(es.product)
+    for barang in (es, gudang):
+        ledger.receive(barang.pk, "OPENING", 10, 80_000)
+    catat = lambda jenis, tempat: StockDoc(kind=jenis, business_date=HARI, outlet=tempat, actor=owner)  # noqa: E731
+    warehouse.waste(catat("WASTE", outlet), [(es, 1)])
+    warehouse.count(catat("COUNT", outlet), [(es, 7, None)])  # tercatat 9
+    warehouse.waste(catat("WASTE", None), [(gudang, 1)])
+    salah = catat("WASTE", outlet)
+    warehouse.waste(salah, [(es, 5)])
+    warehouse.cancel(salah, owner)
+    StockEntry.objects.create(item=es, business_date=HARI, kind="COST_FIX", qty=0, value=-500, ref="uji")
+    kategori = {k.name: k for k in ExpenseCategory.ready()}
+    for nama, tempat, jumlah in (("Gaji", None, 20_000), ("Bensin dan parkir", outlet, 3_000), ("Beli alat", outlet, 900_000)):
+        Expense.objects.create(business_date=HARI, category=kategori[nama], outlet=tempat, amount=jumlah, actor=owner)
+    Expense.objects.create(business_date=HARI, category=kategori["Gaji"], amount=70_000, actor=owner, cancelled_at=timezone.now())
+    ambil(2_000, dari=andi, purpose="EXPENSE", category=kategori["Bensin dan parkir"])
+    ambil(400_000, dari=andi, purpose="EXPENSE", category=kategori["Ambil pribadi"])
+    ambil(500_000, dari=andi, purpose="DEPOSIT"), ambil(600_000, dari=andi, purpose="PURCHASE")
+    assert laba(owner_client) == {
+        "": ["Total", "Gerobak Sudirman", "Kemang", "Umum"],
+        "Penjualan bersih": [150_000, 100_000, 50_000, 0], "HPP terjual": [-70_000, -40_000, -30_000, 0],
+        "Laba kotor": [80_000, 60_000, 20_000, 0], "Margin kotor": ["53%", "60%", "40%", "-"],
+        "Rusak dan selisih stok": [-32_000, -24_000, 0, -8_000], "Koreksi HPP": [-500, -500, 0, 0], "Selisih kas shift": [-5_000, -5_000, 0, 0],
+        "Bensin dan parkir": [-5_000, -5_000, 0, 0], "Gaji": [-20_000, 0, 0, -20_000],
+        "Laba bersih": [17_500, 25_500, 20_000, -28_000]}
+    html = owner_client.get(reverse("keuangan")).content.decode()
+    assert "<dt>Laba bersih</dt><dd>Rp17.500</dd>" in html and "<dt>Pengeluaran</dt><dd>Rp25.000</dd>" in html and 'class="peringatan"' not in html
+    satu = laba(owner_client, outlet=outlet.pk)
+    assert satu[""] == ["Gerobak Sudirman"] and satu["Laba bersih"] == [25_500] and "Gaji" not in satu
+
+
+def test_stok_awal_dari_hitungan_bukan_keuntungan(owner_client, owner, outlet):
+    es = Item.bottle(Product.objects.create(category=Category.objects.create(name="K"), name="Es", price=1), outlet)
+    warehouse.count(StockDoc(kind="COUNT", business_date=HARI, outlet=outlet, actor=owner), [(es, 30, 8_000)])
+    assert laba(owner_client)["Rusak dan selisih stok"] == [0, 0, 0]
+
+
+def test_peringatan_laba_rugi(owner_client, owner, tctx, outlet, ambil):
+    shift = make_shift(outlet, make_staff(tctx, outlet, "Budi"), day=HARI)
+    jual(shift, 36_000, None, items=(("Es Kopi Susu", "Kopi", 2),))
+    SaleItem.objects.filter(sale=jual(shift, 0, 7_955)).update(is_reward=True)
+    jual(shift, 10_000, 4_000)
+    ambil(15_000), ambil(20_000), ambil(9_000, arah="IN")
+    r = owner_client.get(reverse("keuangan"))
+    assert "2 kas keluar (Rp35.000) belum dipilih jenisnya" in teks(r) and "2 item terjual tanpa HPP" in teks(r)
+    assert "termasuk menu gratis Rp7.955" in teks(r) and laba(owner_client)["Laba bersih"] == [34_045, 34_045, 0]
+    Expense.objects.create(business_date=HARI, category=ExpenseCategory.ready().get(name="Gaji"), amount=36_000, actor=owner)
+    assert "Laba bersih -Rp1.955" in teks(owner_client.get(reverse("keuangan")))
+    tautan = re.search(r'href="([^"]+belum=on)"', r.content.decode())[1].replace("&amp;", "&")
+    assert f"dari={HARI.replace(day=1)}&sampai={HARI}" in tautan and len(owner_client.get(tautan).context["kinds"].rows) == 2
+
+
+def test_laba_rugi_kosong_dan_filter_salah(owner_client, tctx, outlet):
+    assert laba(owner_client)["Laba bersih"] == [0, 0, 0] and laba(owner_client)["Margin kotor"] == ["-", "-", "-"]
+    tutup = Outlet.objects.create(code="LMA", name="Outlet lama", is_active=False)
+    assert "Outlet lama" not in laba(owner_client)[""] and laba(owner_client, outlet=tutup.pk)["Laba bersih"] == [0]
+    jual(make_shift(tutup, make_staff(tctx, tutup, "Budi"), day=HARI), 10_000, 10_000)
+    assert "Outlet lama" in laba(owner_client)[""]  # labanya nol, tetapi ada penjualannya
+    r = owner_client.get(reverse("keuangan"), {"dari": HARI, "sampai": HARI - timedelta(1)})
+    assert "harus sebelum" in teks(r) and "Laba bersih" not in teks(r)
+    assert owner_client.get(reverse("keuangan"), {"outlet": uuid.uuid4()}).status_code == 404
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index da0d428..a60266e 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index d3f9b0c..a8e97c8 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -31,7 +31,7 @@ def menu(client, url):
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
     ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"),
-    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"),
+    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -68,7 +68,7 @@ def kolom_angka(html):
 
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
-    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}), ("biaya_list", set()), ("pengeluaran_list", {"Jumlah"}),
+    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}), ("biaya_list", set()), ("pengeluaran_list", {"Jumlah"}), ("keuangan", {"Total", "Gerobak Sudirman", "Umum"}),
     ("pembelian_list", {"Total"}), ("racik_list", {"Takaran", "Jadi", "HPP per botol"}), ("kirim_list", {"Botol", "Nilai"}),
     ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
     ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index a84c42a..7352054 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -17,7 +17,7 @@ from tests.factories import make_sale, make_shift, make_staff
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
               "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
-              "pengeluaran_list", "pengeluaran_create", "kas_keluar"]
+              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan"]
 
 
 @pytest.fixture
```

**`docs/DESAIN-TEKNIS.md`**: §7.7 baru, dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 7b36b26..d6e8a3a 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -506,6 +506,23 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
+### 7.7 Laba rugi
+Kode: `finance/queries.py`. Tidak ada tabel ringkasan: angkanya selalu dihitung dari transaksi, buku stok, shift, dan pengeluaran. Jadi void atau pembatalan yang dilakukan belakangan mengubah laba di tanggal aslinya.
+
+| Baris | Asal | Kolom |
+|---|---|---|
+| Penjualan bersih | `total − tax_total` transaksi selesai, sama dengan omzet sebelum pajak (PRD §8.4) | Outlet |
+| HPP terjual | `sales_saleitem.cost` transaksi selesai. Yang NULL dihitung 0, dan jumlah itemnya disebutkan | Outlet |
+| Rusak dan selisih stok | Entri WASTE dan COUNT dari catatan yang tidak dibatalkan. OPENING dari hitungan pertama tidak ikut | Lokasi barang, gudang = Umum |
+| Koreksi HPP | Semua entri COST_FIX | Lokasi barang, gudang = Umum |
+| Selisih kas shift | `counted_cash − expected_cash` shift yang sudah ditutup | Outlet |
+| Pengeluaran per kategori | `finance_expense` yang tidak dibatalkan, ditambah kas keluar berjenis EXPENSE. Hanya kategori yang masuk laba rugi | Outlet, tanpa outlet = Umum |
+
+- Tanggalnya selalu tanggal bisnis. Kas keluar mengikuti tanggal shift-nya.
+- Setoran ke owner dan beli bahan tidak pernah masuk. Biaya bahan baru muncul sebagai HPP saat botolnya terjual, atau sebagai rusak dan selisih.
+- Kas keluar yang jenisnya belum dipilih tidak dihitung, dan disebutkan jumlahnya.
+- Pemeriksaan silang: selama tidak ada HPP manual dan tambahan HPP modifier, `HPP + rusak + selisih + koreksi = stok awal + pembelian − nilai stok sekarang`.
+
 ## 8. Web
 
 ### 8.1 Dashboard (`app.<domain>`)
@@ -526,6 +543,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
+| `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
 | `/pengeluaran/`, `/pengeluaran/baru/`, `/pengeluaran/<id>/batal/` | Pengeluaran per tanggal dan outlet. Salah catat dibatalkan, dan pembatalannya masuk audit log; hanya owner |
 | `/kas-keluar/` | Memilih jenis tiap kas keluar dari HP: satu kategori pengeluaran, setoran ke owner, atau beli bahan; perubahannya masuk audit log; hanya owner |
 | `/biaya/`, `/biaya/baru/`, `/biaya/<id>/` | Kategori pengeluaran, dan mana yang masuk laba rugi; perubahannya masuk audit log; hanya owner |
```

## Contoh input dan hasil

Kejadian di `test_laba_rugi_dari_semua_sumber`, dalam Rupiah:

| Baris | Total | Gerobak Sudirman | Kemang | Umum |
|---|---|---|---|---|
| Penjualan bersih | 150.000 | 100.000 | 50.000 | 0 |
| HPP terjual | -70.000 | -40.000 | -30.000 | 0 |
| Rusak dan selisih stok | -32.000 | -24.000 | 0 | -8.000 |
| Koreksi HPP | -500 | -500 | 0 | 0 |
| Selisih kas shift | -5.000 | -5.000 | 0 | 0 |
| Bensin dan parkir | -5.000 | -5.000 | 0 | 0 |
| Gaji | -20.000 | 0 | 0 | -20.000 |
| Laba bersih | 17.500 | 25.500 | 20.000 | -28.000 |

| Input | Hasil |
|---|---|
| Transaksi void, shift yang masih terbuka, pengeluaran yang dibatalkan, setoran, beli bahan, dan `Ambil pribadi` | Tidak mengubah satu angka pun |
| Dua kas keluar belum dipilih, Rp35.000 | `2 kas keluar (Rp35.000) belum dipilih jenisnya, jadi belum dihitung di sini.` |
| `dari` sesudah `sampai` (salah) | Pesan di filter, tanpa angka |
| Outlet yang tidak ada (salah) | 404 |

## Kriteria selesai

- [ ] Semua test `test_finance.py` lulus dengan angka di atas.
- [ ] Tidak ada migration baru.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_reports_views.py)
git status --porcelain
```

Hasil yang diharapkan: `196 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
