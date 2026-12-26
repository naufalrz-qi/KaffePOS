# Papan Tugas: Alur jualan (Paket 2)

Sumber rencana: `docs/RENCANA-UI.md`, Paket 2. Papan Paket 1 yang sudah selesai (T01–T08) ada di `docs/tugas/PAPAN-PAKET-1.md`.

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T09 | Header layar jualan memuat status sync dan pencarian | B | - | Selesai |
| T10 | Sepuluh produk terlihat sekaligus di layar jualan | B | T09 | Selesai |
| T11 | Lembar opsi menunjukkan harga dan punya tombol selebar layar | B | T10 | Selesai |
| T12 | Keranjang mengelompokkan member, nama, dan diskon | A | T11 | Selesai |
| T13 | Kembalian dan tombol Selesai selalu terlihat di layar Pembayaran | B | T12 | Selesai |
| T14 | Layar Berhasil menonjolkan kembalian | A | T13 | Selesai |
| T15 | Gerak singkat dan getar di alur jualan | B | T14 | Selesai |
| T17 | Pesan gagal simpan tidak menutupi tombol Selesai | B | T15 | Selesai |
| T16 | Gerbang alur jualan | C | T09, T10, T11, T12, T13, T14, T15, T17 | Selesai |
| T18 | Pesan printer gagal tidak menutupi tombol Transaksi baru | A | T16 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Layar jualan:

- Selama mencari, status sync pindah ke bawah header, karena rencana menaruh kolom cari di tempat header sedangkan PRD K-27 mewajibkan status selalu terlihat. Bar kuning/merah disembunyikan sementara supaya produk tetap terlihat di atas keyboard.
- Pencarian berlaku untuk semua kategori dan baris kategori disembunyikan. Sebelumnya pencarian hanya di kategori yang aktif.
- Teks `Menunggu 3` dan `Belum pernah sync` menjadi satu baris `Offline · menunggu 3 · belum sync`, juga di layar buka shift.
- Merah hanya untuk device dicabut dan data ditolak server, sesuai tabel warna di rencana. Peringatan lain kuning.
- Kalau ada satu produk berfoto di daftar yang tampil, semua tile ikut tinggi supaya barisnya rata. Jumlah produk yang terlihat jadi sekitar 6, sama seperti sekarang.
- Bar keranjang tidak menumpuk di atas grid. Kesan melayangnya dari jarak dan sudut membulat.

Lembar opsi, keranjang, dan bayar:

- Opsi terpilih diberi garis biru 2 dp di samping warna lembut dari contoh visual, supaya jelas di bawah matahari. Metode bayar terpilih tetap biru penuh dengan alasan yang sama.
- Diskon per item saja tidak memunculkan rincian keranjang.
- Nominal cepat tiga kolom, bukan dua seperti di contoh visual, karena jumlahnya bisa enam.
- Kembalian dan tombol `Selesai` ikut naik di atas keyboard. Di posisi mendatar dengan keyboard terbuka, keduanya terlihat utuh tetapi kolom uangnya tertutup.
- Pesan singkat di bawah layar dibatasi 5 baris untuk seluruh app (T17). Rincian lengkap error penyimpanan tetap dikirim lewat `reportError`.
- Uang pas menampilkan `Kembalian` `Rp0` sebagai angka terbesar di layar Berhasil.
- "Tinggi menyesuaikan halus" saat ganti metode bayar tidak dibuat, karena tidak ada isi di bawahnya yang bergeser.

Batas yang diterima:

- Pesan printer gagal (T18) masih menutupi tombol `Cetak` sekitar 4 detik, supaya angka kembalian tidak tertutup. Kalau kasir langsung menekan `Transaksi baru`, pesannya ikut ke layar jualan dan bisa menutupi bar keranjang sampai waktunya habis.
- Di posisi mendatar dengan keyboard terbuka, awal pesan gagal simpan terpotong di atas layar. `Selesai` dan kembalian tetap terlihat dan bisa diketuk (diputuskan pemilik, 26 Desember 2026).
- Dijamin muat di lebar 360 dp sampai huruf 1,3×, juga dengan keyboard terbuka. Pada huruf 2,0× layar jualan masih bisa meluber 12 dp kalau tiga peringatan muncul bersamaan; sebelumnya luberannya 167 dp.
- Di 360×640 dp dengan huruf 1,3× dan bar sistem, baris kedua nominal cepat baru terlihat utuh setelah digulir. Kembalian dan `Selesai` tetap terlihat.
- Dua ketukan `Selesai` dalam frame yang sama masih bisa memunculkan pesan "Transaksi gagal disimpan" walau transaksinya tersimpan. Ini sudah ada sebelum Paket 1 dan tidak diperbaiki di sini, karena `_pay` sengaja tidak disentuh.

## Catatan

- Isi T09–T15 sudah dicoba berurutan di salinan terpisah. Setelah setiap kartu, suite penuh lulus (130, 133, 135, 136, 139, 140, lalu 143 test) dan `flutter analyze` bersih. Test baru di setiap kartu gagal kalau kode lamanya dikembalikan.
- Setiap kartu diterapkan dengan `git apply` dari blok diff di kartunya, jadi kartu harus dikerjakan berurutan dan tidak disunting.
- Yang belum bisa dibuktikan test dan perlu dicek di HP asli: kelancaran di RAM 2 GB, rasa getarnya, keterbacaan di luar ruangan, dan pemakaian satu tangan.
- Gerbang T16 dijalankan 26 Desember 2026 pada commit `a44a92f`: semua butir "Kriteria selesai" terpenuhi, 143 test app dan 198 test server lulus, `flutter analyze` bersih, dan kelima perusakan tertangkap test. Ada satu temuan. Pemilik memilih memperbaikinya sekarang lewat T17, lalu T16 dijalankan ulang.
  - **Temuan 1, akibat T13 (saran: Kotak B).** Kalau transaksi gagal disimpan, pesan `Transaksi gagal disimpan: …` menutupi tombol `Selesai` dan angka kembalian di layar Pembayaran, jadi kasir baru bisa mencoba lagi setelah pesannya hilang (sekitar 4 detik). Uang dan data tidak salah. Sebabnya: T13 memindahkan tombol dari `bottomNavigationBar` ke `body` (`payment_page.dart:66-76`), padahal snackbar mengambang (`theme.dart:104`) hanya menghindari `bottomNavigationBar`. Sebelum T09 tombolnya tidak tertutup.
  - Saat menyusun T17, dua hal lain ikut ditemukan dan diperbaiki di kartu yang sama: pesan error database bisa ratusan huruf sehingga awalnya keluar dari atas layar kalau keyboard terbuka, dan pesan gagal ikut tampil di layar Berhasil kalau kasir mencoba lagi dan berhasil. Keduanya sudah ada sebelum T09.
  - Bukan temuan paket ini: di 360×640 dp gambar QRIS harus digulir dulu supaya terlihat utuh. Ini sudah ada sebelum T09, dan sekarang sedikit lebih baik.
- Gerbang T16 putaran kedua dijalankan 26 Desember 2026 pada commit `91343e7`: temuan 1 sudah beres di 144 kombinasi posisi tegak, 144 test app dan 198 test server lulus, `flutter analyze` bersih. Pemilik menerima temuan 2 sebagai batas (lihat Asumsi), jadi T16 ditutup.
  - **Salah tulis di kartu Gerbang, bukan masalah kode.** Perusakan "hapus `maxLines: 5`" tidak tertangkap test, karena `overflow` yang tersisa membuat pesannya menjadi satu baris dan tidak menutupi apa pun. Kalau keduanya dihapus, test `transaksi gagal disimpan: …` gagal seperti seharusnya. Bunyi Langkah 3 di T16 sudah dibetulkan.
  - **Temuan 2, sebagian akibat T17 (saran: Kotak B, atau diterima sebagai batas).** Di posisi mendatar 640×360 dp dengan keyboard terbuka, awal pesan gagal simpan keluar dari atas layar (pesan pendek mulai di -19 dp, pesan panjang di -79 dp). `Selesai` dan kembalian tetap terlihat dan bisa diketuk, dan tanpa keyboard pesannya utuh. App tidak mengunci arah layar.
  - **Di luar paket ini, sudah ada sebelum T09 (saran: Kotak B).** Kalau cetak struk otomatis gagal, pesan printer menutupi tombol `Transaksi baru` sekitar 4 detik, karena tombolnya ada di `body` (`success_page.dart`). Polanya sama dengan temuan 1. Pemilik memilih memperbaikinya di T18. Gerbang tidak perlu diulang untuk T18: perubahannya satu tombol di satu layar, cukup suite penuh.
- Paket 2 selesai 26 Desember 2026: T18 lulus dengan 146 test app dan `flutter analyze` bersih. Yang belum: melihat tampilannya di HP asli.
