# Papan Tugas: Arus kas dan laporan (Paket 11)

Sumber rencana: `docs/RENCANA-STOK-KEUANGAN.md`, Paket 11 dan bagian 5. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` sampai `docs/tugas/PAPAN-PAKET-10.md` (T01–T89).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T90 | Kolom nama tidak lagi patah per huruf, dan petunjuk biaya ganda | A | - | Selesai |
| T91 | Arus kas per outlet | C | T90 | Selesai |
| T92 | Nilai stok di akhir satu tanggal | C | T91 | Selesai |
| T93 | Kartu stok satu barang per tanggal | C | T92 | Selesai |
| T94 | Laporan pembelian dan racik | C | T93 | Selesai |
| T95 | Laporan rusak dan selisih stok | C | T94 | Selesai |
| T96 | Unduh Excel untuk Keuangan dan Stok | C | T95 | Selesai |
| T98 | Penjelasan untuk harga salah yang terlanjur terpakai | B | T96 | Selesai |
| T97 | Gerbang arus kas dan laporan | C | T90, T91, T92, T93, T94, T95, T96, T98 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Umum:

- Semua laporan baru hanya untuk owner, sama dengan Laba rugi, karena memuat harga modal.
- Semua angka dihitung langsung dari data yang sudah ada, tanpa tabel ringkasan dan tanpa migration.
- Tanggal yang dipakai selalu tanggal bisnis. Data HP yang terlambat masuk mengubah angka di tanggal kejadiannya.
- Yang dibatalkan tidak dihitung, di tanggal mana pun, sama dengan Laba rugi. Jadi angka bulan lalu bisa berubah kalau ada yang dibatalkan hari ini. Batasnya: barang yang terlanjur terpakai dengan harga yang salah baru dikoreksi di tanggal pembatalannya (T98).
- T90 bukan bagian rencana Paket 11. Isinya dua saran dari Gerbang T89.

Arus kas:

- Uang masuk memuat pajak, karena uangnya memang diterima.
- Pembayaran QRIS, transfer, dan e-wallet dianggap diterima di hari transaksinya. Potongan biaya dari penyedia QRIS tidak dihitung; catat sebagai pengeluaran kalau perlu.
- Pembelian dihitung di tanggal bayarnya, di kolom Umum, walaupun uangnya diambil dari laci satu outlet.
- Pembelian yang dibayar sebagian belum didukung. Yang tersedia hanya sudah atau belum dibayar.
- Setoran ke owner dan kas masuk hanya memindahkan uang, jadi tidak dihitung, tetapi jumlahnya disebutkan.
- Pengeluaran yang tidak masuk laba rugi, seperti ambil pribadi, tetap mengurangi arus kas. Halaman ini sekaligus menjadi laporan pengeluaran per kategori dan outlet (nomor 9 di rencana).
- Tidak ada saldo kas atau saldo bank, karena saldo awalnya tidak pernah dicatat.

Stok:

- Kartu stok meringkas penjualan per hari. Rincian per transaksi tetap ada di halaman Transaksi.
- Pembelian dan racik tidak punya filter outlet, karena keduanya terjadi di gudang.
- Pemasok dikelompokkan dari nama yang diketik. Beda huruf besar-kecil dianggap sama, tetapi salah ketik tetap terpisah.
- HPP di laporan racik adalah HPP saat diracik. Koreksi yang datang belakangan tampil di Laba rugi.

Excel:

- Satu file per bagian, bukan per halaman: Keuangan, Stok, dan kartu stok per barang.
- File Laporan penjualan yang lama tidak berubah.

## Catatan

- Kartu diterapkan dengan `git apply` dari blok diff di dalamnya, jadi harus berurutan.
- App di HP dan API-nya tidak berubah, jadi tidak perlu APK baru untuk paket ini.
- Semua kartu sudah dicoba berurutan di salinan bersih, termasuk semua perintah T97: 8.724 langkah acak cocok dengan pembanding yang dihitung terpisah, 38 halaman tanpa salah di 7 ukuran layar, 68 perusakan tertangkap, dan 569 test lulus.
- Percobaan itu menemukan kekurangan yang sudah diperbaiki di dalam kartu: kolom nama hanya 35 px di tablet kalau angkanya panjang (T90), unduhan Excel setahun 6 sampai 8 detik menjadi 2 sampai 3 detik (T96), dan nama outlet berisi rumus di kepala kolom Excel (T96). Lima perusakan yang semula lolos juga sudah punya test.
- Kecepatan dengan data setahun: halaman paling lama 1,2 detik, unduhan paling lama 2,6 detik.
- CSS dashboard (Pico 2.1.1) sekarang disajikan server sendiri, karena `cdn.jsdelivr.net` menolak komputer ini pada 28 Desember 2026. Dikerjakan di sesi terpisah dan di-commit sebelum T90. Yang belum dicek: di dalam Docker.
- Masalah lama yang belum dikerjakan: nama outlet, staf, atau menu 60 sampai 80 huruf tanpa spasi melebarkan tabel di Beranda, Laporan, Transaksi, Outlet, Staf, dan Produk di HP. Nama yang wajar tidak terpengaruh.
- Sebelum server beta diperbarui: jalankan `backend/tests/test_database.py` dengan ODBC Driver 18 dan SQL Server 2025, pakai database sementara.
- **Gerbang T97, putaran pertama (28 Desember 2026): belum lolos, satu temuan.** Semua perintah di kartu sesuai harapan: 570 test, 68 perusakan, 8.325 langkah acak, dan 38 halaman di tujuh ukuran layar. Data setahun: halaman paling lama 1,3 detik, unduhan 3,0 detik. Simulasi acak dari Gerbang T89 dijalankan lagi (20.364 langkah), jadi Laba rugi dan Margin terbukti tidak berubah.
  - Ditambah 23 percobaan di luar contoh kartu, termasuk jual dan void lewat API HP, dan isi Excel yang dicocokkan dengan tabel di halamannya. Semuanya cocok dengan hitungan tangan.
  - **P1 (C), `cancel()` di `backend/stock/ledger.py` dan `live()` di `backend/stock/reports.py`:** pembelian yang dibatalkan sesudah bahannya terpakai masih mengubah nilai stok di tanggal lampau. Ini melanggar kriteria "Yang dibatalkan tidak mengubah angka mana pun, di tanggal mana pun". Contoh: beli 1 kg Rp10.000, besoknya beli 1 kg lagi yang salah ketik Rp1.000.000, 900 g terpakai, lalu yang salah dibatalkan dan dicatat ulang Rp10.000. Di antara hari pemakaian dan hari pembatalan, Nilai stok menampilkan -434.500 dengan harga rata-rata -395.000 / kg, padahal seharusnya 11.000. Sejak hari pembatalan angkanya benar lagi, dan total labanya juga benar. (Dilengkapi di putaran kedua: ini hanya berlaku kalau bahannya belum diracik.)
  - Penyebab P1: koreksi HPP ditulis di tanggal pembatalan. Aturan itu sudah ada sejak Paket 7 dan juga berlaku di Laba rugi. Yang baru di paket ini adalah halaman yang memperlihatkannya, dan kalimat "Yang dibatalkan dianggap tidak pernah ada" yang tidak benar untuk kejadian ini.
  - Pilihan untuk P1: jelaskan di halamannya dan tampilkan `-` untuk harga rata-rata yang minus (kecil, buku stok tidak berubah), atau tulis koreksinya di tanggal pemakaian (angka lampau ikut benar, tetapi mengubah buku stok dan laba bulan lalu).
  - Belum dicoba di HP asli, salinan data server beta, ODBC Driver 18, dan SQL Server 2025.
- **Gerbang T97, putaran kedua (28 Desember 2026): lolos, dengan dua saran.** Semua blok diulang dari awal sesudah T98: 573 test, 70 perusakan, 8.500 langkah acak, dan 38 halaman di tujuh ukuran layar. Ke-23 percobaan tambahan juga diulang.
  - Pengguna memilih menjelaskan P1 di halamannya, tanpa mengubah buku stok. Kriteria di T97 disesuaikan dengan pilihan itu.
  - Pelengkap P1: kalau bahannya sudah diracik, botolnya tetap memakai harga yang salah sampai habis, juga sesudah pembeliannya dibatalkan. Contoh: 50 botol tetap senilai 500.000, padahal seharusnya 5.000, dan labanya sementara kelebihan 495.000. Membatalkan semua catatan racik, kirim, dan rusak yang memakainya lalu mencatat ulang membetulkan semua tanggal. Saran itu ditulis di halaman Nilai stok dan dijaga test. Yang sudah terjual tidak bisa dicatat ulang.
- Saran dari Gerbang T97, bukan pelanggaran:
  - **S1 (A)**, `backend/stock/templates/stock/laporan_rusak.html` (T95): di layar 375 px, tanda minus terpisah baris dari angkanya kalau nilainya belasan miliar (`-` lalu `Rp14.000.046.250`).
  - **S2 (B)**, `DocDetail.post` di `backend/stock/views.py`: saat pembelian yang isinya sudah diracik dibatalkan, belum ada pesan bahwa catatan raciknya juga perlu dibatalkan. Keterangannya baru ada di halaman Nilai stok, jadi owner yang tidak membukanya bisa mendapat HPP botol dan laba yang salah.
- Server beta masih memakai versi sebelum Paket 7. Pembaruannya menunggu Gerbang lolos, backup, percobaan migration di salinan, dan izin pemilik.
- Void dari dashboard sesudah shift ditutup menghapus penjualannya, dan uang yang terlanjur masuk laci menjadi kelebihan di `Selisih kas shift`. Itu benar menurut isi laci. Kalau uangnya dikembalikan ke pembeli dari kantong owner, catat sebagai pengeluaran supaya labanya tidak terlalu besar.
