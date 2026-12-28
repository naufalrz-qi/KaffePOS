# Papan Tugas: Arus kas dan laporan (Paket 11)

Sumber rencana: `docs/RENCANA-STOK-KEUANGAN.md`, Paket 11 dan bagian 5. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` sampai `docs/tugas/PAPAN-PAKET-10.md` (T01–T89).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T90 | Kolom nama tidak lagi patah per huruf, dan petunjuk biaya ganda | A | - | Siap |
| T91 | Arus kas per outlet | C | T90 | Siap |
| T92 | Nilai stok di akhir satu tanggal | C | T91 | Siap |
| T93 | Kartu stok satu barang per tanggal | C | T92 | Siap |
| T94 | Laporan pembelian dan racik | C | T93 | Siap |
| T95 | Laporan rusak dan selisih stok | C | T94 | Siap |
| T96 | Unduh Excel untuk Keuangan dan Stok | C | T95 | Siap |
| T97 | Gerbang arus kas dan laporan | C | T90, T91, T92, T93, T94, T95, T96 | Siap |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Umum:

- Semua laporan baru hanya untuk owner, sama dengan Laba rugi, karena memuat harga modal.
- Semua angka dihitung langsung dari data yang sudah ada, tanpa tabel ringkasan dan tanpa migration.
- Tanggal yang dipakai selalu tanggal bisnis. Data HP yang terlambat masuk mengubah angka di tanggal kejadiannya.
- Yang dibatalkan dianggap tidak pernah ada, di tanggal mana pun, sama dengan Laba rugi. Jadi angka bulan lalu bisa berubah kalau ada yang dibatalkan hari ini.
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
- Kartunya bisa diterapkan dengan atau tanpa perubahan CSS di bawah.
- **CSS dashboard dari server sendiri:** sudah dikerjakan di sesi terpisah pada 28 Desember 2026 karena `cdn.jsdelivr.net` menolak komputer ini, tetapi belum di-commit. Filenya masih berupa perubahan di folder proyek: `backend/dashboard/` (`base.html`, `urls.py`, `views.py`, `pico-2.1.1.blue.min.css`), `backend/tests/test_dashboard_tampilan.py`, `docs/DESAIN-TEKNIS.md`, dan `.gitattributes`. T91 sampai T96 juga mengubah `DESAIN-TEKNIS.md`, dan T91 sampai T95 juga mengubah `test_dashboard_tampilan.py`. Jadi commit dulu CSS-nya sebelum mengerjakan kartu, supaya tidak ikut masuk ke commit kartu.
- Masalah lama yang belum dikerjakan: nama outlet, staf, atau menu 60 sampai 80 huruf tanpa spasi melebarkan tabel di Beranda, Laporan, Transaksi, Outlet, Staf, dan Produk di HP. Nama yang wajar tidak terpengaruh.
- Sebelum server beta diperbarui: jalankan `backend/tests/test_database.py` dengan ODBC Driver 18 dan SQL Server 2025, pakai database sementara.
- Server beta masih memakai versi sebelum Paket 7. Pembaruannya menunggu Gerbang lolos, backup, percobaan migration di salinan, dan izin pemilik.
- Void dari dashboard sesudah shift ditutup menghapus penjualannya, dan uang yang terlanjur masuk laci menjadi kelebihan di `Selisih kas shift`. Itu benar menurut isi laci. Kalau uangnya dikembalikan ke pembeli dari kantong owner, catat sebagai pengeluaran supaya labanya tidak terlalu besar.
