# Papan Tugas: Buku stok (Paket 7)

Sumber rencana: `docs/RENCANA-STOK-KEUANGAN.md`, Paket 7. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` sampai `docs/tugas/PAPAN-PAKET-6.md` (T01–T51), untuk `docs/RENCANA-UI.md`.

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T52 | PRD dan desain teknis memuat stok, HPP, dan keuangan | A | - | Selesai |
| T53 | Buku stok menghitung stok dan HPP rata-rata | C | T52 | Selesai |
| T54 | Owner mengelola daftar bahan di menu Stok | B | T53 | Selesai |
| T55 | Owner mengisi stok awal dan melihat riwayat stok | C | T54 | Selesai |
| T56 | Gerbang buku stok | C | T52, T53, T54, T55, T57, T58, T59, T60 | Selesai |
| T57 | Form Ubah bahan tidak menimpa stok yang masuk bersamaan | C | T55 | Selesai |
| T58 | Angka boleh diketik dengan titik ribuan | B | T57 | Selesai |
| T59 | Pembatalan menghitung ulang stok seolah entrinya tidak pernah ada | C | T58 | Selesai |
| T60 | Stok minus terlihat di samping nama bahan | A | T59 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Lingkup:

- Paket ini hanya untuk bahan di gudang. Lokasi outlet, resep, dan stok botol ditambahkan di Paket 8, karena belum ada halaman yang memakainya.
- Stok awal ikut dibuat walaupun tidak disebut di tabel paket. Tanpa itu, halaman Bahan tidak bisa diisi sampai Paket 8 selesai.
- Isi per kemasan (misalnya 1 karung = 25.000 g) ikut form Pembelian di Paket 8. Stok awal diisi dalam g, ml, atau pcs.
- Rencana menyebut satu kunci per usaha. Di paket ini cukup satu kunci per barang, karena setiap halaman hanya menyentuh satu barang. Kunci per usaha menyusul di Paket 9, saat HP mengirim banyak penjualan sekaligus.

Data:

- Satuan hanya g, ml, dan pcs, supaya resep dan stok selalu memakai satuan yang sama. Harga tetap ditampilkan per kg dan per liter.
- Satuan terkunci setelah bahan punya riwayat. Mengubahnya akan mengubah arti semua angka lama.
- Nama bahan diperiksa di form, tanpa unique di database. Dua orang yang menyimpan nama sama pada detik yang sama bisa menghasilkan nama kembar; akibatnya hanya dua baris, bukan angka yang salah.
- Bahan tidak bisa dihapus, hanya dinonaktifkan, sama seperti data master lain.
- Nomor entri buku stok berurutan, bukan UUID seperti tabel lain, karena pembatalan harus tahu persis mana yang terjadi lebih dulu.

Hitungan:

- Harga stok awal wajib diisi, minimal Rp1. Kalau boleh kosong, HPP menjadi terlalu kecil tanpa ada yang sadar.
- Pembelian salah yang dibatalkan setelah sebagian terpakai tidak mengubah HPP yang sudah tercatat. Bedanya masuk Koreksi HPP. Sejak T59, sisa stok dihitung ulang dari entri yang masih berlaku, jadi total biayanya tetap benar.
- Setiap pembatalan membaca seluruh buku barang itu. Cukup cepat sampai ratusan ribu entri per barang.
- Gerakan stok tidak masuk audit log. Buku stok sudah menyimpan pencatat dan waktunya, dan tidak bisa diubah.

Perbaikan setelah Gerbang (T57–T60):

- Titik ribuan juga berlaku untuk tarif pajak outlet, walaupun tidak disebut di temuan. Penyebabnya sama, dan `1.000` di sana tersimpan menjadi pajak 0,01%.
- Satuan yang diubah tepat saat stok pertama masuk tidak dijaga khusus. Hasilnya sama dengan satuan diubah dulu, lalu stok diisi.

## Catatan

- Kartu diterapkan dengan `git apply` dari blok diff di dalamnya, jadi harus berurutan.
- Semua kartu sudah dicoba berurutan di salinan bersih, termasuk semua perintah T56: lebih dari 30.000 langkah acak cocok, permintaan bersamaan tidak menggandakan stok, 11 halaman tanpa salah di 7 ukuran layar, 20 perusakan tertangkap, dan 316 test lulus.
- Percobaan itu menemukan dua cacat yang sudah diperbaiki di dalam kartu: barang yang keluar sebelum harganya diketahui membuat hitungan gagal, dan isi menu Kelola keluar dari layar 960 px karena tergeser tautan Stok.
- T53 diperbaiki saat dikerjakan (27 Desember 2026): koreksi HPP dari barang masuk sekarang memakai tanggal dan pencatat yang sama dengan barang masuknya. Sebelumnya selalu bertanggal hari ini tanpa pencatat, sehingga bisa jatuh di periode laporan yang salah. Kartu, test, dan §7.6 ikut diperbarui.
- Untuk Paket 8 (dari T55): stok awal yang dibatalkan setelah sebagian stoknya terpakai tidak bisa diisi ulang, padahal teks konfirmasinya menjanjikan bisa. Sekarang belum bisa terjadi, karena belum ada halaman yang mengurangi stok. Putuskan sebelum halaman racik dibuat: tolak pembatalannya, atau izinkan isi ulang.
- **Gerbang T56, putaran pertama (27 Desember 2026): belum lolos.** Semua perintah di kartu sesuai harapan (316 test, 20 perusakan, urutan acak, permintaan bersamaan, 7 ukuran layar), tetapi pemeriksaan di luar skrip menemukan dua pelanggaran:
  - **A1 (C):** menyimpan form Ubah bahan menulis ulang kolom stok, nilai, dan HPP dengan angka lama. Gerakan stok yang masuk pada saat yang sama hilang dari saldo, padahal ada di buku. Tempat: `backend/dashboard/crud.py`, `form_valid`, dipakai `Item` sejak T54. Percobaan: 200 pembelian @10 sambil form disimpan berulang, buku 2.000 tetapi saldo 50.
  - **A2 (B):** angka dengan titik ribuan tersimpan jauh lebih kecil tanpa pesan. `1.000` menjadi 1. Berlaku di form stok awal dan stok minimum. Harga produk dan tambahan harga modifier juga begitu sejak sebelum T52 (`18.000` menjadi Rp18), dan itu sudah ada di server beta.
- Saran dari Gerbang T56, bukan pelanggaran:
  - **B1 (C), sebelum Paket 8:** pembatalan bisa membuat nilai stok lebih besar dari uang yang dibayar, kalau harga belinya berbeda-beda atau stoknya sempat minus. Contoh: beli 10 seharga 1.000, pakai 15, beli 5 seharga 1.000, batalkan pakai. Stok 15 bernilai 3.000, seharusnya 2.000. Kodenya sesuai §7.6, jadi yang perlu diubah rancangannya. Asumsi "total biayanya tetap benar" di atas tidak berlaku untuk kasus ini. Belum bisa terjadi lewat halaman.
  - **B2 (C):** HPP dari pembelian yang dibatalkan bisa tertinggal walaupun stok dan riwayatnya sudah kosong. Belum bisa terjadi lewat halaman.
  - **B3 (A):** di layar 375 px, nama bahan yang panjang mendorong kolom Stok keluar layar, jadi tanda minus tidak langsung terlihat.
- T57–T60 memperbaiki semua temuan dan saran di atas. Sudah dicoba berurutan di salinan: 337 test lulus, kode lama gagal di uji bersamaan dan urutan acak yang baru, kode baru lulus.
- **Di luar paket ini, sebaiknya sebelum Paket 8:** setiap pencarian lewat ID menelusuri seluruh tabel. Kolom ID bertipe `char(32)`, tetapi nilainya dikirim sebagai `nvarchar`, sehingga SQL Server tidak bisa memakai index-nya. Terukur 23 ms di 200.000 baris, seharusnya 0,2 ms. Sudah begitu sejak awal proyek. Selain makin lambat, penguncian satu barang ikut menunggu barang lain, dan racik di Paket 8 mengunci beberapa barang sekaligus.
- T59 dilengkapi saat dikerjakan: `cancel()` menolak entri CANCEL dan COST_FIX. Rumus barunya membuat pembatalan atas pembatalan merusak buku stok, dan itu ditemukan pelaksana sebelum di-commit.
- **Gerbang T56, putaran kedua (27 Desember 2026): lolos.** Kelima temuan putaran pertama dicoba lagi dan sudah hilang, 337 test lulus, dan 28 perusakan tertangkap. Sisa satu saran kecil yang tidak dikerjakan: nama bahan berupa satu kata yang sangat panjang tanpa spasi masih bisa mendorong tanda keluar layar HP.
- Server beta belum berubah. Pembaruannya menunggu Gerbang lolos, backup, dan izin pemilik.
