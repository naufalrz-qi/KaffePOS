# T88: Margin per menu dan kategori

- Kotak: C
- Fitur: Keuangan (Paket 10)
- Bergantung pada: T87

## Tujuan

Owner melihat menu dan kategori mana yang paling untung. Jumlah laba kotor semua menu selalu sama dengan laba kotor di Laba rugi.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `docs/DESAIN-TEKNIS.md`: §7.1 dan §7.7
- `backend/finance/queries.py`: `profit`

## Boleh diubah

- `backend/finance/queries.py` (ubah)
- `backend/finance/views.py` (ubah)
- `backend/finance/urls.py` (ubah)
- `backend/finance/templates/finance/margin.html` (baru)
- `backend/finance/templates/finance/_margin.html` (baru)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_finance.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `margins(outlet_ids, dari, sampai)`: penjualan bersih satu transaksi (`total − tax_total`) dibagi ke itemnya menurut `line_total`. Diskon transaksi, pajak, dan pembulatan ikut terbagi.
- `_share(net, weights)`: pecahan Rupiah terbawa ke item berikutnya, jadi jumlahnya selalu tepat `net`. Kalau semua `line_total` nol, dibagi rata.
- Menu dan kategori memakai nama saat transaksi. Urutannya dari laba kotor terbesar.
- Menu gratis tetap dihitung: penjualannya nol, HPP-nya ada.
- Item tanpa HPP dihitung dengan HPP nol, dan jumlahnya ditandai di barisnya.
- Margin = laba kotor dibagi penjualan bersih, dibulatkan ke persen. Tanpa penjualan tertulis `-`.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T88-margin-menu.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/finance/queries.py`**: `_share` dan `margins`.

```diff
diff --git a/backend/finance/queries.py b/backend/finance/queries.py
index 32530fc..474e265 100644
--- a/backend/finance/queries.py
+++ b/backend/finance/queries.py
@@ -1,5 +1,7 @@
 """Angka keuangan (docs/DESAIN-TEKNIS.md §7.7), dihitung langsung dari transaksi, buku stok, shift, dan pengeluaran."""
 from collections import Counter, defaultdict
+from itertools import groupby
+from operator import itemgetter
 
 from django.db.models import Count, F, Q, Sum
 
@@ -9,6 +11,7 @@ from stock.models import StockEntry
 
 from .models import Expense
 
+ZERO = {"qty": 0, "net": 0, "cost": 0, "missing": 0}
 Kind = StockEntry.Kind
 
 
@@ -66,3 +69,39 @@ def profit(outlets, dari, sampai, general=True):
             "sold": sold["cells"][0], "gross": gross["cells"][0], "margin": margin["cells"][0], "net": rows[-1]["cells"][0],
             "spent": -sum(amounts.total() for _, amounts in expenses), "missing": extra["missing"] or 0, "gifts": extra["gifts"] or 0,
             "unsorted": taken.filter(purpose="").aggregate(n=Count("pk"), total=Sum("amount"))}
+
+
+def _share(net, weights):
+    """Bagi `net` menurut `weights`. Pecahan Rupiahnya terbawa ke bagian berikutnya, jadi jumlahnya selalu tepat `net`."""
+    if not sum(weights):
+        weights = [1] * len(weights)
+    whole, seen, given = sum(weights), 0, 0
+    for weight in weights:
+        seen += weight
+        part = net * seen // whole - given
+        given += part
+        yield part
+
+
+def _margin_rows(totals):
+    rows = [{"label": label, **t, "gross": t["net"] - t["cost"], "margin": percent(t["net"] - t["cost"], t["net"])} for label, t in totals.items()]
+    return sorted(rows, key=lambda row: (-row["gross"], str(row["label"])))
+
+
+def margins(outlet_ids, dari, sampai):
+    """Laba kotor per menu dan per kategori. Diskon, pajak, dan pembulatan transaksi dibagi ke itemnya, jadi jumlahnya sama dengan laba rugi."""
+    sales = sales_between(outlet_ids, dari, sampai).filter(status=Sale.Status.COMPLETED)
+    items = SaleItem.objects.filter(sale__in=sales).order_by("sale_id", "pk").values_list(
+        "sale_id", F("sale__total") - F("sale__tax_total"), "name", "category_name", "qty", "line_total", "cost")
+    menus, categories, total = defaultdict(ZERO.copy), defaultdict(ZERO.copy), ZERO.copy()
+    # ponytail: setiap item dibaca satu per satu; simpan penjualan bersih per item kalau rentang setahun sudah terasa lambat
+    for _, group in groupby(items.iterator(), key=itemgetter(0)):
+        lines = list(group)
+        shares = _share(lines[0][1], [line[5] for line in lines])
+        for (_, _, name, category, qty, _, cost), net in zip(lines, shares):
+            for row in (menus[name], categories[category], total):
+                row["qty"] += qty
+                row["net"] += net
+                row["cost"] += cost or 0
+                row["missing"] += qty if cost is None else 0
+    return {"menus": _margin_rows(menus), "categories": _margin_rows(categories), "total": _margin_rows({"Total": total})[0]}
```

**`backend/finance/views.py`**: `Margin`.

```diff
diff --git a/backend/finance/views.py b/backend/finance/views.py
index 14b915f..08fed37 100644
--- a/backend/finance/views.py
+++ b/backend/finance/views.py
@@ -25,7 +25,7 @@ ROWS = 200  # baris terbanyak di satu halaman
 class FinancePage(OwnerRequired):
     """Halaman di menu Keuangan. `tab` adalah tautan yang ditandai di finance/base.html."""
     tab = "keuangan"
-    tabs = [("keuangan", "Laba rugi"), ("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]
+    tabs = [("keuangan", "Laba rugi"), ("margin", "Margin"), ("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]
 
 
 class FilteredPage(FinancePage, TemplateView):
@@ -54,6 +54,14 @@ class Profit(FilteredPage):
         return {"p": q.profit([outlet] if outlet else list(form.allowed.defer("qris_image")), dari, sampai, general=not outlet)}
 
 
+class Margin(FilteredPage):
+    template_name = "finance/margin.html"
+    tab = "margin"
+
+    def figures(self, form, dari, sampai, outlet):
+        return {"m": q.margins(form.outlet_ids, dari, sampai)}
+
+
 class ExpenseList(FilteredPage):
     template_name = "finance/pengeluaran_list.html"
     tab = "pengeluaran_list"
```

**`backend/finance/urls.py`**: `/keuangan/margin/`.

```diff
diff --git a/backend/finance/urls.py b/backend/finance/urls.py
index 679a79d..18caee0 100644
--- a/backend/finance/urls.py
+++ b/backend/finance/urls.py
@@ -7,6 +7,7 @@ from .models import ExpenseCategory
 
 urlpatterns = [
     path("keuangan/", views.Profit.as_view(), name="keuangan"),
+    path("keuangan/margin/", views.Margin.as_view(), name="margin"),
     path("pengeluaran/", views.ExpenseList.as_view(), name="pengeluaran_list"),
     path("pengeluaran/baru/", views.ExpenseCreate.as_view(), name="pengeluaran_create"),
     path("pengeluaran/<uuid:pk>/batal/", views.ExpenseCancel.as_view(), name="pengeluaran_batal"),
```

**`backend/finance/templates/finance/margin.html`**: halaman.

```diff
diff --git a/backend/finance/templates/finance/margin.html b/backend/finance/templates/finance/margin.html
new file mode 100644
index 0000000..7052ad0
--- /dev/null
+++ b/backend/finance/templates/finance/margin.html
@@ -0,0 +1,13 @@
+{% extends "finance/base.html" %}
+{% block isi %}
+<h2>Margin</h2>
+{% include "reports/_filter.html" %}
+{% if m.menus %}
+{% if m.total.missing %}<div class="peringatan"><p>Menu bertanda "tanpa HPP" terlihat lebih untung dari kenyataan, karena sebagian atau semua HPP-nya belum diketahui.</p></div>{% endif %}
+<h3>Per menu</h3>
+{% include "finance/_margin.html" with rows=m.menus judul="Menu" %}
+<h3>Per kategori</h3>
+{% include "finance/_margin.html" with rows=m.categories judul="Kategori" %}
+<p><small>Diskon, pajak, dan pembulatan transaksi sudah dibagi ke menunya, jadi totalnya sama dengan laba kotor di Laba rugi. Menu gratis ikut dihitung: penjualannya nol, HPP-nya tetap ada.</small></p>
+{% elif m %}<p>Belum ada penjualan di tanggal ini.</p>{% endif %}
+{% endblock %}
```

**`backend/finance/templates/finance/_margin.html`**: satu tabel, dipakai untuk menu dan kategori.

```diff
diff --git a/backend/finance/templates/finance/_margin.html b/backend/finance/templates/finance/_margin.html
new file mode 100644
index 0000000..f2323f5
--- /dev/null
+++ b/backend/finance/templates/finance/_margin.html
@@ -0,0 +1,3 @@
+{% load rupiah %}<div class="overflow-auto"><table><thead><tr><th class="barang">{{ judul }}</th><th class="angka">Laba kotor</th><th class="angka">Margin</th><th class="angka">Penjualan bersih</th><th class="angka">HPP</th><th class="angka">Terjual</th></tr></thead><tbody>
+{% for r in rows %}<tr><td class="barang">{{ r.label }}{% if r.missing %} <mark>{{ r.missing|rupiah }} tanpa HPP</mark>{% endif %}</td><td class="angka">{{ r.gross|rupiah }}</td><td class="angka">{{ r.margin }}</td><td class="angka">{{ r.net|rupiah }}</td><td class="angka">{{ r.cost|rupiah }}</td><td class="angka">{{ r.qty|rupiah }}</td></tr>
+{% endfor %}</tbody><tfoot><tr><td><strong>Total</strong></td><td class="angka"><strong>{{ m.total.gross|rupiah }}</strong></td><td class="angka">{{ m.total.margin }}</td><td class="angka">{{ m.total.net|rupiah }}</td><td class="angka">{{ m.total.cost|rupiah }}</td><td class="angka">{{ m.total.qty|rupiah }}</td></tr></tfoot></table></div>
```

**`backend/dashboard/templates/dashboard/_menu.html`**: halaman baru menyalakan menu Keuangan.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index e5f61c1..b18d66d 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -5,7 +5,7 @@
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 <a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
-<a href="{% url 'keuangan' %}"{% if bagian in "keuangan pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
+<a href="{% url 'keuangan' %}"{% if bagian in "keuangan margin pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/test_finance.py`**: test margin dan pembagian Rupiah.

```diff
diff --git a/backend/tests/test_finance.py b/backend/tests/test_finance.py
index f27b825..4dbfe67 100644
--- a/backend/tests/test_finance.py
+++ b/backend/tests/test_finance.py
@@ -11,6 +11,7 @@ from catalog.models import Category, Product
 from core.models import AuditLog, Outlet, Tenant
 from core.tenancy import tenant_context
 from finance.models import Expense, ExpenseCategory
+from finance.queries import _share
 from sales.models import CashMovement, Sale, SaleItem
 from stock import ledger, warehouse
 from stock.models import Item, StockDoc, StockEntry
@@ -314,3 +315,41 @@ def test_laba_rugi_kosong_dan_filter_salah(owner_client, tctx, outlet):
     r = owner_client.get(reverse("keuangan"), {"dari": HARI, "sampai": HARI - timedelta(1)})
     assert "harus sebelum" in teks(r) and "Laba bersih" not in teks(r)
     assert owner_client.get(reverse("keuangan"), {"outlet": uuid.uuid4()}).status_code == 404
+
+
+def untung(client, **saring):
+    """Isi halaman Margin: {menu: (terjual, penjualan bersih, HPP, laba kotor, margin, tanpa HPP)}, kategori, dan totalnya."""
+    m = client.get(reverse("margin"), saring).context["m"]
+    angka = lambda r: tuple(r[k] for k in ("qty", "net", "cost", "gross", "margin", "missing"))  # noqa: E731
+    return {r["label"]: angka(r) for r in m["menus"]}, {r["label"]: angka(r) for r in m["categories"]}, angka(m["total"])
+
+
+def test_margin_membagi_diskon_dan_pajak_ke_menunya(owner_client, tctx, outlet):
+    """Angka harapannya dihitung tangan."""
+    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=HARI)
+    sale = make_sale(shift, 25_001, items=(("Es Kopi", "Kopi", 2), ("Teh", "Non Kopi", 1), ("Roti", "Makanan", 1)))
+    Sale.objects.filter(pk=sale.pk).update(tax_total=2_001)  # bersihnya 23.000 untuk item seharga 46.000 sebelum diskon
+    for nama, baris_total, hpp, gratis in (("Es Kopi", 36_000, 16_000, False), ("Teh", 10_000, None, False), ("Roti", 0, 3_000, True)):
+        sale.items.filter(name=nama).update(line_total=baris_total, cost=hpp, is_reward=gratis)
+    jual(shift, 10_000, 4_000, items=(("Teh", "Non Kopi", 1),))
+    jual(shift, 99_000, 1_000, voided=True)
+    menu, kategori, total = untung(owner_client)
+    assert menu == {"Es Kopi": (2, 18_000, 16_000, 2_000, "11%", 0), "Teh": (2, 15_000, 4_000, 11_000, "73%", 1), "Roti": (1, 0, 3_000, -3_000, "-", 0)}
+    assert list(menu) == ["Teh", "Es Kopi", "Roti"] and kategori["Non Kopi"] == menu["Teh"] and list(kategori) == ["Non Kopi", "Kopi", "Makanan"]
+    assert total == (5, 33_000, 23_000, 10_000, "30%", 1) and laba(owner_client)["Laba kotor"][0] == 10_000
+    r = owner_client.get(reverse("margin"))
+    assert "Teh 1 tanpa HPP 11.000 73% 15.000 4.000 2" in teks(r) and 'class="peringatan"' in r.content.decode()
+
+
+@pytest.mark.parametrize("bersih, bobot, hasil", [
+    (100, [1, 1, 1], [33, 33, 34]), (-100, [1, 1, 1], [-34, -33, -33]), (7, [0, 0], [3, 4]), (0, [5, 5], [0, 0]), (10, [0, 3], [0, 10])])
+def test_pembagian_selalu_tepat(bersih, bobot, hasil):
+    assert list(_share(bersih, bobot)) == hasil
+
+
+def test_margin_disaring_outlet_dan_kosong(owner_client, tctx, outlet):
+    kemang = Outlet.objects.create(code="KMG", name="Kemang")
+    for tempat, menu in ((outlet, "Es Kopi"), (kemang, "Teh")):
+        jual(make_shift(tempat, make_staff(tctx, tempat, menu), day=HARI), 10_000, 4_000, items=((menu, "Kopi", 1),))
+    assert list(untung(owner_client, outlet=kemang.pk)[0]) == ["Teh"] and untung(owner_client)[2][3] == 12_000
+    assert "Belum ada penjualan di tanggal ini." in teks(owner_client.get(reverse("margin"), {"dari": "2020-01-01", "sampai": "2020-01-31"}))
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index a60266e..287b9ef 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/", "/keuangan/", "/keuangan/margin/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index a8e97c8..6e600a1 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -31,7 +31,7 @@ def menu(client, url):
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
     ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"),
-    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"),
+    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"), ("keuangan", "Keuangan"), ("margin", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 7352054..29ed917 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -17,7 +17,7 @@ from tests.factories import make_sale, make_shift, make_staff
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
               "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
-              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan"]
+              "pengeluaran_list", "pengeluaran_create", "kas_keluar", "keuangan", "margin"]
 
 
 @pytest.fixture
```

**`docs/DESAIN-TEKNIS.md`**: §7.7 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index d6e8a3a..cf8b149 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -521,6 +521,7 @@ Kode: `finance/queries.py`. Tidak ada tabel ringkasan: angkanya selalu dihitung
 - Tanggalnya selalu tanggal bisnis. Kas keluar mengikuti tanggal shift-nya.
 - Setoran ke owner dan beli bahan tidak pernah masuk. Biaya bahan baru muncul sebagai HPP saat botolnya terjual, atau sebagai rusak dan selisih.
 - Kas keluar yang jenisnya belum dipilih tidak dihitung, dan disebutkan jumlahnya.
+- **Margin per menu dan kategori**: penjualan bersih satu transaksi dibagi ke itemnya menurut `line_total`, dengan pecahan Rupiah terbawa ke item berikutnya. Jadi jumlah laba kotor semua menu selalu sama dengan laba kotor di laba rugi. Menu dan kategori memakai nama saat transaksi.
 - Pemeriksaan silang: selama tidak ada HPP manual dan tambahan HPP modifier, `HPP + rusak + selisih + koreksi = stok awal + pembelian − nilai stok sekarang`.
 
 ## 8. Web
@@ -544,6 +545,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
 | `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
+| `/keuangan/margin/` | Penjualan bersih, HPP, laba kotor, dan margin per menu dan per kategori; hanya owner |
 | `/pengeluaran/`, `/pengeluaran/baru/`, `/pengeluaran/<id>/batal/` | Pengeluaran per tanggal dan outlet. Salah catat dibatalkan, dan pembatalannya masuk audit log; hanya owner |
 | `/kas-keluar/` | Memilih jenis tiap kas keluar dari HP: satu kategori pengeluaran, setoran ke owner, atau beli bahan; perubahannya masuk audit log; hanya owner |
 | `/biaya/`, `/biaya/baru/`, `/biaya/<id>/` | Kategori pengeluaran, dan mana yang masuk laba rugi; perubahannya masuk audit log; hanya owner |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Transaksi Rp25.001 dengan pajak Rp2.001: Es Kopi 36.000 dan Teh 10.000 sebelum diskon, Roti gratis | Penjualan bersih Es Kopi 18.000, Teh 5.000, Roti 0 |
| Roti gratis dengan HPP 3.000 | Laba kotor -3.000, margin `-` |
| Teh yang satu itemnya tanpa HPP | Tanda `1 tanpa HPP`, dan peringatan di atas tabel |
| `_share(100, [1, 1, 1])` | 33, 33, 34 |
| Tanggal tanpa penjualan | `Belum ada penjualan di tanggal ini.` |
| Manager membuka `/keuangan/margin/` (salah) | 403 |

## Kriteria selesai

- [ ] Semua test `test_finance.py` lulus dengan angka di atas.
- [ ] Jumlah laba kotor di kedua tabel sama dengan Laba rugi.
- [ ] Tidak ada migration baru.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
git status --porcelain
```

Hasil yang diharapkan: `184 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
