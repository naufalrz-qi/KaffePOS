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
| T39 | Beranda manager dijaga test supaya hanya memuat outletnya | A | T37 | Selesai |
| T40 | Versi app terlihat di beranda tanpa menggeser tabel | A | T39 | Selesai |
| T41 | Ringkasan tetap di dalam kartunya, dan label jam tidak berdempetan | B | T40 | Selesai |
| T42 | Tab laporan manager dan empat angka beranda dijaga test | A | T41 | Selesai |
| T43 | Tabel Device, diagram dengan mouse, omzet miliaran, dan referensi panjang tampil benar | A | T42 | Selesai |
| T38 | Gerbang beranda dan laporan | C | T32, T33, T34, T35, T36, T37, T39, T40, T41, T42, T43 | Selesai |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Lingkup:

- T32 memperbaiki dua temuan Gerbang T31. Ditaruh di sini, bukan di papan Paket 4, supaya pemeriksaan ulangnya cukup sekali di T38. T31 ditutup setelah keduanya terbukti beres di putaran pertama T38.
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

Perbaikan temuan T38 (T39–T41):

- Outlet dan versi app di tabel Device beranda pindah ke bawah nama device, bukan dihapus. Halaman Kelola Device tetap memakai tabel lengkap.
- Kalau diskon atau void terlalu panjang untuk satu baris, angka terakhir turun ke baris berikutnya. Ukuran hurufnya tidak dikecilkan.
- Label jam diselang kalau diagramnya paling lebar 480 px dan batangnya 13 atau lebih, di halaman mana pun.

Perbaikan temuan T38 putaran kedua (T42 dan T43):

- Judul kolom angka boleh turun baris di semua tabel dashboard. Angkanya tetap satu baris.
- Diagram per jam selalu menampilkan satu angka: pilihan keyboard kalau ada, kalau tidak batang yang ditunjuk mouse, kalau tidak batang yang terakhir disentuh.
- Omzet Rp100 miliar ke atas di layar 320 px di luar cakupan.
- Putaran ketiga T38 hanya mendalami T42 dan T43, sesuai pilihan pengguna. Semua perintahnya tetap dijalankan.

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
- T37 selesai 26 Desember 2026, lulus di percobaan pertama. Suite penuh server 262 test.
- Gerbang T38, putaran pertama, 26 Desember 2026: **belum lolos**. Semua perintah di kartu hasilnya sesuai (13 file, angka uang dan Excel sama, 44 halaman tanpa salah di 5 ukuran layar, 12 perusakan tertangkap, 262 test lulus), dan kedua temuan T31 beres. Percobaan di luar data contoh menemukan empat hal, semuanya sudah dibuktikan ulang di salinan:
  1. Pembatasan outlet manager di beranda sudah benar, tetapi tidak dijaga test. Kalau `q.sales_today(outlets)` atau `q.device_status(ids)` di `backend/reports/views.py` (`Beranda`) diganti jadi semua outlet, suite penuh tetap lulus. Sudah ada sebelum T32. Saran: kotak A, satu test dengan penjualan hari ini di dua outlet, ditambah shift lama dan HP telat di outlet lain.
  2. Ringkasan laporan keluar dari kartu putihnya kalau diskon dan void besar. Dengan diskon dan void Rp12.500.000, halaman melebar jadi 365 px di layar 320, 366 px di layar 360, dan 776 px di layar 768. Di 320 px sudah lewat 7 px dari kartu sejak Rp150.000. Baru, dari `.ringkas` di `_gaya.html` (T35) yang dipakai `laporan.html` (T36). Saran: kotak B.
  3. Label jam di diagram laporan berdempetan di layar 960–1024 px kalau penjualannya 24 jam (jarak 1,3–2,6 px), karena diagramnya ada di kartu setengah lebar dan label hanya diselang di bawah 768 px. Baru, gabungan T34 dan T36. Saran: kotak B.
  4. Tabel Device di beranda perlu digulir ke samping di layar 960–1280 px untuk melihat kolom Versi (butuh 521 px, tempatnya 393–504 px). Baru, dari T35. Saran: kotak A.
- Kartu perbaikan: temuan 1 di T39, temuan 4 di T40, temuan 2 dan 3 di T41. Skrip T38 ditambah data diskon dan void besar, dua ukuran layar (360 dan 1024 px), dan pemeriksaan untuk ketiga temuan tampilan. Di kode sebelum perbaikan, skrip baru itu menandai 37 pengukuran salah; sesudah perbaikan tidak ada.
- Di luar paket ini, sudah ada sebelumnya: `/audit/?dari=0001-01-01` menghasilkan error server (`OverflowError`). Hanya owner yang bisa membukanya.
- T39–T41 selesai 26 Desember 2026, masing-masing lulus di percobaan pertama. Suite penuh server berturut-turut 263, 264, dan 264 test.
- Gerbang T38, putaran kedua, 26 Desember 2026: **belum lolos**. Semua perintah di kartu hasilnya sesuai (14 file, 47 halaman tanpa salah di 7 ukuran layar, 16 perusakan tertangkap, 264 test lulus). Temuan 1, 2, dan 3 putaran pertama beres, temuan 4 belum tuntas. Percobaan di luar data contoh menemukan tiga hal, semuanya sudah dibuktikan ulang di salinan:
  1. Tabel Device di beranda masih lebih lebar 6–30 px dari kartunya di sekitar layar 960 px, dan angka Data menunggu yang tertutup. Judul `Data menunggu (saat sync terakhir)` tidak boleh turun baris, karena `.angka` memakai `white-space: nowrap`. Mulai 1024 px sudah muat. Dari T35, belum tuntas di T40, karena device di data contoh hanya bernama `HP`. Saran: kotak A.
  2. Diagram per jam menampilkan dua angka bertumpuk kalau satu batang diklik lalu mouse menunjuk batang lain. Yang terbaca jam yang lebih akhir, bisa jadi bukan yang ditunjuk. Fokus keyboard dan sentuhan benar. Baru, dari T34 (`:is(:hover, :focus)` di `_gaya.html`). Saran: kotak A.
  3. Tab Shift untuk manager sudah benar, tetapi batas outletnya tidak dijaga test (`q.shifts_between(form.outlet_ids, …)` di `backend/reports/views.py`). Sudah ada sebelum T32. Saran: kotak A.
- Hal kecil dari putaran kedua:
  - Omzet Rp10 miliar ke atas lewat batas isi kartu 5–13 px di layar 320–375 px, tetapi masih di dalam kartu putih.
  - Referensi pembayaran 40 karakter tanpa spasi membuat struk harus digeser. Di HP sudah ada sebelum T32, di 768 px baru sejak T37. Referensi 12 angka dan UUID muat.
  - Test beranda memakai satu penjualan, jadi omzet yang tertukar dengan rata-rata tidak ketahuan.
- Kartu perbaikan putaran kedua: temuan 3 dan test beranda di T42, temuan 1 dan 2 serta dua hal kecil tampilan di T43. Skrip T38 ditambah nama device yang wajar, omzet belasan miliar, referensi 56 karakter, serta klik, tunjuk, dan Tab di diagram.
- T42 dan T43 selesai 26 Desember 2026, masing-masing lulus di percobaan pertama. Suite penuh server 268 test.
- Gerbang T38, putaran ketiga (khusus T42 dan T43), 26 Desember 2026: **lolos**. 14 file, 49 halaman tanpa salah di 7 ukuran layar, angka uang dan Excel tidak berubah, 18 perusakan tertangkap, 268 test lulus. Tiga temuan dan tiga hal kecil putaran kedua beres.
- Empat batas yang diterima dari putaran ketiga, belum diperbaiki:
  1. Tabel Device di beranda masih perlu digeser di 960 px kalau nama device berisi satu kata sekitar 27 huruf atau lebih tanpa spasi. Nama panjang yang memakai spasi muat.
  2. Di layar 320 px dengan omzet belasan miliar, tabel Per outlet lebih lebar 20 px dari kartunya. Sebelum T32 28 px.
  3. Kolom Kas fisik di tab Shift belum dijaga test: menggantinya dengan Modal tidak membuat test gagal. Angkanya sekarang benar. Sudah ada sebelum T32.
  4. Aturan satu angka di diagram (T43) memakai CSS bersarang. Di browser yang belum mendukungnya, dua angka mungkin masih bertumpuk saat memakai mouse. Belum dicoba di browser lama.
- Belum dicek di HP asli, termasuk Safari iPhone.
