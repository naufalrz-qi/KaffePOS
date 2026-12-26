# T41: Ringkasan tetap di dalam kartunya, dan label jam tidak berdempetan

- Kotak: B
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T40

## Tujuan

Memperbaiki temuan 2 dan 3 Gerbang T38. Diskon dan void sebesar apa pun tetap ada di dalam kartu putihnya. Label jam di diagram laporan tetap terbaca di layar 960–1024 px walaupun penjualannya 24 jam.

## Wajib dibaca

- `backend/dashboard/templates/dashboard/_gaya.html`: `.ringkas`, `.per-jam`, dan `@media` di bagian bawah
- `backend/reports/templates/reports/laporan.html` dan `backend/reports/templates/reports/beranda.html`: pemakaian `.ringkas`
- `backend/reports/templates/reports/_per_jam.html`: susunan `<ol class="per-jam">`

## Boleh diubah

- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `.ringkas` memakai `flex` yang boleh turun baris. Kalau semuanya muat, tampilannya tetap satu baris di layar lebar, dan omzet di atas tiga angka lain di HP. Kalau tidak muat, angka terakhir turun ke baris berikutnya.
- Label jam diselang berdasarkan lebar diagramnya sendiri, bukan lebar layar: kalau diagramnya paling lebar 480 px dan batangnya 13 atau lebih. Ini memakai `@container`, dan `container-type: inline-size` ada di `.per-jam`.
- Hanya CSS yang berubah. HTML, angka, dan teksnya tidak berubah.
- Test server tidak bisa mengukur tampilan. Pengukurannya ada di Gerbang T38, yang data contohnya sudah ditambah diskon dan void besar.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T41-ringkasan-dan-label-jam.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/templates/dashboard/_gaya.html`**: ringkasan boleh turun baris, dan label jam mengikuti lebar diagram.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 67191ff..2a5e6b8 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -27,13 +27,13 @@
   .dua { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 440px), 1fr)); align-items: start; gap: 0 16px }
   .peringatan { margin-bottom: 16px; padding: 14px 20px; border-radius: 16px; background: #fef3c7 } .peringatan p { margin: 0; color: #78350f } .peringatan p + p { margin-top: 8px }
 
-  .ringkas { display: grid; grid-template-columns: repeat(3, auto); justify-content: space-between; gap: 16px; margin-bottom: 32px }
+  .ringkas { display: flex; flex-wrap: wrap; gap: 16px; margin-bottom: 32px } .ringkas > * { flex: 1 1 0 }
   .ringkas dt, .ringkas dd { margin: 0 } .ringkas dt { color: #475569; font-size: .875rem; font-weight: 400 }
   .ringkas dt + dd { font-size: 1.25rem; font-weight: 600; line-height: 1.25 }
-  .ringkas > :first-child { grid-column: 1 / -1 } .ringkas > :first-child dt + dd { font-size: clamp(2rem, 10vw, 2.5rem); font-weight: 700; line-height: 1.15 }
+  .ringkas > :first-child { flex-basis: 100% } .ringkas > :first-child dt + dd { font-size: clamp(2rem, 10vw, 2.5rem); font-weight: 700; line-height: 1.15 }
 
   .ramai { margin-bottom: 12px }
-  .per-jam { display: flex; position: relative; margin: 0; padding: 0 }
+  .per-jam { display: flex; position: relative; margin: 0; padding: 0; container-type: inline-size }
   .per-jam li { display: flex; flex: 1; flex-direction: column; align-items: center; justify-content: flex-end; min-width: 0; height: 192px; margin: 0; border-radius: 8px; list-style: none }
   .per-jam li > small:last-child { display: flex; justify-content: center; width: 100%; padding-top: 6px; border-top: 1px solid #cbd5e1; white-space: nowrap }
   .batang { width: 56%; max-width: 40px; height: calc(var(--persen, 0) * 1.6px); border-radius: 4px 4px 0 0; background: #0369a1 } .batang[style] { min-height: 2px }
@@ -92,9 +92,10 @@
   }
   @media (min-width: 48rem) {
     .container { padding-inline: 24px }
-    .ringkas { grid-template-columns: 1.6fr 1fr 1fr 1fr; gap: 24px } .ringkas > :first-child { grid-column: auto } .ringkas dt + dd { font-size: 1.75rem }
+    .ringkas { gap: 24px } .ringkas > :first-child { flex: 1.6 1 0 } .ringkas dt + dd { font-size: 1.75rem }
   }
-  @media (max-width: 47.99rem) { article { padding: 16px } main nav a { padding-inline: 10px } .per-jam:has(> :nth-child(13)) > :nth-child(even) > small:last-child { color: transparent } }
+  @media (max-width: 47.99rem) { article { padding: 16px } main nav a { padding-inline: 10px } }
+  @container (max-width: 480px) { .per-jam:has(> :nth-child(13)) > :nth-child(even) > small:last-child { color: transparent } }
   @media (prefers-reduced-motion: no-preference) {
     @view-transition { navigation: auto }
     .batang { transform-origin: bottom; animation: tumbuh .3s ease-out } @keyframes tumbuh { from { transform: scaleY(0) } }
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Diskon dan void Rp125.000.000 di layar 320 px | Void turun ke baris berikutnya, halaman tetap 320 px |
| Diskon Rp12.000 dan void Rp36.000 di layar 375 px | Tiga angka tetap satu baris |
| Penjualan 24 jam di laporan pada layar 960 px | Label tampil berselang: 00, 02, 04, dan seterusnya |
| Penjualan 24 jam di laporan pada layar 1280 px | Semua label tampil |
| Browser lama tanpa dukungan `@container` | Semua label tampil dan bisa berdempetan di HP; angka tiap jam tetap terbaca saat disentuh |

## Kriteria selesai

- [ ] Tidak ada `grid-template-columns` lagi di baris `.ringkas`.
- [ ] `.per-jam:has(> :nth-child(13))` hanya ada di dalam `@container`.
- [ ] Semua test lama lulus dan tidak ada yang berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py)
grep "ringkas" backend/dashboard/templates/dashboard/_gaya.html | grep -c "grid-template-columns"
grep -c "@container (max-width: 480px) { .per-jam:has(> :nth-child(13))" backend/dashboard/templates/dashboard/_gaya.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `55 passed`, lalu `0`, lalu `1`, lalu tidak ada file test yang berubah, lalu hanya satu file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
