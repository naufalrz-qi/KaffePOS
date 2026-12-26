# Papan Tugas: Beranda dan laporan (Paket 5)

Sumber rencana: `docs/RENCANA-UI.md`, Paket 5. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` (T01–T08), `docs/tugas/PAPAN-PAKET-2.md` (T09–T18), `docs/tugas/PAPAN-PAKET-3.md` (T19–T25), dan `docs/tugas/PAPAN-PAKET-4.md` (T26–T31).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T32 | Selisih minus lurus di kolomnya, dan penolakan manager dijaga test | A | T30 | Selesai |
| T33 | Jam tanpa penjualan ikut tampil dengan nilai 0 | A | T32 | Selesai |
| T34 | Penjualan per jam tampil sebagai diagram batang | B | T33 | Selesai |
| T35 | Beranda menonjolkan omzet, dan peringatan jadi satu kotak | B | T34 | Selesai |
| T36 | Filter laporan satu baris dengan pilihan cepat di atas | B | T35 | Selesai |
| T37 | Detail transaksi disusun seperti struk | B | T36 | Selesai |
| T38 | Gerbang beranda dan laporan | C | T32, T33, T34, T35, T36, T37 | Siap |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Lingkup:

- T32 memperbaiki dua temuan Gerbang T31. Ditaruh di sini, bukan di papan Paket 4, supaya pemeriksaan ulangnya cukup sekali di T38. Kalau T38 lolos, T31 ikut ditutup.
- Rencana menyebut template loyalty di Paket 5, tetapi tidak ada satu pun poinnya yang menyentuh halaman member atau stamp. Jadi filenya tidak berubah.
- Selisih kas yang minus tetap kuning, karena artinya perlu ditinjau. Merah hanya untuk yang ditolak, dibatalkan, diblokir, atau saldo stamp minus.

Diagram per jam:

- Urutannya jam 0 sampai 23. Toko yang buka melewati tengah malam melihat jam dini hari di kiri, dan jam tutupnya tampil sebagai jam kosong.
- Jam kosong hanya diisi di antara penjualan pertama dan terakhir, bukan sejak jam buka toko, karena server tidak menyimpan jam buka.
- Angka tiap jam muncul saat batangnya disentuh, ditunjuk, atau difokus. Tanpa itu, yang tampil adalah jam paling ramai.
- Sheet `Per jam` di Excel ikut memuat jam kosong, supaya sama dengan layarnya.

Beranda dan laporan:

- Tanggal di bawah sapaan mengikuti waktu server (WIB). Angkanya tetap mengikuti zona waktu tiap outlet, seperti sekarang.
- Peringatan HP belum sync tidak diberi link ke halaman Device, karena manager tidak boleh membukanya.
- Ringkasan Void di laporan menampilkan nilainya dulu, lalu jumlah transaksinya di bawah.
- Tabel laporan ikut masuk kartu putih supaya sama dengan beranda.
- Pilihan cepat di halaman Transaksi menghapus isian no struk dan centang `Hanya yang perlu ditinjau`, sama seperti sekarang.

Detail transaksi:

- Diskon ditulis dengan tanda minus. Nilainya sama.
- Satu harapan di test lama berubah di T37, karena kolom Qty, Harga, dan Diskon memang dihapus.

## Catatan

- Isi T32–T37 sudah dicoba berurutan di salinan terpisah dengan perintah "Cara cek" di tiap kartu, dan suite penuh server lulus (262 test). Test baru di setiap kartu gagal di kode sebelumnya, kecuali T32: penolakan manager memang sudah benar dan baru sekarang dijaga test. Test T32 gagal begitu penjaganya dicabut.
- Setiap kartu diterapkan dengan `git apply` dari blok diff di kartunya, jadi kartu harus dikerjakan berurutan dan tidak disunting.
- Skrip di T38 sudah dijalankan di salinan yang sama. Semua angka uang di 15 halaman yang berubah dan di 12 sheet Excel sama dengan sebelumnya.
- Di 375 × 812 tanpa peringatan, sumbu diagram ada di 634 px, jadi terlihat tanpa menggulir. Kalau ada peringatan, diagramnya turun.
- Yang perlu dicek di HP asli: menyentuh batang diagram di Safari iPhone dan Chrome Android.
- Di browser lama tanpa dukungan `:has()`, label jam tidak berselang dan batang lain tidak memudar saat satu batang disentuh. Angkanya tetap terbaca.
- Di luar paket ini, sudah ada sebelumnya: kalau penyimpanan gagal saat menutup shift di app kasir, tombol `Tutup shift` tetap mati tanpa pesan sampai layarnya dibuka ulang (`_close` di `shift_pages.dart`).
- Di luar paket ini, sudah ada sebelumnya: contoh isian di kotak cari member terpotong di 375 px.
- T32–T36 selesai 26 Desember 2026, masing-masing lulus di percobaan pertama. Suite penuh server berturut-turut 255, 257, 259, 260, dan 262 test. Tampilannya baru diukur di salinan sebelum kartu dikerjakan; pengukuran pada kode yang sudah di-commit ada di T38.
