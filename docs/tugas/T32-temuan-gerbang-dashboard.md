# T32: Selisih minus lurus di kolomnya, dan penolakan manager dijaga test

- Kotak: A
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T30

## Tujuan

Memperbaiki dua temuan Gerbang T31. Angka minus di dalam lencana tidak lagi bergeser 10 px dari angka lain di kolomnya. Manager yang membuka halaman Kelola tetap ditolak seperti sekarang, dan mulai kartu ini ada test yang menjaganya di semua alamat.

## Wajib dibaca

- `backend/dashboard/templates/dashboard/_gaya.html`: baris `mark` dan `td mark`
- `backend/dashboard/views.py`: `OwnerRequired`
- `backend/dashboard/crud.py`: baris `path(…)` di bagian bawah
- `backend/tests/test_dashboard_crud.py`: `test_manager_cannot_open_master_data_pages`

## Boleh diubah

- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Lencana di kolom angka digeser keluar sebesar padding-nya, yaitu 10 px. Warnanya tidak berubah.
- Hak akses tidak berubah. Kartu ini hanya menambah test, dan test itu langsung lulus di kode sekarang.
- Daftar alamat di test: Usaha, Stamp, Audit log, Member, Device, dan enam daftar data master, termasuk halaman tambah dan ubahnya. Tiap alamat dicoba dengan GET dan POST.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T32-temuan-gerbang-dashboard.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/templates/dashboard/_gaya.html`**: lencana di kolom angka.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 9bb5a98..423b41d 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -34,7 +34,7 @@
 
   mark { display: inline-block; padding: 2px 10px; border-radius: 12px }
   mark.info { background: #e0f2fe; color: #075985 } mark.bahaya { background: #fee2e2; color: #991b1b }
-  td mark { font-size: .875rem }
+  td mark { font-size: .875rem } .angka mark { margin-right: -10px }
 
   form[method=post] { max-width: 640px }
   button[type=submit], details summary[role=button] { width: fit-content } form { margin-bottom: 16px } .grid > form { margin-bottom: 0 }
```

**`backend/tests/test_dashboard_crud.py`**: satu test yang tadinya hanya mencoba `/produk/` sekarang mencoba 26 alamat.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 2e7f0d9..b3c7916 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -1,3 +1,7 @@
+import uuid
+
+import pytest
+
 from catalog.models import Category, ModifierGroup, Product
 from core.models import Outlet, Tenant, User
 from core.tenancy import tenant_context
@@ -32,11 +36,14 @@ def test_owner_creates_product_with_modifier_group(owner_client, tctx):
     assert "Es Kopi Susu" in owner_client.get("/produk/").content.decode()
 
 
-def test_manager_cannot_open_master_data_pages(client, tctx):
+@pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/"]
+                         + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf") for p in ("", "baru/", "{id}/")])
+def test_manager_cannot_open_master_data_pages(client, tctx, path):
     manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
                                        role=User.Role.MANAGER, display_name="Mgr")
     client.force_login(manager)
-    assert client.get("/produk/").status_code == 403
+    url = path.format(id=uuid.uuid4())  # hak akses diperiksa sebelum datanya dicari
+    assert client.get(url).status_code == 403 and client.post(url).status_code == 403
 
 
 def test_text_limit_counts_emoji_like_the_database(owner_client, tctx):
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Selisih shift `-5.000` | Tepi kanan angkanya lurus dengan judul `Selisih` |
| Manager membuka `/device/baru/` (salah) | Ditolak dengan 403 |
| Manager mengirim form ke `/usaha/` (salah) | Ditolak dengan 403 |

## Kriteria selesai

- [ ] Ke-26 kasus `test_manager_cannot_open_master_data_pages` lulus.
- [ ] Test lama lain tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py)
grep -c "angka mark { margin-right: -10px }" backend/dashboard/templates/dashboard/_gaya.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `62 passed`, lalu `1`, lalu hanya `test_dashboard_crud.py`, lalu hanya dua file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
