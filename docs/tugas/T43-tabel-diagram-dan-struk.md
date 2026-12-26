# T43: Tabel Device, diagram dengan mouse, omzet miliaran, dan referensi panjang tampil benar

- Kotak: A
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T42

## Tujuan

Memperbaiki temuan 1 dan 2 Gerbang T38 putaran kedua, dan dua hal kecil. Semuanya hanya tampilan.

## Wajib dibaca

- `backend/dashboard/templates/dashboard/_gaya.html`: `.ringkas`, `.nilai`, `.per-jam`, `.struk`, dan `.angka`
- `backend/reports/templates/reports/beranda.html`: tabel Device
- `backend/reports/templates/reports/transaksi_detail.html`: tabel di `.struk`

## Boleh diubah

- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Judul kolom angka (`th.angka`) boleh turun baris. Angkanya sendiri tetap satu baris. Dengan begitu tabel Device muat di kartunya mulai 960 px.
- Selalu hanya satu angka jam yang tampil. Kalau mouse menunjuk satu batang, angka batang itu yang tampil walaupun batang lain baru saja diklik. Kalau batang dipilih dengan keyboard, pilihan keyboard yang tampil walaupun mouse diam di batang lain. Sentuhan tetap seperti sebelumnya.
- Omzet besar di HP memakai `clamp(1.75rem, 9vw, 2.5rem)`, jadi belasan miliar rupiah tetap di dalam batas isi kartu di 320 px.
- Kata panjang tanpa spasi di struk boleh dipotong ke baris berikutnya.
- Hanya CSS yang berubah. Test server tidak bisa mengukur tampilan; pengukurannya ada di Gerbang T38.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T43-tabel-diagram-dan-struk.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/templates/dashboard/_gaya.html`**: empat aturan CSS.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 2a5e6b8..8ac214b 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -30,7 +30,7 @@
   .ringkas { display: flex; flex-wrap: wrap; gap: 16px; margin-bottom: 32px } .ringkas > * { flex: 1 1 0 }
   .ringkas dt, .ringkas dd { margin: 0 } .ringkas dt { color: #475569; font-size: .875rem; font-weight: 400 }
   .ringkas dt + dd { font-size: 1.25rem; font-weight: 600; line-height: 1.25 }
-  .ringkas > :first-child { flex-basis: 100% } .ringkas > :first-child dt + dd { font-size: clamp(2rem, 10vw, 2.5rem); font-weight: 700; line-height: 1.15 }
+  .ringkas > :first-child { flex-basis: 100% } .ringkas > :first-child dt + dd { font-size: clamp(1.75rem, 9vw, 2.5rem); font-weight: 700; line-height: 1.15 }
 
   .ramai { margin-bottom: 12px }
   .per-jam { display: flex; position: relative; margin: 0; padding: 0; container-type: inline-size }
@@ -39,8 +39,9 @@
   .batang { width: 56%; max-width: 40px; height: calc(var(--persen, 0) * 1.6px); border-radius: 4px 4px 0 0; background: #0369a1 } .batang[style] { min-height: 2px }
   .nilai { position: absolute; inset: -36px 0 auto; padding-bottom: 8px; background: #fff; opacity: 0; pointer-events: none }
   .per-jam li:is(:hover, :focus) .nilai { opacity: 1 } .per-jam:has(li:is(:hover, :focus)) li:not(:hover, :focus) .batang { opacity: .35 }
+  .per-jam:has(li:focus-visible) li:not(:focus-visible), .per-jam:not(:has(li:focus-visible)):has(li:hover) li:not(:hover) { .nilai { opacity: 0 } .batang { opacity: .35 } }
 
-  .struk { max-width: 480px } .struk .total td { padding-top: 16px; font-size: 1.25rem; font-weight: 600 }
+  .struk { max-width: 480px } .struk td { overflow-wrap: anywhere } .struk .total td { padding-top: 16px; font-size: 1.25rem; font-weight: 600 }
   .isian { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 0 12px } .isian > label { flex: 1 1 140px; min-width: 0; margin: 0 } .isian > label:has(> [type=search]) { flex-basis: 175px } .isian > label:has(> [type=checkbox]) { flex-wrap: nowrap; margin-bottom: 16px }
   .aksi { margin-bottom: 16px; white-space: nowrap } .aksi > * { margin: 0 }
 
@@ -50,7 +51,7 @@
   thead th, tfoot td { --pico-border-width: 1px; --pico-font-weight: 400 }
   thead th { --pico-color: #475569; font-size: .875rem }
   tbody tr:last-child > * { border-bottom: 0 }
-  .angka { text-align: right; white-space: nowrap }
+  .angka { text-align: right; white-space: nowrap } th.angka { white-space: normal }
 
   mark { display: inline-block; padding: 2px 10px; border-radius: 12px }
   mark.info { background: #e0f2fe; color: #075985 } mark.bahaya { background: #fee2e2; color: #991b1b }
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Device `HP Gerobak Tanjungpriok` di beranda pada layar 960 px | Tabel tidak perlu digeser, angka Data menunggu terlihat |
| Klik batang jam 20, lalu arahkan mouse ke jam 05 | Hanya angka jam 05 yang tampil |
| Sesudah itu tekan Tab tanpa menggeser mouse | Hanya angka jam 21 yang tampil |
| Omzet Rp12.563.789.000 di layar 320 px | Tetap satu baris di dalam kartu |
| Referensi pembayaran 56 karakter tanpa spasi di layar 375 px | Turun baris, kolom Jumlah tetap terlihat |
| Omzet Rp100 miliar ke atas di layar 320 px | Boleh lewat batas isi kartu; di luar cakupan |

## Kriteria selesai

- [ ] `th.angka` memakai `white-space: normal`, dan `.angka` tetap `nowrap`.
- [ ] Semua test lama lulus dan tidak ada yang berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py)
grep -c "th.angka { white-space: normal }" backend/dashboard/templates/dashboard/_gaya.html
grep -c "per-jam:has(li:focus-visible) li:not(:focus-visible), " backend/dashboard/templates/dashboard/_gaya.html
grep -c ".struk td { overflow-wrap: anywhere }" backend/dashboard/templates/dashboard/_gaya.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `59 passed`, lalu tiga kali `1`, lalu tidak ada file test yang berubah, lalu hanya satu file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
