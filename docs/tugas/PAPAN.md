# Papan Tugas: Layar pendukung kasir (Paket 3)

Sumber rencana: `docs/RENCANA-UI.md`, Paket 3. Papan yang sudah selesai: `docs/tugas/PAPAN-PAKET-1.md` (T01–T08) dan `docs/tugas/PAPAN-PAKET-2.md` (T09–T18).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T19 | PIN diketik di lembar bawah dengan tombol angka besar | C | T18 | Selesai |
| T20 | Layar aktivasi, unduh data, dan login memakai judul besar | B | T19 | Selesai |
| T21 | Tombol buka dan tutup shift terlihat saat keyboard terbuka | B | T20 | Selesai |
| T22 | Riwayat dikelompokkan per hari dan void dicoret | B | T21 | Selesai |
| T23 | Layar member, kartu QR, dan printer punya satu tombol utama di bawah | B | T22 | Selesai |
| T25 | App dikunci tegak dan pesan terbaru langsung tampil | A | T23 | Selesai |
| T24 | Gerbang layar pendukung kasir | C | T19, T20, T21, T22, T23, T25 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

PIN, aktivasi, dan login:

- Lembar PIN tidak tertutup oleh sentuhan di luarnya, sama seperti dialog sekarang. Batal hanya lewat `Batal` atau tombol kembali HP.
- Pesan PIN salah tetap muncul setelah lembar tertutup. Menampilkannya di dalam lembar mengubah alur login, dan rencana menaruhnya di paket tersendiri.
- Login tidak punya tombol utama di bawah, karena aksinya memilih nama.
- Ikon besar di layar aktivasi dan unduh data dihapus. Judul besar menggantikannya.

Shift dan dialog:

- Nama outlet di buka shift pindah ke kalimat penjelas, supaya terbaca utuh di huruf 1,3×.
- Peringatan sync di buka shift pindah ke atas layar, sama seperti di layar jualan. Kartu `Versi aplikasi terlalu lama` dihapus karena isinya sama dengan peringatan itu.
- `SyncStatusBar` dihapus di T21 karena tidak punya pemakai lagi. Rencana Paket 2 masih menyebutnya.
- Kalimat di tutup shift menyebut "laci atau kantong", karena outlet Keliling tidak memakai laci.
- Kolom uang memakai huruf 28 tebal, sama dengan angka penting lain. Ini juga berlaku di layar Pembayaran.
- Dialog kas masuk/keluar tetap dialog. Keyboard di kolom Jumlah punya tombol lanjut ke Catatan, karena kolom Catatan tertutup di layar pendek.

Riwayat:

- Tidak ada total per hari, karena total itu membocorkan kas seharusnya sebelum shift ditutup (PRD K-05).
- Hari mengikuti jam outlet, bukan zona waktu HP.
- Nomor struk mengecil di huruf besar supaya tetap satu baris.

Member dan printer:

- Tombol utama di layar member mengikuti hasil pencarian. `Scan kartu` pindah ke ikon di header setelah ada hasil.
- Saat offline, `Sudah member, pakai nomor ini` menjadi tombol bergaris, karena hanya boleh ada satu tombol utama.
- QR kartu mengecil dari 260 ke 232 dp supaya keterangan masa berlakunya terlihat tanpa menggulir.
- Label tombol printer menjadi `Tampilkan printer yang di-pair`, supaya satu baris di huruf normal.

Posisi layar dan pesan (T25):

- App dikunci tegak (diputuskan pemilik, 26 Desember 2026). Android 16 mengabaikan kunci ini di tablet, tetapi di tablet mendatar kolom isian tetap terlihat. Tablet dengan Android lama ikut terkunci tegak.
- Pesan terbaru menggantikan pesan lama di seluruh app, tidak mengantre.

Batas yang diterima:

- Dijamin muat di lebar 360 dp sampai huruf 1,3×, juga dengan keyboard terbuka.
- Di 360×640 dp dengan huruf 1,3× dan empat peringatan sekaligus, kolom modal awal baru terlihat setelah digulir.
- Layar terbagi (dua app sekaligus) di HP tidak dijamin, karena tingginya bisa sependek posisi mendatar.

## Catatan

- Isi T19–T23 sudah dicoba berurutan di salinan terpisah. Setelah setiap kartu, suite penuh lulus (149, 152, 155, 157, lalu 160 test) dan `flutter analyze` bersih. Test baru di setiap kartu gagal kalau kode lamanya dikembalikan, kecuali `tutup shift tidak bisa ditekan selama uang fisik belum diisi`: aturan itu sudah berlaku dan baru sekarang dijaga test.
- Setiap kartu diterapkan dengan `git apply` dari blok diff di kartunya, jadi kartu harus dikerjakan berurutan dan tidak disunting.
- Yang belum bisa dibuktikan test dan perlu dicek di HP asli: mengetik PIN dengan satu tangan, scan QR kartu 232 dp dari HP pelanggan, dan keterbacaan di luar ruangan.
- Di luar paket ini, sudah ada sebelumnya: kalau penyimpanan gagal saat menutup shift, tombol `Tutup shift` tetap mati tanpa pesan sampai layarnya dibuka ulang (`_close` di `shift_pages.dart`).
- T19–T23 selesai 26 Desember 2026, masing-masing lulus di percobaan pertama.
- Gerbang T24 dijalankan 26 Desember 2026 pada commit `950b473`: semua butir "Kriteria selesai" terpenuhi, 160 test app dan 198 test server lulus, `flutter analyze` bersih, dan kedelapan perusakan tertangkap test. Ada satu temuan dari paket ini, jadi T24 tetap Siap sampai pemilik memutuskan.
  - **Temuan 1, akibat T20, T21, dan T23 (saran: kunci app ke posisi tegak, Kotak A).** Di posisi mendatar dengan keyboard terbuka, tombol utama menutupi kolom isian di aktivasi, buka shift, tutup shift, dan member. Kasir mengetik tanpa melihat angkanya. Paling berisiko di buka shift, karena modal awal langsung tersimpan tanpa konfirmasi. Sebabnya: tombol di `bottomNavigationBar` ikut naik di atas keyboard (`LayarTugas` di `widgets.dart`, dan `member_page.dart`), sehingga di layar 640×360 dp tempat isinya tinggal 8 dp. Buka shift juga kena di 800×400 dp dengan keyboard 180 dp; sebelum T19 kolomnya terlihat utuh di ukuran itu.
  - Layar Pembayaran punya masalah yang sama sejak T13 dan sudah tercatat di Asumsi Paket 2. Mengunci posisi tegak menyelesaikan keduanya.
  - Pilihan lain: tombol ikut tergulir bersama isi kalau layarnya pendek (Kotak B), atau diterima sebagai batas.
  - **Di luar paket ini, sudah ada sebelum T19 (saran: Kotak A).** Pesan di bawah layar mengantre (`snack` di `widgets.dart`). Kalau kasir cepat salah PIN 5 kali, `Sisa 1 kesempatan` masih tampil 4 sampai 9 detik padahal login sudah terkunci.
- Pemilik memilih mengunci posisi tegak untuk Temuan 1, dan memperbaiki pesan yang mengantre sekaligus. Keduanya di T25, lalu T24 dijalankan ulang.
- T25 selesai 26 Desember 2026. Gerbang T24 putaran kedua dijalankan pada commit `9ef9fe0` dan lolos tanpa temuan: 162 test app dan 198 test server lulus, `flutter analyze` bersih, kedua perusakan tertangkap test. Paket 3 selesai.
- Belum dicoba di HP asli: kunci tegak (miringkan HP), dan ketikan di tablet mendatar dengan Android 16. Kunci tegak baru terbukti dari manifest hasil build.
