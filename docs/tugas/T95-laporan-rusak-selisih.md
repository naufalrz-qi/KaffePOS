# T95: Laporan rusak dan selisih stok

- Kotak: C
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: T94

## Tujuan

Owner melihat di lokasi mana dan barang apa stoknya paling banyak hilang atau rusak, dengan total yang sama persis dengan Laba rugi.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `docs/DESAIN-TEKNIS.md`: §7.6 dan §7.7
- `docs/DESAIN-TEKNIS.md`: §7.8

## Boleh diubah

- `backend/stock/reports.py` (ubah)
- `backend/finance/queries.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/laporan_rusak.html` (baru)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_stock_reports.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alamat: `/stok/laporan/rusak/`. Hanya owner, dengan filter outlet.
- Isinya barang rusak dan selisih hitung stok yang tidak dibatalkan. Stok awal dari hitungan pertama dan koreksi HPP tidak termasuk.
- Tandanya sama dengan laba rugi: minus mengurangi laba, plus berarti barangnya lebih banyak dari catatan.
- Totalnya selalu sama dengan baris `Rusak dan selisih stok` di Laba rugi, untuk semua outlet maupun satu outlet, karena keduanya memakai `losses()`.
- Barang yang hitungannya cocok tidak tampil.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T95-laporan-rusak-selisih.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/reports.py`**: `losses()` dan `damage()`.

```diff
diff --git a/backend/stock/reports.py b/backend/stock/reports.py
index c29f71c..bff2a7a 100644
--- a/backend/stock/reports.py
+++ b/backend/stock/reports.py
@@ -27,6 +27,12 @@ def at(outlets, general):
     return found | Q(item__outlet=None) if general else found
 
 
+def losses(entries):
+    """Barang rusak dan selisih hitung stok di antara `entries`. Yang dibatalkan dianggap tidak pernah ada, dan stok awal dari hitungan pertama
+    bukan selisih. Laba rugi memakai saringan yang sama."""
+    return entries.filter(kind__in=[Kind.WASTE, Kind.COUNT], doc__cancelled_at=None)
+
+
 def balances(outlets, day, general):
     """[(barang, stok, nilai)] di akhir `day`. Yang stok dan nilainya nol tidak ikut."""
     sums = live().filter(at(outlets, general), business_date__lte=day).order_by().values_list("item").annotate(qty=Sum("qty"), value=Sum("value"))
@@ -126,3 +132,21 @@ def cooking(dari, sampai):
         row |= {"yield": f"{round(100 * row['made'] / row['planned'])}%", "average": round(row["cost"] / row["made"]),
                 "low": round(min(row["prices"])), "high": round(max(row["prices"])), "last": round(row["prices"][-1])}
     return sorted(menus.values(), key=lambda row: row["name"].lower())
+
+
+def damage(outlets, dari, sampai, general):
+    """Barang rusak dan selisih hitung stok, per lokasi dan per barang. Minus = mengurangi laba."""
+    found = losses(StockEntry.objects.filter(at(outlets, general), business_date__range=(dari, sampai)))
+    empty = {f"{kind}_{unit}": 0 for kind in (Kind.WASTE, Kind.COUNT) for unit in ("qty", "value")} | {"value": 0}
+    goods, places, total = {}, {}, dict(empty)
+    items = {item.pk: item for item in Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image")}
+    for pk, kind, qty, value in found.order_by().values_list("item", "kind").annotate(qty=Sum("qty"), value=Sum("value")):
+        item = items[pk]
+        place = item.outlet.name if item.outlet else "Gudang"
+        for row in (goods.setdefault(pk, {"item": item, "name": str(item), **empty}), places.setdefault(item.outlet_id, {"name": place, **empty}), total):
+            row[f"{kind}_qty"] += qty
+            row[f"{kind}_value"] += value
+            row["value"] += value
+    by_value = {"key": lambda row: (row["value"], row["name"].lower())}  # yang paling merugikan dulu
+    return {"goods": sorted((row for row in goods.values() if any(row[key] for key in empty)), **by_value),
+            "places": sorted((row for row in places.values() if any(row[key] for key in empty)), **by_value), "total": total}
```

**`backend/finance/queries.py`**: laba rugi memakai `losses()` yang sama. Hasilnya tidak berubah.

```diff
diff --git a/backend/finance/queries.py b/backend/finance/queries.py
index 0fd2a51..90d555b 100644
--- a/backend/finance/queries.py
+++ b/backend/finance/queries.py
@@ -9,6 +9,7 @@ from django.db.models import Count, F, Q, Sum
 from reports.queries import sales_between
 from sales.models import CashMovement, Payment, Sale, SaleItem, Shift
 from stock.models import StockDoc, StockEntry
+from stock.reports import losses
 
 from .models import Expense
 
@@ -77,12 +78,10 @@ def profit(outlets, dari, sampai, general=True):
     sales = sales_between(ids, dari, sampai).filter(status=Sale.Status.COMPLETED)
     items = SaleItem.objects.filter(sale__in=sales)
     entries = StockEntry.objects.filter(_at(ids, general, "item__outlet"), business_date__range=days)
-    # Catatan yang dibatalkan dianggap tidak pernah ada, dan stok awal dari hitungan pertama bukan selisih
-    losses = entries.filter(kind__in=[Kind.WASTE, Kind.COUNT], doc__cancelled_at=None)
 
     net = _sums(sales, "outlet", F("total") - F("tax_total"))
     cost = _sums(items, "sale__outlet", -F("cost"))
-    others = [("Rusak dan selisih stok", _sums(losses, "item__outlet", "value")),
+    others = [("Rusak dan selisih stok", _sums(losses(entries), "item__outlet", "value")),
               ("Koreksi HPP", _sums(entries.filter(kind=Kind.COST_FIX), "item__outlet", "value")),
               ("Selisih kas shift", _short(ids, days))]
     expenses = _spent(ids, days, general, category__in_profit=True)
```

**`backend/stock/views.py`**: `DamageReport`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index d0529fe..ece3d1d 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -428,7 +428,7 @@ class WasteCreate(ReportAccess, AtPlace, DocCreate):
 class StockReport(StockPage, PeriodPage):
     """Halaman di tab Laporan. `page` adalah tautan yang ditandai di stock/_laporan.html."""
     tab = "stok_nilai"
-    pages = [("stok_nilai", "Nilai stok"), ("stok_beli", "Pembelian"), ("stok_racik", "Racik")]
+    pages = [("stok_nilai", "Nilai stok"), ("stok_beli", "Pembelian"), ("stok_racik", "Racik"), ("stok_rusak", "Rusak dan selisih")]
 
 
 class ValueReport(StockReport):
@@ -471,3 +471,11 @@ class CookReport(StockReport):
 
     def figures(self, form, dari, sampai):
         return {"menus": reports.cooking(dari, sampai)}
+
+
+class DamageReport(StockReport):
+    template_name = "stock/laporan_rusak.html"
+    page = "stok_rusak"
+
+    def figures(self, form, dari, sampai, outlet):
+        return {"d": reports.damage(form.chosen, dari, sampai, general=not outlet)}
```

**`backend/stock/urls.py`**: satu alamat.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index d6ba45a..e1f06f2 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -36,5 +36,6 @@ urlpatterns = [
     path("stok/laporan/", views.ValueReport.as_view(), name="stok_nilai"),
     path("stok/laporan/pembelian/", views.PurchaseReport.as_view(), name="stok_beli"),
     path("stok/laporan/racik/", views.CookReport.as_view(), name="stok_racik"),
+    path("stok/laporan/rusak/", views.DamageReport.as_view(), name="stok_rusak"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/stock/templates/stock/laporan_rusak.html`**: halamannya.

```diff
diff --git a/backend/stock/templates/stock/laporan_rusak.html b/backend/stock/templates/stock/laporan_rusak.html
new file mode 100644
index 0000000..107fc3a
--- /dev/null
+++ b/backend/stock/templates/stock/laporan_rusak.html
@@ -0,0 +1,26 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+{% include "stock/_laporan.html" %}
+<h2>Rusak dan selisih stok</h2>
+{% include "reports/_filter.html" %}
+{% if d %}
+{% if d.goods %}
+<article>
+  <dl class="ringkas">
+    <div><dt>Pengaruh ke laba</dt><dd>{{ d.total.value|uang }}</dd></div>
+    <div><dt>Barang rusak</dt><dd>{{ d.total.WASTE_value|uang }}</dd></div>
+    <div><dt>Selisih hitung stok</dt><dd>{{ d.total.COUNT_value|uang }}</dd></div>
+  </dl>
+</article>
+<h3>Per lokasi</h3>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Lokasi</th><th class="angka">Total</th><th class="angka">Rusak</th><th class="angka">Selisih</th></tr></thead><tbody>
+{% for r in d.places %}<tr><td class="barang">{{ r.name }}</td><td class="angka">{{ r.value|rupiah }}</td><td class="angka">{{ r.WASTE_value|rupiah }}</td><td class="angka">{{ r.COUNT_value|rupiah }}</td></tr>
+{% endfor %}</tbody></table></div>
+<h3>Per barang</h3>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th><th class="angka">Total</th><th class="angka">Rusak</th><th class="angka">Selisih</th></tr></thead><tbody>
+{% for r in d.goods %}<tr><td class="barang"><a href="{% url 'bahan_kartu' r.item.pk %}?{{ query }}">{{ r.name }}</a></td><td class="angka">{{ r.value|rupiah }}</td><td class="angka">{{ r.WASTE_value|rupiah }}<br><small>{{ r.WASTE_qty|rupiah }} {{ r.item.unit }}</small></td><td class="angka">{{ r.COUNT_value|rupiah }}<br><small>{{ r.COUNT_qty|rupiah }} {{ r.item.unit }}</small></td></tr>
+{% endfor %}</tbody></table></div>
+<p><small>Totalnya sama dengan baris Rusak dan selisih stok di <a href="{% url 'keuangan' %}?{{ query }}">Laba rugi</a>. Selisih plus berarti barangnya lebih banyak dari catatan. Barang yang HPP-nya belum diketahui dihitung Rp0, dan biayanya menyusul sebagai koreksi HPP.</small></p>
+{% else %}<p>Tidak ada barang rusak atau selisih di rentang ini.</p>{% endif %}
+{% endif %}
+{% endblock %}
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok menyala.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index 65279f3..4708142 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -3,7 +3,7 @@
 <a href="{% url 'home' %}"{% if bagian == "home" %} aria-current="page"{% endif %}>Beranda</a>
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
-<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok bahan_kartu botol minimum resep pembelian racik kirim retur hitung rusak catatan stok_nilai stok_beli stok_racik" %} aria-current="page"{% endif %}>Stok</a>
+<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok bahan_kartu botol minimum resep pembelian racik kirim retur hitung rusak catatan stok_nilai stok_beli stok_racik stok_rusak" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
 <a href="{% url 'keuangan' %}"{% if bagian in "keuangan arus_kas margin pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
```

**`backend/tests/test_stock_reports.py`**: satu test.

```diff
diff --git a/backend/tests/test_stock_reports.py b/backend/tests/test_stock_reports.py
index d84d7a7..a84358e 100644
--- a/backend/tests/test_stock_reports.py
+++ b/backend/tests/test_stock_reports.py
@@ -186,6 +186,31 @@ def test_laporan_racik(owner_client, usaha, es, catat):
 def test_pindah_laporan_membawa_tanggalnya(owner_client, usaha, outlet):
     html = owner_client.get(reverse("stok_beli"), {"dari": lalu(9), "sampai": lalu(2), "outlet": outlet.pk}).content.decode()
     assert f'href="/stok/laporan/?dari={lalu(9)}&amp;sampai={lalu(2)}&amp;outlet={outlet.pk}"' in html and 'name="outlet"' not in html
-    for name in ("stok_beli", "stok_racik"):
+    for name in ("stok_beli", "stok_racik", "stok_rusak"):
         r = owner_client.get(reverse(name), {"dari": HARI, "sampai": lalu(2)})
-        assert "harus sebelum" in teks(r) and "Belum ada" not in teks(r)
+        assert "harus sebelum" in teks(r) and "ada" not in teks(r).split("Tampilkan")[1].split()
+
+
+def test_rusak_dan_selisih_sama_dengan_laba_rugi(owner_client, usaha, outlet, catat):
+    """Di outlet: 1 botol pecah (dari fixture) dan dihitung lebih 2. Di gudang: 100 g kopi tumpah, 50 g hilang, 6 botol cocok."""
+    kopi = usaha["kopi"]
+    warehouse.waste(catat("WASTE", 1), [(kopi, 100)])
+    batal = catat("WASTE", 1)
+    warehouse.waste(batal, [(kopi, 700)])
+    warehouse.cancel(batal, batal.actor)
+    warehouse.count(catat("COUNT"), [(kopi, 1850, None), (usaha["gudang"], 6, None)])
+    warehouse.count(catat("COUNT", 0, outlet), [(usaha["outlet"], 5, None)])
+    saring = {"dari": lalu(30), "sampai": HARI}
+    r = owner_client.get(reverse("stok_rusak"), saring)
+    per_lokasi, per_barang = (baris(tabel) for tabel in r.content.decode().split("<h3>")[1:])
+    assert per_lokasi == ["Gudang -18.000 -12.000 -6.000", "Gerobak Sudirman 8.000 -8.000 16.000"]
+    assert per_barang == ["Kopi -18.000 -12.000 -100 g -6.000 -50 g", "Es Kopi (Gerobak Sudirman) 8.000 -8.000 -1 pcs 16.000 2 pcs"]
+    assert "Pengaruh ke laba -Rp10.000 Barang rusak -Rp20.000 Selisih hitung stok Rp10.000" in teks(r)
+
+    def laba(**lain):
+        rows = owner_client.get(reverse("keuangan"), saring | lain).context["p"]["rows"]
+        return next(row["cells"][0] for row in rows if row["label"] == "Rusak dan selisih stok")
+    satu = owner_client.get(reverse("stok_rusak"), saring | {"outlet": outlet.pk}).context["d"]
+    assert (laba(), laba(outlet=outlet.pk)) == (-10_000, 8_000) == (r.context["d"]["total"]["value"], satu["total"]["value"])
+    kosong = teks(owner_client.get(reverse("stok_rusak"), {"dari": lalu(30), "sampai": lalu(20)}))
+    assert "Tidak ada barang rusak atau selisih di rentang ini." in kosong
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 866717e..0f1b774 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/", "/stok/laporan/pembelian/", "/stok/laporan/racik/", "/bahan/{id}/kartu/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/", "/keuangan/arus-kas/", "/stok/laporan/", "/stok/laporan/pembelian/", "/stok/laporan/racik/", "/stok/laporan/rusak/", "/bahan/{id}/kartu/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index a69bcc4..a5aba8b 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -31,7 +31,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"), ("stok_nilai", "Stok"), ("stok_beli", "Stok"), ("stok_racik", "Stok"),
+    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"), ("stok_nilai", "Stok"), ("stok_beli", "Stok"), ("stok_racik", "Stok"), ("stok_rusak", "Stok"),
     ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"), ("margin", "Keuangan"), ("arus_kas", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 4126d65..d0cf669 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -17,7 +17,7 @@ from tests.factories import make_sale, make_shift, make_staff
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
               "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
-              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin", "arus_kas", "stok_nilai", "stok_beli", "stok_racik"]
+              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin", "arus_kas", "stok_nilai", "stok_beli", "stok_racik", "stok_rusak"]
 
 
 @pytest.fixture
```

**`docs/DESAIN-TEKNIS.md`**: §7.8 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 82628ea..4a79fc3 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -534,6 +534,7 @@ Kode: `stock/reports.py`. Semuanya dihitung langsung dari buku stok, tanpa tabel
 - **Nilai stok** di akhir satu tanggal = jumlah `value` entri `live()` sampai tanggal itu. Karena itu, di rentang mana pun, `nilai awal + stok awal yang diisi + pembelian − HPP − rusak − selisih − koreksi = nilai akhir`, selama tidak ada HPP manual dan tambahan HPP modifier.
 - **Kartu stok** satu barang memakai aturan yang sama, jadi sisa akhirnya sama dengan nilai stok di tanggal itu. Catatan yang dibatalkan tetap tampil dengan tanda, tanpa mengubah sisa. Urutannya tanggal bisnis lalu urutan masuk, sedangkan riwayat di `/bahan/<id>/stok/` memakai urutan masuk saja.
 - **Pembelian dan racik** milik gudang, jadi laporannya tidak punya filter outlet. Pembelian dihitung di tanggal belinya, sedangkan arus kas memakai tanggal bayarnya. Nama pemasok yang hanya beda huruf besar-kecil dianggap sama. HPP racik diambil dari nilai entri COOK, jadi koreksi HPP yang datang belakangan tidak mengubahnya.
+- **Rusak dan selisih** dan baris Rusak dan selisih stok di laba rugi memakai saringan yang sama, `losses()`, jadi totalnya selalu sama. Koreksi HPP tidak termasuk; barisnya sendiri di laba rugi.
 
 ## 8. Web
 
@@ -558,6 +559,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/bahan/<id>/kartu/` | Kartu stok satu barang di satu rentang tanggal: sisa awal, setiap kejadian beserta sisanya dan pencatatnya, dan sisa akhir (§7.8); hanya owner |
 | `/stok/laporan/` | Nilai stok di akhir satu tanggal, per bahan dan per menu di setiap lokasi (§7.8); hanya owner |
 | `/stok/laporan/pembelian/`, `/stok/laporan/racik/` | Belanja per barang (dengan harga termurah, termahal, dan terakhir) dan per pemasok; hasil racik per menu dibanding takarannya, beserta HPP per botolnya; hanya owner |
+| `/stok/laporan/rusak/` | Barang rusak dan selisih hitung stok, per lokasi dan per barang; hanya owner |
 | `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
 | `/keuangan/arus-kas/` | Uang masuk per metode bayar, uang keluar, dan pembelian yang belum dibayar sampai sekarang (§7.7); hanya owner |
 | `/keuangan/margin/` | Penjualan bersih, HPP, laba kotor, dan margin per menu dan per kategori; hanya owner |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| 100 g kopi tumpah dan 50 g hilang di gudang, HPP Rp120/g | Gudang −18.000: rusak −12.000, selisih −6.000 |
| 1 botol pecah dan dihitung lebih 2 di outlet, HPP Rp8.000 | Outlet +8.000: rusak −8.000, selisih 16.000 |
| Barang rusak yang dibatalkan | Tidak tampil |
| Manager membuka alamatnya (salah) | 403 |

## Kriteria selesai

- [ ] Test baru lulus, dan semua test laba rugi lulus tanpa diubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_cashflow.py tests/test_stock_reports.py)
git status --porcelain
```

Hasil yang diharapkan: `216 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
