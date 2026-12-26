# T47: Angka di tab Shift dijaga test

- Kotak: A
- Fitur: Beranda dan laporan (sisa Paket 5)
- Bergantung pada: -

## Tujuan

Menutup satu batas dari Gerbang T38. Kalau kolom Modal, Kas seharusnya, Kas fisik, dan Selisih di laporan Shift tertukar, mulai kartu ini ada test yang gagal. Kartu ini tidak berhubungan dengan kartu member dan boleh dikerjakan kapan saja.

## Wajib dibaca

- `backend/reports/templates/reports/laporan.html`: bagian `laporan_shift`
- `backend/reports/queries.py`: `shifts_between`
- `backend/tests/test_reports_views.py`: `owner_client`, `Q`, dan `test_tab_laporan_manager_hanya_memuat_outletnya`
- `backend/tests/factories.py`: `make_shift`

## Boleh diubah

- `backend/tests/test_reports_views.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Kode aplikasi tidak berubah. Test langsung lulus di kode sekarang.
- Keempat angka di test sengaja berbeda, supaya kolom yang tertukar ketahuan.

Aturan proyek yang berlaku: tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`. Nama baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T47-test-angka-tab-shift.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/tests/test_reports_views.py`**: satu test baru dan `import re`.

```diff
diff --git a/backend/tests/test_reports_views.py b/backend/tests/test_reports_views.py
index b9ecccf..9fdca5f 100644
--- a/backend/tests/test_reports_views.py
+++ b/backend/tests/test_reports_views.py
@@ -1,4 +1,5 @@
 import io
+import re
 
 import pytest
 from django.utils import timezone
@@ -56,6 +57,12 @@ def test_tab_laporan_manager_hanya_memuat_outletnya(manager_client, tctx, outlet
     assert "Andi" in isi and "Budi" not in isi and "Kemang" not in isi
 
 
+def test_angka_tab_shift(owner_client, tctx, outlet):
+    make_shift(outlet, make_staff(tctx, outlet, "Andi"), opening=100000, counted=180000, expected=185000)
+    html = owner_client.get("/laporan/shift/" + Q).content.decode()
+    assert re.findall(r'<td class="angka">(?:<mark>)?(-?[\d.]+)', html) == ["100.000", "185.000", "180.000", "-5.000"]
+
+
 def test_beranda_manager_hanya_memuat_outletnya(manager_client, tctx, outlet):
     kemang, hari = Outlet.objects.create(code="KMG", name="Kemang"), timezone.localdate()
     make_sale(make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=hari, closed=False), 31000, hour=8)
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Modal 100.000, seharusnya 185.000, fisik 180.000 | Baris shift: `100.000`, `185.000`, `180.000`, `-5.000` |
| `r.fisik` di template diganti `r.modal` (salah) | Test gagal |

## Kriteria selesai

- [ ] `test_angka_tab_shift` lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_reports_views.py)
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `21 passed`, lalu hanya `test_reports_views.py`, lalu hanya file itu dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
