# Papan Tugas: Gudang (Paket 8)

Sumber rencana: `docs/RENCANA-STOK-KEUANGAN.md`, Paket 8. Papan sebelumnya: `docs/tugas/PAPAN-PAKET-1.md` sampai `docs/tugas/PAPAN-PAKET-7.md` (T01–T60).

| Kartu | Judul | Kotak | Bergantung pada | Status |
|---|---|---|---|---|
| T61 | Buku stok mengenal botol jadi dan catatan gudang | C | - | Selesai |
| T62 | Owner melihat stok botol di gudang dan tiap outlet | B | T61 | Selesai |
| T63 | Owner menyusun resep dan melihat perkiraan HPP | B | T62 | Selesai |
| T64 | Owner mencatat pembelian | C | T63 | Selesai |
| T65 | Owner mencatat racik dan mendapat HPP per botol | C | T64 | Selesai |
| T66 | Owner mencatat kirim ke outlet dan retur ke gudang | C | T65 | Selesai |
| T67 | Gerbang gudang | C | T61, T62, T63, T64, T65, T66, T68, T69, T70, T71, T72, T73 | Selesai |
| T68 | Baris yang sudah tidak ada di form tidak hilang diam-diam | C | T66 | Selesai |
| T69 | Form catatan selalu menjawab dengan pesan yang benar | C | T68 | Selesai |
| T70 | Nama yang panjang tidak mendorong angka stok keluar layar HP | A | T69 | Selesai |
| T71 | Angka yang terlalu besar ditolak di buku stok | C | T70 | Selesai |
| T72 | Resep yang sudah berubah tidak tertimpa form lama | C | T71 | Selesai |
| T73 | Nama pemasok dan outlet yang panjang tidak mendorong angka keluar layar HP | A | T72 | Selesai |
| T74 | Kolom nama tidak memotong angka di layar HP | A | T73 | Dikerjakan |

Status: Siap / Dikerjakan / Selesai / Macet

## Asumsi

Lingkup:

- Semua halaman di paket ini hanya untuk owner, karena memperlihatkan harga modal. Akses manager, hitung stok, barang rusak, dan stok minimum botol masuk Paket 9.
- Penjualan dari HP belum mengurangi stok botol. Itu Paket 9, jadi stok outlet baru benar-benar bisa dipakai setelahnya.
- Ringkasan hutang dan laporannya masuk Paket 11. Di sini pembelian yang belum dibayar hanya ditandai.
- Daftar catatan menampilkan 100 catatan terakhir.

Pembelian:

- Ongkos kirim tidak punya isian sendiri. Masukkan ke total harga barangnya, supaya ikut dihitung di HPP.
- Menu yang tidak punya resep, misalnya air mineral, bisa dibeli langsung sebagai botol jadi. Menu yang punya resep hanya bertambah lewat racik.
- `Sudah dibayar` berarti dibayar pada tanggal pembelian. Dibayar sebagian tidak didukung: isi tanggalnya setelah lunas.
- Tanggal catatan paling lama 90 hari yang lalu, dan tidak boleh besok.

Resep dan racik:

- Satu menu satu resep. Pilihan modifier (misalnya ukuran besar) belum mengubah takaran.
- HPP di halaman Resep adalah perkiraan dengan harga bahan sekarang. HPP sebenarnya muncul setelah racik dicatat, karena botol yang gagal ikut menaikkannya.
- Botol yang jadi minimal 1. Racik yang gagal seluruhnya dicatat sebagai barang rusak di Paket 9.
- Stok boleh minus, sesuai rencana, dan bertanda merah. Tetapi racik dan kirim ditolak kalau harga bahan atau botolnya belum pernah diketahui, karena HPP-nya akan terlalu kecil tanpa ada yang sadar.
- Retur dari outlet yang stoknya minus tetap bisa dicatat. Biasanya berarti kirimannya belum dicatat, padahal botolnya ada.
- Racik yang sudah dicatat tidak berubah kalau resepnya diubah. Racik memakai resep yang berlaku saat disimpan, bukan saat formnya dibuka. Catatannya menampilkan bahan yang benar-benar dipakai.
- Hanya resep yang menolak form lama, karena di sana baris yang tidak dikirim berarti dihapus. Form satu barang (nama, satuan, stok minimum, tanggal bayar) memakai yang terakhir disimpan. Tombol Hapus resep menghapus resep apa pun isinya saat itu. Simpan resep yang tertekan dua kali menulis dua baris audit log yang sama, dan resepnya tetap benar.
- Jumlah dan nilai satu barang dibatasi di bawah 10^12, yaitu satu juta ton atau Rp1 triliun.
- Bahan yang keluar dibulatkan ke satuan terdekat (g, ml, atau pcs). Takaran yang jauh lebih kecil dari resepnya bisa membulatkan bahan yang sedikit menjadi 0. Racik baru ditolak kalau seluruh biayanya menjadi Rp0.

Koreksi:

- Catatan tidak bisa diubah, hanya dibatalkan lalu dicatat ulang. Halaman catatan menjelaskan bahwa racik yang memakai pembelian salah harga perlu dibatalkan dan dicatat ulang juga.
- Stok awal boleh diisi ulang setelah dibatalkan, walaupun sebagian barangnya sudah terpakai. Ini menjawab pertanyaan dari T55.

Data:

- Botol jadi memakai tabel dan rumus yang sama dengan bahan, satu baris per menu dan lokasi. HPP botol bisa berbeda di tiap lokasi, karena mengikuti botol yang benar-benar dikirim ke sana.
- Kunci per usaha dipasang sekarang, bukan di Paket 9. Racik dan kirim mengubah beberapa barang sekaligus, dan dengan kunci per barang dua orang bisa saling menunggu.
- Catatan gudang tidak masuk audit log, karena catatannya sendiri sudah menyimpan pencatat dan waktunya. Yang masuk audit log: perubahan resep dan tanggal bayar.

## Catatan

- Kartu diterapkan dengan `git apply` dari blok diff di dalamnya, jadi harus berurutan.
- Perbaikan pencarian lewat ID (`backend/core/mssql/`, `backend/tests/test_database.py`, `backend/kaffepos/settings.py`, `docs/DESAIN-TEKNIS.md`) di-commit sebelum T61. T61 membutuhkannya, karena ikut mengubah `backend/tests/test_database.py`.
- Semua kartu sudah dicoba berurutan di salinan bersih yang memuat perbaikan itu, termasuk semua perintah T67: lebih dari 9.000 langkah acak cocok dengan pembanding, permintaan bersamaan tidak menggandakan atau menghilangkan stok, 33 halaman tanpa salah di 7 ukuran layar, 44 perusakan tertangkap, dan 404 test lulus.
- Percobaan itu menemukan tiga cacat yang sudah diperbaiki di dalam kartu: botol tidak bisa dibuka karena Django memakai penyaring bahan sebagai bawaan, catatan di hari yang sama tampil tidak menurut waktunya, dan tidak ada test yang menjaga agar menu nonaktif tidak bisa diracik.
- T64 dilengkapi saat dikerjakan (27 Desember 2026): halaman catatan memegang kunci usaha sebelum catatannya dibaca. Sebelumnya, tanggal bayar yang disimpan tepat saat catatannya dibatalkan orang lain tetap tercatat. Ditemukan pelaksana, dan sekarang ikut dicoba di T67.
- **Gerbang T67, putaran pertama (27 Desember 2026): belum lolos.** Semua perintah di kartu sesuai harapan (404 test, 44 perusakan, 4.657 langkah acak, permintaan bersamaan, 7 ukuran layar), dan hitungan stok serta HPP benar di semua percobaan. Pemeriksaan di luar skrip menemukan tiga pelanggaran di butir "isian salah ditolak dengan pesan jelas":
  - **A1 (C), paling penting:** isian untuk baris yang sudah tidak ada di form dibuang diam-diam, dan sisanya tetap tersimpan. Contoh: form pembelian berisi Kopi dan Susu, lalu Susu dinonaktifkan di tab lain sebelum Simpan ditekan. Hanya Kopi yang tercatat, tanpa peringatan. Terjadi juga di resep (bahannya hilang, HPP menjadi terlalu kecil), kirim, dan retur. Tempat: `backend/stock/forms.py`, `RowsForm.clean`.
  - **A2 (B):** isian `id` milik catatan usaha lain menghasilkan status 500. Tidak ada yang tersimpan atau terbuka, dan tidak terjadi di pemakaian biasa. Tempat: `backend/stock/views.py`, `DocCreate.form_valid`.
  - **A3 (B):** racik dengan angka sangat besar menghasilkan status 500, karena hasil kalinya melebihi kolom database. Contoh: resep 100.000 g untuk 1 botol, takaran 100.000 botol. Tidak ada yang tersimpan. Tempat: `backend/stock/forms.py`, `CookForm.clean`.
- Saran dari Gerbang T67, bukan pelanggaran:
  - **B1 (B):** retur seluruh sisa botol lalu Simpan tertekan dua kali menampilkan `Tidak ada botol yang bisa dipindahkan.`, seolah gagal, padahal returnya tercatat sekali dengan benar. Tempatnya sama dengan A2.
  - **B2 (B):** racik yang sangat kecil bisa menghasilkan HPP Rp0, karena semua bahannya dibulatkan menjadi 0. Sebaiknya ditolak.
  - **B3 (A):** di layar HP, nama menu yang sangat panjang tanpa spasi mendorong kolom angka di Stok botol keluar layar.
- A1, A2, A3, dan B1 sudah dibuktikan ulang di luar laporan Gerbang. Perintah `makemigrations` di blok 6 T67 sekarang memakai database `test_kaffepos`, sesuai larangan di kartunya sendiri.
- Perbaikannya (27 Desember 2026): A1 di T68; A2, A3, B1, dan B2 di T69; B3 di T70. Kerjakan T68, T69, T70, lalu ulangi T67. T70 juga membetulkan tombol pilihan menu di halaman Racik, yang melebarkan halaman kalau namanya sangat panjang. Itu baru terlihat setelah halaman uji Gerbang diberi menu seperti itu.
- **Gerbang T67, putaran kedua (27 Desember 2026): belum lolos.** Semua perintah di kartu sesuai harapan (414 test, 55 perusakan, 4.685 langkah acak), dan A1, A2, A3, B1, B2, B3 tidak muncul lagi dengan cara aslinya. Pencarian jalan lain menemukan satu pelanggaran:
  - **P1 (B):** angka sangat besar masih menghasilkan status 500 di dua tombol di luar form catatan: `Stok awal` dan `Batalkan catatan`. T69 hanya menangkapnya di `DocCreate.form_valid`. Contoh: stok minus sekitar 100 ton, lalu barang yang sama masuk seharga Rp100 miliar. Tidak ada yang tersimpan dan buku stok tetap cocok, tetapi owner melihat halaman galat. Tempat: `ItemStock.post` (isi dan batalkan stok awal) dan `DocDetail.post` di `backend/stock/views.py`. Akarnya satu, `_post` di `backend/stock/ledger.py`.
- Saran dari putaran kedua, bukan pelanggaran:
  - **S1 (C):** resep yang dibuka di dua tab bisa kehilangan bahan tanpa pesan. Contoh: Label ditambahkan di tab kedua, lalu tab pertama yang masih lama disimpan. Label hilang dari resep, dan HPP berikutnya terlalu kecil. Akibatnya sama dengan A1. Tempat: `RecipeEdit.form_valid` di `backend/stock/views.py`.
  - **S2 (A):** nama pemasok dan nama outlet yang sangat panjang tanpa spasi masih mendorong kolom angka keluar layar HP. Tempat: `pembelian_list.html` dan `kirim_list.html`, belum memakai kelas `barang`.
- P1 (kedua tombol) dan S1 sudah dibuktikan ulang di luar laporan Gerbang.
- Perbaikannya (27 Desember 2026): P1 di T71, S1 di T72, S2 di T73. Kerjakan T71, T72, T73, lalu ulangi T67, yang mendalami bagian itu saja. Gerbang juga mendapat percobaan baru, `test_ekstrem.py`, supaya jalan lain menuju status 500 tidak bergantung pada tebakan.
- **Gerbang T67, putaran ketiga (27 Desember 2026): lolos.** Semua perintah di kartu sesuai harapan (421 test, 66 perusakan, 4.618 langkah acak, tujuh ukuran layar). P1, S1, dan S2 tidak muncul lagi. Pemeriksaan dengan tangan menambah sekitar 12.700 kiriman isian aneh dan 16 halaman bernama ekstrem, tanpa status 500 dan tanpa halaman yang melebar. Dua saran tampilan, dikerjakan di T74:
  - **R1 (A):** efek samping T73. Kolom Botol di halaman Kirim terpotong di HP walaupun nama outletnya biasa, karena kolom namanya dipaksa selebar 8,5rem.
  - **R2 (A):** nama outlet yang sangat panjang tanpa spasi melebarkan judul kolomnya di halaman Botol.
- `ukur.mjs` di T67 sekarang juga memeriksa keduanya, dan sudah dibuktikan menandai gaya sebelum T74. Kalau T67 diulang sebelum Paket 9, T74 ikut diperiksa di sana.
- Untuk Paket 9: `ledger.issue` bisa melempar `ValidationError` kalau stoknya melewati `LIMIT`. Penjualan dari HP tidak boleh hilang karena itu, jadi sync harus menanganinya.
- Sebelum server beta diperbarui: jalankan `backend/tests/test_database.py` dengan ODBC Driver 18 dan SQL Server 2025, pakai database sementara. Perbaikan pencarian lewat ID baru dicoba dengan Driver 17 dan SQL Server 2022.
- Server beta belum berubah. Pembaruannya menunggu Gerbang lolos, backup, dan izin pemilik.
