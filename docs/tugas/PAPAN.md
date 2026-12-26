# Papan Tugas: Kartu member (Paket 6)

Sumber rencana: `docs/RENCANA-UI.md`, Paket 6. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` (T01–T08), `docs/tugas/PAPAN-PAKET-2.md` (T09–T18), `docs/tugas/PAPAN-PAKET-3.md` (T19–T25), `docs/tugas/PAPAN-PAKET-4.md` (T26–T31), dan `docs/tugas/PAPAN-PAKET-5.md` (T32–T43).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T44 | Halaman kartu member memakai latar netral, dengan jarak dan sudut yang seragam | A | - | Selesai |
| T45 | Tulisan di kartu terbaca di atas warna usaha apa pun | A | T44 | Selesai |
| T46 | Petunjuk pasang dilipat, dan stamp muncul berurutan | A | T45 | Selesai |
| T47 | Angka di tab Shift dijaga test | A | - | Selesai |
| T48 | Gerbang kartu member | C | T44, T45, T46, T47 | Siap |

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
