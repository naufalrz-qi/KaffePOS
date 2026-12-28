# Papan Tugas: Keuangan (Paket 10)

Sumber rencana: `docs/RENCANA-STOK-KEUANGAN.md`, Paket 10. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` sampai `docs/tugas/PAPAN-PAKET-9.md` (T01–T83).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T84 | Owner mengatur kategori pengeluaran | B | - | Selesai |
| T85 | Owner mencatat dan membatalkan pengeluaran | C | T84 | Selesai |
| T86 | Owner memilih jenis tiap kas keluar | C | T85 | Selesai |
| T87 | Laba rugi per outlet | C | T86 | Selesai |
| T88 | Margin per menu dan kategori | C | T87 | Selesai |
| T89 | Gerbang keuangan | C | T84, T85, T86, T87, T88 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Pengeluaran:

- Kategori awal yang masuk laba rugi: `Gaji`, `Sewa tempat`, `Listrik, air, dan gas`, `Bensin dan parkir`, `Perlengkapan`, `Perbaikan`, `Promosi`, `Lain-lain`. Yang tidak masuk: `Ambil pribadi`, `Cicilan pokok`, `Beli alat`. Semuanya bisa diubah owner.
- Memindahkan kategori ke dalam atau ke luar laba rugi berlaku juga untuk catatan lama.
- Pengeluaran bisa dicatat sampai 366 hari ke belakang, dan tidak bisa untuk hari yang belum datang.
- Pengeluaran tidak bisa diubah. Salah catat dibatalkan, lalu dicatat ulang.
- Mencatat pengeluaran tidak masuk audit log, karena catatannya sendiri menyimpan pencatat dan waktunya. Membatalkannya masuk.
- Belum ada pengeluaran berulang otomatis. Gaji dan sewa dicatat tiap bulan.

Kas keluar:

- Kasir tetap hanya mengisi catatan. Jenisnya dipilih owner di dashboard. Kasir memilih sendiri mulai Paket 12.
- Kas keluar yang belum dipilih tidak mengurangi laba, tetapi disebutkan jumlahnya di Laba rugi.
- `Beli bahan` di Kas keluar hanya tanda supaya uangnya tidak dihitung sebagai pengeluaran. Barangnya tetap dicatat di Pembelian.
- Kas masuk bukan pendapatan, jadi tidak tampil di Keuangan.

Laba rugi:

- Penjualan bersih = total transaksi selesai dikurangi pajak. Pembulatan ikut di dalamnya, sama dengan `Sebelum pajak` di Laporan.
- Void dan pembatalan catatan mengubah laba di tanggal aslinya, bukan di hari pembatalannya. Jadi laba bulan lalu bisa berubah kalau ada data yang terlambat atau dibatalkan.
- Penjualan sebelum Paket 9 dipasang tidak punya HPP, jadi laba kotornya terlihat terlalu besar. Halamannya menyebutkan jumlah item itu.
- Barang rusak dan selisih di gudang masuk kolom Umum.
- Pilih satu outlet untuk melihat labanya sendiri, tanpa pengeluaran Umum.
- Tidak ada tutup buku dan pajak penghasilan.

Margin:

- Menu dan kategori memakai nama saat transaksi, jadi menu yang ganti nama tampil dua baris.
- Pembagian diskon ke menu bisa berbeda satu Rupiah antar item karena pembulatan. Jumlahnya tetap tepat.

Akses:

- Semua halaman Keuangan hanya untuk owner. Manager tidak melihat laba, HPP, atau pengeluaran, termasuk pengeluaran outletnya sendiri.
- Unduh Excel dan arus kas masuk Paket 11.

## Catatan

- Kartu diterapkan dengan `git apply` dari blok diff di dalamnya, jadi harus berurutan.
- App di HP dan API-nya tidak berubah, jadi tidak perlu APK baru untuk paket ini.
- Semua kartu sudah dicoba berurutan di salinan bersih, termasuk semua perintah T89: 21.637 langkah acak cocok dengan pembanding yang dihitung terpisah, 20 halaman tanpa salah di 7 ukuran layar, 58 perusakan tertangkap, dan 529 test lulus.
- Percobaan itu menemukan kekurangan yang sudah diperbaiki di dalam kartu: laba minus tertulis `Rp-92.000` dan patah baris, kolom outlet melebar jauh di HP kalau namanya panjang, dan empat perusakan yang semula lolos.
- Kecepatan dengan data setahun (73.000 transaksi): Laba rugi paling lama 1,7 detik, Margin 1,0 detik.
- Migration dicoba di database sementara yang sudah berisi kas keluar: isi lamanya tidak berubah dan jenisnya kosong.
- **Temuan di luar paket ini:** pada 28 Desember 2026, `cdn.jsdelivr.net` menolak komputer ini dengan status 403 (halaman pemeriksaan bot). Dashboard mengambil CSS-nya dari sana, jadi kalau browser owner ikut ditolak, dashboard tampil tanpa gaya, walaupun tetap berfungsi. Perbaikannya menyajikan CSS itu dari server sendiri, dan dikerjakan di sesi terpisah.
- Sebelum server beta diperbarui: jalankan `backend/tests/test_database.py` dengan ODBC Driver 18 dan SQL Server 2025, pakai database sementara.
- Server beta masih memakai versi sebelum Paket 7. Pembaruannya menunggu Gerbang lolos, backup, percobaan migration di salinan, dan izin pemilik.
- **Gerbang T89 (28 Desember 2026): lolos, dengan dua saran.** Semua perintah di kartu sesuai harapan: 529 test, 58 perusakan, 18.635 langkah acak, dan 20 halaman di tujuh ukuran layar. Laba rugi setahun terbuka paling lama 1,8 detik, Margin 1,1 detik.
  - Ditambah 15 percobaan di luar contoh kartu: empat kejadian di langkah 2 yang angkanya dihitung tangan lebih dulu, lalu semua masukan di langkah 4. Semuanya cocok.
  - Suite penuh dijalankan di salinan bersih dari commit T88, karena folder proyek sedang memuat pekerjaan sesi lain yang belum selesai.
  - Belum dicoba di HP asli, salinan data server beta, ODBC Driver 18, dan SQL Server 2025.
- Saran dari Gerbang T89, bukan pelanggaran:
  - **S1**, `backend/finance/templates/finance/kas_keluar.html` (T86): di layar 320 dan 375 px, kolom `Dari` hanya 49 px, jadi `Gerobak Sudirman` patah setiap dua atau tiga huruf dan satu baris setinggi 385 px. Owner harus menggulir jauh untuk memilih jenis beberapa kas keluar di HP. Penyebabnya `form td { overflow-wrap: anywhere }` tanpa lebar minimum di kolom itu. `ukur.mjs` tidak menangkapnya, karena hanya memeriksa lebar halaman. Lebar minimum 9rem sudah dicoba di salinan halamannya: kolomnya menjadi 144 px dan barisnya 177 px.
  - **S2**, `backend/finance/templates/finance/pengeluaran_form.html` (T85): menu tanpa stok memakai HPP manual. Kalau uang belanja barangnya juga dicatat sebagai pengeluaran yang masuk laba rugi, biayanya terhitung dua kali. Petunjuk di form baru menyebut beli bahan. Cukup tambah satu kalimat.
- Void dari dashboard sesudah shift ditutup menghapus penjualannya, dan uang yang terlanjur masuk laci menjadi kelebihan di `Selisih kas shift`. Itu benar menurut isi laci. Kalau uangnya dikembalikan ke pembeli dari kantong owner, catat sebagai pengeluaran supaya labanya tidak terlalu besar.
