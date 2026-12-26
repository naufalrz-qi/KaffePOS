# Papan Tugas: Fondasi dashboard (Paket 4)

Sumber rencana: `docs/RENCANA-UI.md`, Paket 4. Papan yang sudah selesai: `docs/tugas/PAPAN-PAKET-1.md` (T01–T08), `docs/tugas/PAPAN-PAKET-2.md` (T09–T18), dan `docs/tugas/PAPAN-PAKET-3.md` (T19–T25).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T26 | Dashboard memakai warna dan huruf yang sama dengan app kasir | B | T24 | Selesai |
| T27 | Menu dashboard satu baris, dikelompokkan, dan menandai halaman aktif | B | T26 | Selesai |
| T28 | Daftar Kelola tidak melebar dari layar HP dan angkanya rata kanan | B | T27 | Selesai |
| T29 | Angka di beranda, laporan, dan transaksi rata kanan | B | T28 | Selesai |
| T30 | Stamp rata kanan, member diblokir dan saldo minus ditandai merah | A | T29 | Selesai |
| T31 | Gerbang fondasi dashboard | C | T26, T27, T28, T29, T30 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Lingkup:

- Rencana menyebut "semua tabel", jadi tabel laporan dan member ikut di paket ini (T29 dan T30), walaupun filenya tidak disebut di daftar Paket 4.
- `form.html` dan `image_input.html` disebut di rencana tetapi tidak diubah, karena gaya di `_gaya.html` sudah cukup.
- Susunan beranda (4 kartu angka bertumpuk di HP) dan filter laporan tidak disentuh. Itu Paket 5.

Menu:

- Menu satu baris tampil mulai lebar 960 px. Tablet tegak memakai tombol `Menu`, karena di 768 px panel Kelola keluar dari layar.
- Di layar lebar header menempel saat digulir. Di HP tidak, supaya isi halaman lebih banyak terlihat.
- Isi menu ditulis dua kali di HTML (untuk layar lebar dan HP), dan CSS menampilkan salah satunya. Ini menghindari JavaScript.
- Di HP, kelompok Kelola langsung terbuka di dalam menu, jadi semua halaman bisa dicapai dengan dua ketukan.
- Tombol `Keluar` pindah ke ujung menu, di sebelah nama yang sedang login.

Tampilan:

- Tombol sekunder menjadi bergaris, karena satu halaman hanya boleh punya satu warna yang menonjol.
- Harga di daftar Kelola memakai titik ribuan (`18.000`), sama dengan laporan.
- Tanda titik dua di belakang label kotak centang tetap ada, karena berasal dari Django.
- Lencana kuning berarti perlu ditinjau, merah berarti dibatalkan, diblokir, atau minus, dan biru untuk pesan berhasil.
- Perpindahan halaman memudar halus di browser yang mendukung, dan mati kalau perangkat meminta gerak dikurangi.
- Di browser lama tanpa dukungan `:has()`, kotak centang tampil di bawah labelnya seperti sekarang. Fungsinya tidak terganggu.

## Catatan

- Isi T26–T30 sudah dicoba berurutan di salinan terpisah dengan perintah "Cara cek" di tiap kartu, dan suite penuh server lulus (230 test). Test baru di setiap kartu gagal kalau kode lamanya dikembalikan, kecuali kasus `audit`: tabelnya sudah benar dan baru sekarang dijaga test.
- Setiap kartu diterapkan dengan `git apply` dari blok diff di kartunya, jadi kartu harus dikerjakan berurutan dan tidak disunting.
- Skrip di T31 sudah dijalankan di salinan yang sama. Di tampilan lama semua halaman gagal di alat ukur itu; di tampilan baru tidak ada yang gagal.
- Pico tetap dimuat dari jsDelivr. Kalau alamat itu tidak bisa diakses, dashboard tetap bisa dipakai tetapi tampil polos, sama seperti sekarang.
- Yang perlu dicek di HP asli: menu dan tabel di Safari iPhone, dan perpindahan halaman yang memudar.
- Di luar paket ini, sudah ada sebelumnya: pesan salah sandi dari Django berbunyi `Masukkan nama pengguna nama pengguna dan sandi yang benar`.
- Di luar paket ini, sudah ada sebelumnya: kalau penyimpanan gagal saat menutup shift di app kasir, tombol `Tutup shift` tetap mati tanpa pesan sampai layarnya dibuka ulang (`_close` di `shift_pages.dart`).
- T26–T30 selesai 26 Desember 2026, masing-masing lulus di percobaan pertama. Suite penuh server berturut-turut 199, 216, 221, 229, dan 230 test. Tampilannya baru diukur di salinan sebelum kartu dikerjakan; pengukuran pada kode yang sudah di-commit ada di T31.
- Gerbang T31, putaran pertama, 26 Desember 2026: semua kriteria terpenuhi (14 file, teks 37 halaman sama, tidak ada halaman yang meluber di 5 ukuran layar, sembilan perusakan tertangkap, 230 test lulus, manager dan kasir ditolak di 26 alamat Kelola). Ada dua temuan ringan yang diperbaiki di T32, papan Paket 5:
  1. Angka minus di dalam lencana bergeser 10 px dari angka lain di kolomnya, karena padding `mark` di `_gaya.html`. Terlihat di kolom Selisih laporan shift dan kolom Stamp daftar member.
  2. Penolakan manager sudah benar, tetapi tidak dijaga test untuk `/usaha/`, `/device/…`, dan halaman tambah atau ubah data master. Ini sudah ada sebelum T26.
- Gerbang T31 ditutup 26 Desember 2026. Kedua temuan sudah beres di T32 dan diperiksa ulang di dalam Gerbang T38 (Paket 5): angka minus lurus di kolomnya, dan 26 alamat Kelola menolak manager dengan test yang menjaganya. T38 sendiri belum lolos, tetapi temuannya bukan dari Paket 4.
- Catatan kecil dari Gerbang, sudah ada sebelumnya: contoh isian di kotak cari member terpotong di 375 px.
