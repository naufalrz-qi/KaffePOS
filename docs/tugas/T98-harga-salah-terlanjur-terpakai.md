# T98: Penjelasan untuk harga salah yang terlanjur terpakai

- Kotak: B
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: T96

## Tujuan

Temuan P1 dari Gerbang T97. Kalau pembelian yang salah harga dibatalkan sesudah isinya terpakai, koreksi HPP ditulis di tanggal pembatalan. Jadi nilai stok sebelum tanggal itu meleset, bahkan bisa minus, padahal halamannya menulis "Yang dibatalkan dianggap tidak pernah ada". Pengguna memilih menjelaskannya di halaman, bukan mengubah buku stok. Kartu ini membetulkan kalimatnya, menyebut cara membetulkan angkanya, dan menampilkan `-` untuk harga rata-rata yang minus.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: temuan P1 di hasil Gerbang T97
- `docs/DESAIN-TEKNIS.md`: §7.6 (Batal) dan §7.8

## Boleh diubah

- `backend/stock/reports.py` (ubah)
- `backend/stock/excel.py` (ubah)
- `backend/stock/templates/stock/laporan_nilai.html` (ubah)
- `backend/stock/templates/stock/kartu.html` (ubah)
- `backend/tests/test_stock_reports.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Buku stok, laba rugi, dan nilai stok tidak berubah. Yang berubah hanya teks dan harga rata-rata yang minus.
- Harga rata-rata tetap tampil kalau stok dan nilainya sama-sama minus, karena hasilnya plus.
- Saran di halaman: batalkan juga semua catatan racik, kirim, dan rusak yang memakainya, lalu catat ulang. Urutan pembatalannya bebas.

## Contoh input dan hasil

Beli 1 kg Rp10.000 lima hari lalu, 1 kg lagi yang salah ketik Rp1.000.000 empat hari lalu, 900 g tumpah tiga hari lalu, lalu yang salah dibatalkan hari ini.

| Nilai stok di akhir | Nilai | Harga rata-rata |
|---|---|---|
| Empat hari lalu | 10.000 | 10.000 / kg |
| Kemarin | -444.500 | `-` |
| Hari ini | 1.000 | 10.000 / kg |

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T98-harga-salah-terlanjur-terpakai.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/reports.py`**: `average()` baru, dan `price()` memakainya. Harga yang hasilnya minus menjadi `None`.

```diff
diff --git a/backend/stock/reports.py b/backend/stock/reports.py
index bff2a7a..e2c5ff2 100644
--- a/backend/stock/reports.py
+++ b/backend/stock/reports.py
@@ -40,9 +40,16 @@ def balances(outlets, day, general):
     return [(items[pk], qty, value) for pk, qty, value in sums if qty or value]
 
 
+def average(qty, value):
+    """Harga rata-rata per satuan dasar. None kalau stoknya nol, atau kalau hasilnya minus: yang terpakai dengan harga salah
+    baru dikoreksi di tanggal pembatalannya, jadi nilai di tanggal sebelumnya bisa minus."""
+    found = Decimal(value) / qty if qty else None
+    return None if found is None or found < 0 else found
+
+
 def price(item, qty, value):
-    """Harga rata-rata per satuan yang biasa dipakai saat belanja, atau '-' kalau stoknya nol."""
-    return item.price_label(Decimal(value) / qty) if qty else "-"
+    """Harga rata-rata per satuan yang biasa dipakai saat belanja, atau '-' kalau tidak ada."""
+    return item.price_label(average(qty, value))
 
 
 def worth(outlets, dari, sampai, general):
```

**`backend/stock/excel.py`**: lembar Nilai bahan memakai `average()` yang sama, jadi isinya sama dengan halamannya.

```diff
diff --git a/backend/stock/excel.py b/backend/stock/excel.py
index 4fa3650..9bee4e8 100644
--- a/backend/stock/excel.py
+++ b/backend/stock/excel.py
@@ -4,7 +4,9 @@ from .models import StockEntry
 
 
 def _per_unit(item, price):
-    """Harga per kg, liter, atau pcs, dan nama satuannya."""
+    """Harga per kg, liter, atau pcs, dan nama satuannya. Tanda '-' kalau harganya tidak ada."""
+    if price is None:
+        return "-", "-"
     size, name = item.BIG_UNIT[item.unit]
     return round(price * size), name
 
@@ -23,7 +25,7 @@ def content(form, dari, sampai, outlet):
         notes += [("Total belanja", buy["total"]), ("Belanja yang belum dibayar", buy["unpaid"])]
         sheets += [
             ("Nilai bahan", ["Bahan", "Stok", "Satuan", "Harga rata-rata", "Per", "Nilai"],
-             [(c["name"], c["qty"], c["item"].unit, *(_per_unit(c["item"], c["value"] / c["qty"]) if c["qty"] else ("-", "-")), c["value"]) for c in worth["goods"]]),
+             [(c["name"], c["qty"], c["item"].unit, *_per_unit(c["item"], reports.average(c["qty"], c["value"])), c["value"]) for c in worth["goods"]]),
             ("Beli per barang", ["Barang", "Jumlah", "Satuan", "Total", "Berapa kali", "Harga rata-rata", "Termurah", "Termahal", "Terakhir", "Per"],
              [(r["name"], r["qty"], r["item"].unit, r["value"], r["times"],
                *(_per_unit(r["item"], price)[0] for price in (r["value"] / r["qty"], min(r["prices"]), max(r["prices"]), r["prices"][-1])),
```

**`backend/stock/templates/stock/laporan_nilai.html`**: keterangan di bawah tabel Nilai stok.

```diff
diff --git a/backend/stock/templates/stock/laporan_nilai.html b/backend/stock/templates/stock/laporan_nilai.html
index 0b0993e..cf34796 100644
--- a/backend/stock/templates/stock/laporan_nilai.html
+++ b/backend/stock/templates/stock/laporan_nilai.html
@@ -22,6 +22,7 @@
 <div class="overflow-auto"><table><thead><tr><th class="barang">Nama</th><th class="angka">Nilai</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th></tr></thead><tbody>
 {% for c in n.goods %}<tr><td class="barang"><a href="{% url 'bahan_kartu' c.item.pk %}?{{ query }}">{{ c.name }}</a></td><td class="angka">{{ c.value|rupiah }}</td><td class="angka">{{ c.qty|rupiah }} {{ c.item.unit }}</td><td class="angka">{{ c.price }}</td></tr>
 {% endfor %}</tbody></table></div>{% endif %}
-<p><small>Yang dibatalkan dianggap tidak pernah ada. Catatan atau data HP yang terlambat masuk mengikuti tanggal kejadiannya, jadi nilai di tanggal lalu masih bisa berubah.</small></p>
+<p><small>Yang dibatalkan tidak dihitung. Kalau isinya terlanjur terpakai dengan harga yang salah, batalkan juga semua catatan racik, kirim, dan rusak yang memakainya, lalu catat ulang. Yang tidak ikut dibatalkan, termasuk yang sudah terjual, tetap memakai harga yang salah, dan nilai sebelum tanggal pembatalannya meleset, bahkan bisa minus.</small></p>
+<p><small>Catatan atau data HP yang terlambat masuk mengikuti tanggal kejadiannya, jadi nilai di tanggal lalu masih bisa berubah.</small></p>
 {% endif %}
 {% endblock %}
```

**`backend/stock/templates/stock/kartu.html`**: keterangan di bawah kartu stok.

```diff
diff --git a/backend/stock/templates/stock/kartu.html b/backend/stock/templates/stock/kartu.html
index d7e015a..499056f 100644
--- a/backend/stock/templates/stock/kartu.html
+++ b/backend/stock/templates/stock/kartu.html
@@ -9,6 +9,6 @@
 <td class="angka">{% if r.qty > 0 %}+{% endif %}{{ r.qty|rupiah }}</td><td class="angka">{{ r.left|rupiah }}</td><td class="angka">{% if r.value > 0 %}+{% endif %}{{ r.value|rupiah }}</td><td class="angka">{{ r.worth|rupiah }}</td><td class="barang">{{ r.by|default:"-" }}</td></tr>
 {% endfor %}<tr><td>{{ form.cleaned_data.sampai|date:"d/m/Y" }}</td><td class="barang"><strong>Sisa akhir</strong></td><td class="angka"></td><td class="angka"><strong>{{ card.last.0|rupiah }}</strong></td><td class="angka"></td><td class="angka">{{ card.last.1|rupiah }}</td><td class="barang"></td></tr>
 </tbody></table></div>
-<p><small>Penjualan diringkas per hari. Yang dibatalkan tetap tampil, tetapi tidak mengubah sisanya.</small></p>
+<p><small>Penjualan diringkas per hari. Yang dibatalkan tetap tampil, tetapi tidak mengubah jumlah sisanya. Kalau isinya terlanjur terpakai dengan harga yang salah, nilai sisanya baru benar lagi di baris Koreksi HPP.</small></p>
 {% endif %}
 {% endblock %}
```

**`backend/tests/test_stock_reports.py`**: angka dan kalimat di tiga tanggal, lalu bukti bahwa saran di halaman benar-benar membetulkan semua tanggal.

```diff
diff --git a/backend/tests/test_stock_reports.py b/backend/tests/test_stock_reports.py
index a84358e..0604e9b 100644
--- a/backend/tests/test_stock_reports.py
+++ b/backend/tests/test_stock_reports.py
@@ -1,4 +1,5 @@
 """Laporan stok (docs/DESAIN-TEKNIS.md §7.8). Angka harapannya dihitung tangan."""
+import io
 import uuid
 from datetime import timedelta
 
@@ -6,6 +7,7 @@ import pytest
 from django.db.models import Sum
 from django.urls import reverse
 from django.utils import timezone
+from openpyxl import load_workbook
 
 from catalog.models import Category, Product
 from core.models import Outlet, Tenant
@@ -88,6 +90,45 @@ def test_pembelian_dibatalkan_sesudah_isinya_terpakai(owner_client, catat):
     assert [(c["qty"], c["value"]) for c in n["goods"]] == [(-400, 0)] == [(kopi.qty, kopi.value)] and n["total"] == 0
 
 
+def test_harga_salah_yang_terlanjur_terpakai(owner_client, catat):
+    """1.000 g Rp10.000, lalu 1.000 g yang salah ketik Rp1.000.000. 900 g tumpah senilai 454.500, baru yang salah dibatalkan hari ini."""
+    kopi, salah = Item.objects.create(name="Kopi"), catat("PURCHASE", 4)
+    warehouse.purchase(catat("PURCHASE", 5), [(kopi, 1000, 10_000)])
+    warehouse.purchase(salah, [(kopi, 1000, 1_000_000)])
+    warehouse.waste(catat("WASTE", 3), [(kopi, 900)])
+    warehouse.cancel(salah, salah.actor)
+    for hari, harap in ((4, (10_000, "10.000 / kg", 10_000, "kg")), (1, (-444_500, "-", "-", "-")), (0, (1_000, "10.000 / kg", 10_000, "kg"))):
+        saring = {"dari": lalu(30), "sampai": lalu(hari)}
+        lembar = load_workbook(io.BytesIO(owner_client.get(reverse("stok_excel"), saring).content))["Nilai bahan"]
+        cell, = nilai(owner_client, hari)["goods"]
+        assert (cell["value"], cell["price"], lembar["D2"].value, lembar["E2"].value) == harap, hari
+    assert "batalkan juga semua catatan racik, kirim, dan rusak yang memakainya" in teks(owner_client.get(reverse("stok_nilai")))
+    assert "baru benar lagi di baris Koreksi HPP" in teks(owner_client.get(reverse("bahan_kartu", args=[kopi.pk])))
+
+
+@pytest.mark.parametrize("beli_dulu", [True, False])
+def test_saran_di_halaman_membetulkan_semua_tanggal(owner_client, es, outlet, catat, beli_dulu):
+    """Pembelian salah harga sudah diracik, dikirim, dan tumpah. Semuanya dibatalkan lalu dicatat ulang: nilainya benar di tanggal mana pun."""
+    kopi = Item.objects.create(name="Kopi")
+    resep = Recipe.objects.create(product=es, yield_qty=10)
+    RecipeLine.objects.create(recipe=resep, item=kopi, qty=100)
+
+    def tulis(harga):
+        beli, racik, kirim, rusak = catat("PURCHASE", 5), catat("COOK", 4, product=es, planned=50), catat("SEND", 3, outlet), catat("WASTE", 3)
+        warehouse.purchase(beli, [(kopi, 1000, harga)])
+        warehouse.cook(racik, resep, 50)
+        warehouse.move(kirim, [(es, 20)])
+        warehouse.waste(rusak, [(kopi, 100)])
+        return [beli, racik, kirim, rusak]
+
+    salah = tulis(1_000_000)
+    for doc in salah if beli_dulu else reversed(salah):
+        warehouse.cancel(doc, doc.actor)
+    tulis(10_000)
+    per_tanggal = [nilai(owner_client, hari) for hari in (5, 4, 3, 0)]
+    assert [(n["all_goods"], n["in_store"], n["in_outlets"]) for n in per_tanggal] == [(10_000, 0, 0), (5_000, 5_000, 0), (4_000, 3_000, 2_000), (4_000, 3_000, 2_000)]
+
+
 def test_stok_usaha_lain_tidak_ikut(owner_client, usaha):
     with tenant_context(Tenant.objects.create(name="Lain").pk):
         ledger.receive(Item.objects.create(name="RAHASIA").pk, Kind.OPENING, 1, 5_000, business_date=lalu(1))
```

**`docs/DESAIN-TEKNIS.md`**: §7.8 mencatat batasnya.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 305e5a5..4247e88 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -530,7 +530,8 @@ Kode: `finance/queries.py`. Tidak ada tabel ringkasan: angkanya selalu dihitung
 ### 7.8 Laporan stok
 Kode: `stock/reports.py`. Semuanya dihitung langsung dari buku stok, tanpa tabel ringkasan, dan tanggalnya selalu tanggal bisnis.
 
-- **Yang dibatalkan dianggap tidak pernah ada**, sama dengan laba rugi. `live()` membuang isi catatan yang dibatalkan beserta entri pembatalnya, tetapi tetap memakai COST_FIX-nya. Dua entri yang dibuang itu saling meniadakan, jadi jumlah semua entri di `live()` tetap sama dengan stok sekarang.
+- **Yang dibatalkan tidak dihitung**, sama dengan laba rugi. `live()` membuang isi catatan yang dibatalkan beserta entri pembatalnya, tetapi tetap memakai COST_FIX-nya. Dua entri yang dibuang itu saling meniadakan, jadi jumlah semua entri di `live()` tetap sama dengan stok sekarang.
+- **Batasnya:** barang yang terlanjur terpakai dengan harga yang salah baru dikoreksi di tanggal pembatalannya. Sebelum tanggal itu nilai stoknya meleset, bahkan bisa minus, dan harga rata-rata yang minus ditampilkan `-`. Botol yang diracik darinya tetap memakai harga yang salah sampai habis, juga yang sudah dikirim. Kalau semua catatan racik, kirim, dan rusak yang memakainya ikut dibatalkan lalu dicatat ulang, semua tanggal menjadi benar. Yang sudah terjual tidak bisa dicatat ulang: nilai stok hari ini benar, tetapi di antara tanggal jual dan tanggal pembatalan tetap meleset. Halamannya menjelaskan ini.
 - **Nilai stok** di akhir satu tanggal = jumlah `value` entri `live()` sampai tanggal itu. Karena itu, di rentang mana pun, `nilai awal + stok awal yang diisi + pembelian − HPP − rusak − selisih − koreksi = nilai akhir`, selama tidak ada HPP manual dan tambahan HPP modifier.
 - **Kartu stok** satu barang memakai aturan yang sama, jadi sisa akhirnya sama dengan nilai stok di tanggal itu. Catatan yang dibatalkan tetap tampil dengan tanda, tanpa mengubah sisa. Urutannya tanggal bisnis lalu urutan masuk, sedangkan riwayat di `/bahan/<id>/stok/` memakai urutan masuk saja.
 - **Pembelian dan racik** milik gudang, jadi laporannya tidak punya filter outlet. Pembelian dihitung di tanggal belinya, sedangkan arus kas memakai tanggal bayarnya. Nama pemasok yang hanya beda huruf besar-kecil dianggap sama. HPP racik diambil dari nilai entri COOK, jadi koreksi HPP yang datang belakangan tidak mengubahnya.
```

## Kriteria selesai

- [ ] Harga rata-rata tidak pernah minus, di halaman maupun di Excel.
- [ ] Keterangan di halaman sesuai dengan yang benar-benar terjadi, dan sarannya terbukti di test.
- [ ] Nilai stok, kartu stok, dan laba rugi tidak berubah.
- [ ] Test baru lulus, dan test lama tidak dilonggarkan.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_reports.py tests/test_excel_uang_stok.py tests/test_dashboard_tampilan.py)
git status --porcelain
```

Hasil yang diharapkan: `94 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
