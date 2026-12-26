# T39: Beranda manager dijaga test supaya hanya memuat outletnya

- Kotak: A
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T37

## Tujuan

Memperbaiki temuan 1 Gerbang T38. Manager sekarang memang hanya melihat omzet, peringatan, dan HP outletnya sendiri di beranda. Mulai kartu ini ada test yang gagal kalau batas itu rusak.

## Wajib dibaca

- `backend/reports/views.py`: `Beranda`
- `backend/reports/queries.py`: `sales_today`, `device_status`, dan `stale_shifts`
- `backend/tests/test_reports_views.py`: `manager_client` dan `test_manager_only_sees_own_outlet`
- `backend/tests/factories.py`: `make_shift` (jam bukanya 19 November 2026, jadi shift yang belum ditutup selalu lebih dari 24 jam)

## Boleh diubah

- `backend/tests/test_reports_views.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Kode aplikasi tidak berubah. Kartu ini hanya menambah satu test, dan test itu langsung lulus di kode sekarang.
- Test memakai penjualan hari ini di dua outlet, dengan shift lama dan HP yang belum pernah sync di kedua outlet. Manager hanya punya satu outlet.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T39-test-beranda-manager.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/tests/test_reports_views.py`**: satu test baru dan dua `import`.

```diff
diff --git a/backend/tests/test_reports_views.py b/backend/tests/test_reports_views.py
index f82ea8d..2ae9901 100644
--- a/backend/tests/test_reports_views.py
+++ b/backend/tests/test_reports_views.py
@@ -1,9 +1,10 @@
 import io
 
 import pytest
+from django.utils import timezone
 from openpyxl import load_workbook
 
-from core.models import AuditLog, Outlet, User
+from core.models import AuditLog, Device, Outlet, User
 from tests.factories import make_sale, make_shift, make_staff
 
 Q = "?dari=2026-11-19&sampai=2026-11-19"
@@ -45,6 +46,17 @@ def test_manager_only_sees_own_outlet(manager_client, toko):
     assert "Kelola" not in manager_client.get("/").content.decode()
 
 
+def test_beranda_manager_hanya_memuat_outletnya(manager_client, tctx, outlet):
+    kemang, hari = Outlet.objects.create(code="KMG", name="Kemang"), timezone.localdate()
+    make_sale(make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=hari, closed=False), 31000, hour=8)
+    make_sale(make_shift(kemang, make_staff(tctx, kemang, "Budi"), day=hari, closed=False), 77000, hour=20)
+    Device.objects.update(activated_at=timezone.now())  # kedua shift sudah lama terbuka, kedua HP belum pernah sync
+    html = manager_client.get("/").content.decode()
+    assert "<dt>Omzet hari ini</dt><dd>Rp31.000</dd>" in html and "20:00" not in html
+    assert html.count("terbuka lebih dari 24 jam") == html.count("belum sync lebih dari 24 jam") == 1
+    assert "Kemang" not in html and "Budi" not in html
+
+
 def test_manager_without_outlet_gets_message(client, tctx, toko):
     m = User.objects.create_user(username="m2", password="rahasia-123", tenant=tctx,
                                  role=User.Role.MANAGER, display_name="M2")
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Omzet hari ini Rp31.000 di outlet manager dan Rp77.000 di Kemang | Beranda manager menampilkan `Rp31.000` |
| Kedua outlet punya shift lama dan HP yang belum sync | Satu peringatan shift dan satu peringatan HP |
| Penjualan jam 20 hanya ada di Kemang | Jam 20 tidak ada di diagram manager |
| Kode diubah sehingga memuat semua outlet (salah) | Test gagal |

## Kriteria selesai

- [ ] Test `test_beranda_manager_hanya_memuat_outletnya` lulus.
- [ ] Test lama tidak berubah. Di bagian atas file, satu baris `import` bertambah dan satu berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_reports_views.py)
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `17 passed`, lalu hanya `test_reports_views.py`, lalu hanya file itu dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
