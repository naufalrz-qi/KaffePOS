# Papan Tugas: Fondasi gaya app kasir (Paket 1)

Sumber rencana: `docs/RENCANA-UI.md`, Paket 1

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T01 | Nama warna baru, durasi gerak, dan tombol utama siap dipakai | A | - | Selesai |
| T02 | Layar keranjang, member, dan pembayaran memakai warna dan tombol baru | A | T01 | Selesai |
| T03 | Layar jualan, riwayat, dan bar status sync memakai warna baru | A | T01 | Selesai |
| T04 | Layar aktivasi, login, shift, dan Berhasil memakai warna dan tombol baru | A | T01 | Selesai |
| T05 | App kasir memakai tema baru, dan semua layar terbukti muat | A | T02, T03, T04 | Selesai |
| T07 | Dialog Kas, dialog Diskon, dan lembar opsi muat di layar kecil | B | T05 | Selesai |
| T06 | Gerbang fondasi gaya app kasir | C | T01, T02, T03, T04, T05, T07 | Siap |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

- Pemilik menyetujui contoh visual pada 25 Desember 2026. Artinya warna aksen tetap biru langit (U1), tidak ada mode gelap (U2), dan Paket 1 dikerjakan sebelum pilot (U3).
- Tema baru baru menyala di T05, supaya suite penuh tetap lulus di setiap kartu. Antara T02 dan T04 tampilan app campuran, jadi jangan membuat APK di tengah jalan.
- `bodyMedium` tetap 14, karena dipakai untuk keterangan. Isi utama memakai `bodyLarge` 16.
- Tombol `Scan QR` di layar aktivasi menjadi 48 dp seperti tombol kedua lainnya. Yang 56 dp hanya tombol utama.
- `durasiGerak` dibuat dan diuji sekarang, tetapi baru dipakai di Paket 2.
- `AnnotatedRegion` di layar Berhasil dihapus. Sudah diuji: ikon status bar tetap gelap setelah layar pembayaran.
- `Colors.white` yang masih ditulis langsung di beberapa halaman dibiarkan. Ukuran huruf di luar tombol utama juga dibiarkan; keduanya dirapikan di Paket 2 dan 3.
- Susunan layar (header dua baris, tile rata kiri, kembalian terbesar) tidak berubah di paket ini. Itu Paket 2.
- Dua temuan Gerbang digabung dalam satu kartu (T07), karena masing-masing hanya beberapa baris dan mengubah file test yang sama. Kotaknya B, bukan A seperti saran Gerbang, karena menyentuh lima file.
- Tombol di lembar opsi mengisi sisa lebar baris, termasuk saat bertuliskan "Tambah". Ini searah dengan Paket 2, yang nanti menjadikannya selebar layar.
- Judul semua dialog ikut menjadi 20, termasuk konfirmasi, isian teks, dan PIN, karena diatur di tema.

## Catatan

- Saat menyusun kartu, ditemukan bar status sync meluber 19 piksel di HP 360 dp kalau huruf HP diperbesar 1,3×. Ini sudah ada sebelum perubahan gaya dan diperbaiki di T03.
- Isi T01–T05 sudah dicoba berurutan di salinan terpisah. Setelah setiap kartu, suite penuh lulus (111 test, lalu 118 setelah T05) dan `flutter analyze` bersih.
- Gerbang T06 dijalankan 26 Desember 2026 pada commit `940b875`: semua butir "Kriteria selesai" terpenuhi, tetapi ada dua temuan tata letak di luar `tampilan_test.dart` (dialog, lembar opsi, dan keyboard belum dites). Keduanya diperbaiki di T07, lalu T06 diulang. Ukuran di bawah ini dari widget test di lebar 360 dp, belum dari HP asli.
  - **Temuan 1, akibat T05 (saran: Kotak A).** Dialog Kas masuk/keluar (`shift_pages.dart:33`) dan Diskon (`cart_page.dart:245`) meluber saat keyboard terbuka. Judul dialog ikut `headlineSmall` yang kini 28 tebal (`theme.dart:41`), padahal `RENCANA-UI.md` bagian 2 menetapkan 20 untuk judul, jadi judulnya turun ke baris kedua. Di 360×760 dengan keyboard 300 dp: Kas dari muat menjadi meluber 17 px, Diskon dari muat menjadi 31 px. Di 360×640 dengan keyboard 260 dp: Kas 52 → 97 px, Diskon 66 → 111 px. Perbaikan yang sudah dicoba di salinan: `titleTextStyle` 20 di `dialogTheme` (`theme.dart:103`) ditambah `scrollable: true` di kedua `AlertDialog`; semua kombinasi yang diukur muat. Tambahkan test dialog dengan keyboard terbuka.
  - **Temuan 2, masalah lama yang diperparah T05 (saran: Kotak A).** Tombol "Pilih …" di lembar opsi (`modifier_sheet.dart:74-77`) keluar dari tepi kanan karena lebarnya tidak dibatasi dan `labelLarge` naik dari 14 ke 16. Contoh grup wajib "Ukuran" + "Tingkat gula", huruf ×1,0: 23 → 45 px. Penjualan tidak terhalang, karena labelnya menjadi "Tambah" setelah opsi dipilih. Saran yang belum dicoba: ganti `Spacer` dengan `Expanded` di sekitar tombol.
  - Bukan akibat T01–T05: dua ketukan `Selesai` dalam frame yang sama memunculkan pesan "Transaksi gagal disimpan", padahal transaksi pertama tersimpan. Tidak tercatat dobel, karena database menolak yang kedua.
