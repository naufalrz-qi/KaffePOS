# Papan Tugas: Stok outlet (Paket 9)

Sumber rencana: `docs/RENCANA-STOK-KEUANGAN.md`, Paket 9. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` sampai `docs/tugas/PAPAN-PAKET-8.md` (T01–T74).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T75 | Owner mematikan stok satu menu dan mengisi HPP manual | B | - | Selesai |
| T76 | Penjualan dari HP mengurangi stok botol dan menyimpan HPP | C | T75 | Selesai |
| T77 | Void mengembalikan botol ke stok outlet | C | T76 | Selesai |
| T78 | Owner melihat stok sekarang dan mengatur stok minimum botol | B | T77 | Selesai |
| T79 | Manager melihat stok outletnya tanpa harga modal | C | T78 | Selesai |
| T80 | Hitung stok di gudang dan outlet | C | T79 | Selesai |
| T81 | Barang rusak di gudang dan outlet | C | T80 | Selesai |
| T82 | Hasil hitung stok tetap benar kalau ada data yang terlambat | C | T81 | Selesai |
| T83 | Gerbang stok outlet | C | T75, T76, T77, T78, T79, T80, T81, T82 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Penjualan:

- Stok mulai bergerak sejak paket ini dipasang di server, tanpa tombol untuk menyalakannya. Outlet yang kirimannya belum dicatat akan minus. Cara memulainya: isi stok awal gudang, lalu hitung stok di tiap outlet.
- Stok botol boleh minus dan penjualan tetap jalan, sesuai rencana.
- Modifier tidak punya stok sendiri. Yang ada hanya tambahan HPP per opsi.
- HPP disimpan saat penjualannya diterima dan tidak berubah lagi. Kalau HPP-nya belum diketahui, item itu tanpa HPP, dan biayanya masuk Koreksi HPP saat kiriman pertamanya dicatat.
- HPP di transaksi belum tampil di halaman mana pun. Laporannya masuk Paket 10.
- Penjualan yang stoknya gagal dihitung tetap diterima dan bertanda `Stok tidak ikut berubah`. Stoknya dibetulkan lewat hitung stok.

Void:

- Void mengembalikan botolnya ke stok outlet. Kalau botolnya sudah terbuka atau tumpah, catat juga sebagai barang rusak.
- Botol yang kembali bertanggal hari penjualannya, bukan hari void, sama seperti laporan penjualan.

Menu tanpa stok:

- Semua menu lama tetap pakai stok. Yang tidak perlu dihitung dimatikan satu per satu di form Produk.
- Botol yang tersisa saat stoknya dimatikan tetap terlihat sampai dikirim, diretur, atau habis.

Hitung stok dan barang rusak:

- Hitung stok selalu bertanggal hari ini. Barang rusak bisa dicatat sampai 90 hari ke belakang.
- Hitunglah saat tidak ada yang jualan. Botol yang terjual di antara menghitung dan menekan Simpan ikut menjadi selisih.
- Hitungan pertama untuk barang yang belum pernah tercatat masuk menjadi stok awal, bukan selisih yang menguntungkan. HPP-nya dari gudang, atau perkiraan dari resep.
- Penjualan yang terlambat dikenali dari jam HP. Kalau jam HP salah, selisihnya ikut salah dan stoknya perlu dihitung ulang.
- Selisih satu hitungan bisa berubah sesudah HP yang tadinya offline mengirim datanya. Itu disengaja: yang berubah selisihnya, bukan stoknya.
- Hitungan yang barangnya sudah dihitung lagi tidak bisa dibatalkan.

Akses:

- Manager melihat jumlah botol di outletnya, menghitung, mencatat barang rusak, dan membatalkan kedua catatan itu di outletnya. Tidak ada HPP, nilai rupiah, stok gudang, atau riwayat per barang, karena riwayat berisi nilai.
- Stok minimum botol diatur owner per lokasi, dan masuk audit log. Hitung stok dan barang rusak tidak masuk audit log, karena catatannya sendiri menyimpan pencatat dan waktunya.
- Kasir belum melihat stok di HP. Itu Paket 12.

## Catatan

- Kartu diterapkan dengan `git apply` dari blok diff di dalamnya, jadi harus berurutan.
- App di HP tidak berubah, jadi tidak perlu APK baru untuk paket ini.
- Semua kartu sudah dicoba berurutan di salinan bersih, termasuk semua perintah T83: sekitar 18.000 langkah acak cocok dengan jumlah botol yang benar-benar ada, dua HP dan dashboard yang bekerja bersamaan tidak saling mengunci, 31 halaman tanpa salah di 7 ukuran layar, 69 perusakan tertangkap, dan 470 test lulus.
- Percobaan itu menemukan dua kekurangan yang sudah diperbaiki di dalam kartu: daftar hitung stok melebar jauh di HP kalau nama menu atau alasannya panjang, dan 14 perusakan yang semula lolos. 13 di antaranya sekarang dijaga test, satu lagi dihapus karena tidak mengubah hasil apa pun.
- Kecepatan: 100 penjualan dalam satu kiriman selesai dalam 2,3 detik, sebelumnya 0,9 detik. Void dengan buku stok 36.000 baris 0,4 detik.
- Sebelum server beta diperbarui: jalankan `backend/tests/test_database.py` dengan ODBC Driver 18 dan SQL Server 2025, pakai database sementara. Perbaikan pencarian lewat ID baru dicoba dengan Driver 17 dan SQL Server 2022.
- Server beta masih memakai versi sebelum Paket 7. Pembaruannya menunggu Gerbang lolos, backup, percobaan migration di salinan, dan izin pemilik.
- **Gerbang T83 (28 Desember 2026): lolos, tanpa temuan.** Semua perintah di kartu sesuai harapan: 470 test, 69 perusakan, 17.504 langkah acak, dan 31 halaman di tujuh ukuran layar. 100 penjualan dalam satu kiriman selesai dalam 2,3 sampai 2,6 detik.
  - Ditambah 14.827 langkah acak dengan benih lain, dan 22 percobaan di luar contoh kartu: empat kejadian di langkah 2 yang angkanya dihitung tangan lebih dulu, lalu semua masukan di langkah 4. Semuanya cocok.
  - Migration dicoba dari versi sebelum T75 yang sudah berisi 20 transaksi dan stok, di database sementara: hanya kolom baru yang bertambah, isi lama tidak berubah. Salinan data server beta belum dicoba.
  - Belum dicoba di HP asli, ODBC Driver 18, dan SQL Server 2025.
