# Rencana Stok, HPP, dan Keuangan

Dibuat 27 Desember 2026. Status: **disetujui 27 Desember 2026**. Kartu tugasnya di [tugas/PAPAN.md](tugas/PAPAN.md).

Tujuan: owner tahu stok bahan di gudang, stok botol di gudang dan tiap outlet, untung per menu, dan laba bersih usaha, tanpa menambah kerja kasir saat jualan.

## 1. Alurnya

```text
Beli bahan ──► stok BAHAN di gudang
                   │ racik (memakai resep)
                   ▼
               stok BOTOL di gudang ──kirim──► stok BOTOL di outlet ──terjual──► berkurang otomatis
                                    ◄──retur──
```

- **Bahan** (kopi, susu, gula, botol kosong, tutup, label) hanya ada di gudang.
- **Botol jadi** ada di gudang dan di tiap outlet. Outlet tidak punya resep dan tidak memegang bahan.
- Kasir tidak mencatat apa pun saat jualan. Setiap transaksi yang sampai di server mengurangi stok botol outlet itu.

### Contoh angka

Satu kali racik "Es Kopi Susu" jadi 20 botol:

| Bahan | Harga beli | Dipakai | Biaya |
|---|---|---|---|
| Kopi | Rp180.000 / 1.000 g | 400 g | Rp72.000 |
| Susu | Rp216.000 / 12.000 ml | 3.000 ml | Rp54.000 |
| Gula | Rp85.000 / 5.000 g | 300 g | Rp5.100 |
| Botol dan tutup | Rp240.000 / 200 pcs | 20 pcs | Rp24.000 |
| Label | Rp100.000 / 500 pcs | 20 pcs | Rp4.000 |
| **Total** | | | **Rp159.100** |

- HPP per botol: 159.100 / 20 = **Rp7.955**. Dijual Rp18.000 (tanpa pajak dan diskon), laba kotornya Rp10.045 atau 56%.
- Kalau ternyata hanya jadi 19 botol, HPP-nya naik menjadi Rp8.374. Karena itu hasil racik yang sebenarnya ikut dicatat.

## 2. Keputusan yang dipakai

Disetujui 27 Desember 2026.

| # | Keputusan | Alasan |
|---|---|---|
| 1 | Ukuran botol yang berbeda (250 ml, 1 liter) dibuat sebagai **menu berbeda**, bukan modifier | Stok dan HPP-nya berbeda. Modifier tidak punya stok, tetapi bisa diberi HPP manual |
| 2 | HPP memakai **harga rata-rata** | Harga bahan naik turun, dan botol dari racikan berbeda tercampur di rak |
| 3 | HPP hanya berisi **bahan dan kemasan**. Gaji, gas, sewa, dan bensin masuk pengeluaran | Biaya itu tidak berubah per botol, jadi membaginya hanya tebakan |
| 4 | Stok **boleh minus** dan ditandai merah. Kasir tidak pernah ditahan | Biasanya minus berarti kiriman atau racikan belum dicatat, bukan botolnya tidak ada |
| 5 | Kiriman langsung menambah stok outlet, tanpa langkah "terima" | Lebih sedikit kerja. Selisihnya terlihat saat stok dihitung |
| 6 | Hanya **Owner** yang melihat HPP, laba, pembelian, dan pengeluaran. **Manager** melihat stok outletnya, menghitung stok, dan mencatat barang rusak | Harga modal tidak perlu diketahui semua orang |
| 7 | Yang mencatat di gudang adalah Owner. Peran khusus "Gudang" baru dibuat kalau ada stafnya | Menghindari peran yang tidak terpakai |
| 8 | Hanya ada **satu gudang** | Sesuai kondisi sekarang |

Menu yang dibeli jadi (misalnya air mineral) tetap bisa dicatat: dibeli langsung sebagai stok botol, tanpa resep. Menu yang tidak perlu stok bisa ditandai "Tanpa stok" dan diberi HPP manual.

## 3. Aturan angka

### Stok dan HPP

1. Setiap gerakan ditulis di **buku stok** dengan jumlah dan nilai rupiahnya. Buku ini hanya ditambah, tidak pernah diubah, sama seperti buku stamp.
2. HPP disalin ke item transaksi saat transaksi diterima server. Perubahan harga bahan sesudahnya tidak mengubah laba yang lama.
3. Kalau stok sempat minus lalu diisi dengan harga berbeda, bedanya masuk baris **Koreksi HPP**. Tanpa ini HPP rata-rata menjadi salah.
4. Void mengembalikan botol ke stok dengan nilai semula. Kalau botolnya terbuka atau tumpah, catat sebagai rusak.
5. Menu gratis dari stamp tetap mengurangi stok dan tetap punya HPP. Laporan menampilkannya sebagai "termasuk menu gratis".
6. Salah catat diperbaiki dengan tombol **Batalkan**, yang menulis gerakan kebalikannya.
7. Transaksi sebelum fitur ini dipasang tidak punya HPP. Laporan menyebutkan jumlah item yang belum punya HPP, supaya laba tidak terlihat lebih besar dari kenyataan.

### Laba rugi

| Baris | Asal |
|---|---|
| Penjualan bersih | Omzet sebelum pajak, sama dengan definisi di PRD §8.4 |
| − HPP terjual | Jumlah HPP item transaksi selesai |
| **= Laba kotor** dan margin | |
| − Rusak dan selisih hitung stok | Buku stok |
| − Koreksi HPP | Buku stok |
| ± Selisih kas shift | Laporan shift yang sudah ada |
| − Pengeluaran operasional | Pengeluaran per kategori |
| **= Laba bersih** | Sebelum pajak penghasilan |

- Penjualan bersih dibagi ke tiap item transaksi, sesudah diskon dan pajak. Jadi jumlah laba kotor per menu selalu sama dengan laba kotor usaha.
- **Beli bahan bukan pengeluaran di laba rugi.** Biayanya baru muncul sebagai HPP saat botolnya terjual. Kalau dihitung dua kali, laba terlihat terlalu kecil.
- Setiap kategori pengeluaran ditandai "masuk laba rugi" atau tidak. Ambil pribadi, cicilan pokok, dan beli alat hanya muncul di arus kas.
- Pengeluaran tanpa outlet masuk kolom **Umum** dan tidak dibagi paksa ke outlet.

### Kas keluar dari app kasir

Kas keluar saat ini hanya punya catatan bebas, padahal isinya bisa berbeda-beda. Di dashboard, Owner memilih jenisnya:

| Jenis | Pengaruh |
|---|---|
| Pengeluaran (pilih kategori) | Masuk laba rugi dan arus kas |
| Setoran ke owner | Tidak mengurangi laba, hanya uang berpindah |
| Beli bahan | Dicatat lewat Pembelian |

Yang belum dipilih tampil sebagai peringatan di halaman Laba rugi. Mulai Paket 12, kasir memilih jenisnya langsung di app.

## 4. Halaman baru di dashboard

| Menu | Halaman | Owner | Manager |
|---|---|---|---|
| Stok | Stok sekarang: bahan, serta botol per lokasi dengan tanda menipis dan minus | Semua | Botol di outletnya, tanpa nilai rupiah |
| Stok | Bahan dan resep | Bisa | Tidak |
| Stok | Pembelian, racik, kirim dan retur | Bisa | Tidak |
| Stok | Hitung stok, barang rusak | Semua lokasi | Outletnya |
| Keuangan | Laba rugi, margin menu, arus kas, pengeluaran, hutang pembelian | Bisa | Tidak |

## 5. Laporan

Semua memakai filter tanggal dan outlet yang sudah ada, dan bisa diunduh ke Excel.

1. **Laba rugi** per periode, dengan kolom per outlet dan Umum.
2. **Margin** per menu dan kategori: jumlah, penjualan bersih, HPP, laba kotor, persen margin.
3. **Arus kas:** uang masuk per metode bayar, dikurangi pembelian yang sudah dibayar dan pengeluaran.
4. **Nilai stok** di akhir periode, per bahan dan per menu.
5. **Kartu stok:** semua gerakan satu barang, beserta siapa yang mencatat.
6. **Pembelian:** per bahan, per pemasok, riwayat harga, dan yang belum dibayar.
7. **Racik:** hasil dibanding resep, dan HPP per botol tiap kali racik.
8. **Rusak dan selisih** per outlet.
9. **Pengeluaran** per kategori dan outlet.

## 6. Paket kerja

Dikerjakan berurutan. Setiap paket dipecah menjadi kartu tugas lewat `/pecah-tugas` dan ditutup dengan Gerbang.

| Paket | Isi | Hasil yang terasa |
|---|---|---|
| **7. Buku stok** | Data barang, buku stok, HPP rata-rata, halaman Bahan. PRD disesuaikan | Dasar untuk semua paket lain |
| **8. Gudang** | Pembelian, resep, racik, kirim dan retur | HPP per botol terlihat |
| **9. Stok outlet** | Penjualan dan void menggerakkan stok, HPP tersimpan di transaksi, hitung stok, barang rusak, halaman Stok sekarang | Stok outlet jalan sendiri |
| **10. Keuangan** | Pengeluaran, jenis kas keluar, laba rugi, margin | Laba bersih terlihat |
| **11. Laporan lengkap** | Arus kas, nilai stok, kartu stok, laporan 6 sampai 9, Excel | Semua laporan di bagian 5 |
| **12. App kasir (beta 2)** | Sisa stok di menu, hitung botol saat tutup shift, catat rusak, jenis kas keluar | Kasir ikut menjaga stok |

Paket 7 sampai 11 hanya mengubah server, jadi APK di HP tidak perlu dipasang ulang. APK baru hanya untuk Paket 12.

## 7. Pengaman

- **Server beta sudah berisi data asli.** Semua perubahan database hanya menambah. Sebelum server diperbarui: backup, lalu coba migrasinya di salinan. Pembaruan server selalu menunggu persetujuan pemilik.
- **Transaksi tidak pernah ditolak karena stok.** Stok yang belum diatur atau resep yang kosong tidak boleh membuat kiriman data dari HP gagal.
- **Dua HP mengirim bersamaan.** Perubahan stok memakai satu kunci per usaha yang selalu diambil paling awal, supaya angkanya tidak saling menimpa. Lama kirim 100 transaksi diukur sebelum dan sesudah di Gerbang Paket 9.
- **Sisa stok di HP dikirim terpisah dari data menu.** Kalau digabung, setiap penjualan membuat semua HP mengunduh ulang seluruh menu.
- **App versi lama tetap jalan**, karena HPP dan stok dihitung di server.

### Yang sudah diuji

Rumus di bagian 3 sudah dicoba dengan simulasi, belum dengan database dan app:

- 3.000 rangkaian acak berisi beli dan jual, termasuk stok minus: buku stok selalu cocok, HPP selalu di antara harga beli terendah dan tertinggi, dan stok yang habis selalu bernilai nol.
- 20.000 transaksi acak dengan pajak, diskon, dan pembulatan, memakai rumus total yang sudah dipakai app: jumlah penjualan bersih per item selalu sama dengan transaksinya.
- Pembelian yang salah ketik lalu dibatalkan, termasuk setelah sebagian terpakai: nilai stok dan biayanya kembali benar.

## 8. Yang tidak dibuat

- Jurnal, neraca, penyusutan alat, dan laporan pajak.
- Lebih dari satu gudang, dan pemesanan otomatis ke pemasok.
- Tanggal kedaluwarsa per racikan. Botol basi dicatat sebagai rusak.
- Gaji per staf. Gaji dicatat sebagai pengeluaran.
- Kirim uang atau bayar pemasok dari aplikasi. Aplikasi hanya mencatat.
