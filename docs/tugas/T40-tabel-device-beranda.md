# T40: Versi app terlihat di beranda tanpa menggeser tabel

- Kotak: A
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T39

## Tujuan

Memperbaiki temuan 4 Gerbang T38. Tabel Device di beranda muat di kartunya mulai lebar layar 960 px, termasuk versi app.

## Wajib dibaca

- `backend/reports/templates/reports/beranda.html`: tabel Device
- `backend/reports/queries.py`: `device_status`
- `backend/tests/test_dashboard_tampilan.py`: `test_angka_laporan_rata_kanan`

## Boleh diubah

- `backend/reports/templates/reports/beranda.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Outlet dan versi app pindah ke bawah nama device sebagai teks kecil: `Gerobak Sudirman · versi 1.0.0`. Kolomnya tinggal tiga: Device, Sync terakhir, dan Data menunggu.
- Datanya sama, dan `queries.py` tidak berubah.
- Halaman Kelola Device tidak berubah.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T40-tabel-device-beranda.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/reports/templates/reports/beranda.html`**: tabel Device tiga kolom.

```diff
diff --git a/backend/reports/templates/reports/beranda.html b/backend/reports/templates/reports/beranda.html
index 559fa04..644ecb6 100644
--- a/backend/reports/templates/reports/beranda.html
+++ b/backend/reports/templates/reports/beranda.html
@@ -31,8 +31,8 @@
 {% for r in terlaris %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div></article>
 <article><h4>Device</h4>
-<div class="overflow-auto"><table><thead><tr><th>Device</th><th>Outlet</th><th>Sync terakhir</th><th class="angka">Data menunggu (saat sync terakhir)</th><th>Versi</th></tr></thead><tbody>
-{% for d in devices %}<tr><td>{{ d.nama }}</td><td>{{ d.outlet }}</td><td>{{ d.sync|date:"d/m/y H:i"|default:"Belum pernah" }}</td><td class="angka">{{ d.menunggu }}</td><td>{{ d.versi }}</td></tr>{% empty %}<tr><td colspan="5">Belum ada device aktif.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Device</th><th>Sync terakhir</th><th class="angka">Data menunggu (saat sync terakhir)</th></tr></thead><tbody>
+{% for d in devices %}<tr><td>{{ d.nama }}<br><small>{{ d.outlet }} · versi {{ d.versi }}</small></td><td>{{ d.sync|date:"d/m/y H:i"|default:"Belum pernah" }}</td><td class="angka">{{ d.menunggu }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada device aktif.</td></tr>{% endfor %}
 </tbody></table></div></article>
 </div>
 {% endif %}
```

**`backend/tests/test_dashboard_tampilan.py`**: test versi device.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index b9a2f03..5ab9051 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -164,3 +164,9 @@ def test_ringkasan_laporan(owner_client, penjualan):
     html = owner_client.get(reverse("laporan")).content.decode()
     assert "<dt>Omzet</dt><dd>Rp18.000</dd>" in html and "<dt>Diskon</dt><dd>Rp2.000</dd>" in html
     assert "<dt>Void</dt><dd>Rp20.000</dd><dd><small>1 transaksi</small></dd>" in html
+
+
+def test_versi_device_ada_di_bawah_namanya(owner_client, outlet):
+    Device.objects.create(outlet=outlet, name="HP Kasir", activated_at=timezone.now(), app_version="1.2.0")
+    html = owner_client.get("/").content.decode()
+    assert f"<td>HP Kasir<br><small>{outlet.name} · versi 1.2.0</small></td>" in html and "<th>Versi</th>" not in html
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| HP Kasir di Gerobak Sudirman dengan versi 1.2.0 | `HP Kasir`, lalu `Gerobak Sudirman · versi 1.2.0` di bawahnya |
| Device yang belum pernah mengirim versi | `… · versi -` |
| Belum ada device aktif | `Belum ada device aktif.` selebar tabel, tanpa error |

## Kriteria selesai

- [ ] Test `test_versi_device_ada_di_bawah_namanya` lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py)
grep -c "<th>Versi</th>" backend/reports/templates/reports/beranda.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `55 passed`, lalu `0`, lalu hanya `test_dashboard_tampilan.py` yang bertambah barisnya, lalu hanya dua file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
