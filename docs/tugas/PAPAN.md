# Papan Tugas: Layar pendukung kasir (Paket 3)

Sumber rencana: `docs/RENCANA-UI.md`, Paket 3. Papan yang sudah selesai: `docs/tugas/PAPAN-PAKET-1.md` (T01–T08) dan `docs/tugas/PAPAN-PAKET-2.md` (T09–T18).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T19 | PIN diketik di lembar bawah dengan tombol angka besar | C | T18 | Selesai |
| T20 | Layar aktivasi, unduh data, dan login memakai judul besar | B | T19 | Selesai |
| T21 | Tombol buka dan tutup shift terlihat saat keyboard terbuka | B | T20 | Selesai |
| T22 | Riwayat dikelompokkan per hari dan void dicoret | B | T21 | Selesai |
| T23 | Layar member, kartu QR, dan printer punya satu tombol utama di bawah | B | T22 | Selesai |
| T24 | Gerbang layar pendukung kasir | C | T19, T20, T21, T22, T23 | Siap |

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

Batas yang diterima:

- Dijamin muat di lebar 360 dp sampai huruf 1,3×, juga dengan keyboard terbuka.
- Di 360×640 dp dengan huruf 1,3× dan empat peringatan sekaligus, kolom modal awal baru terlihat setelah digulir.

## Catatan

- Isi T19–T23 sudah dicoba berurutan di salinan terpisah. Setelah setiap kartu, suite penuh lulus (149, 152, 155, 157, lalu 160 test) dan `flutter analyze` bersih. Test baru di setiap kartu gagal kalau kode lamanya dikembalikan, kecuali `tutup shift tidak bisa ditekan selama uang fisik belum diisi`: aturan itu sudah berlaku dan baru sekarang dijaga test.
- Setiap kartu diterapkan dengan `git apply` dari blok diff di kartunya, jadi kartu harus dikerjakan berurutan dan tidak disunting.
- Yang belum bisa dibuktikan test dan perlu dicek di HP asli: mengetik PIN dengan satu tangan, scan QR kartu 232 dp dari HP pelanggan, dan keterbacaan di luar ruangan.
- Di luar paket ini, sudah ada sebelumnya: kalau penyimpanan gagal saat menutup shift, tombol `Tutup shift` tetap mati tanpa pesan sampai layarnya dibuka ulang (`_close` di `shift_pages.dart`).
