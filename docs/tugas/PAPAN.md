# Papan Tugas: Kartu member (Paket 6)

Sumber rencana: `docs/RENCANA-UI.md`, Paket 6. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` (T01–T08), `docs/tugas/PAPAN-PAKET-2.md` (T09–T18), `docs/tugas/PAPAN-PAKET-3.md` (T19–T25), `docs/tugas/PAPAN-PAKET-4.md` (T26–T31), dan `docs/tugas/PAPAN-PAKET-5.md` (T32–T43).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T44 | Halaman kartu member memakai latar netral, dengan jarak dan sudut yang seragam | A | - | Selesai |
| T45 | Tulisan di kartu terbaca di atas warna usaha apa pun | A | T44 | Selesai |
| T46 | Petunjuk pasang dilipat, dan stamp muncul berurutan | A | T45 | Selesai |
| T47 | Angka di tab Shift dijaga test | A | - | Selesai |
| T48 | Gerbang kartu member | C | T44, T45, T46, T47 | Selesai |
| T49 | Kartu jujur saat pilihan reward kosong, dan data pribadi dijaga test | A | T48 | Selesai |
| T50 | Kartu member tidak menawarkan menu yang kategorinya nonaktif | A | T49 | Selesai |
| T51 | Owner diperingatkan kalau tidak ada menu reward yang aktif | B | T50 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Lingkup:

- `backend/card/views.py` ikut berubah walaupun tidak disebut di rencana. Isinya pemilihan warna tulisan (T45), warna layar pembuka (T45), dan kapan petunjuk pasang terbuka (T46).
- T47 bukan bagian kartu member. Isinya menutup batas nomor 3 dari Gerbang T38, karena menyangkut angka uang.
- Halaman aktivasi, hapus, privasi, dan pesan ikut berubah gayanya lewat `base.html`, tetapi teksnya tidak. Jadi `VERSION` di `loyalty/terms.py` tidak naik.

Tampilan:

- Tulisan di atas warna usaha dipilih otomatis antara hitam dan putih. Sebelumnya sekitar 28% pilihan warna menghasilkan kontras di bawah 4,5:1, misalnya oranye, hijau, dan biru muda dengan tulisan putih.
- Warna tulisan gelap menjadi `#000`, bukan `#0f172a` seperti teks lain, karena hanya hitam murni yang menjamin 4,5:1 di semua warna usaha.
- Warna usaha yang hampir sama dengan latar halaman membuat tepi kartunya samar. Tulisannya tetap terbaca, jadi tidak dibatasi.
- Kata panjang tanpa spasi turun baris di semua halaman kartu.

Petunjuk pasang:

- Rencana meminta petunjuk dilipat, sedangkan PRD C-07 meminta pelanggan diarahkan memasang kartu setelah aktivasi. Keduanya dipenuhi: terbuka selama 15 menit setelah aktivasi, sesudah itu tertutup.
- Kalimat larangan membagikan alamat kartu keluar dari petunjuk, supaya tidak ikut terlipat.

Gerak:

- Stamp muncul lagi setiap halaman dimuat ulang, termasuk saat kartu dibuka kembali setelah lebih dari 20 detik.

## Catatan

- Kartu diterapkan dengan `git apply` dari blok diff di dalamnya, jadi T44, T45, dan T46 harus berurutan.
- Semua kartu sudah dicoba berurutan di salinan bersih, termasuk semua perintah T48: 36 halaman tanpa salah di 7 ukuran layar, isi halaman sama, kartu tetap tampil saat server mati, 12 perusakan tertangkap, dan 281 test lulus.
- Di luar jangkauan paket ini, tetapi wajib sebelum kartu dibagikan ke pelanggan: ikon layar utama dicoba di iPhone dan Android asli (PRD C-07), dan teks privasi diperiksa ahli hukum (PRD Q8).
- T44–T47 selesai 26 Desember 2026, masing-masing lulus di percobaan pertama. Suite penuh server berturut-turut 268, 276, 280, dan 281 test. Tampilannya baru diukur di salinan sebelum kartu dikerjakan; pemeriksaan ulangnya di T48.
- Gerbang T48, 26 Desember 2026: **lolos**. 6 file, 36 halaman tanpa salah di 7 ukuran layar, isi halaman tidak berubah, kartu tetap tampil saat server mati, 12 perusakan tertangkap, 281 test lulus. Data di luar contoh (125 halaman tambahan) dan 94 kunci kartu yang diubah juga tidak menemukan masalah.
- Dua saran dari T48, diperbaiki di T49. Keduanya sudah ada sebelum T44:
  1. Kalau semua menu pilihan reward dinonaktifkan di halaman Produk, pelanggan yang stampnya cukup membaca "1 menu gratis siap ditukar! … Pilihannya: ." tanpa nama menu, dan kasir tidak bisa menukarnya (`backend/loyalty/stamps.py` menolak menu nonaktif). Sudah dibuktikan lewat form Produk di dashboard. Lokasi: `backend/card/templates/card/kartu.html`. Saran: kotak A.
  2. Test privasi kartu masih sempit: no HP hanya dicek di halaman kartu, dan kunci palsu dicoba tanpa member kedua. Percobaan yang lebih luas tidak menemukan kebocoran. Saran: kotak A.
- Dengan T48, keenam paket di `docs/RENCANA-UI.md` selesai di sisi kode. Yang tersisa adalah pemeriksaan di HP asli (bagian 5 rencana, PRD C-07) dan pemeriksaan hukum teks privasi (PRD Q8).
- Kedua saran T48 dikerjakan di T49. Tidak perlu Gerbang ulang: perubahannya satu keadaan di `kartu.html`, dan mandor mengulang pengukuran T48 sebelum commit.
- T49 selesai 26 Desember 2026, lulus di percobaan pertama. Suite penuh server 287 test. Pengukuran T48 diulang dengan tambahan keadaan pilihan reward kosong: 37 halaman tanpa salah di 7 ukuran layar.
- Atas permintaan pengguna, T50 dan T51 menambahkan peringatan di dashboard saat tidak ada menu reward yang aktif. Kategori yang nonaktif ikut dihitung, karena app kasir juga menyembunyikan menunya. Tidak perlu Gerbang ulang: mandor mengukur kotaknya di 6 halaman dan 5 lebar layar sebelum kartu ditulis.
- T50 dan T51 selesai 26 Desember 2026, lulus di percobaan pertama. Suite penuh server 288 lalu 289 test. Kotak peringatan diukur di 6 halaman dashboard pada lebar 320, 375, 768, 1024, dan 1280 px: 0 salah.
- Batas yang diterima: menu yang dibatasi ke outlet tertentu tetap dihitung aktif, dan server masih menerima penukaran menu yang kategorinya nonaktif dari HP yang belum sync.
