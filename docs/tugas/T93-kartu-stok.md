# T93: Kartu stok satu barang per tanggal

- Kotak: C
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: T92

## Tujuan

Kalau stok terasa aneh, owner bisa menelusurinya: sisa awal, setiap kejadian beserta sisanya dan pencatatnya, lalu sisa akhir.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `docs/DESAIN-TEKNIS.md`: §7.6 dan §7.7
- `docs/DESAIN-TEKNIS.md`: §7.8
- `backend/stock/views.py`: `history()`, riwayat 100 kejadian terakhir yang sudah ada

## Boleh diubah

- `backend/stock/reports.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/kartu.html` (baru)
- `backend/stock/templates/stock/bahan_stok.html` (ubah)
- `backend/stock/templates/stock/laporan_nilai.html` (ubah)
- `backend/reports/filters.py` (ubah)
- `backend/reports/templates/reports/_filter.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_stock_reports.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alamat: `/bahan/<id>/kartu/`, untuk bahan dan untuk botol di satu lokasi. Hanya owner. Barang usaha lain: 404.
- Urutannya tanggal bisnis, lalu urutan masuk. Riwayat lama di `/bahan/<id>/stok/` tidak berubah; ia memakai urutan masuk.
- Penjualan diringkas satu baris per hari, sesudah dikurangi void. Hari yang semua penjualannya di-void tidak tampil.
- Catatan yang dibatalkan tetap tampil dengan tanda `Dibatalkan`, tetapi tidak mengubah sisa. Entri pembatalnya tidak ditampilkan.
- Sisa akhir selalu sama dengan Nilai stok di tanggal itu.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T93-kartu-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/reports.py`**: `card()`.

```diff
diff --git a/backend/stock/reports.py b/backend/stock/reports.py
index 3a23d75..df8e0e0 100644
--- a/backend/stock/reports.py
+++ b/backend/stock/reports.py
@@ -1,7 +1,7 @@
 """Laporan stok (docs/DESAIN-TEKNIS.md §7.8), dihitung langsung dari buku stok. Tanggalnya selalu tanggal bisnis."""
 from decimal import Decimal
 
-from django.db.models import Q, Sum
+from django.db.models import Max, Q, Sum
 
 from .models import Item, StockEntry
 
@@ -58,3 +58,24 @@ def worth(outlets, dari, sampai, general):
     return {"columns": [name for _, name in columns], "goods": sorted(goods, key=lambda cell: cell["name"].lower()),
             "bottles": sorted(bottles, key=lambda row: row["menu"].name.lower()), "all_goods": all_goods, "in_store": in_store,
             "in_outlets": all_bottles - in_store, "total": all_goods + all_bottles, "before": before}
+
+
+def card(item, dari, sampai):
+    """Kartu stok satu barang, yang lama dulu: sisa awal, setiap kejadian beserta sisa sesudahnya, lalu sisa akhir. Penjualan diringkas per hari.
+    Catatan yang dibatalkan tetap tampil, tetapi tidak mengubah sisa. Entri pembatalnya tidak ditampilkan lagi."""
+    book, days, void = live().filter(item=item), {"business_date__range": (dari, sampai)}, cancelled_openings()
+    before = book.filter(business_date__lt=dari).aggregate(qty=Sum("qty"), value=Sum("value"))
+    rows = [{"date": day["business_date"], "pk": day["last"], "what": "Penjualan sehari", "qty": day["qty"], "value": day["value"], "gone": False}
+            for day in book.exclude(sale=None).filter(**days).order_by().values("business_date").annotate(qty=Sum("qty"), value=Sum("value"), last=Max("pk"))
+            if day["qty"] or day["value"]]
+    for entry in StockEntry.objects.filter(item=item, sale=None, **days).exclude(kind=Kind.CANCEL).select_related("actor", "doc"):
+        gone = entry.pk in void or bool(entry.doc and entry.doc.cancelled_at and entry.kind != Kind.COST_FIX)
+        rows.append({"date": entry.business_date, "pk": entry.pk, "what": entry.get_kind_display(), "qty": entry.qty, "value": entry.value, "gone": gone,
+                     "doc": entry.doc, "counted": entry.counted, "by": entry.actor.display_name if entry.actor else ""})
+    qty, value = first = before["qty"] or 0, before["value"] or 0
+    rows.sort(key=lambda row: (row["date"], row["pk"]))
+    for row in rows:
+        if not row["gone"]:
+            qty, value = qty + row["qty"], value + row["value"]
+        row |= {"left": qty, "worth": value}
+    return {"first": first, "rows": rows, "last": (qty, value)}
```

**`backend/stock/views.py`**: `ItemCard`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index c38f8b6..5dafe9a 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -15,7 +15,7 @@ from core.audit import form_changes, record
 from core.models import AuditLog, User
 from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
-from reports.filters import allowed_outlets
+from reports.filters import DateFilter, allowed_outlets
 from reports.views import PeriodPage, ReportAccess
 
 from . import ledger, reports, warehouse
@@ -431,3 +431,19 @@ class ValueReport(StockPage, PeriodPage):
 
     def figures(self, form, dari, sampai, outlet):
         return {"n": reports.worth(form.chosen, dari, sampai, general=not outlet), "sampai": sampai}
+
+
+class ItemCard(StockPage, PeriodPage):
+    template_name = "stock/kartu.html"
+    filter_class = DateFilter
+
+    @cached_property
+    def item(self):
+        return get_object_or_404(Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image"), pk=self.kwargs["pk"])
+
+    @property
+    def tab(self):
+        return "botol_list" if self.item.product else "bahan_list"
+
+    def figures(self, form, dari, sampai):
+        return {"card": reports.card(self.item, dari, sampai)}
```

**`backend/stock/urls.py`**: satu alamat.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index c5c0e44..18aaf16 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -11,6 +11,7 @@ Kind = StockDoc.Kind
 urlpatterns = [
     path("bahan/", views.ItemList.as_view(), name="bahan_list"),
     path("bahan/<uuid:pk>/stok/", views.ItemStock.as_view(), name="bahan_stok"),
+    path("bahan/<uuid:pk>/kartu/", views.ItemCard.as_view(), name="bahan_kartu"),
     path("pembelian/", views.DocList.as_view(kinds=[Kind.PURCHASE], tab="pembelian_list", template_name="stock/pembelian_list.html"),
          name="pembelian_list"),
     path("pembelian/baru/", views.DocCreate.as_view(form_class=PurchaseForm, tab="pembelian_list", template_name="stock/pembelian_form.html"),
```

**`backend/stock/templates/stock/kartu.html`**: halamannya.

```diff
diff --git a/backend/stock/templates/stock/kartu.html b/backend/stock/templates/stock/kartu.html
new file mode 100644
index 0000000..d7e015a
--- /dev/null
+++ b/backend/stock/templates/stock/kartu.html
@@ -0,0 +1,14 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Kartu stok {{ view.item }}</h2>
+{% include "reports/_filter.html" %}
+{% if card %}
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="barang">Kejadian</th><th class="angka">Jumlah ({{ view.item.unit }})</th><th class="angka">Sisa</th><th class="angka">Nilai</th><th class="angka">Nilai sisa</th><th class="barang">Oleh</th></tr></thead><tbody>
+<tr><td>{{ form.cleaned_data.dari|date:"d/m/Y" }}</td><td class="barang"><strong>Sisa awal</strong></td><td class="angka"></td><td class="angka"><strong>{{ card.first.0|rupiah }}</strong></td><td class="angka"></td><td class="angka">{{ card.first.1|rupiah }}</td><td class="barang"></td></tr>
+{% for r in card.rows %}<tr><td>{{ r.date|date:"d/m/Y" }}</td><td class="barang">{% if r.doc %}<a href="{% url 'catatan' r.doc.pk %}">{{ r.what }}</a>{% else %}{{ r.what }}{% endif %}{% if r.gone %} <mark class="info">Dibatalkan</mark>{% endif %}{% if r.counted is not None %}<br><small>Dihitung {{ r.counted|rupiah }}</small>{% endif %}</td>
+<td class="angka">{% if r.qty > 0 %}+{% endif %}{{ r.qty|rupiah }}</td><td class="angka">{{ r.left|rupiah }}</td><td class="angka">{% if r.value > 0 %}+{% endif %}{{ r.value|rupiah }}</td><td class="angka">{{ r.worth|rupiah }}</td><td class="barang">{{ r.by|default:"-" }}</td></tr>
+{% endfor %}<tr><td>{{ form.cleaned_data.sampai|date:"d/m/Y" }}</td><td class="barang"><strong>Sisa akhir</strong></td><td class="angka"></td><td class="angka"><strong>{{ card.last.0|rupiah }}</strong></td><td class="angka"></td><td class="angka">{{ card.last.1|rupiah }}</td><td class="barang"></td></tr>
+</tbody></table></div>
+<p><small>Penjualan diringkas per hari. Yang dibatalkan tetap tampil, tetapi tidak mengubah sisanya.</small></p>
+{% endif %}
+{% endblock %}
```

**`backend/stock/templates/stock/bahan_stok.html`**: tautan ke kartu stok.

```diff
diff --git a/backend/stock/templates/stock/bahan_stok.html b/backend/stock/templates/stock/bahan_stok.html
index f4a4d1d..a47cca4 100644
--- a/backend/stock/templates/stock/bahan_stok.html
+++ b/backend/stock/templates/stock/bahan_stok.html
@@ -6,6 +6,7 @@
 {% if can_open %}<h4>Stok awal</h4>
 <form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit" name="opening" value="1">Simpan stok awal</button></form>{% endif %}
 <h4>Riwayat stok</h4>
+<p><a href="{% url 'bahan_kartu' item.pk %}">Kartu stok per tanggal</a></p>
 <div class="overflow-auto"><table><thead><tr><th>Waktu (WIB)</th><th>Kejadian</th><th class="angka">Jumlah ({{ item.unit }})</th><th class="angka">Nilai</th><th>Oleh</th></tr></thead><tbody>
 {% for e in entries %}<tr><td>{% if e.kind %}{{ e.at|date:"d/m/y H:i" }}{% else %}{{ e.business_date|date:"d/m/y" }}{% endif %}</td><td>{% if not e.kind %}Penjualan sehari{% elif e.doc_id %}<a href="{% url 'catatan' e.doc_id %}">{{ e.get_kind_display }}</a>{% else %}{{ e.get_kind_display }}{% endif %}</td>
 <td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty|rupiah }}</td><td class="angka">{% if e.value > 0 %}+{% endif %}{{ e.value|rupiah }}</td><td>{{ e.actor.display_name|default:"-" }}</td></tr>
```

**`backend/stock/templates/stock/laporan_nilai.html`**: nama barang membuka kartu stoknya di rentang yang sama.

```diff
diff --git a/backend/stock/templates/stock/laporan_nilai.html b/backend/stock/templates/stock/laporan_nilai.html
index 7912c5d..7d801a3 100644
--- a/backend/stock/templates/stock/laporan_nilai.html
+++ b/backend/stock/templates/stock/laporan_nilai.html
@@ -15,11 +15,11 @@
 {% if n.bottles %}<h3>Botol</h3>
 <div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th><th class="angka">Total</th>{% for nama in n.columns %}<th class="angka">{{ nama }}</th>{% endfor %}</tr></thead><tbody>
 {% for r in n.bottles %}<tr><td class="barang">{{ r.menu.name }}</td><td class="angka">{{ r.value|rupiah }}<br><small>{{ r.qty|rupiah }} botol</small></td>
-{% for c in r.cells %}<td class="angka">{% if c %}<a href="{% url 'bahan_stok' c.item.pk %}">{{ c.value|rupiah }}</a><br><small>{{ c.qty|rupiah }} botol</small>{% else %}-{% endif %}</td>{% endfor %}</tr>
+{% for c in r.cells %}<td class="angka">{% if c %}<a href="{% url 'bahan_kartu' c.item.pk %}?{{ query }}">{{ c.value|rupiah }}</a><br><small>{{ c.qty|rupiah }} botol</small>{% else %}-{% endif %}</td>{% endfor %}</tr>
 {% endfor %}</tbody></table></div>{% endif %}
 {% if n.goods %}<h3>Bahan</h3>
 <div class="overflow-auto"><table><thead><tr><th class="barang">Nama</th><th class="angka">Nilai</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th></tr></thead><tbody>
-{% for c in n.goods %}<tr><td class="barang"><a href="{% url 'bahan_stok' c.item.pk %}">{{ c.name }}</a></td><td class="angka">{{ c.value|rupiah }}</td><td class="angka">{{ c.qty|rupiah }} {{ c.item.unit }}</td><td class="angka">{{ c.price }}</td></tr>
+{% for c in n.goods %}<tr><td class="barang"><a href="{% url 'bahan_kartu' c.item.pk %}?{{ query }}">{{ c.name }}</a></td><td class="angka">{{ c.value|rupiah }}</td><td class="angka">{{ c.qty|rupiah }} {{ c.item.unit }}</td><td class="angka">{{ c.price }}</td></tr>
 {% endfor %}</tbody></table></div>{% endif %}
 <p><small>Yang dibatalkan dianggap tidak pernah ada. Catatan atau data HP yang terlambat masuk mengikuti tanggal kejadiannya, jadi nilai di tanggal lalu masih bisa berubah.</small></p>
 {% endif %}
```

**`backend/reports/filters.py`**: `DateFilter`, filter tanpa outlet.

```diff
diff --git a/backend/reports/filters.py b/backend/reports/filters.py
index 551e0f3..33cb015 100644
--- a/backend/reports/filters.py
+++ b/backend/reports/filters.py
@@ -73,6 +73,14 @@ class PeriodFilter(ReportFilter):
         return [outlet] if outlet else list(self.allowed.defer("qris_image"))
 
 
+class DateFilter(PeriodFilter):
+    """Tanggal saja, untuk halaman satu barang atau catatan gudang."""
+
+    def __init__(self, data, user):
+        super().__init__(data, user)
+        del self.fields["outlet"]
+
+
 class TransactionFilter(ReportFilter):
     struk = forms.CharField(label="No struk", required=False, widget=forms.SearchInput)
     tinjau = forms.BooleanField(label="Hanya yang perlu ditinjau", required=False)
```

**`backend/reports/templates/reports/_filter.html`**: pilihan outlet hanya tampil di form yang punya outlet.

```diff
diff --git a/backend/reports/templates/reports/_filter.html b/backend/reports/templates/reports/_filter.html
index a6a7bed..be65461 100644
--- a/backend/reports/templates/reports/_filter.html
+++ b/backend/reports/templates/reports/_filter.html
@@ -4,7 +4,7 @@
   <div class="isian">
     <label>Dari {{ form.dari }}{{ form.dari.errors }}</label>
     <label>Sampai {{ form.sampai }}{{ form.sampai.errors }}</label>
-    <label>Outlet {{ form.outlet }}{{ form.outlet.errors }}</label>
+    {% if form.outlet %}<label>Outlet {{ form.outlet }}{{ form.outlet.errors }}</label>{% endif %}
     {% if form.staf %}<label>Staf {{ form.staf }}{{ form.staf.errors }}</label>{% endif %}
     {% if form.struk %}<label>No struk <small>(semua tanggal)</small> {{ form.struk }}</label>
     <label>{{ form.tinjau }} {{ form.tinjau.label }}</label>{% endif %}
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok menyala.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index 87ace5f..09726fa 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -3,7 +3,7 @@
 <a href="{% url 'home' %}"{% if bagian == "home" %} aria-current="page"{% endif %}>Beranda</a>
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
-<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan stok_nilai" %} aria-current="page"{% endif %}>Stok</a>
+<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok bahan_kartu botol minimum resep pembelian racik kirim retur hitung rusak catatan stok_nilai" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
 <a href="{% url 'keuangan' %}"{% if bagian in "keuangan arus_kas margin pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
```

**`backend/tests/test_stock_reports.py`**: empat test.

```diff
diff --git a/backend/tests/test_stock_reports.py b/backend/tests/test_stock_reports.py
index 4889bd3..5ca2e88 100644
--- a/backend/tests/test_stock_reports.py
+++ b/backend/tests/test_stock_reports.py
@@ -12,6 +12,7 @@ from core.models import Outlet, Tenant
 from core.tenancy import tenant_context
 from stock import ledger, warehouse
 from stock.models import Item, StockDoc, StockEntry
+from tests.factories import make_sale, make_shift, make_staff
 from tests.test_finance import HARI, baris, teks
 
 Kind = StockEntry.Kind
@@ -103,3 +104,51 @@ def test_stok_minus_dan_koreksinya(owner_client, es, outlet, catat):
     sebelum, sesudah = nilai(owner_client, 3), nilai(owner_client)
     assert [(c["qty"], c["value"]) for c in sebelum["bottles"][0]["cells"] if c] == [(-3, 0)]
     assert [(c["qty"], c["value"]) for c in sesudah["bottles"][0]["cells"] if c] == [(7, 56_000)] and sesudah["total"] == 56_000
+
+
+def kartu(client, item, dari=30, sampai=0):
+    """[(tanggal mundur berapa hari, kejadian, jumlah, sisa, nilai, nilai sisa, dibatalkan)], lalu sisa awal dan akhir."""
+    r = client.get(reverse("bahan_kartu", args=[item.pk]), {"dari": lalu(dari), "sampai": lalu(sampai)})
+    c = r.context["card"]
+    return [((HARI - x["date"]).days, x["what"], x["qty"], x["left"], x["value"], x["worth"], x["gone"]) for x in c["rows"]], c["first"], c["last"]
+
+
+def test_kartu_stok_dengan_sisa_berjalan(owner_client, usaha):
+    kopi, outlet = usaha["kopi"], usaha["outlet"]
+    assert kartu(owner_client, kopi) == ([
+        (12, "Stok awal", 5, 0, 700_000, 0, True), (10, "Stok awal", 1000, 1000, 100_000, 100_000, False),
+        (5, "Pembelian", 1000, 2000, 140_000, 240_000, False), (5, "Pembelian", 500, 2000, 900_000, 240_000, True)], (0, 0), (2000, 240_000))
+    assert kartu(owner_client, kopi, 5, 1)[1:] == ((1000, 100_000), (2000, 240_000)) and kartu(owner_client, kopi, 1) == ([], (2000, 240_000), (2000, 240_000))
+    assert kartu(owner_client, outlet) == ([(3, "Kirim ke outlet", 4, 4, 32_000, 32_000, False), (2, "Barang rusak", -1, 3, -8_000, 24_000, False)], (0, 0), (3, 24_000))
+    r = owner_client.get(reverse("bahan_kartu", args=[kopi.pk]))
+    isi = teks(r)
+    assert "Kartu stok Kopi" in isi and "Pembelian Dibatalkan +500 2.000 +900.000 240.000 Pak Owner" in isi
+    assert 'name="outlet"' not in r.content.decode()
+
+
+def test_kartu_stok_urut_tanggal_kejadiannya(owner_client, usaha, catat):
+    """Pembelian tujuh hari lalu yang baru dicatat sekarang tampil di tanggalnya, dan sisa sesudahnya ikut bergeser."""
+    warehouse.purchase(catat("PURCHASE", 7), [(usaha["kopi"], 100, 12_000)])
+    rows = kartu(owner_client, usaha["kopi"], 11)[0]
+    assert [(hari, sisa) for hari, _, _, sisa, *_ in rows] == [(10, 1000), (7, 1100), (5, 2100), (5, 2100)]
+
+
+def test_kartu_stok_meringkas_penjualan_dan_hitungan(owner_client, owner, tctx, usaha, outlet, catat):
+    """Dua penjualan dan satu yang di-void di hari yang sama, lalu dihitung: sisa 2 dihitung 3."""
+    botol, hari = usaha["outlet"], lalu(1)
+    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=hari)
+    for qty, void in ((1, False), (2, False), (1, True)):
+        sale = make_sale(shift, 18_000 * qty)
+        entri = ledger.issue(botol.pk, Kind.SALE, qty, sale=sale, actor=owner, business_date=hari)
+        if void:
+            ledger.cancel(entri, sale=sale, actor=owner, business_date=hari)
+        if qty == 2:
+            warehouse.count(catat("COUNT", 0, outlet), [(botol, 1, None)])
+    assert kartu(owner_client, botol, 1) == ([(1, "Penjualan sehari", -3, 0, -24_000, 0, False), (0, "Hitung stok", 1, 1, 8_000, 8_000, False)], (3, 24_000), (1, 8_000))
+    assert "Hitung stok Dihitung 1 +1 1 +8.000 8.000" in teks(owner_client.get(reverse("bahan_kartu", args=[botol.pk])))
+
+
+def test_kartu_stok_barang_yang_tidak_ada_atau_filter_salah(owner_client, usaha):
+    assert owner_client.get(reverse("bahan_kartu", args=[uuid.uuid4()])).status_code == 404
+    r = owner_client.get(reverse("bahan_kartu", args=[usaha["kopi"].pk]), {"dari": HARI, "sampai": lalu(3)})
+    assert "harus sebelum" in teks(r) and "card" not in r.context
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 2784f6e..d7dcb0c 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/", "/bahan/{id}/kartu/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index dd5ab14..30207d0 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -12,6 +12,7 @@ from core.models import AuditLog, Device
 from loyalty.models import Member
 from loyalty.stamps import post
 from sales.models import Sale, Shift
+from stock.models import Item
 from tests.factories import make_sale, make_shift, make_staff
 
 
@@ -43,6 +44,12 @@ def test_menu_menandai_halaman_yang_dibuka(owner_client, halaman, label):
     assert html.count('<summary aria-current="true">Kelola</summary>') == (2 if kelola else 0)
 
 
+def test_kartu_stok_menandai_menu_dan_angkanya_rata_kanan(owner_client):
+    url = reverse("bahan_kartu", args=[Item.objects.create(name="Kopi").pk])
+    assert re.findall(r'aria-current="page">([^<]+)</a>', menu(owner_client, url)) == ["Stok", "Stok"]
+    assert kolom_angka(owner_client.get(url).content.decode()) == {"Jumlah (g)", "Sisa", "Nilai", "Nilai sisa"}
+
+
 def test_menu_tetap_milik_owner_saat_mengubah_kasir(owner_client, tctx, outlet):
     kasir = make_staff(tctx, outlet, "Andi")
     html = menu(owner_client, reverse("staf_update", args=[kasir.pk]))
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 0e81bfa..f8967e1 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -61,6 +61,7 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert client.get(detail).status_code == client.post(detail, {"card": 1}).status_code == 404
     stok = reverse("bahan_stok", args=[two_tenants["b"]["objects"]["bahan"].pk])
     assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
+    assert client.get(reverse("bahan_kartu", args=[two_tenants["b"]["objects"]["bahan"].pk])).status_code == 404
     for name in ("botol", "resep", "racik_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404, name
     for name in ("kirim_create", "retur_create", "minimum", "hitung_create", "rusak_create"):
```

**`docs/DESAIN-TEKNIS.md`**: §7.8 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index bd68531..b8ea060 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -532,6 +532,7 @@ Kode: `stock/reports.py`. Semuanya dihitung langsung dari buku stok, tanpa tabel
 
 - **Yang dibatalkan dianggap tidak pernah ada**, sama dengan laba rugi. `live()` membuang isi catatan yang dibatalkan beserta entri pembatalnya, tetapi tetap memakai COST_FIX-nya. Dua entri yang dibuang itu saling meniadakan, jadi jumlah semua entri di `live()` tetap sama dengan stok sekarang.
 - **Nilai stok** di akhir satu tanggal = jumlah `value` entri `live()` sampai tanggal itu. Karena itu, di rentang mana pun, `nilai awal + stok awal yang diisi + pembelian − HPP − rusak − selisih − koreksi = nilai akhir`, selama tidak ada HPP manual dan tambahan HPP modifier.
+- **Kartu stok** satu barang memakai aturan yang sama, jadi sisa akhirnya sama dengan nilai stok di tanggal itu. Catatan yang dibatalkan tetap tampil dengan tanda, tanpa mengubah sisa. Urutannya tanggal bisnis lalu urutan masuk, sedangkan riwayat di `/bahan/<id>/stok/` memakai urutan masuk saja.
 
 ## 8. Web
 
@@ -553,6 +554,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
+| `/bahan/<id>/kartu/` | Kartu stok satu barang di satu rentang tanggal: sisa awal, setiap kejadian beserta sisanya dan pencatatnya, dan sisa akhir (§7.8); hanya owner |
 | `/stok/laporan/` | Nilai stok di akhir satu tanggal, per bahan dan per menu di setiap lokasi (§7.8); hanya owner |
 | `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
 | `/keuangan/arus-kas/` | Uang masuk per metode bayar, uang keluar, dan pembelian yang belum dibayar sampai sekarang (§7.7); hanya owner |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Kirim 4 botol, lalu 1 pecah | +4 sisa 4, lalu −1 sisa 3 |
| Jual 1, jual 2, jual 1 lalu di-void, di hari yang sama | Satu baris `Penjualan sehari` −3 |
| Pembelian 500 g yang dibatalkan | Tampil dengan tanda, sisanya tetap |
| Dihitung fisik 1, padahal catatannya 0 | `Hitung stok`, `Dihitung 1`, +1 |
| ID barang yang tidak ada (salah) | 404 |

## Kriteria selesai

- [ ] Empat test baru lulus.
- [ ] Riwayat di halaman stok barang tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_reports_views.py tests/test_stock_pages.py tests/test_stock_reports.py)
git status --porcelain
```

Hasil yang diharapkan: `285 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
