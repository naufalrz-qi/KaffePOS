# Rencana: UI modern (dashboard ubin dan app kasir yang lebih sederhana)

## Tujuan

- **Owner dan manager** memakai dashboard di laptop dan HP. Masalahnya sekarang: boros tempat. Di layar 1280×900 beranda hanya memuat 4 angka, 1 diagram, dan 2 tabel kecil. Stok punya baris 8 tab di bawah menu atas, dan 11 halaman lain sembunyi di dropdown Kelola.
- **Kasir** memakai app di HP Android, sering dengan satu tangan. Masalahnya sekarang: 8 fungsi sembunyi di menu titik tiga, dan satu penjualan harus melewati keranjang dulu sebelum membayar.
- Alur utama sesudah rencana ini:
  - Dashboard: buka beranda, semua yang penting terlihat dalam satu layar, termasuk yang harus ditindak. Pindah halaman lewat menu di kiri.
  - App: ketuk menu, ketuk "Bayar Rp…", pilih nominal, Selesai. Fungsi lain ada di tab Riwayat dan Lainnya.

## Scope

**Wajib**
- Font Plus Jakarta Sans di dashboard dan app.
- Dashboard: menu di kiri, tampilan lebih rapat, beranda berbentuk ubin terpisah, ubin "Perlu ditindak".
- App: tab bawah Jualan / Riwayat / Lainnya, ubin produk 2 kolom yang lebih ringkas, tombol Bayar langsung ke layar Bayar.

**Nanti**: tema gelap, ubin yang bisa digeser atau diatur sendiri, tata letak khusus tablet, tombol − dan + di layar jualan.

**Tidak**: hitungan uang, stok, dan stamp; sync; API; skema database server dan HP; hak akses; isi struk cetak; halaman kartu member pelanggan (`loyalty`, domain kartu).

## Keputusan

### Pilihan pengguna (28 Des 2026)

1. Dashboard: ubin **terpisah** (putih di latar abu, omzet di ubin biru), bukan ubin menyatu.
2. Layar jualan: **ubin 2 kolom**, bukan daftar.
3. Tombol Bayar **langsung ke layar Bayar**. Pesanan, member, dan diskon diubah dari layar Bayar.
4. Font **Plus Jakarta Sans**, boleh diunduh dari repo resmi google/fonts.

### Aturan yang tidak boleh dilanggar

- PRD K-06: menu tanpa opsi wajib masuk keranjang dengan 1 ketukan.
- PRD K-11: transaksi tersimpan di HP dulu, baru layar Berhasil muncul.
- PRD K-24: stamp reward dipotong **sebelum** pelanggan membayar.
- PRD K-27: Online/Offline, jumlah data menunggu, dan jam sync terakhir selalu terlihat. Di app berarti di ketiga tab.
- PRD §12: sasaran ketuk minimal 48 dp, tombol utama 56 dp, HP Android 8 dengan RAM 2 GB.
- Kontras teks minimal 4,5:1, dan bentuk diagram minimal 3:1.
- Tanpa dependency baru, tanpa file dari domain lain, tanpa JavaScript baru di dashboard.
- Isi halaman yang hanya untuk owner tetap hanya untuk owner. Manager hanya melihat outletnya.

### Font

- Sumber: `https://raw.githubusercontent.com/google/fonts/8b11abe44fd77de37dc0b451d782c2b21335d684/ofl/plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf`, 176.288 byte, SHA-256 `89b3fb38aa0d275d7a731d0d817a4f1622b316b4d7fbdedcf02ee9099ff68bc8`.
- Lisensi: `OFL.txt` di folder yang sama, 4.402 byte, SHA-256 `995c7199cab65954f545996326755daee7b63cc6b42b06c13da1f9502ab08a99`.
- Satu file memuat semua ketebalan. Sudah diuji: Flutter 3.50 memilih ketebalan dari `FontWeight` tanpa `fontVariations`, dan angkanya selebar sama dengan `tabularFigures`. Karakter `· × – − … →` tersedia.
- Struk di layar (`ReceiptPaper`) tetap memakai huruf monospace.

### Warna dashboard

Tetap memakai warna sekarang, kecuali:

| Untuk | Nilai |
|---|---|
| Latar halaman | `#edf1f5` (ganti `#f1f5f9`) |
| Ubin omzet | latar `#0369a1`, angka `#fff`, teks kecil `#cfe6f4` |
| Batang di ubin omzet | `#8ccbec`, jam paling ramai `#fbbf24` |
| Batang di ubin putih | `#0369a1` |
| Metode bayar | QRIS `#0369a1`, Tunai `#3b9bcb`, E-wallet `#d97706`, Transfer `#64748b` |
| Ikon "Perlu ditindak" | latar `#fef3c7`, garis `#78350f` |

Warna metode mengikuti metodenya, bukan urutannya, jadi tidak berganti dari hari ke hari.

### Ukuran dashboard

- Mulai lebar 60rem (960 px): huruf isi 14 px. Di bawahnya tetap 16 px supaya nyaman di HP dan iPhone tidak membesarkan halaman saat isian diketuk.
- `small` dan judul kolom tabel: `max(.875rem, 13px)`.
- Judul halaman (`h2`): 20 px tebal 700. Judul ubin (`h4`): 13 px tebal 600 warna `#475569`; di HP 14 px.
- Ubin (`article`): radius 14 px, padding 16px 18px, jarak antar ubin 10 px.
- Sel tabel: padding 8px 12px, jadi satu baris sekitar 38 px. Di HP tetap 12px.
- Tombol dan isian: radius 10 px. Tinggi minimal 40 px di layar lebar, 48 px di HP.
- Isi halaman: mengisi seluruh lebar di sebelah menu (sebelumnya dibatasi 1320 px; di layar 1920 px sisi kanannya kosong). Beranda juga mengisi tinggi layar kalau sudah ada penjualan. Form tetap maksimal 640 px.

### Menu dashboard

- Lebar ≥60rem: `<aside class="samping">` selebar 196 px di kiri, `position: sticky; top: 0; height: 100vh; overflow-y: auto`. Isinya dari atas: ikon dan nama Arunika Kaffe, menu, lalu nama pengguna dan tombol Keluar di paling bawah.
- Menu utama: Beranda, Transaksi, Laporan, Stok, Keuangan (owner), Kelola (owner). Tiap baris 38 px, berikon 20 px, radius 9 px. Yang aktif berlatar putih.
- Halaman anak tampil menjorok di bawah menu yang sedang dibuka: Stok 8 anak (manager 2), Keuangan 6 anak, Laporan 4 anak. Baris tab di atas isi halaman hilang di layar lebar.
- Kelola adalah `<details>` berisi tiga kelompok seperti sekarang (Katalog, Orang, Toko). Terbuka sendiri kalau halamannya sedang dibuka.
- Lebar <60rem: header atas dengan tombol Menu seperti sekarang. Baris tab anak tetap ada di atas isi halaman, satu baris yang bisa digeser mendatar.
- Penanda: halaman yang dibuka `aria-current="page"`. Kalau halaman itu punya anak, induknya `aria-current="true"` dan anaknya `aria-current="page"`.

### Beranda dashboard

Grid 12 kolom di lebar ≥60rem, dengan urutan HTML seperti ini:

```
┌───────────────────────────────┬───────┬───────┐
│ Omzet hari ini   Paling ramai │ Trans-│ Item  │
│ Rp1.294.000      13:00 Rp270… │ aksi  │terjual│
│                               ├───────┴───────┤
│ ▂ ▆ ▅ ▂ ▃ ▄ █   ▆ ▂ ▃         │ Perlu ditindak│
├───────────────┬───────────────┼───────────────┤
│ Produk        │ Per outlet    │ Metode bayar  │
│ terlaris      │ HP kasir      │ Rata-rata     │
└───────────────┴───────────────┴───────────────┘
```

Omzet 8 kolom dan 2 baris, Transaksi 2, Item 2, Perlu ditindak 4, lalu tiga ubin masing-masing 4 kolom. Di HP satu kolom, dengan Transaksi dan Item berdampingan.

### Ubin "Perlu ditindak"

Menggantikan kotak kuning untuk shift dan HP. Isinya, dengan urutan tetap, hanya yang jumlahnya lebih dari 0:

| Jenis | Judul | Keterangan | Tautan | Untuk |
|---|---|---|---|---|
| `shift` | `Shift Andi terbuka lebih dari 24 jam` | nama outlet | tidak ada | semua |
| `hp` | `HP Kasir 1 belum sync lebih dari 24 jam` | `Gerobak Sudirman, ada 3 data menunggu saat sync terakhir` | tidak ada | semua |
| `kas` | `2 kas keluar belum dipilih jenisnya` | `Rp85.000 bulan ini belum dihitung di laba rugi` | `kas_keluar?dari=<tgl 1>&sampai=<hari ini>&belum=on` | owner |
| `stok` | `3 menu menipis` | nama tempatnya, dipisah koma, gudang terakhir | `botol_list` | semua |
| `bahan` | `2 bahan menipis` | `Di bawah stok minimum` | `bahan_list` | owner |

- Menu menipis = menu aktif yang pakai stok dan punya `Item` dengan `qty < min_qty` di outlet aktif yang boleh dilihat pengguna. Untuk owner ditambah gudang (`outlet=None`). Satu menu dihitung sekali walau menipis di dua tempat. Stok minus otomatis ikut, karena `min_qty` tidak pernah di bawah 0.
- Kalau kosong: `Tidak ada. Semua beres.`
- Peringatan reward kosong di `base.html` tidak berubah.

### App: kerangka

- Tab bawah (`NavigationBar`, tinggi 60) muncul sesudah shift dibuka: **Jualan** (`Icons.storefront_outlined`), **Riwayat** (`Icons.receipt_long`), **Lainnya** (`Icons.more_horiz`). Labelnya selalu tampil.
- Ada data yang ditolak server → lencana merah berisi jumlahnya di ikon Lainnya.
- Header ketiga tab sama bentuknya, tinggi 60: judul (16 tebal 600) dan `BarisSync` di bawahnya. Ketuk = sync sekarang. Judulnya: nama outlet di Jualan, `Riwayat`, dan `Lainnya`.
- Tombol kembali Android di Riwayat atau Lainnya → pindah ke Jualan. Di Jualan perilakunya seperti sekarang.
- Pindah tab tidak menghapus keranjang, kategori, atau pencarian.

### App: layar Jualan

- Ubin putih tanpa garis, radius 12. Nama di atas, di bawahnya harga di kiri dan sisa di kanan. Harga ditulis tanpa Rp (`18.000`).
- Sisa: lebih dari 0 `Sisa 7`; 0 `Habis`; di bawah 0 `Minus 2`. Habis dan Minus berwarna `Warna.diBahaya`, dan menunya tetap bisa dijual.
- Ubin yang sudah dipilih: tetap putih, garis `Warna.aksen` 2 dp, lencana jumlah di kanan atas.
- Kategori: teks dengan garis bawah `Warna.aksen` 3 dp di yang aktif, tinggi baris 48, bisa digeser mendatar. Bukan chip.
- Bar bawah: tinggi 56, `3 item` di kiri dan `Bayar Rp51.000` di kanan. Ketuk membuka layar Bayar.
- Target: 10 produk tetap terlihat utuh di 360×760 saat bar dan tab bawah tampil. Hitungannya: 760 − 60 (header) − 48 (kategori) − 68 (bar: 4 + 56 + 8) − 60 (tab) = 524 dp, sedangkan 5 baris butuh 5×96 + 4×8 + 4 = 516 dp.

### App: tab Lainnya

Daftar berkelompok, tiap baris minimal 60 dp: ikon, judul, satu baris penjelasan.

| Kelompok | Judul | Penjelasan | Tampil kalau |
|---|---|---|---|
| Uang dan shift | Kas masuk / keluar | `Ambil atau tambah uang di laci` | selalu |
| | Tutup shift | `Hitung uang dan botol`; tanpa menu berstok: `Hitung uang di laci` | selalu |
| Barang dan pelanggan | Barang rusak | `Tumpah, basi, atau pecah` | `state.stockedProducts` tidak kosong |
| | Member | `Cari, daftar, dan QR kartu` | `state.stampRule` tidak null |
| HP ini | Printer | nama printer; belum ada: `Belum dipilih` | selalu |
| | Masalah sync | `Tidak ada masalah`; ada: `3 data ditolak server` (warna `Warna.diBahaya`) | selalu |
| | Ganti staf | `Keluar dari akun Andi` | selalu |

- Kelompok tanpa isi tidak ditampilkan.
- Ganti staf saat keranjang berisi minta konfirmasi dulu, karena keranjangnya ikut terhapus: judul `Ganti staf?`, isi `Pesanan yang belum dibayar akan dihapus.` Keranjang kosong: langsung keluar seperti sekarang.

### App: layar Bayar dan Pesanan

Urutan isi layar Bayar dari atas:

1. Total, ukuran 40, rata kiri.
2. Kartu dua baris:
   - **Pesanan**: judul `3 item`, penjelasan `2 Es Kopi Susu, 1 Americano` (satu baris, dipotong `…`), kanan `Ubah`. Membuka layar Pesanan.
   - **Member**, hanya kalau `state.stampRule` tidak null. Belum ada member: judul `Tambah member`, membuka `MemberPage`. Sudah ada: judul `member.label`, penjelasan `+2 stamp` atau `Kartu diblokir: tidak dapat stamp`, ditambah `, bisa tukar reward` kalau `member.rewards > 0` dan belum ada reward. Membuka layar Pesanan.
3. Metode bayar: satu baris pilihan teks (`paymentLabels`), tinggi 48, latar `Warna.garis`, yang aktif putih.
4. Tunai: nominal cepat 3 kolom setinggi 56, lalu isian `Uang diterima`. Selain tunai: isinya seperti sekarang.
5. Menempel di bawah: Kembalian dan tombol Selesai / Sudah dibayar, seperti sekarang.

Aturannya:

- `CartPage` tetap memakai nama class itu. Judul layarnya menjadi `Pesanan`. Isinya sama, dan tombol bawah `Bayar Rp…` **kembali** ke layar Bayar, bukan membuka layar baru.
- Pesanan menjadi kosong: layar Pesanan menampilkan `EmptyState(Icons.shopping_bag_outlined, 'Pesanan kosong')` dan tombol `Pilih menu` yang kembali ke layar pertama. Kalau kasir kembali dengan tombol Android, layar Bayar ikut menutup diri. Pesanan kosong tidak pernah bisa dibayar.
- Total berubah sesudah kembali dari Pesanan atau Member: isian uang diterima dikosongkan, supaya kembalian tidak dihitung dari total lama.
- **Reward.** Selama `cart.reward` ada dan belum dipotong di layar Bayar ini, metode bayar dan uang diterima disembunyikan, dan tombol bawah menjadi `Potong stamp` (`Icons.redeem`). Tombol itu memanggil `state.redeemReward()` lewat `withProgress`. Gagal: tampilkan pesannya, tombol tetap `Potong stamp`. Berhasil: layar Bayar biasa muncul.
- "Sudah dipotong" dicatat dengan menyimpan objek `CartLine` reward-nya (`CartLine? _rewardTerpotong`) dan dibandingkan memakai `identical`. Reward diganti atau dihapus otomatis berarti belum dipotong. Jangan pakai `bool`.
- `redeemReward()` tidak dipanggil dari tempat lain. Pengembalian stamp untuk transaksi yang batal tidak berubah.
- Layar Bayar **tidak** mendengarkan perubahan `cart`. `checkout()` mengosongkan keranjang sebelum layar Berhasil muncul, jadi totalnya akan berkedip menjadi Rp0. Cukup `setState` sesudah kembali dari layar lain dan sesudah potong stamp.

### Asumsi

- Palet app tidak berubah, hanya cara memakainya.
- Batang di ubin omzet dibuat lebih terang dari gambar contoh, karena warna contohnya hanya 2,3:1 terhadap latarnya.
- Baris Member ikut ditaruh di layar Bayar, supaya kasir tidak lupa menawarkannya sesudah layar keranjang dilewati.
- Halaman lain di app (login, buka dan tutup shift, member, printer, berhasil) hanya ikut font dan tema.
- Versi app menjadi `1.2.0+4`. Memasang ke server dan menerbitkan APK bukan bagian rencana ini, dan butuh izin pengguna.

### Cara menjalankan

- Test server: `cd backend && .venv/Scripts/python.exe -m pytest <file> -q 2>&1 | tail -5`. Dua pytest bersamaan butuh `DB_NAME` berbeda, misalnya `DB_NAME=kaffepos_ui2`. Jangan menyentuh database `test_*` lain di SQL Server.
- Test app: `cd mobile && flutter test <file> 2>&1 | tail -5`.
- Tugas 2–5 (server) dan 6–8 (app) tidak memakai file yang sama, jadi boleh berjalan bersamaan.

## Tugas

- [x] 1. Font terpasang di server dan app
  - Porsi: mudah
  - Butuh: -
  - File: `backend/dashboard/plus-jakarta-sans.ttf`, `backend/dashboard/OFL.txt`, `backend/dashboard/views.py`, `backend/dashboard/urls.py`, `backend/dashboard/templates/dashboard/_gaya.html`, `backend/tests/test_dashboard_tampilan.py`, `mobile/assets/huruf/PlusJakartaSans.ttf`, `mobile/assets/huruf/OFL.txt`, `mobile/pubspec.yaml`, `mobile/lib/ui/theme.dart`, `mobile/test/fixtures.dart`, `mobile/test/tampilan_test.dart`, `mobile/test/bottles_test.dart`
  - Detail:
    - Unduh kedua file dari alamat di bagian Font. Cocokkan SHA-256-nya. Berbeda: berhenti dan laporkan.
    - Server: view `huruf` meniru `pico` (decorator dan cache sama, tanpa login), `content_type="font/ttf"`, alamat `path("plus-jakarta-sans-1.ttf", views.huruf, name="huruf")`.
    - `_gaya.html`: `@font-face { font-family: "Plus Jakarta Sans"; src: url("{% url 'huruf' %}") format("truetype"); font-weight: 200 800; font-display: swap }` dan `--pico-font-family: "Plus Jakarta Sans", system-ui, sans-serif`.
    - Test baru `test_huruf_dari_server_sendiri`: 200 tanpa login, `font/ttf`, `max-age=31536000`, dan SHA-256 isinya cocok.
    - App: daftarkan `family: PlusJakartaSans` di `pubspec.yaml` dengan satu asset dan tanpa `weight`. Di `kasirTheme()` isi `ThemeData(fontFamily: 'PlusJakartaSans')`.
    - `muatRoboto` diganti `muatHuruf`: memuat `assets/huruf/PlusJakartaSans.ttf` ke `FontLoader('PlusJakartaSans')`. Test yang membaca file di dalam `testWidgets` tidak akan selesai, jadi tetap panggil lewat `setUpAll`.
  - Cek: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py -q 2>&1 | tail -5` → semua lulus. `cd mobile && flutter test test/tampilan_test.dart test/theme_test.dart test/bottles_test.dart 2>&1 | tail -5` → `All tests passed!`

- [x] 2. Data untuk ubin beranda: yang perlu ditindak dan panjang batang
  - Porsi: besar
  - Butuh: -
  - File: `backend/reports/tindak.py` (baru), `backend/reports/queries.py`, `backend/reports/views.py`, `backend/tests/test_tindak.py` (baru), `backend/tests/test_reports_queries.py`
  - Detail:
    - `reports/tindak.py`: `perlu_ditindak(user, outlets, devices)` mengembalikan list dict `{"jenis", "judul", "ket", "url"}` sesuai tabel di Keputusan. `url` berisi `None` kalau tidak ada tautan. Shift dari `q.stale_shifts(ids)`, HP dari `devices` yang `telat`.
    - Kas keluar: `CashMovement` dengan `direction=OUT`, `purpose=""`, `shift__outlet__in=ids`, `shift__business_date` dari tanggal 1 bulan ini sampai `timezone.localdate()`. Hitung jumlah dan total dalam satu query.
    - `kas` dan `bahan` hanya untuk `user.role == User.Role.OWNER`. Stok gudang juga hanya dihitung untuk owner.
    - `queries.py`: fungsi `with_share(rows, key)` menambah `persen` (0–100, dibulatkan, 0 kalau nilai terbesarnya 0) dan mengembalikan `rows`. `by_hour` memakainya. `by_method` menambah kunci `kode` berisi `r["method"]`.
    - View `Beranda`: kirim `tindak`, `per_outlet` dan `terlaris` yang sudah lewat `with_share` (`omzet` untuk outlet, `qty` untuk terlaris). Hapus `hp_telat` dan `shift_lama` baru di tugas 4, supaya template lama tetap jalan.
    - `stock/views.py` dan `finance/queries.py` mengimpor dari `reports`. Di `tindak.py` impor hanya model (`stock.models`, `sales.models`) dan `reports.queries`, supaya tidak melingkar.
    - Test: owner melihat kelima jenis dengan teks persis; manager hanya melihat outletnya, tanpa `kas`, `bahan`, dan stok gudang; menu nonaktif, menu tanpa stok, dan outlet nonaktif tidak dihitung; menu yang menipis di dua outlet dihitung 1; stok minus ikut dihitung; kas keluar bulan lalu dan yang jenisnya sudah dipilih tidak ikut; tautan kas keluar membuka daftar dengan jumlah baris yang sama; usaha lain tidak terlihat.
  - Cek: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_tindak.py tests/test_reports_queries.py tests/test_reports_views.py -q 2>&1 | tail -5` → semua lulus

- [x] 3. Kerangka dashboard: menu kiri, warna, dan ukuran yang lebih rapat
  - Porsi: besar
  - Butuh: 1
  - File: `backend/dashboard/templates/dashboard/base.html`, `_menu.html`, `_gaya.html`, `_bagian.html` (baru), `backend/stock/templates/stock/base.html`, `backend/finance/templates/finance/base.html`, `backend/reports/templates/reports/laporan.html`, `backend/finance/views.py`, `backend/reports/views.py`, `backend/tests/test_dashboard_tampilan.py`
  - Detail:
    - `_bagian.html` menulis daftar tautan anak dari `view.visible_tabs`, dengan `aria-current="page"` kalau `alamat == view.tab`, dan menambahkan `?{{ query }}` kalau `query` ada. Dipakai dua kali: di `<div class="anak">` di bawah menu aktif, dan di `<nav class="bagian" aria-label="Halaman lain di bagian ini">` di atas isi halaman. `.bagian` disembunyikan mulai 60rem, `.sempit .anak` selalu disembunyikan.
    - `FinancePage` dan `Laporan` mendapat property `visible_tabs`. `StockPage.visible_tabs` sudah ada, dan aturan hak aksesnya tidak diubah.
    - `base.html`: `<aside class="samping">` dan `<header class="atas">` sama-sama memakai `_menu.html`, dan CSS menampilkan salah satu. Parameter `terbuka` dihapus. Nama pengguna tetap `<small class="nama">`. Halaman login tanpa menu tidak berubah susunannya.
    - `_menu.html`: enam ikon SVG `viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"`, dengan `path d`:
      - Beranda `M3 9.5 10 4l7 5.5V16a1 1 0 0 1-1 1h-4v-4H8v4H4a1 1 0 0 1-1-1z`
      - Transaksi `M5 3h10v14l-2.5-1.5L10 17l-2.5-1.5L5 17zM8 7h4M8 10h4`
      - Laporan `M4 16V9M10 16V4M16 16v-5`
      - Stok `M8 3h4v3l1.5 2.5V16a1 1 0 0 1-1 1h-5a1 1 0 0 1-1-1V8.5L8 6zM6.5 11h7`
      - Keuangan `M3 6h14v9H3zM10 8.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4M3 6l9-3v3`
      - Kelola `M4 6h7M15 6h1M4 14h1M9 14h7M13 4v4M7 12v4`
    - `_gaya.html`: terapkan bagian Warna, Ukuran, dan Menu di Keputusan. Hapus aturan yang tidak terpakai lagi (`.lebar`, `.kelola` posisi absolut, `summary::before` untuk layar lebar). Jangan menambah `!important`. Fokus keyboard, `prefers-reduced-motion`, dan tabel yang bisa digulir tetap ada.
    - Test menu diubah: halaman tanpa anak → `page` = `[label, label]`. Halaman dengan anak → `true` = `[label, label]` dan `page` = nama anaknya, dua kali. Halaman Kelola → `page` = `[label, label]` dan `<details … open>` dua kali. Tambah test: manager tidak melihat Keuangan dan Kelola, dan anak Stok-nya hanya `Stok sekarang` serta `Hitung dan rusak`.
    - Periksa hasilnya sebagai gambar di lebar 1280, 1024, 768, dan 390 px (misalnya HTML dari test client lalu Edge headless; untuk 390 px pakai `<iframe width=390>` karena jendela Edge tidak bisa sekecil itu). Simpan gambarnya di luar repo. Halaman yang dilihat: stok sekarang, laba rugi, laporan, produk, form ubah produk, login.
  - Cek: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py tests/test_stock_pages.py tests/test_finance.py tests/test_dashboard_auth.py -q 2>&1 | tail -5` → semua lulus. Di 390 px tidak ada halaman yang bisa digeser mendatar, kecuali tabel dan baris tab.

- [x] 4. Beranda berbentuk ubin
  - Porsi: sedang
  - Butuh: 2, 3
  - File: `backend/reports/templates/reports/beranda.html`, `backend/dashboard/templates/dashboard/_gaya.html`, `backend/reports/views.py`, `backend/tests/test_dashboard_tampilan.py`, `backend/tests/test_reports_views.py`
  - Detail:
    - Susunan mengikuti gambar di Keputusan. Pembungkusnya `<div class="ubin">` dan tiap ubin `<article>`. Ubin omzet `<article class="omzet">`.
    - Judul halaman `Beranda`, di kanannya tanggal. Kalimat `Angka mencakup data sampai sync terakhir tiap HP.` pindah ke bawah ubin.
    - Angka tetap `<dl><div><dt>…</dt><dd>…</dd></div></dl>` dengan urutan dan label: `Omzet hari ini`, `Transaksi`, `Item terjual`, `Rata-rata per transaksi`.
    - Diagram tetap `reports/_per_jam.html` dan tidak diubah isinya. Di dalam `.omzet` warnanya ditimpa lewat CSS, termasuk latar `.nilai` yang sekarang putih. Jam paling ramai: `li:has(.batang[style="--persen: 100"]) .batang` berwarna `#fbbf24`.
    - Produk terlaris dan Per outlet: baris nama dan angka, dengan batang 4 px di bawahnya memakai `style="--isi: {{ r.persen }}"`. Jangan memakai nama `--persen`, karena test diagram menghitungnya. Per outlet menulis jumlah transaksi sebagai `<small>`.
    - HP kasir: nama, `<small>outlet · versi 1.2.0</small>`, dan sync terakhir di kanan. Hari ini `H:i`, selain itu `d/m H:i`, belum pernah `Belum pernah`. Data menunggu lebih dari 0 ditulis `3 menunggu`.
    - Metode bayar: satu batang bertumpuk setinggi 10 px dengan jarak 2 px, lalu daftar metode dengan kotak warna dan jumlah rupiah. Class warnanya `m-{{ r.kode|lower }}`.
    - Perlu ditindak: daftar dari `tindak`. Yang punya `url` menjadi tautan untuk seluruh barisnya, minimal 48 px di HP. Ikon `stok` dan `bahan` memakai ikon Stok, `kas` memakai ikon Keuangan, `shift` dan `hp` memakai `M10 6v4l2.5 1.5M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14`.
    - Ubin tanpa data tetap tampil dengan tulisan `Belum ada data.`
    - Hapus `hp_telat` dan `shift_lama` dari view. Test lama yang memeriksa `class="peringatan"`, `<td>HP Kasir…`, dan label `Rata-rata` diubah ke bentuk baru, dan yang diperiksa tetap sama.
    - Periksa gambar di 1280×800, 1024, dan 390 px, dengan data dan tanpa data. Di 1280×800 semua ubin terlihat tanpa menggulir untuk 2 outlet dan 2 HP.
  - Cek: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py tests/test_tindak.py tests/test_dashboard_member.py -q 2>&1 | tail -5` → semua lulus

- [x] 5. Halaman dashboard lain rapi dengan gaya baru
  - Porsi: sedang
  - Butuh: 4
  - File: `backend/dashboard/templates/dashboard/_gaya.html`, `list.html`, `form.html`, `device_detail.html`, `login.html`, `backend/reports/templates/reports/*.html`, `backend/stock/templates/stock/*.html`, `backend/finance/templates/finance/*.html`
  - Detail:
    - Hanya susunan dan gaya. Teks, kolom, angka, tautan, dan nama isian tidak berubah.
    - Laporan, laporan stok, laba rugi, dan arus kas: ringkasan angka (`.ringkas`) menjadi satu ubin dengan angka pertama 28 px, dan tabelnya memakai `.dua` berjarak 10 px.
    - Daftar (`list.html` dan daftar stok): judul di kiri, tombol tambah di kanan dalam satu baris, lalu tabel dalam satu ubin.
    - Filter (`_filter.html`): satu baris di layar ≥60rem. Pilihan cepat tetap menandai yang aktif.
    - Form: satu ubin selebar maksimal 640 px, dengan tombol simpan di kiri bawah.
    - Login: ubin 400 px di tengah layar.
    - Perbaiki lewat aturan umum di `_gaya.html` dulu. Ubah template hanya kalau CSS saja tidak cukup.
    - Periksa gambar tiap halaman di menu, di 1280 dan 390 px, dengan data. Yang dicari: teks terpotong, angka turun baris, tombol lebih kecil dari 48 px di HP, dan dua jarak berbeda untuk hal yang sama.
  - Cek: `cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_dashboard_crud.py tests/test_stock_pages.py tests/test_stock_reports.py tests/test_cashflow.py tests/test_transaksi.py -q 2>&1 | tail -5` → semua lulus tanpa mengubah test

- [x] 6. App: layar Jualan yang lebih ringkas
  - Porsi: sedang
  - Butuh: 1
  - File: `mobile/lib/ui/pos_page.dart`, `mobile/lib/ui/theme.dart`, `mobile/test/pages_test.dart`, `mobile/test/gerak_test.dart`, `mobile/test/theme_test.dart`
  - Detail:
    - Ubin, kategori, dan bar bawah sesuai bagian "App: layar Jualan". Menu titik tiga dan tujuan bar belum diubah di tugas ini.
    - `_tinggiHeader` menjadi 60. Bar: `EdgeInsets.fromLTRB(12, 4, 12, 8)` dan tinggi isi 56. Teks `3 item` dan `Bayar Rp51.000` adalah dua `Text` terpisah. Ikon member tetap ada, ikon tas dan panah dihapus.
    - Harga dan sisa: `Row` dengan dua `Text` di dalam `FittedBox(scaleDown)` selebar ubin, dan `ribuan()` untuk harga. Kalau menu punya tombol opsi, sisakan 28 dp di kanan.
    - Kategori: `InkWell` setinggi 48 dengan `Semantics(button: true, selected: …)`.
    - Test: `Sisa 2` tidak merah, `Habis` dan `Minus 1` merah, itemnya tetap masuk keranjang. Tinggi bar di `gerak_test.dart` menjadi `greaterThanOrEqualTo(68)`. Di `theme_test.dart` hapus pasangan `bahaya di aksen lembut` dan tambah `bahaya di permukaan`.
  - Cek: `cd mobile && flutter test test/pages_test.dart test/gerak_test.dart test/theme_test.dart test/tampilan_test.dart 2>&1 | tail -5` → `All tests passed!`. `flutter analyze 2>&1 | tail -3` → `No issues found!`

- [x] 7. App: tab bawah dan halaman Lainnya
  - Porsi: sedang
  - Butuh: 6
  - File: `mobile/lib/ui/rangka.dart` (baru), `mobile/lib/ui/lainnya_page.dart` (baru), `mobile/lib/ui/app.dart`, `mobile/lib/ui/pos_page.dart`, `mobile/lib/ui/history_page.dart`, `mobile/lib/ui/sync_status.dart`, `mobile/lib/ui/theme.dart`, `mobile/test/rangka_test.dart` (baru), `mobile/test/bottles_test.dart`, `mobile/test/pages_test.dart`, `mobile/test/sync_status_test.dart`, `mobile/test/tampilan_test.dart`
  - Detail:
    - `Rangka(state)` menggantikan `PosPage(state)` di `app.dart`. Isinya `Scaffold` dengan `NavigationBar`, dan `IndexedStack` berisi `PosPage`, lalu `HistoryPage` dan `LainnyaPage` yang hanya dibuat saat tabnya aktif (selain itu `SizedBox.shrink()`), supaya riwayat tidak dibaca ulang dari database selama tidak terlihat.
    - Pindah tab menutup keyboard: `FocusManager.instance.primaryFocus?.unfocus()`.
    - `PopScope(canPop: tab == 0)`; kalau tidak bisa keluar, pindah ke tab 0.
    - Header bersama `AppBar headerTab(BuildContext context, AppState state, String judul, {List<Widget> actions = const []})` di `sync_status.dart`, diambil dari `PosPage._header`. `PosPage` memakai `state.snapshot!.outlet.name`.
    - `PeringatanSync(state)` juga tampil di atas isi tab Riwayat dan Lainnya.
    - `PopupMenuButton` dan `_menuItems` dihapus dari `PosPage`. Isinya pindah ke `LainnyaPage` sesuai tabel di Keputusan.
    - Kalimat `Lihat menu Masalah sync.` menjadi `Lihat Masalah sync di tab Lainnya.`
    - Tema: `NavigationBarThemeData(height: 60, backgroundColor: Warna.permukaan, indicatorColor: Warna.aksenLembut, elevation: 0)`, label 14, ikon dan label aktif `Warna.aksen`.
    - Test baru: tiga tab membuka halaman yang benar; status sync terlihat di ketiganya; keranjang dan kategori tetap sesudah bolak-balik tab; tombol kembali di Riwayat menuju Jualan; lencana muncul saat `rejectedCount` 2; Ganti staf dengan keranjang berisi bertanya dulu, dan Batal tidak menghapus apa pun; Barang rusak dan Member hilang kalau syaratnya tidak terpenuhi.
    - Test `10 produk terlihat utuh di 360×760` memakai `Rangka`, bukan `PosPage`, dan tetap minta 10. `bottles_test.dart` membuka Barang rusak lewat tab Lainnya. `tampilan_test.dart` memeriksa `Rangka` di ketiga tabnya pada semua ukuran dan huruf ×1,3.
  - Cek: `cd mobile && flutter test test/rangka_test.dart test/bottles_test.dart test/pages_test.dart test/sync_status_test.dart test/tampilan_test.dart 2>&1 | tail -5` → `All tests passed!`. `flutter analyze 2>&1 | tail -3` → `No issues found!`

- [x] 8. App: Bayar langsung dari layar Jualan
  - Porsi: besar
  - Butuh: 7
  - File: `mobile/lib/ui/payment_page.dart`, `mobile/lib/ui/cart_page.dart`, `mobile/lib/ui/pos_page.dart`, `mobile/test/pages_test.dart`, `mobile/test/member_test.dart`, `mobile/test/tampilan_test.dart`
  - Detail:
    - Terapkan bagian "App: layar Bayar dan Pesanan" persis. Bar di `PosPage` membuka `PaymentPage`.
    - `CartPage._pay` diganti `Navigator.pop`. Pemotongan stamp pindah ke `PaymentPage`.
    - `_pay` di `PaymentPage` menolak jalan kalau keranjang kosong atau stamp belum dipotong, walaupun tombolnya sudah disembunyikan.
    - `Cart`, `AppState`, `SalesStore`, dan data yang dikirim ke server tidak diubah.
    - Test yang diubah: penjualan tunai satu produk cukup **5** ketukan (menu, bar, Uang pas, Selesai, Transaksi baru); metode bayar dipilih lewat teks `QRIS`; test reward pindah ke `PaymentPage`.
    - Test baru: stamp gagal dipotong → metode bayar dan Selesai tidak ada, pesannya tampil, dan reward bisa dihapus lewat Pesanan lalu dibayar biasa; stamp berhasil dipotong → tepat satu panggilan tukar dan `sale_id`-nya sama dengan transaksi yang tersimpan; reward diganti sesudah dipotong → harus potong lagi; diskon dari Pesanan mengubah total dan mengosongkan uang diterima; pesanan dikosongkan → kembali ke Jualan, tidak ada transaksi tersimpan; Selesai ditekan dua kali cepat → satu transaksi; total tidak berkedip menjadi Rp0 sesudah Selesai.
    - Di 360×640 huruf ×1, nominal cepat, isian uang diterima, Kembalian, dan Selesai terlihat tanpa menggulir. Di huruf ×1,3 minimal Kembalian dan Selesai.
  - Cek: `cd mobile && flutter test test/pages_test.dart test/member_test.dart test/tampilan_test.dart test/app_state_test.dart 2>&1 | tail -5` → `All tests passed!`. `flutter analyze 2>&1 | tail -3` → `No issues found!`

- [x] 9. Pemeriksaan akhir
  - Porsi: besar
  - Butuh: 5, 8
  - File: `mobile/pubspec.yaml`, `docs/RENCANA-UI.md`, `docs/STATUS-PENGEMBANGAN.md`, dan file yang ternyata perlu diperbaiki
  - Detail:
    - Jalankan semua test server dan app, `flutter analyze`, dan `makemigrations --check`. Pastikan tidak ada perubahan di `backend/api/`, folder `migrations/`, `mobile/lib/core/`, dan `mobile/lib/data/`.
    - Hak akses diperiksa di server, bukan hanya di menu: sebagai manager buka `keuangan`, `kas_keluar`, `bahan_list`, `produk_list`, dan `staf_list` → 403. Beranda manager tidak memuat nama outlet lain, kas keluar, bahan, atau gudang.
    - Uang: jumlah di ubin Per outlet dan Metode bayar sama dengan Omzet, dan sama dengan halaman Laporan untuk hari yang sama.
    - App: coba penjualan tunai, QRIS, dengan diskon, dengan member, dengan reward, offline, dan gagal simpan. Struk dan data yang tersimpan harus sama dengan versi sebelumnya untuk isi pesanan yang sama.
    - Lihat semua layar sebagai gambar: dashboard di 1280 dan 390 px, app di 360×640 dan 360×760 pada huruf ×1 dan ×1,3 (`matchesGoldenFile` di file sementara yang tidak di-commit). Bandingkan dengan Keputusan.
    - Keyboard di dashboard: semua menu bisa dicapai dengan Tab, dan garis fokusnya terlihat, termasuk di ubin biru.
    - Naikkan versi app ke `1.2.0+4`. Di atas `docs/RENCANA-UI.md` tulis satu baris bahwa tata letak dan ukurannya diganti oleh `docs/rencana-ui-modern.md`. Perbarui `docs/STATUS-PENGEMBANGAN.md`.
    - Jangan memasang ke server, membuat APK, commit, atau push.
  - Cek: `cd backend && .venv/Scripts/python.exe -m pytest -q 2>&1 | tail -3` → semua lulus. `.venv/Scripts/python.exe manage.py makemigrations --check --dry-run` → `No changes detected`. `cd mobile && flutter test 2>&1 | tail -3` → `All tests passed!`

## Rencanakan ulang jika

- SHA-256 font tidak cocok, atau di HP asli ketebalan hurufnya tidak berubah.
- 10 produk tidak muat di 360×760 tanpa mengecilkan sasaran ketuk di bawah 48 dp.
- Stamp ternyata bisa terpotong dua kali, atau transaksi bisa tersimpan tanpa stamp dipotong, lewat alur Bayar yang baru.
- Tugas mana pun ternyata butuh mengubah API, migration, `mobile/lib/core/`, atau `mobile/lib/data/`.
- Ubin beranda butuh lebih dari 1 detik untuk dimuat dengan data satu bulan.
