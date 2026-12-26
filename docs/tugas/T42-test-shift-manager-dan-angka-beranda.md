# T42: Tab laporan manager dan empat angka beranda dijaga test

- Kotak: A
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T41

## Tujuan

Memperbaiki temuan 3 Gerbang T38 putaran kedua, dan satu hal kecil tentang test beranda. Batas outlet manager di tab Produk, Shift, dan Void & diskon sekarang sudah benar. Mulai kartu ini ada test yang gagal kalau batas itu rusak, atau kalau angka di beranda tertukar.

## Wajib dibaca

- `backend/reports/views.py`: `ReportView.get_context_data` dan `Beranda`
- `backend/tests/test_reports_views.py`: `manager_client`, `Q`, dan `test_beranda_manager_hanya_memuat_outletnya`
- `backend/tests/test_dashboard_tampilan.py`: test terakhir di file
- `backend/tests/factories.py`: `make_sale` dan `make_shift`

## Boleh diubah

- `backend/tests/test_reports_views.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Kode aplikasi tidak berubah. Kartu ini hanya menambah test, dan semuanya langsung lulus di kode sekarang.
- Test tab laporan memeriksa isi mulai dari ringkasan ke bawah, karena pilihan staf di filter memang memuat semua staf.
- Test beranda memakai dua penjualan, supaya omzet dan rata-rata nilainya berbeda.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T42-test-shift-manager-dan-angka-beranda.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/tests/test_reports_views.py`**: satu test untuk tiga tab laporan.

```diff
diff --git a/backend/tests/test_reports_views.py b/backend/tests/test_reports_views.py
index 2ae9901..b9ecccf 100644
--- a/backend/tests/test_reports_views.py
+++ b/backend/tests/test_reports_views.py
@@ -46,6 +46,16 @@ def test_manager_only_sees_own_outlet(manager_client, toko):
     assert "Kelola" not in manager_client.get("/").content.decode()
 
 
+@pytest.mark.parametrize("path", ["/laporan/produk/", "/laporan/shift/", "/laporan/void-diskon/"])
+def test_tab_laporan_manager_hanya_memuat_outletnya(manager_client, tctx, outlet, path):
+    kemang = Outlet.objects.create(code="KMG", name="Kemang")
+    for o, nama in ((outlet, "Andi"), (kemang, "Budi")):
+        shift = make_shift(o, make_staff(tctx, o, nama))
+        make_sale(shift, 30000, discount=1000, items=((f"Kopi {nama}", "Kopi", 1),))
+    isi = manager_client.get(path + Q).content.decode().split('class="ringkas"')[1]  # di bawah pilihan staf
+    assert "Andi" in isi and "Budi" not in isi and "Kemang" not in isi
+
+
 def test_beranda_manager_hanya_memuat_outletnya(manager_client, tctx, outlet):
     kemang, hari = Outlet.objects.create(code="KMG", name="Kemang"), timezone.localdate()
     make_sale(make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=hari, closed=False), 31000, hour=8)
```

**`backend/tests/test_dashboard_tampilan.py`**: test empat angka beranda.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 5ab9051..4fd818a 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -170,3 +170,12 @@ def test_versi_device_ada_di_bawah_namanya(owner_client, outlet):
     Device.objects.create(outlet=outlet, name="HP Kasir", activated_at=timezone.now(), app_version="1.2.0")
     html = owner_client.get("/").content.decode()
     assert f"<td>HP Kasir<br><small>{outlet.name} · versi 1.2.0</small></td>" in html and "<th>Versi</th>" not in html
+
+
+def test_empat_angka_beranda(owner_client, tctx, outlet):
+    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate())
+    make_sale(shift, 30000, items=(("Es Kopi Susu", "Kopi", 3),))
+    make_sale(shift, 10000)
+    html = owner_client.get("/").content.decode()
+    assert re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", html) == [
+        ("Omzet hari ini", "Rp40.000"), ("Transaksi", "2"), ("Item terjual", "4"), ("Rata-rata", "Rp20.000")]
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Manager outlet Sudirman membuka tab Shift, dan Kemang juga punya shift | Hanya shift Sudirman yang tampil |
| Penjualan Rp30.000 (3 item) dan Rp10.000 (1 item) hari ini | Omzet Rp40.000, 2 transaksi, 4 item, rata-rata Rp20.000 |
| `form.outlet_ids` di tab Shift diganti semua outlet (salah) | Test gagal |
| Omzet beranda diganti rata-rata (salah) | Test gagal |

## Kriteria selesai

- [ ] Test `test_tab_laporan_manager_hanya_memuat_outletnya` (tiga alamat) dan `test_empat_angka_beranda` lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py)
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `59 passed`, lalu dua file test yang hanya bertambah barisnya, lalu hanya dua file itu dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
