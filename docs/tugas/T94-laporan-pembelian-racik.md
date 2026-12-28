# T94: Laporan pembelian dan racik

- Kotak: C
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: T93

## Tujuan

Owner melihat harga bahan yang naik, belanja per pemasok, dan racikan yang hasilnya kurang dari takaran.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `docs/DESAIN-TEKNIS.md`: §7.6 dan §7.7
- `docs/DESAIN-TEKNIS.md`: §7.8
- `backend/stock/warehouse.py`: `purchase()` dan `cook()`

## Boleh diubah

- `backend/stock/reports.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/_laporan.html` (baru)
- `backend/stock/templates/stock/laporan_beli.html` (baru)
- `backend/stock/templates/stock/laporan_racik.html` (baru)
- `backend/stock/templates/stock/laporan_nilai.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_stock_reports.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alamat: `/stok/laporan/pembelian/` dan `/stok/laporan/racik/`. Hanya owner, tanpa filter outlet, karena keduanya terjadi di gudang.
- Pembelian dihitung di tanggal belinya, bukan tanggal bayarnya. Per barang: total, jumlah, berapa kali, dan harga rata-rata, termurah, termahal, terakhir, per kg, liter, atau pcs. Rata-rata = total dibagi jumlah.
- Pemasok yang hanya beda huruf besar-kecil dianggap satu, dan namanya memakai tulisan yang terakhir. Tanpa pemasok: `Tanpa nama`.
- Hasil racik = botol jadi dibagi takaran. HPP rata-rata = semua biaya bahan dibagi semua botol jadi. Koreksi HPP yang datang belakangan tidak mengubahnya.
- Yang dibatalkan tidak ikut.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T94-laporan-pembelian-racik.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/reports.py`**: `purchases()`, `batches()`, dan `cooking()`.

```diff
diff --git a/backend/stock/reports.py b/backend/stock/reports.py
index df8e0e0..c29f71c 100644
--- a/backend/stock/reports.py
+++ b/backend/stock/reports.py
@@ -3,7 +3,7 @@ from decimal import Decimal
 
 from django.db.models import Max, Q, Sum
 
-from .models import Item, StockEntry
+from .models import Item, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
 GONE = Q(doc__cancelled_at__isnull=False) & ~Q(kind=Kind.COST_FIX)  # isi catatan yang dibatalkan, beserta entri pembatalnya
@@ -79,3 +79,50 @@ def card(item, dari, sampai):
             qty, value = qty + row["qty"], value + row["value"]
         row |= {"left": qty, "worth": value}
     return {"first": first, "rows": rows, "last": (qty, value)}
+
+
+def purchases(dari, sampai):
+    """Pembelian yang tidak dibatalkan: per barang beserta riwayat harganya, dan per pemasok."""
+    bought = StockEntry.objects.filter(kind=Kind.PURCHASE, doc__cancelled_at=None, business_date__range=(dari, sampai)).select_related(
+        "item__product", "item__outlet", "doc").defer("item__product__photo", "item__outlet__qris_image").order_by("business_date", "pk")
+    goods, shops = {}, {}
+    for entry in bought:
+        good = goods.setdefault(entry.item_id, {"item": entry.item, "name": str(entry.item), "times": 0, "qty": 0, "value": 0, "prices": []})
+        good["times"] += 1
+        good["qty"] += entry.qty
+        good["value"] += entry.value
+        good["prices"].append(Decimal(entry.value) / entry.qty)
+        shop = shops.setdefault(entry.doc.supplier.casefold(), {"docs": set(), "value": 0, "unpaid": 0})  # "toko jaya" dan "Toko Jaya" satu pemasok
+        shop["name"] = entry.doc.supplier or "Tanpa nama"
+        shop["docs"].add(entry.doc_id)
+        shop["value"] += entry.value
+        shop["unpaid"] += entry.value if entry.doc.paid_on is None else 0
+    for good in goods.values():
+        prices, label = good["prices"], good["item"].price_label
+        good |= {"average": price(good["item"], good["qty"], good["value"]), "low": label(min(prices)), "high": label(max(prices)), "last": label(prices[-1])}
+    by_value = {"key": lambda row: (-row["value"], row["name"].lower())}
+    return {"goods": sorted(goods.values(), **by_value), "shops": sorted(shops.values(), **by_value),
+            "total": sum(shop["value"] for shop in shops.values()), "unpaid": sum(shop["unpaid"] for shop in shops.values())}
+
+
+def batches(dari, sampai):
+    """Catatan racik yang tidak dibatalkan, yang lama dulu. `made` = botol yang jadi, `cost` = biaya bahannya."""
+    result = Q(entries__kind=Kind.COOK)
+    return StockDoc.objects.filter(kind=StockDoc.Kind.COOK, cancelled_at=None, business_date__range=(dari, sampai)).select_related("product", "actor").defer(
+        "product__photo").annotate(made=Sum("entries__qty", filter=result), cost=Sum("entries__value", filter=result)).order_by("business_date", "at")
+
+
+def cooking(dari, sampai):
+    """Hasil racik per menu dibanding takaran resepnya, dan HPP per botolnya."""
+    menus = {}
+    for doc in batches(dari, sampai):
+        row = menus.setdefault(doc.product_id, {"name": doc.product.name, "times": 0, "planned": 0, "made": 0, "cost": 0, "prices": []})
+        row["times"] += 1
+        row["planned"] += doc.planned
+        row["made"] += doc.made
+        row["cost"] += doc.cost
+        row["prices"].append(doc.cost / doc.made)
+    for row in menus.values():
+        row |= {"yield": f"{round(100 * row['made'] / row['planned'])}%", "average": round(row["cost"] / row["made"]),
+                "low": round(min(row["prices"])), "high": round(max(row["prices"])), "last": round(row["prices"][-1])}
+    return sorted(menus.values(), key=lambda row: row["name"].lower())
```

**`backend/stock/views.py`**: `StockReport`, `PurchaseReport`, dan `CookReport`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 5dafe9a..d0529fe 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -425,9 +425,15 @@ class WasteCreate(ReportAccess, AtPlace, DocCreate):
         return super().get_context_data(title=f"Barang rusak {self.place}", kosong="Belum ada barang di sini.", **kwargs)
 
 
-class ValueReport(StockPage, PeriodPage):
-    template_name = "stock/laporan_nilai.html"
+class StockReport(StockPage, PeriodPage):
+    """Halaman di tab Laporan. `page` adalah tautan yang ditandai di stock/_laporan.html."""
     tab = "stok_nilai"
+    pages = [("stok_nilai", "Nilai stok"), ("stok_beli", "Pembelian"), ("stok_racik", "Racik")]
+
+
+class ValueReport(StockReport):
+    template_name = "stock/laporan_nilai.html"
+    page = "stok_nilai"
 
     def figures(self, form, dari, sampai, outlet):
         return {"n": reports.worth(form.chosen, dari, sampai, general=not outlet), "sampai": sampai}
@@ -447,3 +453,21 @@ class ItemCard(StockPage, PeriodPage):
 
     def figures(self, form, dari, sampai):
         return {"card": reports.card(self.item, dari, sampai)}
+
+
+class PurchaseReport(StockReport):
+    template_name = "stock/laporan_beli.html"
+    page = "stok_beli"
+    filter_class = DateFilter
+
+    def figures(self, form, dari, sampai):
+        return {"b": reports.purchases(dari, sampai)}
+
+
+class CookReport(StockReport):
+    template_name = "stock/laporan_racik.html"
+    page = "stok_racik"
+    filter_class = DateFilter
+
+    def figures(self, form, dari, sampai):
+        return {"menus": reports.cooking(dari, sampai)}
```

**`backend/stock/urls.py`**: dua alamat.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index 18aaf16..d6ba45a 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -34,5 +34,7 @@ urlpatterns = [
     path("rusak/baru/", views.WasteCreate.as_view(), name="rusak_create"),
     path("rusak/baru/<uuid:pk>/", views.WasteCreate.as_view(), name="rusak_create"),
     path("stok/laporan/", views.ValueReport.as_view(), name="stok_nilai"),
+    path("stok/laporan/pembelian/", views.PurchaseReport.as_view(), name="stok_beli"),
+    path("stok/laporan/racik/", views.CookReport.as_view(), name="stok_racik"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/stock/templates/stock/_laporan.html`**: tautan antar laporan, membawa tanggal yang sedang dipilih.

```diff
diff --git a/backend/stock/templates/stock/_laporan.html b/backend/stock/templates/stock/_laporan.html
new file mode 100644
index 0000000..a21975d
--- /dev/null
+++ b/backend/stock/templates/stock/_laporan.html
@@ -0,0 +1 @@
+<nav aria-label="Jenis laporan"><ul>{% for alamat, label in view.pages %}<li><a href="{% url alamat %}?{{ query }}"{% if alamat == view.page %} aria-current="page"{% endif %}>{{ label }}</a></li>{% endfor %}</ul></nav>
```

**`backend/stock/templates/stock/laporan_beli.html`**: halaman pembelian.

```diff
diff --git a/backend/stock/templates/stock/laporan_beli.html b/backend/stock/templates/stock/laporan_beli.html
new file mode 100644
index 0000000..135faa2
--- /dev/null
+++ b/backend/stock/templates/stock/laporan_beli.html
@@ -0,0 +1,25 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+{% include "stock/_laporan.html" %}
+<h2>Laporan pembelian</h2>
+{% include "reports/_filter.html" %}
+{% if b %}
+{% if b.goods %}
+<article>
+  <dl class="ringkas">
+    <div><dt>Total belanja</dt><dd>{{ b.total|uang }}</dd></div>
+    <div><dt>Belum dibayar</dt><dd>{{ b.unpaid|uang }}</dd></div>
+  </dl>
+</article>
+<h3>Per barang</h3>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th><th class="angka">Total</th><th class="angka">Jumlah</th><th class="angka">Berapa kali</th><th class="angka">Harga rata-rata</th><th class="angka">Termurah</th><th class="angka">Termahal</th><th class="angka">Terakhir</th></tr></thead><tbody>
+{% for r in b.goods %}<tr><td class="barang"><a href="{% url 'bahan_kartu' r.item.pk %}?{{ query }}">{{ r.name }}</a></td><td class="angka">{{ r.value|rupiah }}</td><td class="angka">{{ r.qty|rupiah }} {{ r.item.unit }}</td><td class="angka">{{ r.times|rupiah }}</td><td class="angka">{{ r.average }}</td><td class="angka">{{ r.low }}</td><td class="angka">{{ r.high }}</td><td class="angka">{{ r.last }}</td></tr>
+{% endfor %}</tbody></table></div>
+<h3>Per pemasok</h3>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Beli di</th><th class="angka">Total</th><th class="angka">Berapa kali</th><th class="angka">Belum dibayar</th></tr></thead><tbody>
+{% for r in b.shops %}<tr><td class="barang">{{ r.name }}</td><td class="angka">{{ r.value|rupiah }}</td><td class="angka">{{ r.docs|length }}</td><td class="angka">{{ r.unpaid|rupiah }}</td></tr>
+{% endfor %}</tbody></table></div>
+<p><small>Dihitung di tanggal belinya, bukan tanggal bayarnya.</small></p>
+{% else %}<p>Belum ada pembelian di rentang ini.</p>{% endif %}
+{% endif %}
+{% endblock %}
```

**`backend/stock/templates/stock/laporan_racik.html`**: halaman racik.

```diff
diff --git a/backend/stock/templates/stock/laporan_racik.html b/backend/stock/templates/stock/laporan_racik.html
new file mode 100644
index 0000000..d7a9d8d
--- /dev/null
+++ b/backend/stock/templates/stock/laporan_racik.html
@@ -0,0 +1,12 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+{% include "stock/_laporan.html" %}
+<h2>Laporan racik</h2>
+{% include "reports/_filter.html" %}
+{% if menus %}
+<div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th><th class="angka">Berapa kali</th><th class="angka">Takaran</th><th class="angka">Jadi</th><th class="angka">Hasil</th><th class="angka">HPP rata-rata</th><th class="angka">Termurah</th><th class="angka">Termahal</th><th class="angka">Terakhir</th></tr></thead><tbody>
+{% for r in menus %}<tr><td class="barang">{{ r.name }}</td><td class="angka">{{ r.times|rupiah }}</td><td class="angka">{{ r.planned|rupiah }}</td><td class="angka">{{ r.made|rupiah }}</td><td class="angka">{{ r.yield }}</td><td class="angka">{{ r.average|rupiah }}</td><td class="angka">{{ r.low|rupiah }}</td><td class="angka">{{ r.high|rupiah }}</td><td class="angka">{{ r.last|rupiah }}</td></tr>
+{% endfor %}</tbody></table></div>
+<p><small>Hasil di bawah 100% berarti botol yang jadi lebih sedikit dari takaran resepnya. HPP di sini per botol, menurut harga bahan saat diracik.</small></p>
+{% elif menus is not None %}<p>Belum ada racik di rentang ini.</p>{% endif %}
+{% endblock %}
```

**`backend/stock/templates/stock/laporan_nilai.html`**: tautan antar laporan.

```diff
diff --git a/backend/stock/templates/stock/laporan_nilai.html b/backend/stock/templates/stock/laporan_nilai.html
index 7d801a3..0b0993e 100644
--- a/backend/stock/templates/stock/laporan_nilai.html
+++ b/backend/stock/templates/stock/laporan_nilai.html
@@ -1,5 +1,6 @@
 {% extends "stock/base.html" %}{% load rupiah %}
 {% block isi %}
+{% include "stock/_laporan.html" %}
 <h2>Nilai stok</h2>
 {% include "reports/_filter.html" %}
 {% if n %}
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok menyala.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index 09726fa..65279f3 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -3,7 +3,7 @@
 <a href="{% url 'home' %}"{% if bagian == "home" %} aria-current="page"{% endif %}>Beranda</a>
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
-<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok bahan_kartu botol minimum resep pembelian racik kirim retur hitung rusak catatan stok_nilai" %} aria-current="page"{% endif %}>Stok</a>
+<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok bahan_kartu botol minimum resep pembelian racik kirim retur hitung rusak catatan stok_nilai stok_beli stok_racik" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
 <a href="{% url 'keuangan' %}"{% if bagian in "keuangan arus_kas margin pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
```

**`backend/tests/test_stock_reports.py`**: tiga test.

```diff
diff --git a/backend/tests/test_stock_reports.py b/backend/tests/test_stock_reports.py
index 5ca2e88..d84d7a7 100644
--- a/backend/tests/test_stock_reports.py
+++ b/backend/tests/test_stock_reports.py
@@ -11,7 +11,7 @@ from catalog.models import Category, Product
 from core.models import Outlet, Tenant
 from core.tenancy import tenant_context
 from stock import ledger, warehouse
-from stock.models import Item, StockDoc, StockEntry
+from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry
 from tests.factories import make_sale, make_shift, make_staff
 from tests.test_finance import HARI, baris, teks
 
@@ -152,3 +152,40 @@ def test_kartu_stok_barang_yang_tidak_ada_atau_filter_salah(owner_client, usaha)
     assert owner_client.get(reverse("bahan_kartu", args=[uuid.uuid4()])).status_code == 404
     r = owner_client.get(reverse("bahan_kartu", args=[usaha["kopi"].pk]), {"dari": HARI, "sampai": lalu(3)})
     assert "harus sebelum" in teks(r) and "card" not in r.context
+
+
+def test_laporan_pembelian(owner_client, usaha, catat):
+    """Kopi dibeli Rp140.000, Rp130.000 dan Rp180.000 per kg. Es Kopi dibeli jadi untuk stok botol di gudang."""
+    kopi = usaha["kopi"]
+    warehouse.purchase(catat("PURCHASE", 4, supplier="toko jaya"), [(kopi, 2000, 260_000), (usaha["gudang"], 2, 15_000)])
+    warehouse.purchase(catat("PURCHASE", 3), [(kopi, 500, 90_000)])
+    warehouse.purchase(catat("PURCHASE", 31, supplier="Bulan lalu"), [(kopi, 1, 1)])
+    r = owner_client.get(reverse("stok_beli"), {"dari": lalu(30), "sampai": HARI})
+    assert [x for tabel in r.content.decode().split("<h3>")[1:] for x in baris(tabel)] == [
+        "Kopi 490.000 3.500 g 3 140.000 / kg 130.000 / kg 180.000 / kg 180.000 / kg",
+        "Es Kopi (Gudang) 15.000 2 pcs 1 7.500 / pcs 7.500 / pcs 7.500 / pcs 7.500 / pcs",
+        "toko jaya 415.000 2 275.000", "Tanpa nama 90.000 1 90.000"]
+    assert "Total belanja Rp505.000 Belum dibayar Rp365.000" in teks(r)
+    kosong = owner_client.get(reverse("stok_beli"), {"dari": lalu(60), "sampai": lalu(50)})
+    assert "Belum ada pembelian di rentang ini." in teks(kosong) and baris(kosong.content.decode()) == []
+
+
+def test_laporan_racik(owner_client, usaha, es, catat):
+    """Resep 10 botol memakai 100 g kopi seharga Rp120/g. Racik 10 jadi 8 (HPP 1.500), lalu racik 20 jadi 20 (HPP 1.200)."""
+    resep = Recipe.objects.create(product=es, yield_qty=10)
+    RecipeLine.objects.create(recipe=resep, item=usaha["kopi"], qty=100)
+    for hari, takaran, jadi in ((2, 10, 8), (1, 20, 20), (1, 10, 1)):
+        doc = catat("COOK", hari, product=es, planned=takaran)
+        warehouse.cook(doc, resep, jadi)
+    warehouse.cancel(doc, doc.actor)
+    r = owner_client.get(reverse("stok_racik"), {"dari": lalu(30), "sampai": HARI})
+    assert baris(r.content.decode()) == ["Es Kopi 2 30 28 93% 1.286 1.200 1.500 1.200"]
+    assert "Belum ada racik di rentang ini." in teks(owner_client.get(reverse("stok_racik"), {"dari": HARI, "sampai": HARI}))
+
+
+def test_pindah_laporan_membawa_tanggalnya(owner_client, usaha, outlet):
+    html = owner_client.get(reverse("stok_beli"), {"dari": lalu(9), "sampai": lalu(2), "outlet": outlet.pk}).content.decode()
+    assert f'href="/stok/laporan/?dari={lalu(9)}&amp;sampai={lalu(2)}&amp;outlet={outlet.pk}"' in html and 'name="outlet"' not in html
+    for name in ("stok_beli", "stok_racik"):
+        r = owner_client.get(reverse(name), {"dari": HARI, "sampai": lalu(2)})
+        assert "harus sebelum" in teks(r) and "Belum ada" not in teks(r)
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index d7dcb0c..866717e 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/", "/bahan/{id}/kartu/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/", "/stok/laporan/pembelian/", "/stok/laporan/racik/", "/bahan/{id}/kartu/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 30207d0..a69bcc4 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -31,7 +31,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"), ("stok_nilai", "Stok"),
+    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"), ("stok_nilai", "Stok"), ("stok_beli", "Stok"), ("stok_racik", "Stok"),
     ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"), ("margin", "Keuangan"), ("arus_kas", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index f8967e1..4126d65 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -17,7 +17,7 @@ from tests.factories import make_sale, make_shift, make_staff
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
               "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
-              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin", "arus_kas", "stok_nilai"]
+              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin", "arus_kas", "stok_nilai", "stok_beli", "stok_racik"]
 
 
 @pytest.fixture
```

**`docs/DESAIN-TEKNIS.md`**: §7.8 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index b8ea060..82628ea 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -533,6 +533,7 @@ Kode: `stock/reports.py`. Semuanya dihitung langsung dari buku stok, tanpa tabel
 - **Yang dibatalkan dianggap tidak pernah ada**, sama dengan laba rugi. `live()` membuang isi catatan yang dibatalkan beserta entri pembatalnya, tetapi tetap memakai COST_FIX-nya. Dua entri yang dibuang itu saling meniadakan, jadi jumlah semua entri di `live()` tetap sama dengan stok sekarang.
 - **Nilai stok** di akhir satu tanggal = jumlah `value` entri `live()` sampai tanggal itu. Karena itu, di rentang mana pun, `nilai awal + stok awal yang diisi + pembelian − HPP − rusak − selisih − koreksi = nilai akhir`, selama tidak ada HPP manual dan tambahan HPP modifier.
 - **Kartu stok** satu barang memakai aturan yang sama, jadi sisa akhirnya sama dengan nilai stok di tanggal itu. Catatan yang dibatalkan tetap tampil dengan tanda, tanpa mengubah sisa. Urutannya tanggal bisnis lalu urutan masuk, sedangkan riwayat di `/bahan/<id>/stok/` memakai urutan masuk saja.
+- **Pembelian dan racik** milik gudang, jadi laporannya tidak punya filter outlet. Pembelian dihitung di tanggal belinya, sedangkan arus kas memakai tanggal bayarnya. Nama pemasok yang hanya beda huruf besar-kecil dianggap sama. HPP racik diambil dari nilai entri COOK, jadi koreksi HPP yang datang belakangan tidak mengubahnya.
 
 ## 8. Web
 
@@ -556,6 +557,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
 | `/bahan/<id>/kartu/` | Kartu stok satu barang di satu rentang tanggal: sisa awal, setiap kejadian beserta sisanya dan pencatatnya, dan sisa akhir (§7.8); hanya owner |
 | `/stok/laporan/` | Nilai stok di akhir satu tanggal, per bahan dan per menu di setiap lokasi (§7.8); hanya owner |
+| `/stok/laporan/pembelian/`, `/stok/laporan/racik/` | Belanja per barang (dengan harga termurah, termahal, dan terakhir) dan per pemasok; hasil racik per menu dibanding takarannya, beserta HPP per botolnya; hanya owner |
 | `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
 | `/keuangan/arus-kas/` | Uang masuk per metode bayar, uang keluar, dan pembelian yang belum dibayar sampai sekarang (§7.7); hanya owner |
 | `/keuangan/margin/` | Penjualan bersih, HPP, laba kotor, dan margin per menu dan per kategori; hanya owner |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Kopi 1 kg Rp140.000, 2 kg Rp260.000, 500 g Rp90.000 | Rata-rata 140.000 / kg, termurah 130.000, termahal dan terakhir 180.000 |
| Beli di `Toko Jaya`, lalu di `toko jaya` | Satu pemasok, 2 kali |
| Racik takaran 10 jadi 8, lalu takaran 20 jadi 20 | Hasil 93%, HPP rata-rata 1.286 |
| Rentang tanpa pembelian | `Belum ada pembelian di rentang ini.` |
| `dari` sesudah `sampai` (salah) | Pesan salah, tanpa tabel |

## Kriteria selesai

- [ ] Tiga test baru lulus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_stock_reports.py)
git status --porcelain
```

Hasil yang diharapkan: `208 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
