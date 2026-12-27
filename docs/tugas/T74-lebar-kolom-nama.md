# T74: Kolom nama tidak memotong angka di layar HP

- Kotak: A
- Fitur: Gudang (Paket 8)
- Bergantung pada: T73

## Tujuan

Kolom nama di tabel stok kembali selebar yang diperlukan, dan hanya dibatasi kalau namanya memang panjang. Sebelumnya lebar minimalnya 8,5rem untuk semua nama, jadi kolom Botol di halaman Kirim terpotong walaupun nama outletnya biasa. Judul kolom outlet yang sangat panjang di halaman Botol juga dibatasi (saran R1 dan R2 Gerbang T67).

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Catatan, saran R1 dan R2
- `backend/dashboard/templates/dashboard/_gaya.html`: aturan `.barang`, `.angka`, dan `@media (max-width: 47.99rem)`

## Boleh diubah

- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Di layar di bawah 48rem, `.barang` paling sempit 6rem dan paling lebar 7rem. Nama biasa dipecah di spasi, dan hanya kata yang tidak muat yang dipecah di tengah.
- Di layar yang lebih lebar, kolom nama tidak dibatasi.
- Judul kolom angka (`th.angka`) paling lebar 9rem di semua ukuran layar. Angkanya sendiri tidak pernah dipecah.
- Hanya gaya yang berubah. Isi halaman, urutan kolom, dan teksnya tetap.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T74-lebar-kolom-nama.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/templates/dashboard/_gaya.html`**: batas lebar kolom nama di HP, dan batas lebar judul kolom angka.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 51238f1..fff9670 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -48,11 +48,11 @@
 
   .overflow-auto { padding: 4px 8px }
   table { margin: 0 }
-  td, th { padding: 12px; background: none } td > input[inputmode] { min-width: 7rem; margin: 0 } form td, .barang { overflow-wrap: anywhere } .barang { min-width: 8.5rem }
+  td, th { padding: 12px; background: none } td > input[inputmode] { min-width: 7rem; margin: 0 } form td, .barang { overflow-wrap: anywhere }
   thead th, tfoot td { --pico-border-width: 1px; --pico-font-weight: 400 }
   thead th { --pico-color: #475569; font-size: .875rem }
   tbody tr:last-child > * { border-bottom: 0 }
-  .angka { text-align: right; white-space: nowrap } th.angka { white-space: normal }
+  .angka { text-align: right; white-space: nowrap } th.angka { max-width: 9rem; white-space: normal }
 
   mark { display: inline-block; padding: 2px 10px; border-radius: 12px }
   mark.info { background: #e0f2fe; color: #075985 } mark.bahaya { background: #fee2e2; color: #991b1b }
@@ -98,7 +98,7 @@
     .container { padding-inline: 24px }
     .ringkas { gap: 24px } .ringkas > :first-child { flex: 1.6 1 0 } .ringkas dt + dd { font-size: 1.75rem }
   }
-  @media (max-width: 47.99rem) { article { padding: 16px } main nav a { padding-inline: 10px } }
+  @media (max-width: 47.99rem) { article { padding: 16px } main nav a { padding-inline: 10px } .barang { min-width: 6rem; max-width: 7rem; overflow-wrap: break-word } }
   @container (max-width: 480px) { .per-jam:has(> :nth-child(13)) > :nth-child(even) > small:last-child { color: transparent } }
   @media (prefers-reduced-motion: no-preference) {
     @view-transition { navigation: auto }
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Outlet `Gerobak Sudirman`, halaman Kirim, layar 375 px | Kolom Botol terlihat tanpa digeser |
| Outlet bernama 80 huruf tanpa spasi, halaman Kirim, layar 375 px | Kolom Botol tetap terlihat |
| Outlet bernama 80 huruf tanpa spasi, halaman Botol, layar 1280 px | Judulnya menjadi beberapa baris, semua kolom terlihat tanpa digeser |

## Kriteria selesai

- [ ] Test tampilan yang sudah ada tetap lulus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py)
git status --porcelain
```

Hasil yang diharapkan: `52 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
