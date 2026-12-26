# T33: Jam tanpa penjualan ikut tampil dengan nilai 0

- Kotak: A
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T32

## Tujuan

Owner melihat jam yang sepi, bukan hanya jam yang ada penjualannya. Berlaku di beranda, laporan, dan sheet `Per jam` di Excel.

## Wajib dibaca

- `docs/RENCANA-UI.md`: "Paket 5"
- `backend/reports/queries.py`: `_group` dan `by_hour`
- `backend/reports/excel.py`: sheet `Per jam`
- `backend/tests/factories.py`: `make_sale`

## Boleh diubah

- `backend/reports/queries.py` (ubah)
- `backend/tests/test_reports_queries.py` (ubah)
- `backend/tests/test_reports_excel.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `by_hour(sales)` tetap mengembalikan daftar `{"label", "omzet", "transaksi", "persen"}` yang urut jam. Jam kosong di antara jam pertama dan terakhir ditambahkan dengan nilai 0.
- Jam sebelum penjualan pertama dan sesudah penjualan terakhir tidak ditambahkan.
- Tanpa penjualan, hasilnya tetap daftar kosong.
- Jumlah omzet dan transaksi tidak berubah. Query lain tidak disentuh.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T33-jam-kosong.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/reports/queries.py`**: `by_hour` mengisi jam yang kosong.

```diff
diff --git a/backend/reports/queries.py b/backend/reports/queries.py
index 27f0159..6d11bf6 100644
--- a/backend/reports/queries.py
+++ b/backend/reports/queries.py
@@ -72,7 +72,9 @@ def by_method(sales):
 
 
 def by_hour(sales):
-    rows = _group(sales, "local_hour", int)
+    """Jam kosong di antara jam pertama dan terakhir ikut tampil dengan nilai 0, supaya jam sepi terlihat."""
+    ada = {r["label"]: r for r in _group(sales, "local_hour", int)}
+    rows = [ada.get(jam, {"label": jam, "omzet": 0, "transaksi": 0}) for jam in range(min(ada), max(ada) + 1)] if ada else []
     top = max((r["omzet"] for r in rows), default=0)
     for r in rows:
         r["persen"] = round(r["omzet"] * 100 / top) if top else 0
```

**`backend/tests/test_reports_queries.py`**: test jam kosong.

```diff
diff --git a/backend/tests/test_reports_queries.py b/backend/tests/test_reports_queries.py
index e9950bf..5fb34f4 100644
--- a/backend/tests/test_reports_queries.py
+++ b/backend/tests/test_reports_queries.py
@@ -127,3 +127,15 @@ def test_average_rounds_half_up(tctx, outlet):
     make_sale(shift, 2)
     make_sale(shift, 3)
     assert q.summary(q.sales_between([outlet.pk], DAY, DAY))["rata_rata"] == 3  # 2,5 -> 3 (bukan 2)
+
+
+def test_jam_kosong_di_antara_penjualan_bernilai_nol(tctx, outlet):
+    shift = make_shift(outlet, make_staff(tctx, outlet))
+    make_sale(shift, 30000, hour=8)
+    make_sale(shift, 15000, hour=11)
+    make_sale(shift, 99000, hour=13, voided=True)  # void tidak memperpanjang diagram
+    sales = q.sales_between([outlet.pk], DAY, DAY)
+    assert q.by_hour(sales) == [
+        {"label": 8, "omzet": 30000, "transaksi": 1, "persen": 100}, {"label": 9, "omzet": 0, "transaksi": 0, "persen": 0},
+        {"label": 10, "omzet": 0, "transaksi": 0, "persen": 0}, {"label": 11, "omzet": 15000, "transaksi": 1, "persen": 50}]
+    assert q.by_hour(sales.none()) == []
```

**`backend/tests/test_reports_excel.py`**: test sheet `Per jam`.

```diff
diff --git a/backend/tests/test_reports_excel.py b/backend/tests/test_reports_excel.py
index d8df0e1..0622843 100644
--- a/backend/tests/test_reports_excel.py
+++ b/backend/tests/test_reports_excel.py
@@ -55,3 +55,10 @@ def test_waktu_void_dan_diskon_dalam_wib(tctx, outlet):
     wb = _wb(outlet)
     assert wb["Void"]["B2"].value == datetime(2026, 11, 19, 8, 0)
     assert wb["Diskon"]["B2"].value == datetime(2026, 11, 19, 8, 0)
+
+
+def test_sheet_per_jam_memuat_jam_kosong(tctx, outlet):
+    shift = make_shift(outlet, make_staff(tctx, outlet))
+    make_sale(shift, 30000, hour=8)
+    make_sale(shift, 12000, hour=10)
+    assert list(_wb(outlet)["Per jam"].iter_rows(min_row=2, values_only=True)) == [(8, 1, 30000), (9, 0, 0), (10, 1, 12000)]
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Penjualan jam 8 dan 11 | Baris 8, 9, 10, 11; jam 9 dan 10 bernilai 0 |
| Penjualan jam 8, dan jam 13 yang di-void | Hanya baris 8 |
| Belum ada penjualan | Daftar kosong, tanpa error |

## Kriteria selesai

- [ ] Test `test_jam_kosong_di_antara_penjualan_bernilai_nol` dan `test_sheet_per_jam_memuat_jam_kosong` lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_reports_queries.py tests/test_reports_excel.py tests/test_reports_views.py)
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `36 passed`, lalu dua file test yang hanya bertambah barisnya, lalu hanya tiga file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
