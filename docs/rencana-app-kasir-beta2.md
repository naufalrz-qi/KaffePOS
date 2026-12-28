# Rencana: App kasir (beta 2)

Baca baris 1–174 saja (sampai sebelum `## Lampiran`). Isi lampiran adalah kode jadi yang diterapkan dengan perintah, tidak perlu dibaca.

Sumber: Paket 12 di `docs/RENCANA-STOK-KEUANGAN.md`. Dasar kode: commit `094bac2`.

## Tujuan

Pengguna: kasir di outlet, lalu owner dan manager di dashboard.

Masalah: stok botol outlet sudah dihitung server, tetapi kasir tidak melihatnya. Botol rusak dan hasil hitung harus dicatat orang lain di dashboard, dan jenis kas keluar selalu ditebak owner belakangan.

Alur utama:
1. Kasir melihat sisa botol di tiap menu, juga saat offline.
2. Botol tumpah atau basi dicatat kasir di HP.
3. Saat tutup shift, kasir mengisi uang fisik dan jumlah semua botol yang tersisa.
4. Saat uang diambil dari laci, kasir memilih untuk apa.
5. Owner melihat selisih stok dan pengeluaran di dashboard tanpa mengetik ulang.

## Scope

Wajib: sisa botol di tile menu; layar Barang rusak; hitung botol saat tutup shift; jenis kas keluar; versi app 1.1.0+3.

Nanti: memasang di server beta, membangun APK, dan mencoba di HP asli. Ketiganya dilakukan sesudah rencana ini selesai dan menunggu izin pengguna.

Tidak: kiriman botol dari HP, stok bahan di HP, selisih stok di HP, membatalkan catatan rusak di HP, menolak penjualan karena stok habis.

## Keputusan

### Diputuskan pengguna (28 Des 2026)
- Kasir boleh mencatat botol rusak tanpa PIN manager. Alasan wajib diisi dan nama kasir tercatat. Yang bisa membatalkan hanya manager atau owner di dashboard.
- Saat tutup shift, **semua** menu yang stoknya dihitung wajib diisi. `0` berarti habis. Shift tidak bisa ditutup di HP sebelum semuanya terisi.
- Selisih stok hanya tampil di dashboard. Rekap shift di HP hanya memuat jumlah yang dihitung.
- Kas keluar wajib dipilih jenisnya, dan "Tidak tahu" adalah salah satu pilihannya.

### Kontrak API
- `GET /api/v1/sync/master` (juga saat `changed: false`) dan jawaban `POST /api/v1/sync/push` memuat `"stock": {"<product_id>": <sisa>}`. Isinya hanya outlet HP itu, menu aktif dengan `track_stock`, dan yang HPP botolnya sudah diketahui. Angka boleh minus. HPP tidak pernah dikirim. `stock` tidak masuk `snapshot`, karena setiap penjualan akan membuat semua HP mengunduh ulang menu.
- Event `stock.wasted`: `{id, shift_id, staff_id, at, note, lines: [{product_id, qty}]}`. `note` 1–200 huruf dan tidak boleh hanya spasi, `qty` 1–100000.
- Event `stock.counted`: bentuknya sama. `note` boleh kosong, `qty` 0–100000.
- Event `cash.moved` mendapat `purpose` (`EXPENSE`, `DEPOSIT`, `PURCHASE`, atau kosong) dan `category_id` (hanya untuk `EXPENSE`). Keduanya opsional.
- `snapshot.expense_categories`: `[{id, name}]`, hanya kategori aktif dengan `in_profit`.
- Hasil: `ok`, `duplicate` untuk ID yang sudah ada, `retry` kalau shift belum sampai, `rejected` dengan alasan `invalid_payload: …` atau `stock_refused: …`.

### Aturan server
- Tanggal bisnis catatan mengikuti shift. Waktunya memakai jam HP, tetapi tidak pernah melewati jam server.
- Hitungan dibandingkan dengan stok pada jam menghitung, bukan stok saat event sampai. Kejadian yang terlambat sampai tetapi terjadi sebelum hitungan dibetulkan lewat selisih hitungan itu, jadi stoknya tetap sama dengan hasil hitung.
- Urutan catatan HP terhadap hitungan ditentukan dari jamnya saja. Tanggalnya mengikuti shift, dan shift itu bisa saja dibuka kemarin.
- Catatan susulan dari dashboard tetap seperti sebelumnya: yang tanggalnya sebelum hari menghitung dianggap sudah ikut terhitung. Hari menghitung diambil dari jam hitungannya (WIB), bukan dari tanggal shift-nya.
- `StockDoc.device` membedakan keduanya: terisi = dicatat di HP, kosong = dicatat di dashboard, termasuk semua catatan lama. Peringatan "sudah dihitung sesudah tanggal catatan ini" dan larangan membatalkan hitungan lama memakai aturan yang sama.
- Jenis kas keluar yang tidak dikenal menjadi "Belum dipilih" dan tidak ditolak, karena uangnya sudah keluar. Kategori yang baru dinonaktifkan tetap diterima. Kategori milik usaha lain tidak pernah dipakai. Kas masuk tidak pernah punya jenis.
- Event stok mengunci buku stok paling awal, sama seperti penjualan.
- Server tetap menerima `shift.closed` tanpa hitungan botol. Kewajiban menghitung hanya ada di layar HP, supaya shift dari app versi lama tidak pernah hilang.

### Aturan app
- Tidak ada perubahan skema SQLite. Angka server disimpan di tabel `meta`, kunci `stock`.
- Sisa di layar = angka server terakhir, lalu event yang belum terkirim diterapkan berurutan: penjualan dan rusak mengurangi, void mengembalikan, hitungan menggantikan.
- Tile menampilkan `Sisa n` sesudah dikurangi isi keranjang, merah kalau `n <= 0`. Menu tetap bisa dijual.
- Server versi lama tidak mengirim `stock` dan `expense_categories`. Semua tampilan baru lalu tersembunyi dan tidak ada event baru yang dikirim.
- Kategori yang bukan biaya usaha, mis. ambil pribadi, tidak ditawarkan ke kasir.

### Asumsi
- Menu yang belum pernah tercatat masuk ke outlet tidak menampilkan sisa dan tidak ikut dihitung.
- Kalau satu outlet memakai beberapa HP, setiap HP menghitung semua botol outlet saat menutup shift-nya. Penjualan HP lain baru terlihat sesudah sync, paling lama sekitar 5 menit.
- Jam HP yang salah membuat selisih salah, dan diperbaiki dengan menghitung ulang.
- Daftar botol dikunci saat layar tutup shift dibuka. Menu yang baru datang lewat sync saat kasir mengetik tidak ikut diwajibkan.
- Ada dua migration. `stock/0007_catatan_dari_hp` hanya menambah satu kolom yang boleh kosong, `stock_stockdoc.device_id`, beserta index dan foreign key-nya. `finance/0003` hanya menaikkan `master_version`, supaya HP mengunduh kategori pengeluaran. Tidak ada data stok lama yang diisi ulang, diubah, atau dihapus.

### Cara menerapkan lampiran
Dari folder utama proyek, ganti `L1` dengan nomor lampiran tugasnya:

```bash
awk '/^```diff L1$/{f=1;next} /^```$/{f=0} f' docs/rencana-app-kasir-beta2.md | git apply
```

- Kode di lampiran sudah lolos semua test di salinan proyek: 599 test server dan 174 test app, lalu ditambah satu test app.
- `L1` **sudah diterapkan** di folder kerja (belum di-commit). Jangan diterapkan ulang.
- Terapkan berurutan L2 sampai L6, karena tiap lampiran dibuat di atas lampiran sebelumnya. Perbaikan di tugas 1 tidak menyentuh baris yang dipakai L2 sampai L6; ini sudah dicoba di salinan proyek.
- Kalau `git apply` gagal, berhenti dan laporkan. Jangan menyalin isinya dengan tangan dan jangan memakai `--reject` atau `--3way`.

## Tugas

- [x] 1. Server mengirim sisa botol, dan menerima botol rusak serta hasil hitung dari HP
  - Porsi: besar
  - Butuh: -
  - File: `backend/api/api.py`, `backend/api/push.py`, `backend/stock/warehouse.py`, `backend/stock/selling.py`, `backend/stock/forms.py`, `backend/stock/models.py`, `backend/stock/migrations/0007_catatan_dari_hp.py` (baru), `backend/tests/test_api_stock.py` (baru), `backend/tests/test_api_master.py`, `docs/DESAIN-TEKNIS.md`
  - Detail: `L1` sudah diterapkan, jangan diterapkan ulang. Baca perubahan di `push.py` dan `warehouse.py` dan cocokkan dengan "Kontrak API" dan "Aturan server". Fungsi utamanya `bottles_left(device)`, `stock_wasted`, `stock_counted`, `warehouse.count`, `warehouse.absorb`, `warehouse.guess`. Contoh benar: stok 20, terjual 23 → `stock` berisi `-3`. Contoh salah: `stock.wasted` dengan `qty: 0` → `rejected`. Lalu perbaiki dua kesalahan di `L1` dengan tangan: catatan HP dari shift yang tanggalnya berbeda salah diurutkan terhadap hitungan, dan alasan yang hanya berisi spasi diterima.
    1. `stock/models.py`, `StockDoc`, tepat sebelum `cancelled_at`: `device = models.ForeignKey("core.Device", on_delete=models.PROTECT, null=True, related_name="+")  # HP yang mencatat; kosong = dashboard`.
    2. Dari folder `backend`: `.venv/Scripts/python.exe manage.py makemigrations stock -n catatan_dari_hp`. Hasilnya `0007_catatan_dari_hp.py` dengan satu operasi `AddField` dan dependensi `core.0007_aksi_audit_member` dan `stock.0006_barang_rusak`. Jangan menjalankan `migrate`.
    3. `api/push.py`, `StockWasted`: `note: text(200) = Field(pattern=r"\S")  # spasi saja bukan alasan`. Jangan memakai `StringConstraints(strip_whitespace=True, min_length=1)` sesudah `text(200)`, karena panjangnya diperiksa sebelum spasinya dibuang, jadi spasi tetap lolos. `StockCounted.note` tidak diubah.
    4. `api/push.py`, `_stock_doc`: tambahkan `device=device` di `StockDoc(…)`, di antara `actor=…` dan `note=d.note`.
    5. `stock/warehouse.py`, `_since`: `changes, day = Counter(), timezone.localdate(doc.at)`; tambahkan `"doc__device"` sesudah `"doc__business_date"` di `values_list` dan `device` sesudah `date` di baris `for`; kondisinya menjadi `at = noted if device or date >= day else doc.at`. Sesuaikan docstring-nya: catatan dashboard dilihat tanggal dan jamnya, catatan HP hanya jamnya.
    6. `stock/warehouse.py`, `recounted`: buat `after = Q(doc__at__gt=doc.at)`, lalu `if not doc.device_id: after |= Q(doc__at__date__gt=doc.business_date)`. Pakai `after` sebagai pengganti `Q(business_date__gt=doc.business_date) | Q(doc__at__gt=doc.at)`. `absorb` dan `cancel` tidak diubah, karena `absorb` hanya memakai jam.
    7. `docs/DESAIN-TEKNIS.md`, hanya dua tempat: di baris tabel `stock_stockdoc` tambahkan `device_id (HP yang mencatat, NULL = dashboard)` sesudah `outlet_id`; di akhir butir **Catatan gudang** di §7.6 tambahkan `Urutan catatan HP terhadap hitungan stok ditentukan dari jamnya (at) saja, karena tanggalnya mengikuti shift. Catatan dashboard juga melihat tanggalnya, karena jamnya hanya jam mencatat.` Butir **Data yang terlambat sampai** sampai **ID catatan dibuat** jangan disentuh, karena dipakai `L5`.
    8. `tests/test_api_stock.py`, memakai fixture `jam` yang sudah ada (`jam(0)` = saat HP 1 menghitung). Buat fixture HP kedua di outlet yang sama dengan token sendiri dan shift bertanggal kemarin, yaitu `timezone.localdate(jam(0))` dikurangi satu hari. Stok awal 20:
       - Rusak dari shift kemarin: HP 2 mencatat 2 rusak pada `jam(1)` dan terkirim dulu (stok 18), lalu hitungan 20 dari HP 1 pada `jam(0)` sampai → stok **18** dan selisih hitungan 0. Tanpa perbaikan: 20. `device` catatan rusaknya HP 2, `recounted` kosong, dan sesudah dibatalkan stok 20.
       - Dua hitungan: HP 2 menghitung 12 pada `jam(1)` dan sampai dulu, lalu hitungan 18 dari HP 1 pada `jam(0)` sampai → stok 12, selisih HP 1 **-2** dan HP 2 **-6**. Tanpa perbaikan: +6 dan -14. `recounted` berisi Es Kopi Susu untuk hitungan HP 1 dan kosong untuk hitungan HP 2.
       - Catatan susulan dashboard: jalankan `test_catatan_susulan_bertanggal_sebelum_hitungan_sudah_ikut_terhitung` dua kali lewat `parametrize`, dengan shift hari ini dan shift kemarin. Kiriman 5 bertanggal kemarin dicatat pada `jam(6)`, lalu hitungan 25 pada `jam(0)` sampai → stok **25** dan selisih 0 di keduanya. Tanpa perbaikan, yang shift kemarin menjadi 30. `recounted` untuk kiriman itu berisi Es Kopi Susu di keduanya.
       - `test_barang_rusak_salah_ditolak`: tambahkan `{"note": "   "}` → `invalid_payload: note`, stok tetap 20.
  - Cek: `(cd backend && .venv/Scripts/python.exe -m pytest -q tests/test_api_stock.py tests/test_stock_sale.py tests/test_stock_count.py tests/test_api_master.py tests/test_api_push.py 2>&1 | tail -15)` → `102 passed`, tidak ada `failed`. `(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)` → `No changes detected`

- [x] 2. Server menerima jenis kas keluar dari HP dan mengirim daftar kategorinya
  - Porsi: besar
  - Butuh: 1
  - File: `backend/api/push.py`, `backend/api/snapshot.py`, `backend/core/master.py`, `backend/finance/migrations/0003_unduh_ulang_menu.py` (baru), `backend/finance/templates/finance/kas_keluar.html`, `backend/sales/models.py`, `backend/tests/test_finance.py`, `backend/tests/test_master_version.py`, `docs/DESAIN-TEKNIS.md`
  - Detail: terapkan `L2`. Lalu pastikan `cash_moved` memakai `ExpenseCategory.objects`, bukan `all_tenants`. Contoh benar: `purpose: "EXPENSE"` dengan kategori sendiri → tersimpan dengan kategori itu. Contoh salah: `purpose: "NGAWUR"` → hasilnya tetap `ok` dan jenisnya kosong.
  - Cek: `(cd backend && .venv/Scripts/python.exe -m pytest -q tests/test_finance.py tests/test_master_version.py tests/test_api_master.py tests/test_api_push.py tests/test_dashboard_tampilan.py 2>&1 | tail -15)` → semua lolos. `(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)` → `No changes detected`

- [x] 3. App menyimpan angka server dan menghitung sisa botol saat offline
  - Porsi: besar
  - Butuh: 2
  - File: `mobile/lib/data/store.dart`, `mobile/lib/data/sales_store.dart`, `mobile/lib/sync/sync_engine.dart`, `mobile/lib/app/app_state.dart`, `mobile/test/fake_server.dart`, `mobile/test/sales_store_test.dart`, `mobile/test/app_state_test.dart`, `docs/DESAIN-TEKNIS.md`
  - Detail: terapkan `L3`. Lalu pastikan `applyResults` menyimpan `stock` di transaksi yang sama dengan status `SENT`, supaya penjualan yang sudah terkirim tidak dikurangi dua kali. Contoh: server bilang 5, terjual 6 saat offline → `-1`. Sesudah sync dan server bilang 2 → `2`.
  - Cek: `(cd mobile && flutter test -r failures-only test/sales_store_test.dart test/app_state_test.dart test/store_test.dart test/sync_engine_test.dart 2>&1 | tail -15)` → `All tests passed!`

- [x] 4. Tile menu menampilkan sisa botol
  - Porsi: mudah
  - Butuh: 3
  - File: `mobile/lib/ui/pos_page.dart`, `mobile/test/pages_test.dart`, `mobile/test/theme_test.dart`, `mobile/test/tampilan_test.dart`
  - Detail: terapkan `L4`. Tidak ada kode lain yang ditulis. Contoh: sisa 2 dan 3 di keranjang → `Rp15.000   Sisa -1`, angka sisanya merah.
  - Cek: `(cd mobile && flutter analyze 2>&1 | tail -3; flutter test -r failures-only test/pages_test.dart test/theme_test.dart test/tampilan_test.dart 2>&1 | tail -15)` → `No issues found!` dan `All tests passed!`

- [x] 5. Kasir bisa mencatat botol rusak di HP
  - Porsi: sedang
  - Butuh: 4
  - File: `mobile/lib/ui/bottles.dart` (baru), `mobile/lib/data/sales_store.dart`, `mobile/lib/app/app_state.dart`, `mobile/lib/ui/pos_page.dart`, `mobile/lib/ui/history_page.dart`, `mobile/test/bottles_test.dart` (baru), `mobile/test/fixtures.dart`, `mobile/test/tampilan_test.dart`, `docs/DESAIN-TEKNIS.md`
  - Detail: terapkan `L5`. Lalu tambahkan satu pemeriksaan di `mobile/test/bottles_test.dart`, test `barang rusak: dari menu sampai tercatat, dan sisanya langsung berkurang`, tepat sesudah `expect(find.textContaining('2 Americano'), findsOneWidget);`: ketuk `Batal`, `pumpAndSettle`, pastikan `(await eventTerakhir(tester, state))['type']` masih `'shift.opened'`, lalu ketuk `Simpan` lagi dan `pumpAndSettle`. Tujuannya: menjawab Batal tidak mencatat apa pun. Kode aplikasi tidak diubah untuk ini.
  - Cek: `(cd mobile && flutter analyze 2>&1 | tail -3; flutter test -r failures-only test/bottles_test.dart test/tampilan_test.dart 2>&1 | tail -15)` → `No issues found!` dan `All tests passed!`

- [x] 6. Tutup shift mewajibkan hitung semua botol, kas keluar menanyakan jenisnya, dan app menjadi versi 1.1.0
  - Porsi: besar
  - Butuh: 5
  - File: `mobile/lib/ui/shift_pages.dart`, `mobile/lib/data/sales_store.dart`, `mobile/lib/data/snapshot.dart`, `mobile/lib/app/app_state.dart`, `mobile/lib/print/receipt.dart`, `mobile/lib/config.dart`, `mobile/pubspec.yaml`, `mobile/test/bottles_test.dart`, `mobile/test/pages_test.dart`, `mobile/test/receipt_test.dart`, `mobile/test/store_test.dart`, `mobile/test/sync_engine_test.dart`, `mobile/test/tampilan_test.dart`, `mobile/test/fixtures.dart`, `docs/PRD.md`
  - Detail: terapkan `L6`. Isinya masih membolehkan botol tidak dihitung, jadi ubah lima hal ini dengan tangan:
    1. `shift_pages.dart`, teks di bawah judul `Hitung botol` menjadi `Botol yang benar-benar ada sekarang. Semua menu wajib diisi, isi 0 kalau habis.`
    2. `shift_pages.dart`, baris pertama `_close()`, sebelum dialog konfirmasi: kumpulkan nama menu di `_menu` yang ID-nya tidak ada di `_botol`. Kalau ada, tampilkan `snack` berisi `Belum dihitung: <jumlah> menu, mis. <nama menu pertama>. Isi 0 kalau habis.` lalu keluar tanpa membuka dialog. Tombol `Tutup shift` tetap aktif begitu uang fisik terisi, supaya kasir tahu apa yang kurang.
    3. `shift_pages.dart`, kalimat di dialog menjadi `Botol dihitung: <jumlah _menu> menu. `. Tanpa menu yang dihitung stoknya, kalimat ini tidak ada.
    4. `docs/PRD.md`: di K-05, `dan hitung botol kalau stoknya dipakai (S-08)` menjadi `dan jumlah semua botol kalau stoknya dipakai (S-08)`. Di S-08, `Menghitung botol tidak wajib dan tidak menahan tutup shift; selisihnya hanya tampil di dashboard` menjadi `Semua menu yang stoknya dihitung wajib diisi sebelum shift ditutup di HP, 0 = habis; selisihnya hanya tampil di dashboard`.
    5. `bottles_test.dart`: test `tutup shift: hanya menu yang diisi yang dihitung, …` menjadi test kewajiban. Isi Es Kopi Susu `4`, hapus lagi, isi Americano `0`, ketuk `Tutup shift` → muncul `Belum dihitung: 1 menu, mis. Es Kopi Susu`, tidak ada dialog, dan event terakhir masih `shift.opened`. Lalu isi Es Kopi Susu `3` → dialog memuat `Botol dihitung: 2 menu.`, urutan event `shift.opened, stock.counted, shift.closed`, dan `state.stock` menjadi `{'p-eskopi': 3, 'p-americano': 0}`. Baris `state.stock = {}` di tengah test dipertahankan. Test `tutup shift tanpa menghitung botol tetap bisa, …` hanya menyisakan kasus stok kosong: tidak ada judul `Hitung botol`, dan shift langsung bisa ditutup.
  - Cek: `(cd mobile && flutter analyze 2>&1 | tail -3; flutter test -r failures-only 2>&1 | tail -15)` → `No issues found!` dan `All tests passed!`

- [x] 7. Pemeriksaan akhir
  - Porsi: besar
  - Butuh: 6
  - File: tidak ada yang diubah
  - Detail: periksa seluruh perubahan dan coba hal berikut, dengan test sementara di luar repo kalau perlu.
    - Hak akses: token HP outlet A tidak pernah menerima sisa outlet B atau usaha lain. Event dengan `shift_id` milik HP lain tidak mengubah stok. `staff_id` milik usaha lain tidak tersimpan. Kasir tidak bisa membatalkan catatan lewat API. HPP tidak ada di jawaban API mana pun.
    - Input salah ditolak: `lines` kosong, `qty` minus, desimal, atau di atas 100000, `note` kosong untuk rusak, waktu tanpa zona. Event lain di kiriman yang sama tetap diproses.
    - Edge case stok: event dikirim dua kali; penjualan, void, dan rusak yang sampai sesudah hitungan tetapi terjadi sebelumnya; dua hitungan yang sampai dengan urutan terbalik; dua HP yang tanggal shift-nya berbeda; hitungan yang dibatalkan di dashboard; jam HP satu hari terlalu cepat; menu yang stoknya dimatikan sesudah dihitung. Sesudah tiap kasus, stok sama dengan hasil hitung ditambah kejadian sesudahnya, dan jumlah buku stok sama dengan stok sekarang.
    - Edge case bersamaan: dua HP di satu outlet mengirim penjualan dan hitungan pada saat yang sama. Dua HP melakukan sync pertama bersamaan, sehingga kategori bawaan tidak kembar dan tidak ada error 500.
    - Edge case app: app baru dengan server lama tidak menampilkan apa pun yang baru; tutup shift saat offline; penyimpanan gagal tidak membuat tombol mati; huruf ×1,3 di layar 360×640 dengan keyboard terbuka.
    - Uang: laba rugi dan arus kas menghitung kas keluar dari HP sesuai jenisnya, dan yang kosong tetap muncul di peringatan "Belum dipilih".
  - Cek: `(cd backend && .venv/Scripts/python.exe -m pytest -q 2>&1 | tail -15)` → tidak ada `failed`. `(cd mobile && flutter analyze 2>&1 | tail -3; flutter test -r failures-only 2>&1 | tail -15)` → `No issues found!` dan `All tests passed!`. `git diff --stat` → hanya file yang disebut di tugas 1–6, file rencana ini, dan penggantian paket delegasi yang sudah ada sebelumnya

- [x] 8. Perbaiki temuan pemeriksaan akhir
  - Porsi: sedang
  - Butuh: 7
  - File: `mobile/lib/ui/bottles.dart`, `mobile/lib/ui/shift_pages.dart`, `backend/api/push.py`, `mobile/test/bottles_test.dart`, `mobile/test/pages_test.dart`, `backend/tests/test_finance.py`
  - Detail: empat perbaikan, masing-masing dengan test yang gagal sebelum diperbaiki.
    1. `IsianBotol`: tombol Berikutnya di keyboard harus pindah ke isian botol berikutnya, juga kalau isian itu masih di luar layar. Sekarang fokus melompat ke tombol utama. Di layar tutup shift, Berikutnya dari isian uang pindah ke botol pertama. Uji dengan 12 menu di 360×760.
    2. `WastePage`: kunci daftar menu saat layar dibuka, sama seperti `_menu` di `_CloseShiftPageState`, dan beri tiap baris `IsianBotol` key dari ID menunya. Uji: isi Americano `2`, `state.stock` bertambah Es Kopi Susu, ketik alasan → angka `2` tetap di Americano.
    3. `CashMoved`: `category_id` yang bukan UUID (mis. `""`) dan `purpose` yang bukan teks dianggap kosong, bukan `rejected`. Hasilnya `ok` dengan jenis "Belum dipilih".
    4. `askCashMove`: kalau penyimpanan gagal, panggil `reportError` dan tampilkan `Kas gagal disimpan: <error>`, sama seperti pola di `_close()`.
  - Cek: `(cd backend && .venv/Scripts/python.exe -m pytest -q tests/test_finance.py tests/test_api_push.py 2>&1 | tail -15)` → tidak ada `failed`. `(cd mobile && flutter analyze 2>&1 | tail -3; flutter test -r failures-only 2>&1 | tail -15)` → `No issues found!` dan `All tests passed!`

Sesudah semua tugas selesai: commit, perbarui server beta (backup dulu), baru bangun dan bagikan APK. Urutannya jangan dibalik, walaupun app baru tetap aman dengan server lama.

## Rencanakan ulang jika

- `git apply` untuk salah satu lampiran gagal, artinya kode proyek sudah berubah sejak `094bac2`.
- `backend/finance/migrations/` sudah punya file `0003_…` lain, atau `backend/stock/migrations/` sudah punya file `0007_…` lain.
- Setelah tugas 1, satu penjualan membuat HP mengunduh ulang seluruh menu (`changed: true`).
- Ada cara membuat stok di server berbeda dari hasil hitung ditambah kejadian sesudahnya.
- Pengguna ingin selisih stok tampil di HP, atau hitungan botol boleh dilewati.

## Lampiran

Diterapkan dengan perintah di "Cara menerapkan lampiran". Jangan diubah dengan tangan.

### L1

```diff L1
diff --git a/backend/api/api.py b/backend/api/api.py
index 17911ac..9c381af 100644
--- a/backend/api/api.py
+++ b/backend/api/api.py
@@ -16,7 +16,7 @@ from core.ratelimit import client_ip, hit
 from core.tenancy import activate_tenant
 from loyalty import members, stamps
 from loyalty.models import StampRule
-from stock.models import StockBook
+from stock.models import Item, StockBook
 
 from .push import MOVES_STOCK, process_event
 from .snapshot import build_snapshot
@@ -89,13 +89,21 @@ def master_version(device) -> int:
     return Tenant.objects.values_list("master_version", flat=True).get(pk=device.tenant_id)
 
 
+def bottles_left(device) -> dict:
+    """Sisa botol di outlet HP ini per menu yang pakai stok. Yang belum pernah tercatat masuk tidak ikut, karena angkanya belum berarti.
+    Di luar snapshot: kalau ikut, setiap penjualan membuat semua HP mengunduh ulang seluruh menu."""
+    left = Item.objects.filter(outlet=device.outlet_id, product__is_active=True, product__track_stock=True, unit_cost__isnull=False)
+    return {str(product): qty for product, qty in left.values_list("product_id", "qty")}
+
+
 @api.get("/sync/master", auth=device_auth)
 def sync_master(request, version: int = 0):
     device = request.auth
     current = master_version(device)  # dibaca SEBELUM data, jadi tidak ada perubahan yang terlewat (desain §5)
     Device.all_tenants.filter(pk=device.pk).update(last_sync_at=timezone.now())
     body = {"changed": current != version, "version": current, "server_time": timezone.now(),
-            "min_app_version": settings.MIN_APP_VERSION}  # setting server, tidak ikut menaikkan versi master
+            "min_app_version": settings.MIN_APP_VERSION,  # setting server, tidak ikut menaikkan versi master
+            "stock": bottles_left(device)}
     if body["changed"]:
         body["snapshot"] = build_snapshot(device)
     return body
@@ -168,4 +176,4 @@ def sync_push(request, payload: PushIn):
     Device.all_tenants.filter(pk=device.pk).update(
         last_sync_at=timezone.now(), pending_count=payload.pending_after + retries,
         app_version=request.headers.get("X-App-Version", "")[:20])
-    return {"results": results, "server_time": timezone.now(), "master_version": master_version(device)}
+    return {"results": results, "server_time": timezone.now(), "master_version": master_version(device), "stock": bottles_left(device)}
diff --git a/backend/api/push.py b/backend/api/push.py
index 3042441..0bd4b14 100644
--- a/backend/api/push.py
+++ b/backend/api/push.py
@@ -10,10 +10,12 @@ from typing import Annotated, Literal
 from uuid import UUID
 from zoneinfo import ZoneInfo
 
+from django.core.exceptions import ValidationError as Refused
 from django.db import transaction
 from django.utils import timezone
 from pydantic import AfterValidator, AwareDatetime, BaseModel, BeforeValidator, Field, StringConstraints, ValidationError
 
+from catalog.models import Product
 from core.audit import record, rupiah
 from core.models import AuditLog, User, token_hash
 from core.text import clip
@@ -22,7 +24,9 @@ from loyalty.models import CardActivation
 from sales.models import CashMovement, Payment, Sale, SaleItem, SaleItemModifier, Shift
 from sales.shifts import expected_cash, recount, void_sale
 from sales.totals import compute_totals
-from stock import selling
+from stock import selling, warehouse
+from stock.forms import MAX_BOTTLES
+from stock.models import Item, StockDoc
 
 logger = logging.getLogger(__name__)
 
@@ -277,6 +281,61 @@ def sale_voided(device, data):
     return "ok"
 
 
+class BottlesIn(BaseModel):
+    product_id: UUID
+    qty: int = Field(gt=0, le=MAX_BOTTLES)
+
+
+class StockWasted(BaseModel):
+    id: UUID
+    shift_id: UUID
+    staff_id: UUID
+    at: AwareDatetime
+    note: text(200) = Field(min_length=1)
+    lines: list[BottlesIn] = Field(min_length=1)
+
+
+class CountedIn(BottlesIn):
+    qty: int = Field(ge=0, le=MAX_BOTTLES)
+
+
+class StockCounted(StockWasted):
+    note: text(200) = ""
+    lines: list[CountedIn] = Field(min_length=1)
+
+
+def _stock_doc(device, d, kind, save):
+    """Catatan stok dari kasir di outlet HP-nya. Menu yang stoknya sudah dimatikan owner dilewati."""
+    if StockDoc.objects.filter(pk=d.id).exists():
+        return "duplicate"
+    shift = shift_for(device, d.shift_id)
+    menus = Product.objects.filter(track_stock=True).defer("photo").in_bulk([line.product_id for line in d.lines])
+    lines = [(Item.bottle(menus[line.product_id], shift.outlet), line.qty) for line in d.lines if line.product_id in menus]
+    if lines:
+        # Jam HP yang terlalu cepat tidak boleh menaruh kejadian ini sesudah hitungan yang belum dilakukan
+        doc = StockDoc(id=d.id, kind=kind, outlet=shift.outlet, business_date=shift.business_date, at=min(d.at, timezone.now()),
+                       actor=staff_for(device, d.staff_id), note=d.note)
+        try:
+            save(doc, lines)
+        except Refused as e:  # angkanya melewati batas buku stok, jadi mengirim ulang tidak akan pernah berhasil
+            raise Reject(f"stock_refused: {e.messages[0]}")
+    return "ok"
+
+
+def stock_wasted(device, data):
+    return _stock_doc(device, StockWasted.model_validate(data), StockDoc.Kind.WASTE, warehouse.waste)
+
+
+def _count(doc, lines):
+    """Botol yang HPP-nya sama sekali belum diketahui dilewati, karena mencatatnya akan membuat HPP-nya nol."""
+    priced = [(item, qty, None if item.unit_cost is not None else warehouse.guess(item.product)) for item, qty in lines]
+    warehouse.count(doc, [line for line in priced if line[0].unit_cost is not None or line[2] is not None])
+
+
+def stock_counted(device, data):
+    return _stock_doc(device, StockCounted.model_validate(data), StockDoc.Kind.COUNT, _count)
+
+
 class MemberRegistered(BaseModel):
     phone: str
     username: Annotated[text(30), StringConstraints(strip_whitespace=True, min_length=1)]
@@ -328,7 +387,7 @@ def redeem_cancelled(device, data):
     return "ok"
 
 
-MOVES_STOCK = {"sale.completed", "sale.voided"}
+MOVES_STOCK = {"sale.completed", "sale.voided", "stock.wasted", "stock.counted"}
 HANDLERS = {
     "shift.opened": shift_opened,
     "cash.moved": cash_moved,
@@ -338,6 +397,8 @@ HANDLERS = {
     "member.registered": member_registered,
     "card.issued": card_issued,
     "redeem.cancelled": redeem_cancelled,
+    "stock.wasted": stock_wasted,
+    "stock.counted": stock_counted,
 }
 
 
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 08a98f5..b70c4ce 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -12,7 +12,7 @@ from core.audit import rupiah
 from dashboard.forms import NumberField
 
 from . import warehouse
-from .models import Item, Recipe, StockDoc, stocked_menus
+from .models import Item, StockDoc, stocked_menus
 
 MAX_BOTTLES = 10**5
 MAX_BACKDATE = 90  # hari
@@ -258,21 +258,13 @@ class CountForm(PlaceForm):
     label, least = "Hasil hitung", 0
     business_date = None  # selalu hari ini, karena dibandingkan dengan stok sekarang
 
-    def _guess(self, thing):
-        """Perkiraan HPP botol yang belum pernah tercatat masuk di sini: HPP di gudang, atau hitungan resepnya."""
-        if isinstance(thing, Item):
-            return None
-        stored = Item.objects.filter(product=thing, outlet=None).first()
-        recipe = Recipe.objects.filter(product=thing).first()
-        return stored.unit_cost if stored and stored.unit_cost is not None else recipe and recipe.unit_cost
-
     def clean(self):
         super().clean()
         self.lines = []
         for thing, row in self.filled:
             item, guess = thing if isinstance(thing, Item) else self.bottles.get(thing.pk), None
             if row["qty"] is not None and (item is None or item.unit_cost is None) and row["qty"] > (item.qty if item else 0):
-                guess = self._guess(thing)
+                guess = None if isinstance(thing, Item) else warehouse.guess(thing)
                 if guess is None:
                     self.add_error(f"qty_{thing.pk.hex}", "Belum bisa dihitung, karena pembelian, racik, atau stok awalnya di gudang belum dicatat.")
             self.lines.append((thing, row["qty"], guess))
diff --git a/backend/stock/selling.py b/backend/stock/selling.py
index 50437bd..fb44037 100644
--- a/backend/stock/selling.py
+++ b/backend/stock/selling.py
@@ -8,7 +8,8 @@ from catalog.models import ModifierOption, Product
 from sales.models import SaleItem
 
 from . import ledger
-from .models import Item, StockDoc, StockEntry
+from .models import Item, StockEntry
+from .warehouse import absorb
 
 logger = logging.getLogger(__name__)
 Kind = StockEntry.Kind
@@ -27,21 +28,6 @@ def _sale_first(sale):
         sale.add_flags("stock_failed")
 
 
-def _absorb(sale, at, entries):
-    """`entries` terjadi pada `at`, tetapi baru sampai sekarang. Kalau botolnya sudah dihitung sesudah itu, hasil hitungnya sudah
-    memuat kejadian ini. Jadi yang dibetulkan selisih hitungannya, dan stoknya tetap sama dengan hasil hitung."""
-    counts = list(StockDoc.objects.filter(kind=StockDoc.Kind.COUNT, outlet=sale.outlet_id, cancelled_at=None, at__gt=at))
-    for entry in entries if counts else []:
-        first = StockEntry.objects.filter(doc__in=counts, item=entry.item, counted__isnull=False).order_by("pk").first()
-        if first is None or entry.item.unit_cost is None:  # HPP belum diketahui: biarkan minus sampai kirimannya dicatat
-            continue
-        extra = {"doc": first.doc, "actor": entry.actor, "business_date": first.business_date}
-        if entry.qty < 0:
-            ledger.receive(entry.item_id, first.kind, -entry.qty, -entry.value, **extra)
-        else:
-            ledger.issue(entry.item_id, first.kind, entry.qty, **extra)
-
-
 def sell(sale):
     """Kurangi stok botol di outletnya, lalu simpan HPP tiap item."""
     with _sale_first(sale):
@@ -61,11 +47,11 @@ def sell(sale):
             if cost is not None:  # tanpa HPP menunya, HPP modifier saja akan membuat labanya terlihat terlalu besar
                 cost += item.qty * sum(extras.get(m.option_id) or 0 for m in item.modifiers.all())
                 SaleItem.objects.filter(pk=item.pk).update(cost=cost)
-        _absorb(sale, sale.created_at, entries)
+        absorb(sale.outlet_id, sale.created_at, entries)
 
 
 def unsell(sale, actor, at):
     """Kembalikan botolnya dengan nilai semula. `at`: waktu void-nya. Bertanggal hari penjualannya, karena laporan hari itu juga tidak menghitungnya lagi."""
     with _sale_first(sale):
         sold = StockEntry.objects.filter(sale=sale).exclude(kind__in=ledger.DERIVED).order_by("-pk")
-        _absorb(sale, at, [ledger.cancel(entry, sale=sale, actor=actor, business_date=sale.business_date) for entry in sold])
+        absorb(sale.outlet_id, at, [ledger.cancel(entry, sale=sale, actor=actor, business_date=sale.business_date) for entry in sold])
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index 55ec115..980ebcc 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -1,4 +1,6 @@
 """Catatan gudang (desain §7.6). Satu catatan menulis beberapa entri buku stok sekaligus, dan dibatalkan sekaligus."""
+from collections import Counter
+
 from django.core.exceptions import ValidationError
 from django.db import transaction
 from django.db.models import Q
@@ -7,7 +9,7 @@ from django.utils import timezone
 from sales.totals import half_up
 
 from . import ledger
-from .models import Item, StockBook, StockDoc, StockEntry
+from .models import Item, Recipe, StockBook, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
 
@@ -49,25 +51,64 @@ def move(doc, lines):
         ledger.receive(target.pk, doc.kind, qty, worth, **_origin(doc))
 
 
+def guess(product):
+    """Perkiraan HPP botol yang belum pernah tercatat masuk di outletnya: HPP di gudang, atau hitungan resepnya. None kalau keduanya belum ada."""
+    stored = Item.objects.filter(product=product, outlet=None).first()
+    recipe = Recipe.objects.filter(product=product).first()
+    return stored.unit_cost if stored and stored.unit_cost is not None else recipe and recipe.unit_cost
+
+
+def _since(doc, items):
+    """Perubahan jumlah tiap barang yang terjadi sesudah hitungan `doc`, tetapi lebih dulu tercatat. Hanya ada kalau hitungannya dari HP yang
+    terlambat mengirim. Catatan yang tanggalnya sebelum hitungan dianggap sudah ikut terhitung, walaupun baru dicatat sesudahnya."""
+    changes = Counter()
+    found = StockEntry.objects.filter(item__in=items, at__gt=doc.at).values_list(
+        "item", "qty", "kind", "at", "doc__at", "doc__business_date", "sale__created_at", "sale__voided_at")
+    for item, qty, kind, at, noted, date, sold, voided in found:
+        if sold:
+            at = voided if kind == Kind.CANCEL else sold
+        elif noted:  # juga untuk pembatalannya: catatan yang batal dianggap tidak pernah ada
+            at = noted if date >= doc.business_date else doc.at
+        if at > doc.at:
+            changes[item] += qty
+    return changes
+
+
 def count(doc, lines):
-    """Samakan stok dengan hasil hitung fisik. `lines`: (barang, hasil hitung, perkiraan HPP kalau HPP-nya belum diketahui)."""
+    """Samakan stok dengan hasil hitung fisik pada `doc.at`. `lines`: (barang, hasil hitung, perkiraan HPP kalau HPP-nya belum diketahui)."""
     doc.save(force_insert=True)
-    for item, counted, guess in lines:
+    since, entries = _since(doc, [item.pk for item, *_ in lines]), []
+    for item, counted, price in lines:
         item, extra = ledger.lock(item.pk), _origin(doc) | {"counted": counted}
-        missing = item.qty - counted
+        missing = item.qty - since[item.pk] - counted
         if missing >= 0:  # yang cocok ikut dicatat, sebagai tanda sudah dihitung
-            ledger.issue(item.pk, Kind.COUNT, missing, **extra)
+            entries.append(ledger.issue(item.pk, Kind.COUNT, missing, **extra))
         else:
             # Barang yang belum pernah tercatat masuk adalah stok awal, bukan selisih yang menguntungkan
-            kind, price = (Kind.OPENING, guess) if item.unit_cost is None else (Kind.COUNT, item.unit_cost)
-            ledger.receive(item.pk, kind, -missing, ledger.worth_of(price, -missing), **extra)
+            kind, price = (Kind.OPENING, price) if item.unit_cost is None else (Kind.COUNT, item.unit_cost)
+            entries.append(ledger.receive(item.pk, kind, -missing, ledger.worth_of(price, -missing), **extra))
+    absorb(doc.outlet_id, doc.at, entries)
+
+
+def absorb(outlet, at, entries):
+    """`entries` terjadi pada `at`, tetapi baru sampai sekarang. Kalau botolnya sudah dihitung sesudah itu, hasil hitungnya sudah
+    memuat kejadian ini. Jadi yang dibetulkan selisih hitungannya, dan stoknya tetap sama dengan hasil hitung."""
+    counts = list(StockDoc.objects.filter(kind=StockDoc.Kind.COUNT, outlet=outlet, cancelled_at=None, at__gt=at))
+    for entry in entries if counts else []:
+        first = StockEntry.objects.filter(doc__in=counts, item=entry.item, counted__isnull=False).order_by("doc__at", "pk").first()
+        if first is None or not entry.qty or entry.item.unit_cost is None:  # HPP belum diketahui: biarkan minus sampai kirimannya dicatat
+            continue
+        extra = {"doc": first.doc, "actor": entry.actor, "business_date": first.business_date}
+        if entry.qty < 0:
+            ledger.receive(entry.item_id, first.kind, -entry.qty, -entry.value, **extra)
+        else:
+            ledger.issue(entry.item_id, first.kind, entry.qty, **extra)
 
 
 def waste(doc, lines):
     """Barang yang rusak, tumpah, atau basi. `lines`: (barang, jumlah). Nilainya 0 kalau HPP-nya belum diketahui; biayanya menyusul lewat COST_FIX."""
     doc.save(force_insert=True)
-    for item, qty in lines:
-        ledger.issue(item.pk, Kind.WASTE, qty, **_origin(doc))
+    absorb(doc.outlet_id, doc.at, [ledger.issue(item.pk, Kind.WASTE, qty, **_origin(doc)) for item, qty in lines])
 
 
 def item_lines(doc):
diff --git a/backend/tests/test_api_master.py b/backend/tests/test_api_master.py
index 9fad223..e1a53ef 100644
--- a/backend/tests/test_api_master.py
+++ b/backend/tests/test_api_master.py
@@ -60,7 +60,7 @@ def test_unchanged_version_returns_no_snapshot(client, tctx, device, auth, setti
     settings.MIN_APP_VERSION = "2.0.0"  # harus sampai ke HP walau data master tidak berubah
     v = Tenant.objects.get(pk=tctx.pk).master_version
     body = client.get(f"/api/v1/sync/master?version={v}", **auth).json()
-    assert body == {"changed": False, "version": v, "server_time": body["server_time"], "min_app_version": "2.0.0"}
+    assert body == {"changed": False, "version": v, "server_time": body["server_time"], "min_app_version": "2.0.0", "stock": {}}
     device.refresh_from_db()
     assert device.last_sync_at is not None
 
diff --git a/backend/tests/test_api_stock.py b/backend/tests/test_api_stock.py
new file mode 100644
index 0000000..d0b8767
--- /dev/null
+++ b/backend/tests/test_api_stock.py
@@ -0,0 +1,196 @@
+"""Stok outlet lewat API HP: sisa botol, barang rusak, dan hitung botol (docs/DESAIN-TEKNIS.md §5 dan §7.6)."""
+import uuid
+from datetime import timedelta
+
+import pytest
+from django.db import connection
+from django.test.utils import CaptureQueriesContext
+from django.urls import reverse
+from django.utils import timezone
+
+from catalog.models import Product
+from core.models import Device, Outlet
+from sales.models import Shift
+from stock import ledger, warehouse
+from stock.models import Item, StockDoc, StockEntry
+from tests.test_api_push import NOW, kasir, push  # noqa: F401
+from tests.test_stock_sale import botol, dikunci_dulu, es, hitung, isi, jual, selisih, shift  # noqa: F401
+
+Kind = StockEntry.Kind
+
+
+def sisa(client, auth, versi=0):
+    """`stock` di balasan GET /sync/master."""
+    return client.get(f"/api/v1/sync/master?version={versi}", **auth).json()["stock"]
+
+
+def test_sisa_botol_hanya_untuk_outlet_hp_itu(client, auth, es, botol, outlet):  # noqa: F811
+    lain = Outlet.objects.create(code="OUT02", name="Outlet Lain")
+    ledger.receive(Item.bottle(es, lain).pk, Kind.SEND, 7, 7_000)
+    ledger.receive(Item.bottle(Product.objects.create(category=es.category, name="Hanya di sana", price=1), lain).pk, Kind.SEND, 3, 3_000)
+    ledger.receive(Item.bottle(es).pk, Kind.COOK, 90, 90_000)  # di gudang
+    for nama, berubah in [("Nonaktif", {"is_active": False}), ("Tanpa stok", {"track_stock": False})]:
+        menu = Product.objects.create(category=es.category, name=nama, price=1)
+        ledger.receive(Item.bottle(menu, outlet).pk, Kind.SEND, 5, 5_000)
+        Product.objects.filter(pk=menu.pk).update(**berubah)
+    Item.bottle(Product.objects.create(category=es.category, name="Belum pernah dikirim", price=1), outlet)
+    body = client.get("/api/v1/sync/master?version=0", **auth).json()
+    assert body["stock"] == {str(es.pk): 20} and "stock" not in body["snapshot"]
+
+
+def test_penjualan_mengubah_sisa_tanpa_unduh_ulang_menu(client, auth, kasir, shift, es, botol):  # noqa: F811
+    versi = push(client, auth)[1]["master_version"]
+    hasil, body = push(client, auth, jual(shift, kasir, (es, 23))[1])
+    assert hasil == ["ok"] and body["stock"] == {str(es.pk): -3}  # minus tetap dikirim apa adanya
+    assert body["master_version"] == versi
+    assert sisa(client, auth, versi) == {str(es.pk): -3}
+
+
+def rusak(shift, kasir, *botol, **lain):  # noqa: F811
+    """Event barang rusak. `botol`: (menu, jumlah)."""
+    return ("stock.wasted", {"id": str(uuid.uuid4()), "shift_id": str(shift), "staff_id": str(kasir.pk), "at": NOW, "note": "Tumpah",
+                             "lines": [{"product_id": str(getattr(m, "pk", m)), "qty": qty} for m, qty in botol]} | lain)
+
+
+def test_barang_rusak_dari_hp(client, auth, kasir, shift, es, botol, manager_client):  # noqa: F811
+    event = rusak(shift, kasir, (es, 2))
+    hasil, body = push(client, auth, event, event)
+    assert hasil == ["ok", "duplicate"] and body["stock"] == {str(es.pk): 18} and isi(botol) == (18, 144_000)
+    doc = StockDoc.objects.get()
+    assert (doc.kind, doc.note, doc.actor, doc.outlet, doc.business_date.isoformat(), doc.at.isoformat()) == (
+        "WASTE", "Tumpah", kasir, botol.outlet, "2026-11-19", "2026-11-19T03:00:00+00:00")
+    halaman = manager_client.get(reverse("catatan", args=[doc.pk])).content.decode()
+    assert "Dicatat oleh Andi" in halaman and "Tumpah" in halaman
+
+
+def test_barang_rusak_yang_terlambat_sampai_tidak_mengubah_hasil_hitung(client, auth, kasir, shift, es, botol):  # noqa: F811
+    doc = hitung(botol, 17)  # 2 tumpah dan 1 hilang, tetapi yang tumpah belum terkirim
+    push(client, auth, rusak(shift, kasir, (es, 2)))
+    assert isi(botol) == (17, 136_000) and selisih(doc) == (-1, -8_000)
+    push(client, auth, rusak(shift, kasir, (es, 4), at=timezone.now().isoformat()))  # tumpah sesudah dihitung
+    assert isi(botol) == (13, 104_000) and selisih(doc) == (-1, -8_000)
+
+
+def test_jam_hp_yang_terlalu_cepat(client, auth, kasir, shift, es, botol):  # noqa: F811
+    push(client, auth, rusak(shift, kasir, (es, 1), at=(timezone.now() + timedelta(hours=3)).isoformat()))
+    assert StockDoc.objects.get().at <= timezone.now()
+
+
+def test_barang_rusak_menu_tanpa_stok_dilewati(client, auth, kasir, shift, es, botol):  # noqa: F811
+    air = Product.objects.create(category=es.category, name="Air", price=1, track_stock=False)
+    assert push(client, auth, rusak(shift, kasir, (air, 3), (uuid.uuid4(), 1)))[0] == ["ok"] and not StockDoc.objects.exists()
+    assert push(client, auth, rusak(shift, kasir, (air, 3), (es, 1)))[0] == ["ok"] and isi(botol) == (19, 152_000)
+    assert not Item.objects.filter(product=air).exists()
+
+
+@pytest.mark.parametrize("lain, alasan", [
+    ({"lines": []}, "invalid_payload: lines"), ({"note": ""}, "invalid_payload: note"), ({"staff_id": str(uuid.uuid4())}, "unknown_staff"),
+    ({"lines": [{"product_id": str(uuid.uuid4()), "qty": 0}]}, "invalid_payload: lines.0.qty"),
+    ({"lines": [{"product_id": str(uuid.uuid4()), "qty": 100_001}]}, "invalid_payload: lines.0.qty")])
+def test_barang_rusak_salah_ditolak(client, auth, kasir, shift, es, botol, lain, alasan):  # noqa: F811
+    hasil, body = push(client, auth, rusak(shift, kasir, (es, 1), **lain))
+    assert (hasil, body["results"][0]["reason"]) == (["rejected"], alasan) and isi(botol) == (20, 160_000)
+
+
+def test_barang_rusak_shift_belum_sampai_atau_milik_hp_lain(client, auth, kasir, shift, es, botol, outlet):  # noqa: F811
+    assert push(client, auth, rusak(uuid.uuid4(), kasir, (es, 1)))[1]["results"][0]["reason"] == "shift_unknown"
+    lain = Shift.objects.create(id=uuid.uuid4(), outlet=outlet, device=Device.objects.create(outlet=outlet, name="HP 2"), staff=kasir,
+                                opened_at=timezone.now(), opening_cash=0, business_date=timezone.localdate())
+    assert push(client, auth, rusak(lain.pk, kasir, (es, 1)))[1]["results"][0]["reason"] == "forbidden"
+    assert isi(botol) == (20, 160_000)
+
+
+def test_barang_rusak_yang_melewati_batas_tidak_dikirim_terus(client, auth, kasir, shift, es, botol, monkeypatch):  # noqa: F811
+    monkeypatch.setattr(ledger, "LIMIT", 100_000)
+    hasil, body = push(client, auth, rusak(shift, kasir, (es, 1)))
+    assert hasil == ["rejected"] and body["results"][0]["reason"].startswith("stock_refused: Angkanya terlalu besar")
+    assert isi(botol) == (20, 160_000) and not StockDoc.objects.exists()
+
+
+def dihitung(shift, kasir, *botol, **lain):  # noqa: F811
+    """Event hitung botol. `botol`: (menu, hasil hitung)."""
+    return "stock.counted", rusak(shift, kasir, *botol, **{"at": timezone.now().isoformat(), "note": "Tutup shift"} | lain)[1]
+
+
+def test_hitung_botol_dari_hp(client, auth, kasir, shift, es, botol, manager_client):  # noqa: F811
+    event = dihitung(shift, kasir, (es, 18))
+    hasil, body = push(client, auth, event, event)
+    assert hasil == ["ok", "duplicate"] and body["stock"] == {str(es.pk): 18} and isi(botol) == (18, 144_000)
+    doc = StockDoc.objects.get()
+    assert (doc.kind, doc.note, doc.actor, doc.outlet, doc.business_date.isoformat()) == ("COUNT", "Tutup shift", kasir, botol.outlet, "2026-11-19")
+    assert selisih(doc) == (-2, -16_000) and doc.entries.get().counted == 18
+    assert "Dicatat oleh Andi" in manager_client.get(reverse("catatan", args=[doc.pk])).content.decode()
+    assert push(client, auth, dihitung(shift, kasir, (es, 0)))[0] == ["ok"] and isi(botol) == (0, 0)  # habis
+
+
+@pytest.mark.parametrize("lain", [{"lines": []}, {"lines": [{"product_id": str(uuid.uuid4()), "qty": -1}]}, {"at": "kemarin"},
+                                  {"lines": [{"product_id": str(uuid.uuid4()), "qty": 100_001}]}])
+def test_hitungan_salah_ditolak(client, auth, kasir, shift, es, botol, lain):  # noqa: F811
+    assert push(client, auth, dihitung(shift, kasir, (es, 1), **lain))[0] == ["rejected"] and isi(botol) == (20, 160_000)
+
+
+@pytest.fixture
+def jam(botol, shift):  # noqa: F811
+    """jam(n) = n jam sesudah HP menghitung. HP itu offline, dan hitungannya baru terkirim sekarang, 10 jam kemudian. `botol` sudah ada sejak sebelumnya."""
+    malam = timezone.now() - timedelta(hours=10)
+    StockEntry.objects.update(at=malam - timedelta(hours=5))
+    Shift.objects.update(business_date=timezone.localdate(malam))
+    return lambda n: malam + timedelta(hours=n)
+
+
+def catat(jenis, simpan, outlet, jam, *baris, tanggal=None):
+    """Catatan gudang dari dashboard pada `jam`."""
+    doc = StockDoc(kind=jenis, business_date=tanggal or timezone.localdate(jam), at=jam, outlet=outlet)
+    simpan(doc, list(baris))
+    return doc
+
+
+def test_hitungan_yang_terlambat_tidak_menelan_kejadian_sesudahnya(client, auth, kasir, shift, es, botol, outlet, jam):  # noqa: F811
+    ledger.receive(Item.bottle(es).pk, Kind.COOK, 90, 720_000)
+    batal = catat("SEND", warehouse.move, outlet, jam(-3), (es, 6))  # salah catat, dibatalkan sesudah HP menghitung
+    lama, lama_event = jual(shift, kasir, (es, 2), created_at=jam(-2).isoformat())
+    push(client, auth, lama_event, jual(shift, kasir, (es, 1), created_at=jam(-1).isoformat())[1], jual(shift, kasir, (es, 3), created_at=jam(1).isoformat())[1])
+    warehouse.cancel(batal, kasir)
+    catat("SEND", warehouse.move, outlet, jam(2), (es, 10))
+    catat("WASTE", warehouse.waste, outlet, jam(3), (botol, 1))
+    push(client, auth, ("sale.voided", {"sale_id": str(lama), "staff_id": str(kasir.pk), "voided_at": jam(4).isoformat(), "reason": "batal"}))
+    assert isi(botol)[0] == 25  # 20 - 2 - 1 - 3 + 10 - 1 + 2
+    push(client, auth, dihitung(shift, kasir, (es, 15), at=jam(0).isoformat()))
+    assert isi(botol)[0] == 23  # 15 dihitung, lalu - 3 terjual + 10 dikirim - 1 rusak + 2 di-void
+    doc = StockDoc.objects.get(kind="COUNT")
+    assert selisih(doc)[0] == -2 and doc.at == jam(0)  # saat dihitung tercatat 17, jadi yang hilang 2
+
+
+def test_catatan_susulan_bertanggal_sebelum_hitungan_sudah_ikut_terhitung(client, auth, kasir, shift, es, botol, outlet, jam):  # noqa: F811
+    ledger.receive(Item.bottle(es).pk, Kind.COOK, 90, 720_000)
+    catat("SEND", warehouse.move, outlet, jam(6), (es, 5), tanggal=timezone.localdate(jam(0)) - timedelta(days=1))
+    push(client, auth, dihitung(shift, kasir, (es, 25), at=jam(0).isoformat()))
+    assert isi(botol)[0] == 25 and selisih(StockDoc.objects.get(kind="COUNT"))[0] == 0
+
+
+def test_hitungan_terlambat_sesudah_hitungan_lain(client, auth, kasir, shift, es, botol, outlet, jam):  # noqa: F811
+    pagi = catat("COUNT", warehouse.count, outlet, jam(5), (botol, 12, None))
+    assert selisih(pagi) == (-8, -64_000)
+    push(client, auth, dihitung(shift, kasir, (es, 18), at=jam(0).isoformat()))
+    malam = StockDoc.objects.get(kind="COUNT", at=jam(0))
+    assert isi(botol) == (12, 96_000)  # hitungan yang terakhir tetap berlaku
+    assert (selisih(malam), selisih(pagi)) == ((-2, -16_000), (-6, -48_000))  # yang hilang malam itu 2, sisanya sesudahnya
+    push(client, auth, jual(shift, kasir, (es, 1), created_at=jam(-1).isoformat())[1], jual(shift, kasir, (es, 4), created_at=jam(1).isoformat())[1])
+    assert isi(botol) == (12, 96_000) and (selisih(malam)[0], selisih(pagi)[0]) == (-1, -2)  # masing-masing ke hitungan pertama sesudahnya
+    assert warehouse.recounted(malam) == ["Es Kopi Susu"] and not warehouse.recounted(pagi)
+
+
+def test_hitungan_botol_yang_hpp_nya_belum_diketahui(client, auth, kasir, shift, es, botol, outlet):  # noqa: F811
+    latte, teh = [Product.objects.create(category=es.category, name=nama, price=1) for nama in ("Latte", "Teh")]
+    ledger.receive(Item.bottle(latte).pk, Kind.COOK, 10, 70_000)  # HPP-nya baru diketahui di gudang
+    assert push(client, auth, dihitung(shift, kasir, (latte, 3), (teh, 4), (es, 20)))[0] == ["ok"]
+    assert isi(Item.bottle(latte, outlet)) == (3, 21_000) and StockEntry.objects.get(counted=3).kind == "OPENING"
+    teh = Item.bottle(teh, outlet)
+    assert (teh.qty, teh.unit_cost, teh.entries.count()) == (0, None, 0)  # dilewati, supaya HPP-nya tidak menjadi nol
+
+
+@pytest.mark.parametrize("buat", [rusak, dihitung])
+def test_event_stok_mengunci_buku_paling_awal(client, auth, kasir, shift, es, botol, buat):  # noqa: F811
+    with CaptureQueriesContext(connection) as q:
+        push(client, auth, buat(shift, kasir, (es, 1)))
+    assert dikunci_dulu(q.captured_queries, ["stock_stockdoc"])
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 4247e88..52e38fd 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -214,9 +214,9 @@ Response 200:
 ```
 
 ### GET /sync/master?version=41
-Jika tidak berubah: `{"changed": false, "version": 41, "server_time": "…", "min_app_version": "1.0.0"}`. Jika berubah:
+Jika tidak berubah: `{"changed": false, "version": 41, "server_time": "…", "min_app_version": "1.0.0", "stock": {"<product_id>": 12}}`. Jika berubah:
 ```json
-{"changed": true, "version": 42, "server_time": "…", "min_app_version": "1.0.0", "snapshot": {
+{"changed": true, "version": 42, "server_time": "…", "min_app_version": "1.0.0", "stock": {"<product_id>": 12}, "snapshot": {
   "card_base_url": "https://card.contoh.id",
   "resend_requested_at": null,
   "business": {"name": "Kopi Contoh", "receipt_footer": "IG @kopicontoh", "contact": "WA 0812…",
@@ -247,6 +247,7 @@ Jika tidak berubah: `{"changed": false, "version": 41, "server_time": "…", "mi
 - `resend_requested_at` diisi `manage.py request_resend` setelah restore backup (§10.4).
 - `stamp_rule` = `null` berarti owner belum mengatur stamp; app tidak menampilkan apa pun soal member. `terms_*` = ringkasan S&K yang dibacakan kasir (`loyalty/terms.py`).
 - `min_app_version` ada di setiap balasan, bukan di snapshot, karena ini setting server yang tidak menaikkan versi master.
+- `stock` = sisa botol di outlet HP itu, per ID menu, dan boleh minus. Juga ada di setiap balasan, termasuk balasan `POST /sync/push`, karena perubahan stok tidak menaikkan versi master. Isinya hanya menu aktif yang pakai stok dan pernah tercatat masuk di outlet itu. HPP tidak pernah dikirim ke HP.
 
 ### GET /products/{id}/photo
 Isi foto produk (`image/jpeg`, ≤ 480×480). 404 `not_found` jika produknya tidak punya foto.
@@ -262,7 +263,7 @@ Response:
              {"id": "…", "status": "duplicate"},
              {"id": "…", "status": "retry", "reason": "shift_unknown"},
              {"id": "…", "status": "rejected", "reason": "invalid_payload: items[0].qty"}],
- "server_time": "…", "master_version": 42}
+ "server_time": "…", "master_version": 42, "stock": {"<product_id>": 11}}
 ```
 
 | Status | Arti | Tindakan HP |
@@ -286,6 +287,8 @@ Server memproses event berurutan, masing-masing dalam savepoint sendiri, jadi sa
 | `member.registered` | phone, username, registered_at, consent_version, activation_token | hash token | — |
 | `card.issued` | member_code, staff_id, issued_at, activation_token | hash token | — |
 | `redeem.cancelled` | sale_id: stamp sudah dipotong tapi transaksinya tidak jadi | sudah ada REVERSE_REDEEM | — |
+| `stock.wasted` | id, shift_id, staff_id, at, note (alasan), lines: [{product_id, qty}] | id | shift belum ada |
+| `stock.counted` | sama dengan `stock.wasted`, tetapi `note` boleh kosong dan `qty` = hasil hitung (0 = habis) | id | shift belum ada |
 
 Contoh `sale.completed`:
 ```json
@@ -492,9 +495,10 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
 - **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
 - **Hitung stok** (COUNT) menyamakan stok dengan hasil hitung fisik di satu lokasi. Bedanya ditulis dengan HPP saat itu, dan yang cocok ditulis dengan `qty` 0 sebagai tanda sudah dihitung. Barang yang `unit_cost`-nya belum diketahui dicatat sebagai stok awal (OPENING), bukan selisih, dengan HPP gudang atau perkiraan dari resepnya. Dengan begitu yang terlanjur terjual tetap menjadi biaya lewat COST_FIX.
-- **Data yang terlambat sampai.** Penjualan atau void yang terjadi sebelum hitung stok, tetapi baru diterima sesudahnya, sudah ikut terhitung di hasil hitungnya. Server menulis entri biasa untuk kejadian itu, lalu entri kebalikannya di catatan hitung stok pertama sesudah kejadian. Stoknya tetap sama dengan hasil hitung, dan yang berubah hanya selisihnya. Waktunya memakai jam HP (`created_at`, `voided_at`) dan jam server saat hitungannya disimpan.
+- **Data yang terlambat sampai.** Penjualan atau void yang terjadi sebelum hitung stok, tetapi baru diterima sesudahnya, sudah ikut terhitung di hasil hitungnya. Server menulis entri biasa untuk kejadian itu, lalu entri kebalikannya di catatan hitung stok pertama sesudah kejadian. Stoknya tetap sama dengan hasil hitung, dan yang berubah hanya selisihnya. Waktunya memakai jam HP (`created_at`, `voided_at`, `at`), atau jam server untuk yang dicatat di dashboard.
+- **Hitungan yang terlambat sampai** (`stock.counted`, dihitung kasir saat tutup shift) disamakan dengan stok pada jam hitungannya, bukan stok sekarang. Yang terjadi sesudahnya tetapi lebih dulu diterima, misalnya kiriman pagi berikutnya, tetap berlaku di atas hasil hitung itu. Catatan dashboard yang tanggalnya sebelum hitungan dianggap sudah ikut terhitung. Kalau sudah ada hitungan lain sesudahnya, hitungan yang terakhir tetap berlaku dan hanya pembagian selisihnya yang berubah.
 - Hitung stok yang barangnya sudah dihitung lagi sesudahnya tidak bisa dibatalkan. Catatan lain yang tanggalnya sebelum hitung stok tetap bisa disimpan atau dibatalkan, dengan peringatan untuk menghitung ulang.
-- **Barang rusak** (WASTE) mengurangi stok di satu lokasi dan wajib berisi alasan. Melebihi stok boleh, seperti penjualan.
+- **Barang rusak** (WASTE) mengurangi stok di satu lokasi dan wajib berisi alasan. Melebihi stok boleh, seperti penjualan. Kasir mencatatnya di HP (`stock.wasted`): tanggalnya mengikuti shift, waktunya memakai jam HP tetapi tidak pernah melewati jam server, dan yang terlambat sampai diperlakukan sama seperti penjualan. Menu yang stoknya sudah dimatikan dilewati.
 - Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
 - Form resep membawa isi resep saat dibuka (`seen`). Kalau resepnya sudah berubah sejak itu, simpanannya ditolak dan isi terbarunya ditampilkan, supaya dua tab tidak saling membuang bahan. Isian yang sama persis dengan yang tersimpan tetap dianggap berhasil.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
@@ -502,7 +506,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Penjualan** (kode: `stock/selling.py`): setiap item transaksi yang diterima server mengurangi stok botol di outletnya, walaupun menjadi minus, lalu HPP-nya disalin ke `sales_saleitem.cost`. Tambahan HPP dari modifier ikut dihitung di sana, tetapi tidak di buku stok. Menu tanpa stok memakai HPP manual. HPP yang belum diketahui disimpan NULL, dan biayanya masuk COST_FIX saat kiriman pertamanya dicatat.
 - **Void**, dari HP maupun dashboard, membatalkan entri penjualannya, jadi botolnya kembali dengan nilai semula. Entri batalnya memakai tanggal bisnis penjualannya, karena laporan hari itu juga tidak menghitungnya lagi. Botol yang terbuka atau tumpah dicatat sebagai barang rusak.
 - Transaksi dan void tidak pernah ditolak karena stok. Kalau hitungan stoknya gagal, transaksinya tetap diterima, diberi tanda `stock_failed`, dan stoknya tidak berubah sama sekali.
-- Push yang berisi penjualan atau void mengambil kunci usaha sebelum event pertama diproses, dan void dari dashboard mengambilnya sebelum mengubah transaksinya. Jadi semuanya bergantian, bukan saling menunggu.
+- Push yang berisi penjualan, void, barang rusak, atau hitungan mengambil kunci usaha sebelum event pertama diproses, dan void dari dashboard mengambilnya sebelum mengubah transaksinya. Jadi semuanya bergantian, bukan saling menunggu.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
```

### L2

```diff L2
diff --git a/backend/api/push.py b/backend/api/push.py
index 0bd4b14..7e0760b 100644
--- a/backend/api/push.py
+++ b/backend/api/push.py
@@ -19,6 +19,7 @@ from catalog.models import Product
 from core.audit import record, rupiah
 from core.models import AuditLog, User, token_hash
 from core.text import clip
+from finance.models import ExpenseCategory
 from loyalty import members, stamps
 from loyalty.models import CardActivation
 from sales.models import CashMovement, Payment, Sale, SaleItem, SaleItemModifier, Shift
@@ -102,6 +103,8 @@ class CashMoved(BaseModel):
     direction: Literal["IN", "OUT"]
     amount: int = Field(gt=0)
     note: text(120) = ""
+    purpose: str | None = None
+    category_id: UUID | None = None
 
 
 def cash_moved(device, data):
@@ -109,8 +112,13 @@ def cash_moved(device, data):
     if CashMovement.objects.filter(pk=d.id).exists():
         return "duplicate"
     shift = shift_for(device, d.shift_id)
-    CashMovement.objects.create(id=d.id, shift=shift, staff=staff_for(device, d.staff_id), at=d.at,
-                                direction=d.direction, amount=d.amount, note=d.note)
+    purpose, category = d.purpose if d.direction == "OUT" else "", None
+    if purpose == "EXPENSE":
+        category = ExpenseCategory.objects.filter(pk=d.category_id).first()  # yang baru dinonaktifkan owner tetap berlaku
+    if not category and purpose not in ("DEPOSIT", "PURCHASE"):
+        purpose = ""  # tidak dikenal: uangnya sudah keluar, jadi tetap dicatat dan owner yang memilih jenisnya
+    CashMovement.objects.create(id=d.id, shift=shift, staff=staff_for(device, d.staff_id), at=d.at, direction=d.direction,
+                                amount=d.amount, note=d.note, purpose=purpose, category=category)
     recount(shift)
     return "ok"
 
diff --git a/backend/api/snapshot.py b/backend/api/snapshot.py
index 5534d49..602f3e6 100644
--- a/backend/api/snapshot.py
+++ b/backend/api/snapshot.py
@@ -6,6 +6,7 @@ from django.db.models import Q
 
 from catalog.models import Category, ModifierGroup, Product
 from core.models import User
+from finance.models import ExpenseCategory
 from loyalty import terms
 from loyalty.models import StampRule
 
@@ -51,6 +52,8 @@ def build_snapshot(device):
                              "options": [{"id": str(o.id), "name": o.name, "price_delta": o.price_delta}
                                          for o in g.options.all() if o.is_active]}
                             for g in ModifierGroup.objects.prefetch_related("options")],
+        # Jenis kas keluar yang bisa dipilih kasir. Yang bukan biaya usaha, mis. ambil pribadi, tetap dipilih owner di dashboard.
+        "expense_categories": [{"id": str(c.id), "name": c.name} for c in ExpenseCategory.ready().filter(is_active=True, in_profit=True)],
         "payment_methods": [m for m in tenant.payment_methods.split(",") if m],
         "card_base_url": settings.CARD_BASE_URL,
         "stamp_rule": _stamp_rule(),
diff --git a/backend/core/master.py b/backend/core/master.py
index ebb5a35..19c47f8 100644
--- a/backend/core/master.py
+++ b/backend/core/master.py
@@ -7,7 +7,7 @@ from django.db.models.signals import m2m_changed, post_delete, post_save
 MASTER_MODELS = [
     "core.Tenant", "core.Outlet", "core.User",
     "catalog.Category", "catalog.ModifierGroup", "catalog.ModifierOption", "catalog.Product",
-    "loyalty.StampRule",
+    "loyalty.StampRule", "finance.ExpenseCategory",
 ]
 MASTER_M2M = [("core.User", "outlets"), ("catalog.Product", "modifier_groups"), ("catalog.Product", "available_outlets"),
               ("loyalty.StampRule", "reward_products")]
diff --git a/backend/finance/migrations/0003_unduh_ulang_menu.py b/backend/finance/migrations/0003_unduh_ulang_menu.py
new file mode 100644
index 0000000..8c3c89c
--- /dev/null
+++ b/backend/finance/migrations/0003_unduh_ulang_menu.py
@@ -0,0 +1,14 @@
+from django.db import migrations
+from django.db.models import F
+
+
+def naikkan_versi(apps, schema_editor):
+    """Kategori pengeluaran baru ikut data menu di HP. Tanpa ini HP menunggu perubahan menu berikutnya untuk mengunduhnya."""
+    apps.get_model("core", "Tenant").objects.update(master_version=F("master_version") + 1)
+
+
+class Migration(migrations.Migration):
+
+    dependencies = [("finance", "0002_pengeluaran"), ("core", "0007_aksi_audit_member")]
+
+    operations = [migrations.RunPython(naikkan_versi, migrations.RunPython.noop)]
diff --git a/backend/finance/templates/finance/kas_keluar.html b/backend/finance/templates/finance/kas_keluar.html
index d483f33..7d789d2 100644
--- a/backend/finance/templates/finance/kas_keluar.html
+++ b/backend/finance/templates/finance/kas_keluar.html
@@ -1,7 +1,7 @@
 {% extends "finance/base.html" %}{% load rupiah %}
 {% block isi %}
 <h2>Kas keluar</h2>
-<p><small>Uang yang diambil kasir dari laci. Yang jenisnya belum dipilih belum dihitung di laba rugi. Beli bahan tetap dicatat di <a href="{% url 'pembelian_create' %}">Pembelian</a>, supaya stoknya bertambah.</small></p>
+<p><small>Uang yang diambil kasir dari laci. Kasir memilih jenisnya di HP, dan di sini bisa dibetulkan. Yang jenisnya belum dipilih belum dihitung di laba rugi. Beli bahan tetap dicatat di <a href="{% url 'pembelian_create' %}">Pembelian</a>, supaya stoknya bertambah.</small></p>
 {% include "reports/_filter.html" %}
 {% if kinds.rows %}
 {% if more %}<p><small>Baru {{ kinds.rows|length }} kas keluar terbaru yang tampil. Persempit tanggalnya untuk melihat yang lain.</small></p>{% endif %}
diff --git a/backend/sales/models.py b/backend/sales/models.py
index 8be5ff3..dbd24f7 100644
--- a/backend/sales/models.py
+++ b/backend/sales/models.py
@@ -46,7 +46,7 @@ class CashMovement(TenantScoped):
     direction = models.CharField(max_length=3, choices=Direction.choices)
     amount = models.BigIntegerField()
     note = models.CharField(max_length=120, blank=True)
-    purpose = models.CharField(max_length=8, choices=Purpose.choices, blank=True)  # jenis kas keluar, dipilih owner. Kosong = belum dipilih
+    purpose = models.CharField(max_length=8, choices=Purpose.choices, blank=True)  # jenis kas keluar, dipilih kasir di HP atau owner di dashboard. Kosong = belum dipilih
     category = models.ForeignKey("finance.ExpenseCategory", on_delete=models.PROTECT, null=True, related_name="+")  # hanya untuk EXPENSE
 
     @property
diff --git a/backend/tests/test_finance.py b/backend/tests/test_finance.py
index 0fee8a9..af66ed6 100644
--- a/backend/tests/test_finance.py
+++ b/backend/tests/test_finance.py
@@ -227,6 +227,38 @@ def test_kas_dari_hp_belum_punya_jenis(client, auth, kasir):  # noqa: F811
     assert push(client, auth, es)[0] == ["duplicate"] and CashMovement.objects.get().purpose == "DEPOSIT"  # HP mengirim ulang
 
 
+def test_kasir_memilih_jenisnya_di_hp(client, auth, kasir, tctx):  # noqa: F811
+    lain = Tenant.objects.create(name="Usaha lain")
+    with tenant_context(lain.pk):
+        asing = ExpenseCategory.ready().first()
+    es = ExpenseCategory.ready().get(name="Lain-lain")
+    ExpenseCategory.objects.filter(pk=es.pk).update(is_active=False)  # dimatikan owner saat HP-nya offline
+    shift = uuid.uuid4()
+    push(client, auth, shift_opened(shift, kasir))
+
+    def catat(arah="OUT", **jenis):
+        event, data = cash_moved(shift, kasir, direction=arah)
+        assert push(client, auth, (event, data | jenis))[0] == ["ok"]  # apa pun jenisnya, uangnya sudah keluar
+        move = CashMovement.objects.get(pk=data["id"])
+        return move.purpose, move.category
+
+    assert catat(purpose="EXPENSE", category_id=str(es.pk)) == ("EXPENSE", es)
+    assert catat(purpose="DEPOSIT", category_id=str(es.pk)) == ("DEPOSIT", None) and catat(purpose="PURCHASE") == ("PURCHASE", None)
+    for salah in ({"purpose": "EXPENSE"}, {"purpose": "EXPENSE", "category_id": str(asing.pk)}, {"purpose": "NGAWUR"}, {"purpose": None}):
+        assert catat(**salah) == ("", None)
+    assert catat("IN", purpose="EXPENSE", category_id=str(es.pk)) == ("", None)
+
+
+def test_kategori_dikirim_ke_hp(owner_client, auth, tctx):
+    kirim = lambda versi=0: owner_client.get(f"/api/v1/sync/master?version={versi}", **auth).json()  # noqa: E731
+    nama = [k["name"] for k in kirim()["snapshot"]["expense_categories"]]
+    assert nama == ["Bensin dan parkir", "Gaji", "Lain-lain", "Listrik, air, dan gas", "Perbaikan", "Perlengkapan", "Promosi", "Sewa tempat"]
+    versi = kirim()["version"]
+    assert kirim(versi)["changed"] is False
+    owner_client.post(reverse("biaya_update", args=[ExpenseCategory.objects.get(name="Gaji").pk]), {"name": "Gaji", "in_profit": "on"})  # dinonaktifkan
+    assert "Gaji" not in [k["name"] for k in kirim(versi)["snapshot"]["expense_categories"]]
+
+
 def test_kas_keluar_usaha_lain_tidak_tersentuh(owner_client, ambil):
     punya = ambil(15_000)
     lain = Tenant.objects.create(name="Usaha lain")
diff --git a/backend/tests/test_master_version.py b/backend/tests/test_master_version.py
index fbc4557..27f6e1f 100644
--- a/backend/tests/test_master_version.py
+++ b/backend/tests/test_master_version.py
@@ -1,3 +1,7 @@
+from importlib import import_module
+
+from django.apps import apps
+
 from catalog.models import Category, Product
 from core.models import Tenant, User
 
@@ -26,6 +30,12 @@ def test_login_timestamp_does_not_bump_version(tctx):
     assert version(tctx) == v
 
 
+def test_naik_versi_server_membuat_hp_mengunduh_kategori(tctx):
+    v = version(tctx)
+    import_module("finance.migrations.0003_unduh_ulang_menu").naikkan_versi(apps, None)
+    assert version(tctx) == v + 1
+
+
 def test_saving_stale_tenant_keeps_counters(tctx):
     stale = Tenant.objects.get(pk=tctx.pk)
     Category.objects.create(name="Kopi")  # versi di database naik, objek `stale` tidak tahu
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 52e38fd..3b39e96 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -95,7 +95,7 @@ KaffePOS/
 | PIN staf (diverifikasi offline di HP) | PBKDF2-SHA256 format Django `pbkdf2_sha256$iterasi$salt$hash` dengan iterasi rendah (awal 20.000). Jumlah iterasi adalah kenop kalibrasi: setel di HP termurah supaya verifikasi < 300 ms. PIN terpisah dari password dashboard |
 
 ### 3.4 Versi master data
-- `Tenant.master_version` (bigint) naik +1 setiap kali data master berubah: profil usaha, Outlet, Category, Product, ModifierGroup, ModifierOption, staf (User), StampRule, termasuk relasi M2M-nya.
+- `Tenant.master_version` (bigint) naik +1 setiap kali data master berubah: profil usaha, Outlet, Category, Product, ModifierGroup, ModifierOption, staf (User), StampRule, kategori pengeluaran, termasuk relasi M2M-nya.
 - Satu receiver sinyal (`post_save`, `post_delete`, `m2m_changed`) untuk daftar model tersebut menjalankan `UPDATE … SET master_version = master_version + 1`. Karena `ATOMIC_REQUESTS`, kenaikan versi commit bersama perubahannya.
 - Penyimpanan yang hanya mengubah `last_login` diabaikan.
 - Aturan: jangan memakai `QuerySet.update()`/`bulk_update()` pada model master, karena keduanya tidak memicu sinyal.
@@ -138,7 +138,7 @@ KaffePOS/
 | Tabel | Kolom utama | Kunci / index |
 |---|---|---|
 | `sales_shift` | outlet_id, device_id, staff_id, opened_at, opening_cash, business_date, closed_at, closed_by_id, counted_cash, expected_cash, reported_count & reported_total (jumlah & total penjualan versi HP), received_at | index (tenant, business_date) |
-| `sales_cashmovement` | shift_id, staff_id, at, direction (IN/OUT), amount, note, purpose (kas keluar: EXPENSE/DEPOSIT/PURCHASE, kosong = belum dipilih owner), category_id (hanya EXPENSE) | index shift_id |
+| `sales_cashmovement` | shift_id, staff_id, at, direction (IN/OUT), amount, note, purpose (kas keluar: EXPENSE/DEPOSIT/PURCHASE, kosong = belum dipilih), category_id (hanya EXPENSE) | index shift_id |
 | `sales_sale` | outlet_id, device_id, shift_id, staff_id, receipt_no, created_at, received_at, business_date, local_hour, customer_label, member_id, member_ref, subtotal, discount_total, discount_reason, tax_total, rounding, total, tax_enabled, tax_rate_bp, tax_inclusive, rounding_unit, status (COMPLETED/VOIDED), voided_at, voided_by_id, void_approved_by_id, void_reason, voided_on_dashboard, discount_approved_by_id, stamps_earned, flags, duration_s, online | index (tenant, business_date, outlet_id), shift_id, receipt_no, member_id |
 | `sales_saleitem` | sale_id, product_id (tanpa FK), name, category_name, qty, unit_price, modifiers_total, discount, line_total, cost (HPP seluruh qty saat diterima, NULL = belum diketahui), is_reward, earns_stamp, note | index sale_id |
 | `sales_saleitemmodifier` | sale_item_id, option_id (tanpa FK), group_name, name, price_delta | index sale_item_id |
@@ -234,6 +234,7 @@ Jika tidak berubah: `{"changed": false, "version": 41, "server_time": "…", "mi
   "modifier_groups": [{"id": "…", "name": "Ukuran", "required": true, "multi": false, "sort": 1,
                        "options": [{"id": "…", "name": "Regular", "price_delta": 0},
                                    {"id": "…", "name": "Large", "price_delta": 5000}]}],
+  "expense_categories": [{"id": "…", "name": "Bensin dan parkir"}],
   "payment_methods": ["CASH", "QRIS", "TRANSFER", "EWALLET"],
   "stamp_rule": {"version": 3, "stamps_per_reward": 10, "daily_cap": 10,
                  "reward_product_ids": ["…"],
@@ -241,6 +242,7 @@ Jika tidak berubah: `{"changed": false, "version": 41, "server_time": "…", "mi
 }}
 ```
 - Isinya hanya produk aktif yang tersedia di outlet itu, dan staf aktif yang punya akses ke outlet itu (owner selalu ikut).
+- `expense_categories` = kategori pengeluaran aktif yang masuk laba rugi, untuk jenis kas keluar. Yang bukan biaya usaha, mis. ambil pribadi, tidak dikirim.
 - `payment_methods` = metode aktif dari profil usaha (PRD M-06). `outlet.qris_image` dan `business.logo` ikut snapshot sebagai base64 supaya tetap tampil saat offline; jika snapshot membesar, pindahkan seperti foto produk.
 - `products[].photo` hanya hash isi fotonya. Byte-nya diambil lewat `GET /products/{id}/photo`, dan hanya untuk hash yang belum ada di HP.
 - Server membaca `master_version` **sebelum** mengambil data. Jika ada perubahan di antara keduanya, HP mendapat data yang lebih baru dengan label versi lama, lalu mengunduh ulang di siklus berikutnya. Jadi tidak ada perubahan yang terlewat.
@@ -280,7 +282,7 @@ Server memproses event berurutan, masing-masing dalam savepoint sendiri, jadi sa
 | `type` | Isi `data` | Kunci idempotensi | `retry` jika |
 |---|---|---|---|
 | `shift.opened` | shift_id, staff_id, opened_at, opening_cash | shift_id | — |
-| `cash.moved` | id, shift_id, staff_id, at, direction, amount, note | id | shift belum ada |
+| `cash.moved` | id, shift_id, staff_id, at, direction, amount, note, purpose (kas keluar: EXPENSE/DEPOSIT/PURCHASE atau kosong), category_id (hanya EXPENSE). Dua yang terakhir opsional; jenis yang tidak dikenal menjadi "Belum dipilih", tidak ditolak | id | shift belum ada |
 | `sale.completed` | lihat contoh di bawah | sale_id | shift belum ada |
 | `sale.voided` | sale_id, staff_id, approved_by_id, voided_at, reason | status sale sudah VOIDED | sale belum ada |
 | `shift.closed` | shift_id, staff_id (penutup), closed_at, counted_cash, sales_count, sales_total | closed_at sudah terisi | shift belum ada |
```

### L3

```diff L3
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 3b39e96..4c920cf 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -372,7 +372,7 @@ State memakai `ChangeNotifier` + `ListenableBuilder` bawaan Flutter, tanpa libra
 
 | Tabel | Isi |
 |---|---|
-| `meta` (key, value) | last_sync_at, clock_skew_ms, min_app_version, revoked, last_error, status kunci PIN (pin_fails, pin_locked_until), setting printer (printer_address, printer_name, paper_width, auto_print), resend_applied (M5). Token device ada di `flutter_secure_storage`; nomor device & outlet dibaca dari snapshot |
+| `meta` (key, value) | stock (sisa botol dari server), last_sync_at, clock_skew_ms, min_app_version, revoked, last_error, status kunci PIN (pin_fails, pin_locked_until), setting printer (printer_address, printer_name, paper_width, auto_print), resend_applied (M5). Token device ada di `flutter_secure_storage`; nomor device & outlet dibaca dari snapshot |
 | `master_snapshot` (version, json) | 1 baris: snapshot master utuh, dimuat ke memori saat app dibuka. `version` adalah versi master yang dikirim ke `GET /sync/master` |
 | `shifts` | id, staff_id, opened_at, opening_cash, closed_at, counted_cash (`business_date` dihitung server) |
 | `cash_movements` | id, shift_id, at, direction, amount, note |
@@ -394,17 +394,18 @@ sync():
       batch = outbox PENDING urut seq, maks 100
       if batch kosong: break
       res = POST /sync/push
-      ok/duplicate → SENT · rejected → REJECTED (+alasan) · retry → attempts += 1
+      ok/duplicate → SENT · rejected → REJECTED (+alasan) · retry → attempts += 1; simpan res.stock (1 transaksi)
       if semua hasil batch = retry: break        # tidak ada kemajuan, tunggu siklus berikutnya
     res = GET /sync/master?version=meta.master_version
     if res.changed: ganti master_snapshot (1 transaksi), muat ulang ke memori
-    simpan last_sync_at, min_app_version & selisih jam (server_time − jam HP)
+    simpan res.stock, last_sync_at, min_app_version & selisih jam (server_time − jam HP)
   catch error jaringan: diam, coba lagi di pemicu berikutnya
   finally: sedang_sync = false
 ```
 - **Pemicu**: setelah transaksi selesai, perubahan jaringan (`connectivity_plus`), timer 5 menit selama app terbuka, `workmanager` ±15 menit di background, dan tombol "Sync sekarang".
 - Sync foreground dan background kadang jalan bersamaan dan mengirim event yang sama. Ini aman karena server idempotent, jadi tidak perlu kunci antar-isolate.
 - **Foto menu** diunduh setelah sync berhasil, di luar `sync()`, supaya internet lambat tidak menahan pengiriman transaksi. Yang diambil hanya hash yang belum ada di `photos`; hash yang tidak dipakai lagi dihapus. Unduhan yang gagal dicoba lagi setelah sync berikutnya, dan selama itu tile menu tampil tanpa foto.
+- **Sisa botol** di layar = angka terakhir dari server, lalu semua event PENDING di HP ini diterapkan berurutan: penjualan dan barang rusak mengurangi, void mengembalikan, hitungan menggantikan. Angka server disimpan dalam transaksi yang sama dengan perubahan status event, jadi tidak ada yang terhitung dua kali. Penjualan HP lain di outlet yang sama baru terlihat setelah sync.
 - Jika `snapshot.resend_requested_at` berbeda dari `meta.resend_applied`, server baru dipulihkan dari backup: **semua** event SENT yang masih disimpan (7 hari) kembali ke PENDING, dan `resend_applied` diperbarui di transaksi yang sama. Bukan hanya event sesudah waktu backup, karena HP yang sempat offline bisa mengirim event lama sesudah backup itu.
 - Error yang bukan gangguan jaringan dilaporkan sekali per gangguan (§9), tidak tiap siklus sync, supaya kuota gratisnya tidak habis.
 - Jika versi app < `min_app_version`: sync & tutup shift tetap boleh, tapi buka shift baru diblokir.
diff --git a/mobile/lib/app/app_state.dart b/mobile/lib/app/app_state.dart
index a33b049..2a86be3 100644
--- a/mobile/lib/app/app_state.dart
+++ b/mobile/lib/app/app_state.dart
@@ -76,6 +76,7 @@ class AppState extends ChangeNotifier {
   Staff? staff;
   Shift? shift;
   Map<String, Uint8List> photos = {}; // foto menu: hash → JPEG
+  Map<String, int> stock = {}; // sisa botol per id menu, boleh minus; menu yang tidak ada di sini tidak dihitung
 
   bool online = false;
   bool revoked = false;
@@ -100,6 +101,7 @@ class AppState extends ChangeNotifier {
   Future<void> load() async {
     if (snapshot?.version != await store.snapshotVersion()) snapshot = await store.loadSnapshot();
     shift = await store.openShift();
+    stock = await store.stock();
     pending = await store.pendingCount();
     rejectedCount = (await store.rejected()).length;
     oldestPending = DateTime.tryParse(await store.oldestPendingAt() ?? '');
diff --git a/mobile/lib/data/sales_store.dart b/mobile/lib/data/sales_store.dart
index 3f99f73..32b59ee 100644
--- a/mobile/lib/data/sales_store.dart
+++ b/mobile/lib/data/sales_store.dart
@@ -134,6 +134,41 @@ extension SalesStore on Store {
             {'sale_id': saleId, 'staff_id': staffId, 'approved_by_id': approvedById, 'voided_at': isoUtc(now), 'reason': reason}, now);
       });
 
+  /// Sisa botol per id menu: angka terakhir dari server, lalu semua kejadian di HP ini yang belum sampai ke sana (desain §6.3).
+  /// Hanya menu yang dikirim server; kosong = stok belum dipakai di outlet ini.
+  Future<Map<String, int>> stock() async {
+    final left = <String, int>{};
+    void change(Object? lines, int Function(int left, int qty) result) {
+      for (final l in (lines as List).cast<Map<String, dynamic>>()) {
+        final id = l['product_id'] as String;
+        if (left.containsKey(id)) left[id] = result(left[id]!, l['qty'] as int);
+      }
+    }
+
+    // Satu query, supaya angka server dan antreannya selalu dari saat yang sama walaupun sync background sedang menulis.
+    final rows = await db.rawQuery("SELECT 0 AS seq, 'stock' AS type, value AS payload FROM meta WHERE key = 'stock' "
+        "UNION ALL SELECT seq, type, payload FROM outbox WHERE status = 'PENDING' ORDER BY seq");
+    for (final row in rows) {
+      final data = jsonDecode(row['payload'] as String) as Map<String, dynamic>;
+      switch (row['type']) {
+        case 'stock':
+          left.addAll(data.cast<String, int>());
+        case 'sale.completed':
+          change(data['items'], (left, qty) => left - qty);
+        case 'sale.voided':
+          for (final sale in await db.query('sales', columns: ['payload'], where: 'id = ?', whereArgs: [data['sale_id']])) {
+            change((jsonDecode(sale['payload'] as String) as Map)['items'], (left, qty) => left + qty);
+          }
+        case 'stock.wasted':
+          change(data['lines'], (left, qty) => left - qty);
+        case 'stock.counted':
+          change(data['lines'], (_, qty) => qty);
+      }
+      if (left.isEmpty) break;
+    }
+    return left;
+  }
+
   Future<ShiftRecap> recap(Shift shift) async {
     var cashSales = 0, salesTotal = 0, cashIn = 0, cashOut = 0;
     final sales = await db.query('sales', where: "shift_id = ? AND status = 'COMPLETED'", whereArgs: [shift.id]);
diff --git a/mobile/lib/data/store.dart b/mobile/lib/data/store.dart
index fccf453..e4d9537 100644
--- a/mobile/lib/data/store.dart
+++ b/mobile/lib/data/store.dart
@@ -90,9 +90,13 @@ class Store {
   Future<List<OutboxRow>> rejected() async =>
       [for (final r in await db.query('outbox', where: "status = 'REJECTED'", orderBy: 'seq DESC')) OutboxRow(r)];
 
+  /// Simpan sisa botol dari server (`stock`, desain §5): id menu → jumlah. Server versi lama tidak mengirimnya.
+  Future<void> saveStock(Object? stock, [DatabaseExecutor? tx]) => (tx ?? db)
+      .insert('meta', {'key': 'stock', 'value': jsonEncode(stock ?? {})}, conflictAlgorithm: ConflictAlgorithm.replace);
+
   /// Terapkan hasil POST /sync/push (desain §5): ok/duplicate → SENT, rejected → REJECTED, retry → tetap antre,
-  /// kecuali void yang penjualannya sudah ditolak.
-  Future<void> applyResults(List<dynamic> results) => db.transaction((tx) async {
+  /// kecuali void yang penjualannya sudah ditolak. [stock] sudah memuat yang terkirim, jadi keduanya disimpan sekaligus.
+  Future<void> applyResults(List<dynamic> results, {Object? stock}) => db.transaction((tx) async {
         for (final r in results.cast<Map<String, dynamic>>()) {
           switch (r['status']) {
             case 'ok' || 'duplicate':
@@ -106,6 +110,7 @@ class Store {
           }
         }
         await _rejectOrphanVoids(tx);
+        await saveStock(stock, tx);
       });
 
   /// Penjualan yang ditolak tidak pernah ada di server, jadi void-nya dibalas retry terus. Tanpa ini HP selamanya
diff --git a/mobile/lib/sync/sync_engine.dart b/mobile/lib/sync/sync_engine.dart
index 13357a4..35f8f93 100644
--- a/mobile/lib/sync/sync_engine.dart
+++ b/mobile/lib/sync/sync_engine.dart
@@ -30,13 +30,14 @@ class SyncEngine {
         final pending = await store.pendingCount();
         final res = await api.push([for (final e in batch) e.toEvent()], math.max(0, pending - batch.length));
         final results = res['results'] as List;
-        await store.applyResults(results);
+        await store.applyResults(results, stock: res['stock']);
         if (results.every((r) => r['status'] == 'retry')) break; // tidak ada kemajuan; coba lagi siklus berikutnya
       }
       final master = await api.master(await store.snapshotVersion());
       if (master['changed'] == true) {
         await store.saveSnapshot(master['version'] as int, master['snapshot'] as Map<String, dynamic>);
       }
+      await store.saveStock(master['stock']);
       await store.setMeta('min_app_version', master['min_app_version'] as String?);
       final now = _clock().toUtc();
       await store.setMeta('last_sync_at', isoUtc(now));
diff --git a/mobile/test/app_state_test.dart b/mobile/test/app_state_test.dart
index 75004fe..0dff5c5 100644
--- a/mobile/test/app_state_test.dart
+++ b/mobile/test/app_state_test.dart
@@ -85,6 +85,29 @@ void main() {
     expect(server.pushed.last['data'], allOf(containsPair('sales_count', 0), containsPair('sales_total', 0)));
   });
 
+  test('sisa botol: ikut turun saat offline, lalu mengikuti server', () async {
+    server.stock = {'p-americano': 5};
+    await activateAndLogin();
+    await state.openShift(0);
+    expect(state.stock, {'p-americano': 5});
+
+    server.offline = true;
+    state.cart.add(state.snapshot!.products[1], const [], qty: 6);
+    await state.checkout({'method': 'CASH', 'amount': 90000});
+    await state.syncNow();
+    expect(state.stock, {'p-americano': -1});
+
+    server
+      ..offline = false
+      ..stock = {'p-americano': 2}; // HP lain juga menjual, lalu ada kiriman
+    await state.syncNow();
+    expect([state.pending, state.stock], [0, {'p-americano': 2}]);
+
+    server.stock = null; // server versi lama
+    await state.syncNow();
+    expect(state.stock, isEmpty);
+  });
+
   test('shift > 24 jam: transaksi baru ditahan, keranjang yang sudah terisi boleh diselesaikan', () async {
     await activateAndLogin();
     expect(state.mustCloseShift, isFalse); // belum ada shift
diff --git a/mobile/test/fake_server.dart b/mobile/test/fake_server.dart
index 5e313ee..0f8e462 100644
--- a/mobile/test/fake_server.dart
+++ b/mobile/test/fake_server.dart
@@ -16,6 +16,7 @@ class FakeServer {
   String minAppVersion = '1.0.0';
   Map<String, dynamic> snapshot = snapshotJson();
   Map<String, List<int>> photos = {}; // id produk → isi foto
+  Map<String, int>? stock = {}; // id produk → sisa botol; null = server versi lama
   String Function(Map<String, dynamic> event) statusFor = (_) => 'ok';
   int? failStatus;
   bool offline = false;
@@ -61,6 +62,7 @@ class FakeServer {
         ],
         'server_time': serverTime,
         'master_version': masterVersion,
+        'stock': ?stock,
       }, 200);
     }
     if (path.endsWith('/members/lookup')) {
@@ -79,7 +81,7 @@ class FakeServer {
           : http.Response.bytes(bytes, 200, headers: {'content-type': 'image/jpeg'});
     }
     final version = int.parse(request.url.queryParameters['version']!);
-    final body = {'version': masterVersion, 'server_time': serverTime, 'min_app_version': minAppVersion};
+    final body = {'version': masterVersion, 'server_time': serverTime, 'min_app_version': minAppVersion, 'stock': ?stock};
     if (version == masterVersion) return _json({...body, 'changed': false}, 200);
     snapshotsSent++;
     return _json({...body, 'changed': true, 'snapshot': snapshot}, 200);
diff --git a/mobile/test/sales_store_test.dart b/mobile/test/sales_store_test.dart
index 4570cf7..f3320aa 100644
--- a/mobile/test/sales_store_test.dart
+++ b/mobile/test/sales_store_test.dart
@@ -77,6 +77,39 @@ void main() {
     });
   });
 
+  test('sisa botol: angka server dikurangi yang belum terkirim, menurut urutan kejadiannya', () async {
+    Map<String, dynamic> jual(int kopi, int teh) => {
+          ...sale(shift.id),
+          'items': [
+            {'product_id': 'kopi', 'qty': kopi},
+            {'product_id': 'kopi', 'qty': 1}, // dua baris dengan opsi berbeda
+            {'product_id': 'teh', 'qty': teh},
+            {'product_id': 'air', 'qty': 9}, // tidak pakai stok
+          ],
+        };
+    Future<void> catat(String type, int qty) => store.addEvent(store.db, type, {
+          'lines': [
+            {'product_id': 'kopi', 'qty': qty},
+            {'product_id': 'air', 'qty': 7},
+          ],
+        }, t0);
+
+    final batal = await save(store, jual(2, 1));
+    expect(await store.stock(), isEmpty); // server belum pernah mengirim angkanya
+    await store.saveStock({'kopi': 10, 'teh': 0});
+    expect(await store.stock(), {'kopi': 7, 'teh': -1});
+    await store.voidSale(saleId: batal['sale_id'] as String, staffId: 'u-kasir', reason: 'salah', now: t0);
+    await catat('stock.wasted', 4);
+    expect(await store.stock(), {'kopi': 6, 'teh': 0});
+    await catat('stock.counted', 5);
+    await save(store, jual(1, 1));
+    expect(await store.stock(), {'kopi': 3, 'teh': -1});
+
+    // Terkirim: angka server yang datang bersama jawabannya sudah memuat semuanya.
+    await store.applyResults([for (final e in await store.pendingBatch(100)) {'id': e.eventId, 'status': 'ok'}], stock: {'kopi': 3, 'teh': -1});
+    expect(await store.stock(), {'kopi': 3, 'teh': -1});
+  });
+
   test('riwayat tidak dipotong, terbaru di atas (PRD K-15)', () async {
     final batch = store.db.batch();
     for (var i = 0; i < 600; i++) {
```

### L4

```diff L4
diff --git a/mobile/lib/ui/pos_page.dart b/mobile/lib/ui/pos_page.dart
index 6d3c2fc..64aad51 100644
--- a/mobile/lib/ui/pos_page.dart
+++ b/mobile/lib/ui/pos_page.dart
@@ -130,6 +130,7 @@ class _PosPageState extends State<PosPage> {
                       _ProductTile(p,
                           photo: state.photos[p.photo],
                           qty: inCart[p.id] ?? 0,
+                          sisa: state.stock[p.id],
                           opsional: snap.groupsOf(p).isNotEmpty && !snap.groupsOf(p).any((g) => g.required),
                           onTap: () => _add(p),
                           onOpsi: () => _add(p, chooseOptions: true)),
@@ -258,11 +259,12 @@ class _PosPageState extends State<PosPage> {
 /// Tile menu. Lencana jumlah menandai produk yang sudah di keranjang, jadi kasir langsung tahu ketukannya tercatat.
 class _ProductTile extends StatelessWidget {
   const _ProductTile(this.product,
-      {this.photo, required this.qty, required this.opsional, required this.onTap, required this.onOpsi});
+      {this.photo, required this.qty, this.sisa, required this.opsional, required this.onTap, required this.onOpsi});
 
   final Product product;
   final Uint8List? photo;
   final int qty;
+  final int? sisa; // botol di outlet sebelum isi keranjang ini terjual; null = menu ini tidak dihitung stoknya
   final bool opsional; // punya opsi yang tidak wajib: beri tombol, karena ketukan biasa langsung masuk keranjang
   final VoidCallback onTap, onOpsi;
 
@@ -273,6 +275,7 @@ class _ProductTile extends StatelessWidget {
   Widget build(BuildContext context) {
     final picked = qty > 0;
     final huruf = Theme.of(context).textTheme;
+    final tersisa = sisa == null ? null : sisa! - qty; // habis atau minus tetap bisa dijual, hanya ditandai merah
     final teks = Padding(
       padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
       child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
@@ -281,7 +284,22 @@ class _ProductTile extends StatelessWidget {
           child: Text(product.name,
               maxLines: 2, overflow: TextOverflow.ellipsis, style: huruf.titleMedium?.copyWith(height: 1.25)),
         ),
-        Text(rp(product.price), style: huruf.bodyMedium?.copyWith(color: picked ? Warna.diAksenLembut : Warna.teksRedup)),
+        Padding(
+          padding: EdgeInsets.only(right: opsional ? 22 : 0), // tempat ikon opsi
+          child: FittedBox(
+            fit: BoxFit.scaleDown,
+            child: Text.rich(
+              TextSpan(text: rp(product.price), children: [
+                if (tersisa != null)
+                  TextSpan(
+                    text: '   Sisa $tersisa',
+                    style: TextStyle(fontWeight: FontWeight.w600, color: tersisa > 0 ? null : Warna.diBahaya),
+                  ),
+              ]),
+              style: huruf.bodyMedium?.copyWith(color: picked ? Warna.diAksenLembut : Warna.teksRedup),
+            ),
+          ),
+        ),
       ]),
     );
     return Card(
diff --git a/mobile/test/pages_test.dart b/mobile/test/pages_test.dart
index 2e6a300..bee391f 100644
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -111,6 +111,29 @@ void main() {
     expect(find.widgetWithText(Badge, '2'), findsOneWidget);
   });
 
+  testWidgets('tile menunjukkan sisa botol, merah saat habis atau minus, dan tetap bisa dijual', (tester) async {
+    final state = await _state(tester);
+    state.stock = {'p-americano': 2};
+    await tester.pumpWidget(_app(PosPage(state)));
+    Color? warna(String teks) {
+      Color? hasil;
+      tester.widget<Text>(find.text(teks)).textSpan!.visitChildren((s) {
+        if ((s as TextSpan).text!.contains('Sisa')) hasil = s.style!.color;
+        return true;
+      });
+      return hasil;
+    }
+
+    expect(find.text('Rp18.000'), findsOneWidget); // Es Kopi Susu tidak dihitung stoknya
+    expect(warna('Rp15.000   Sisa 2'), isNull);
+    for (final sisa in [1, 0, -1]) {
+      await tester.tap(find.text('Americano'));
+      await tester.pump();
+      expect(warna('Rp15.000   Sisa $sisa'), sisa > 0 ? isNull : Warna.diBahaya); // isi keranjang langsung dihitung
+    }
+    expect(state.cart.itemCount, 3);
+  });
+
   testWidgets('10 produk terlihat utuh di 360×760 saat bar keranjang tampil', (tester) async {
     tester.view.physicalSize = const Size(720, 1520);
     tester.view.devicePixelRatio = 2;
@@ -121,6 +144,7 @@ void main() {
     json['products'] = [for (var i = 0; i < 20; i++) {...contoh, 'id': 'p$i', 'name': 'Menu $i'}];
     state
       ..snapshot = Snapshot(2, json)
+      ..stock = {for (var i = 0; i < 20; i++) 'p$i': 12}
       ..online = true;
     state.cart.add(state.snapshot!.products.first, const []);
     await tester.pumpWidget(_app(PosPage(state)));
diff --git a/mobile/test/tampilan_test.dart b/mobile/test/tampilan_test.dart
index 14a68bf..882f164 100644
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -55,6 +55,7 @@ void main() {
     final store = (await tester.runAsync(memoryStore))!;
     state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false)
       ..snapshot = snap
+      ..stock = {'p-eskopi': -128, 'p-americano': 1250}
       ..staff = snap.staff.first;
     state.cart
       ..add(snap.products[0], [snap.groupsOf(snap.products[0]).first.options[1]], qty: 3, note: 'kurang manis')
diff --git a/mobile/test/theme_test.dart b/mobile/test/theme_test.dart
index 22df442..32fa936 100644
--- a/mobile/test/theme_test.dart
+++ b/mobile/test/theme_test.dart
@@ -34,6 +34,7 @@ void main() {
     'peringatan': (Warna.diPeringatan, Warna.peringatan),
     'bahaya': (Warna.diBahaya, Warna.bahaya),
     'bahaya di latar': (Warna.diBahaya, Warna.latar),
+    'bahaya di aksen lembut': (Warna.diBahaya, Warna.aksenLembut), // sisa botol di tile yang sudah dipilih
     'sukses': (Warna.diSukses, Warna.sukses),
   };
   for (final MapEntry(key: nama, value: (teks, latar)) in pasanganTeks.entries) {
```

### L5

```diff L5
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 4c920cf..9fe0c70 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -501,7 +501,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Data yang terlambat sampai.** Penjualan atau void yang terjadi sebelum hitung stok, tetapi baru diterima sesudahnya, sudah ikut terhitung di hasil hitungnya. Server menulis entri biasa untuk kejadian itu, lalu entri kebalikannya di catatan hitung stok pertama sesudah kejadian. Stoknya tetap sama dengan hasil hitung, dan yang berubah hanya selisihnya. Waktunya memakai jam HP (`created_at`, `voided_at`, `at`), atau jam server untuk yang dicatat di dashboard.
 - **Hitungan yang terlambat sampai** (`stock.counted`, dihitung kasir saat tutup shift) disamakan dengan stok pada jam hitungannya, bukan stok sekarang. Yang terjadi sesudahnya tetapi lebih dulu diterima, misalnya kiriman pagi berikutnya, tetap berlaku di atas hasil hitung itu. Catatan dashboard yang tanggalnya sebelum hitungan dianggap sudah ikut terhitung. Kalau sudah ada hitungan lain sesudahnya, hitungan yang terakhir tetap berlaku dan hanya pembagian selisihnya yang berubah.
 - Hitung stok yang barangnya sudah dihitung lagi sesudahnya tidak bisa dibatalkan. Catatan lain yang tanggalnya sebelum hitung stok tetap bisa disimpan atau dibatalkan, dengan peringatan untuk menghitung ulang.
-- **Barang rusak** (WASTE) mengurangi stok di satu lokasi dan wajib berisi alasan. Melebihi stok boleh, seperti penjualan. Kasir mencatatnya di HP (`stock.wasted`): tanggalnya mengikuti shift, waktunya memakai jam HP tetapi tidak pernah melewati jam server, dan yang terlambat sampai diperlakukan sama seperti penjualan. Menu yang stoknya sudah dimatikan dilewati.
+- **Barang rusak** (WASTE) mengurangi stok di satu lokasi dan wajib berisi alasan. Melebihi stok boleh, seperti penjualan. Kasir mencatatnya di HP (`stock.wasted`): tanggalnya mengikuti shift, waktunya memakai jam HP tetapi tidak pernah melewati jam server, dan yang terlambat sampai diperlakukan sama seperti penjualan. Menu yang stoknya sudah dimatikan dilewati. Layarnya hanya muncul kalau server mengirim sisa botol untuk menu di outlet itu, jadi server versi lama tidak pernah menerima event ini.
 - Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
 - Form resep membawa isi resep saat dibuka (`seen`). Kalau resepnya sudah berubah sejak itu, simpanannya ditolak dan isi terbarunya ditampilkan, supaya dua tab tidak saling membuang bahan. Isian yang sama persis dengan yang tersimpan tetap dianggap berhasil.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
diff --git a/mobile/lib/app/app_state.dart b/mobile/lib/app/app_state.dart
index 2a86be3..206619d 100644
--- a/mobile/lib/app/app_state.dart
+++ b/mobile/lib/app/app_state.dart
@@ -197,6 +197,14 @@ class AppState extends ChangeNotifier {
     await _afterWrite();
   }
 
+  /// Menu yang dihitung stoknya, urut seperti di layar jualan. Kosong = layar barang rusak dan hitung botol tidak ditampilkan.
+  List<Product> get stockedProducts => [for (final p in snapshot!.products) if (stock.containsKey(p.id)) p];
+
+  Future<void> wasteBottles(Map<String, int> bottles, String note) async {
+    await store.addBottles('stock.wasted', bottles, shiftId: shift!.id, staffId: staff!.id, note: note, now: now());
+    await _afterWrite();
+  }
+
   Future<ShiftRecap> recap() => store.recap(shift!);
 
   Future<void> closeShift(int countedCash) async {
diff --git a/mobile/lib/data/sales_store.dart b/mobile/lib/data/sales_store.dart
index 32b59ee..9889f1c 100644
--- a/mobile/lib/data/sales_store.dart
+++ b/mobile/lib/data/sales_store.dart
@@ -134,6 +134,15 @@ extension SalesStore on Store {
             {'sale_id': saleId, 'staff_id': staffId, 'approved_by_id': approvedById, 'voided_at': isoUtc(now), 'reason': reason}, now);
       });
 
+  /// Botol rusak (`stock.wasted`) dan hasil hitung (`stock.counted`): hanya lewat outbox, dan [stock] membacanya dari sana.
+  /// [bottles]: id menu → jumlah.
+  Future<void> addBottles(String type, Map<String, int> bottles,
+          {required String shiftId, required String staffId, required String note, required DateTime now, DatabaseExecutor? tx}) =>
+      addEvent(tx ?? db, type, {
+        'id': newId(), 'shift_id': shiftId, 'staff_id': staffId, 'at': isoUtc(now), 'note': note,
+        'lines': [for (final MapEntry(key: id, value: qty) in bottles.entries) {'product_id': id, 'qty': qty}],
+      }, now);
+
   /// Sisa botol per id menu: angka terakhir dari server, lalu semua kejadian di HP ini yang belum sampai ke sana (desain §6.3).
   /// Hanya menu yang dikirim server; kosong = stok belum dipakai di outlet ini.
   Future<Map<String, int>> stock() async {
diff --git a/mobile/lib/ui/bottles.dart b/mobile/lib/ui/bottles.dart
new file mode 100644
index 0000000..259421e
--- /dev/null
+++ b/mobile/lib/ui/bottles.dart
@@ -0,0 +1,109 @@
+import 'package:flutter/services.dart';
+import 'package:material_ui/material_ui.dart';
+
+import '../app/app_state.dart';
+import '../crash.dart';
+import '../data/snapshot.dart';
+import 'widgets.dart';
+
+/// Satu isian angka per menu yang dihitung stoknya. [isi]: id menu → angka yang diketik; yang kosong tidak ada di dalamnya.
+class IsianBotol extends StatelessWidget {
+  const IsianBotol(this.menu, this.isi, {super.key, required this.onChanged});
+
+  final List<Product> menu;
+  final Map<String, int> isi;
+  final VoidCallback onChanged;
+
+  @override
+  Widget build(BuildContext context) => Column(children: [
+        for (final p in menu)
+          Padding(
+            padding: const EdgeInsets.only(bottom: 8),
+            child: Row(children: [
+              Expanded(
+                child: ExcludeSemantics(child: Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.bodyLarge)),
+              ),
+              const SizedBox(width: 12),
+              SizedBox(
+                width: 104,
+                child: Semantics(
+                  label: 'Jumlah ${p.name}',
+                  child: TextField(
+                    keyboardType: TextInputType.number,
+                    textInputAction: p == menu.last ? TextInputAction.done : TextInputAction.next,
+                    inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(4)],
+                    textAlign: TextAlign.center,
+                    style: Theme.of(context).textTheme.titleLarge,
+                    decoration: const InputDecoration(isDense: true),
+                    onChanged: (teks) {
+                      final angka = int.tryParse(teks);
+                      angka == null ? isi.remove(p.id) : isi[p.id] = angka;
+                      onChanged();
+                    },
+                  ),
+                ),
+              ),
+            ]),
+          ),
+      ]);
+}
+
+/// Catat botol yang tumpah, basi, atau pecah (PRD S-08). Tidak bisa dibatalkan di HP, jadi ditanyakan dulu.
+class WastePage extends StatefulWidget {
+  const WastePage(this.state, {super.key});
+
+  final AppState state;
+
+  @override
+  State<WastePage> createState() => _WastePageState();
+}
+
+class _WastePageState extends State<WastePage> {
+  final _alasan = TextEditingController();
+  final _isi = <String, int>{};
+  var _busy = false;
+
+  List<Product> get _rusak => [for (final p in widget.state.stockedProducts) if ((_isi[p.id] ?? 0) > 0) p];
+
+  @override
+  Widget build(BuildContext context) => LayarTugas(
+        konteks: 'Barang rusak',
+        judul: 'Catat botol rusak',
+        penjelasan: 'Botol yang tumpah, basi, atau pecah. Sisanya di menu ikut berkurang, dan catatan ini terlihat owner.',
+        isi: [
+          TextField(
+            controller: _alasan,
+            maxLength: 120,
+            decoration: const InputDecoration(labelText: 'Alasan (mis. tumpah)'),
+            onChanged: (_) => setState(() {}),
+          ),
+          const SizedBox(height: 8),
+          IsianBotol(widget.state.stockedProducts, _isi, onChanged: () => setState(() {})),
+        ],
+        bawah: [
+          TombolUtama(
+            icon: Icons.check,
+            label: 'Simpan',
+            onPressed: _busy || _alasan.text.trim().isEmpty || _rusak.isEmpty ? null : _simpan,
+          ),
+        ],
+      );
+
+  Future<void> _simpan() async {
+    final daftar = [for (final p in _rusak) '${_isi[p.id]} ${p.name}'].join('\n');
+    final ok = await confirm(context, 'Catat barang rusak?', '$daftar\n\nKalau salah, yang bisa membatalkan hanya manager atau owner di dashboard.');
+    if (!ok || !mounted) return;
+    setState(() => _busy = true);
+    try {
+      await widget.state.wasteBottles({for (final p in _rusak) p.id: _isi[p.id]!}, _alasan.text.trim());
+    } catch (e, st) {
+      reportError(e, st);
+      if (!mounted) return;
+      setState(() => _busy = false);
+      return snack(context, 'Barang rusak gagal disimpan: $e');
+    }
+    if (!mounted) return;
+    snack(context, 'Barang rusak tercatat');
+    Navigator.pop(context);
+  }
+}
diff --git a/mobile/lib/ui/history_page.dart b/mobile/lib/ui/history_page.dart
index 3069740..17d6ccf 100644
--- a/mobile/lib/ui/history_page.dart
+++ b/mobile/lib/ui/history_page.dart
@@ -148,6 +148,8 @@ class SaleDetailPage extends StatelessWidget {
     final reason = await askText(context, 'Alasan void (wajib)');
     if (reason == null || reason.isEmpty) return;
     await state.voidSale(sale, reason, approvedBy: approver);
-    if (context.mounted) Navigator.pop(context);
+    if (!context.mounted) return;
+    if (state.stock.isNotEmpty) snack(context, 'Botolnya kembali ke stok. Kalau sudah dibuka atau tumpah, catat di Barang rusak.');
+    Navigator.pop(context);
   }
 }
diff --git a/mobile/lib/ui/pos_page.dart b/mobile/lib/ui/pos_page.dart
index 64aad51..15ec2e0 100644
--- a/mobile/lib/ui/pos_page.dart
+++ b/mobile/lib/ui/pos_page.dart
@@ -5,6 +5,7 @@ import '../app/app_state.dart';
 import '../core/cart.dart';
 import '../core/format.dart';
 import '../data/snapshot.dart';
+import 'bottles.dart';
 import 'cart_page.dart';
 import 'history_page.dart';
 import 'member_page.dart';
@@ -65,6 +66,7 @@ class _PosPageState extends State<PosPage> {
         (Icons.receipt_long, 'Riwayat transaksi', () => _open(HistoryPage(state))),
         if (state.stampRule != null) (Icons.loyalty_outlined, 'Member', () => _open(MemberPage(state))),
         (Icons.swap_vert, 'Kas masuk / keluar', () => askCashMove(context, state)),
+        if (state.stockedProducts.isNotEmpty) (Icons.delete_outline, 'Barang rusak', () => _open(WastePage(state))),
         (Icons.lock_clock, 'Tutup shift', () => _open(CloseShiftPage(state))),
         (Icons.print_outlined, 'Printer', () => _open(PrinterPage(state))),
         (Icons.sync_problem, 'Masalah sync', () => _open(SyncProblemsPage(state))),
diff --git a/mobile/test/bottles_test.dart b/mobile/test/bottles_test.dart
new file mode 100644
index 0000000..67989d5
--- /dev/null
+++ b/mobile/test/bottles_test.dart
@@ -0,0 +1,130 @@
+import 'package:flutter_test/flutter_test.dart';
+import 'package:kasir/app/app_state.dart';
+import 'package:kasir/sync/api.dart';
+import 'package:kasir/ui/bottles.dart';
+import 'package:kasir/ui/history_page.dart';
+import 'package:kasir/ui/pos_page.dart';
+import 'package:kasir/ui/theme.dart';
+import 'package:kasir/ui/widgets.dart';
+import 'package:material_ui/material_ui.dart';
+
+import 'fixtures.dart';
+
+/// Kasir dengan shift terbuka. Server mencatat 5 Americano; Es Kopi Susu tidak dihitung stoknya.
+Future<AppState> kasir(WidgetTester tester, {Map<String, int> stock = const {'p-americano': 5}}) async {
+  final store = (await tester.runAsync(memoryStore))!;
+  final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false, clock: () => DateTime.utc(2026, 11, 19, 3));
+  await tester.runAsync(() async {
+    await store.saveSnapshot(1, snapshotJson());
+    await store.saveStock(stock);
+    await state.load();
+    state.staff = state.snapshot!.staff.first;
+    await state.openShift(100000);
+  });
+  return state;
+}
+
+/// Tunggu SQLite sungguhan sampai [selesai].
+Future<void> tunggu(WidgetTester tester, bool Function() selesai) async {
+  for (var i = 0; i < 100 && !selesai(); i++) {
+    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
+    await tester.pump(const Duration(milliseconds: 50));
+  }
+  expect(selesai(), isTrue);
+}
+
+Future<Map<String, Object?>> eventTerakhir(WidgetTester tester, AppState state) async =>
+    (await tester.runAsync(() => state.store.pendingBatch(100)))!.last.toEvent();
+
+VoidCallback? tombol(WidgetTester tester) => tester.widget<TombolUtama>(find.byType(TombolUtama)).onPressed;
+
+void main() {
+  setUpAll(muatRoboto);
+
+  testWidgets('barang rusak: dari menu sampai tercatat, dan sisanya langsung berkurang', (tester) async {
+    final state = await kasir(tester);
+    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: PosPage(state)));
+    await tester.tap(find.byType(PopupMenuButton<VoidCallback>));
+    await tester.pumpAndSettle();
+    await tester.tap(find.text('Barang rusak'));
+    await tester.pumpAndSettle();
+    expect(find.text('Es Kopi Susu'), findsNothing);
+
+    final jumlah = find.bySemanticsLabel('Jumlah Americano');
+    await tester.enterText(jumlah, '2');
+    await tester.pump();
+    expect(tombol(tester), isNull); // alasan wajib
+    await tester.enterText(find.byType(TextField).first, ' Tumpah ');
+    await tester.enterText(jumlah, '0');
+    await tester.pump();
+    expect(tombol(tester), isNull); // nol bukan barang rusak
+    await tester.enterText(jumlah, '2');
+    await tester.pump();
+    await tester.tap(find.text('Simpan'));
+    await tester.pumpAndSettle();
+    expect(find.textContaining('2 Americano'), findsOneWidget);
+    await tester.tap(find.text('Ya'));
+    await tunggu(tester, () => find.byType(WastePage).evaluate().isEmpty);
+
+    expect(state.stock, {'p-americano': 3});
+    final event = await eventTerakhir(tester, state);
+    expect(event['type'], 'stock.wasted');
+    expect(event['data'], {
+      'id': isA<String>(), 'shift_id': state.shift!.id, 'staff_id': 'u-kasir', 'at': '2026-11-19T03:00:00.000Z', 'note': 'Tumpah',
+      'lines': [{'product_id': 'p-americano', 'qty': 2}],
+    });
+  });
+
+  testWidgets('barang rusak gagal disimpan: pesannya tampil dan bisa dicoba lagi', (tester) async {
+    final state = await kasir(tester);
+    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: WastePage(state)));
+    await tester.enterText(find.byType(TextField).first, 'Pecah');
+    await tester.enterText(find.bySemanticsLabel('Jumlah Americano'), '1');
+    await tester.pump();
+    await tester.runAsync(() => state.store.db.execute('ALTER TABLE outbox RENAME TO rusak'));
+    await tester.tap(find.text('Simpan'));
+    await tester.pumpAndSettle();
+    await tester.tap(find.text('Ya'));
+    await tunggu(tester, () => find.textContaining('Barang rusak gagal disimpan').evaluate().isNotEmpty);
+    expect(tombol(tester), isNotNull);
+  });
+
+  testWidgets('void mengingatkan botol yang sudah terbuka, hanya kalau stoknya dihitung', (tester) async {
+    for (final (stock, pesan) in [(const {'p-americano': 5}, 1), (const <String, int>{}, 0)]) {
+      final state = await kasir(tester, stock: stock);
+      state.cart.add(state.snapshot!.products[1], const []);
+      final sale = (await tester.runAsync(() async {
+        await state.checkout({'method': 'CASH', 'amount': 15000, 'tendered': 15000, 'change': 0});
+        return (await state.history()).single;
+      }))!;
+      await tester.pumpWidget(MaterialApp(
+        key: UniqueKey(),
+        theme: kasirTheme(),
+        home: Scaffold(
+          body: Builder(
+            builder: (context) => TextButton(
+                onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => SaleDetailPage(state, sale))),
+                child: const Text('buka')),
+          ),
+        ),
+      ));
+      await tester.tap(find.text('buka'));
+      await tester.pumpAndSettle();
+      await tester.tap(find.text('Void'));
+      await tester.pumpAndSettle();
+      await tester.enterText(find.byType(TextField), 'salah input');
+      await tester.tap(find.text('Simpan'));
+      await tunggu(tester, () => find.byType(SaleDetailPage).evaluate().isEmpty);
+      expect(find.textContaining('catat di Barang rusak').evaluate().length, pesan);
+      expect(state.stock, stock);
+    }
+  });
+
+  testWidgets('tanpa menu yang dihitung stoknya, Barang rusak tidak ada di menu', (tester) async {
+    final state = await kasir(tester, stock: const {'p-lain': 3}); // tidak dijual di outlet ini
+    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: PosPage(state)));
+    await tester.tap(find.byType(PopupMenuButton<VoidCallback>));
+    await tester.pumpAndSettle();
+    expect([find.text('Tutup shift').evaluate().length, find.text('Barang rusak').evaluate().length], [1, 0]);
+  });
+}
diff --git a/mobile/test/fixtures.dart b/mobile/test/fixtures.dart
index 36fc008..7b3bc04 100644
--- a/mobile/test/fixtures.dart
+++ b/mobile/test/fixtures.dart
@@ -1,3 +1,6 @@
+import 'dart:io';
+
+import 'package:flutter/services.dart';
 import 'package:kasir/data/db.dart';
 import 'package:kasir/data/store.dart';
 import 'package:sqflite/sqflite.dart';
@@ -13,6 +16,16 @@ Future<Store> memoryStore() async {
   return Store(await openDb(inMemoryDatabasePath, singleInstance: false, factory: databaseFactoryFfi));
 }
 
+/// Font bawaan test selebar kotak, jadi hampir semua baris terlihat meluber. Pakai Roboto dari Flutter SDK, seperti di HP.
+Future<void> muatRoboto() async {
+  final folder = '${Platform.environment['FLUTTER_ROOT']}/bin/cache/artifacts/material_fonts';
+  final roboto = FontLoader('Roboto');
+  for (final berkas in ['roboto-regular.ttf', 'roboto-medium.ttf', 'roboto-bold.ttf']) {
+    roboto.addFont(File('$folder/$berkas').readAsBytes().then(ByteData.sublistView));
+  }
+  await roboto.load();
+}
+
 /// PNG 10×2 piksel: baris 1 = 9 hitam + 1 putih, baris 2 transparan.
 const logoPng =
     'iVBORw0KGgoAAAANSUhEUgAAAAoAAAACCAYAAABhYU3QAAAAFklEQVR4nGNkYGD4z0AA/P9PUAkCAADR0gP+flYiwQAAAABJRU5ErkJggg==';
diff --git a/mobile/test/tampilan_test.dart b/mobile/test/tampilan_test.dart
index 882f164..ba2c7a4 100644
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -7,6 +7,7 @@ import 'package:kasir/data/sales_store.dart';
 import 'package:kasir/data/snapshot.dart';
 import 'package:kasir/sync/api.dart';
 import 'package:kasir/ui/app.dart';
+import 'package:kasir/ui/bottles.dart';
 import 'package:kasir/ui/cart_page.dart';
 import 'package:kasir/ui/history_page.dart';
 import 'package:kasir/ui/member_page.dart';
@@ -32,20 +33,10 @@ const _sale = {
   'local': {'member': 'budikopi', 'stamps': 10, 'card_url': 'https://card.uji/a/x'},
 };
 
-/// Font bawaan test selebar kotak, jadi hampir semua baris terlihat meluber. Pakai Roboto dari Flutter SDK, seperti di HP.
-Future<void> _muatRoboto() async {
-  final folder = '${Platform.environment['FLUTTER_ROOT']}/bin/cache/artifacts/material_fonts';
-  final roboto = FontLoader('Roboto');
-  for (final berkas in ['roboto-regular.ttf', 'roboto-medium.ttf', 'roboto-bold.ttf']) {
-    roboto.addFont(File('$folder/$berkas').readAsBytes().then(ByteData.sublistView));
-  }
-  await roboto.load();
-}
-
 void main() {
   late AppState state;
 
-  setUpAll(_muatRoboto);
+  setUpAll(muatRoboto);
 
   /// Nama menu panjang, keranjang terisi, offline, belum pernah sync: keadaan yang paling makan tempat.
   Future<void> siapkan(WidgetTester tester) async {
@@ -74,6 +65,7 @@ void main() {
     'riwayat': () => HistoryPage(state),
     'member': () => MemberPage(state),
     'tutup shift': () => CloseShiftPage(state),
+    'barang rusak': () => WastePage(state),
     'printer': () => PrinterPage(state),
     'QR kartu': () => CardQrPage(state, 'https://card.uji/a/x', 'budikopi'),
     'shift ditutup': () => ShiftClosedPage(state, List.filled(40, 'Kas seharusnya           100.000')),
```

### L6

```diff L6
diff --git a/docs/PRD.md b/docs/PRD.md
index 35b83d8..5bd9cd4 100644
--- a/docs/PRD.md
+++ b/docs/PRD.md
@@ -153,8 +153,8 @@ Developer merawat sistem lewat perintah admin di server (`manage.py`), tanpa hal
 | ID | P | Kebutuhan | Kriteria penerimaan |
 |---|---|---|---|
 | K-03 | P0 | Buka shift dengan modal awal; satu shift aktif per HP. Shift milik staf yang membukanya, dan selisih kasnya menjadi tanggung jawab staf tersebut. Staf lain boleh berjualan di shift yang sama (K-02) | Tidak bisa transaksi tanpa shift aktif; penjualan tercatat atas nama staf yang login saat itu |
-| K-04 | P0 | Kas masuk/keluar selama shift (mis. beli es batu) + catatan | Muncul di rekap shift |
-| K-05 | P0 | Tutup shift: input kas fisik → tampil kas seharusnya (modal + penjualan tunai + kas masuk − kas keluar) & selisih; cetak/bagikan rekap | Bisa ditutup saat offline. Kas seharusnya & selisih baru tampil setelah kas fisik dikonfirmasi, supaya angkanya tidak bisa disesuaikan. Staf yang menutup shift dicatat dan tampil di laporan. Shift terbuka > 24 jam wajib ditutup sebelum transaksi baru, dan ditandai di dashboard |
+| K-04 | P0 | Kas masuk/keluar selama shift (mis. beli es batu) + catatan; kas keluar dengan jenisnya (S-06) | Muncul di rekap shift. Kasir boleh menjawab tidak tahu, lalu owner yang memilih di dashboard |
+| K-05 | P0 | Tutup shift: input kas fisik, dan hitung botol kalau stoknya dipakai (S-08) → tampil kas seharusnya (modal + penjualan tunai + kas masuk − kas keluar) & selisih; cetak/bagikan rekap | Bisa ditutup saat offline. Kas seharusnya & selisih baru tampil setelah kas fisik dikonfirmasi, supaya angkanya tidak bisa disesuaikan. Staf yang menutup shift dicatat dan tampil di laporan. Shift terbuka > 24 jam wajib ditutup sebelum transaksi baru, dan ditandai di dashboard |
 
 **Transaksi**
 
@@ -260,7 +260,7 @@ Bahan diracik di gudang menjadi botol, lalu botolnya dikirim ke outlet. Alur, at
 | S-05 | P1 | Penjualan dan void menggerakkan stok outlet, dan HPP disalin ke transaksi | Transaksi tidak pernah ditolak karena stok. Perubahan harga bahan tidak mengubah laba transaksi lama |
 | S-06 | P1 | Pengeluaran per kategori dan outlet; jenis kas keluar | Beli bahan dan setoran ke owner tidak dihitung sebagai pengeluaran |
 | S-07 | P1 | Laba rugi, margin per menu, arus kas, nilai stok, dan laporan stok; ekspor Excel | Jumlah laba kotor per menu = laba kotor usaha. Item tanpa HPP disebutkan jumlahnya |
-| S-08 | P1 | App kasir: sisa stok di menu, hitung botol saat tutup shift, catat rusak | Tetap jalan saat offline |
+| S-08 | P1 | App kasir: sisa stok di menu, hitung botol saat tutup shift, catat rusak | Tetap jalan saat offline. Menghitung botol tidak wajib dan tidak menahan tutup shift; selisihnya hanya tampil di dashboard |
 
 Harga modal dan laba hanya terlihat oleh Owner. Manager hanya melihat jumlah stok botol di outletnya.
 
diff --git a/mobile/lib/app/app_state.dart b/mobile/lib/app/app_state.dart
index 206619d..88aa9f1 100644
--- a/mobile/lib/app/app_state.dart
+++ b/mobile/lib/app/app_state.dart
@@ -192,8 +192,8 @@ class AppState extends ChangeNotifier {
     await _afterWrite();
   }
 
-  Future<void> moveCash(String direction, int amount, String note) async {
-    await store.moveCash(shiftId: shift!.id, staffId: staff!.id, direction: direction, amount: amount, note: note, now: now());
+  Future<void> moveCash(String direction, int amount, String note, [Map<String, String> jenis = const {}]) async {
+    await store.moveCash(shiftId: shift!.id, staffId: staff!.id, direction: direction, amount: amount, note: note, jenis: jenis, now: now());
     await _afterWrite();
   }
 
@@ -207,8 +207,8 @@ class AppState extends ChangeNotifier {
 
   Future<ShiftRecap> recap() => store.recap(shift!);
 
-  Future<void> closeShift(int countedCash) async {
-    await store.closeShift(shift: shift!, staffId: staff!.id, countedCash: countedCash, now: now());
+  Future<void> closeShift(int countedCash, [Map<String, int> bottles = const {}]) async {
+    await store.closeShift(shift: shift!, staffId: staff!.id, countedCash: countedCash, bottles: bottles, now: now());
     await _afterWrite();
   }
 
diff --git a/mobile/lib/config.dart b/mobile/lib/config.dart
index 9a4cd62..094618d 100644
--- a/mobile/lib/config.dart
+++ b/mobile/lib/config.dart
@@ -6,4 +6,4 @@ const appName = 'Arunika Kaffe';
 const apiBase = String.fromEnvironment('API_BASE', defaultValue: 'http://127.0.0.1:8010/api/v1');
 
 /// Samakan dengan `version` di pubspec.yaml (bagian sebelum tanda +). Dikirim di header X-App-Version.
-const appVersion = '1.0.0';
+const appVersion = '1.1.0';
diff --git a/mobile/lib/data/sales_store.dart b/mobile/lib/data/sales_store.dart
index 9889f1c..719fe5f 100644
--- a/mobile/lib/data/sales_store.dart
+++ b/mobile/lib/data/sales_store.dart
@@ -71,18 +71,20 @@ extension SalesStore on Store {
     return Shift(row);
   }
 
+  /// [jenis] kas keluar (`purpose` dan `category_id`, desain §5) hanya dikirim ke server; rekap di HP tidak memakainya.
   Future<void> moveCash({
     required String shiftId,
     required String staffId,
     required String direction,
     required int amount,
     required String note,
+    Map<String, String> jenis = const {},
     required DateTime now,
   }) =>
       db.transaction((tx) async {
         final row = {'id': newId(), 'shift_id': shiftId, 'at': isoUtc(now), 'direction': direction, 'amount': amount, 'note': note};
         await tx.insert('cash_movements', row);
-        await addEvent(tx, 'cash.moved', {...row, 'staff_id': staffId}, now);
+        await addEvent(tx, 'cash.moved', {...row, 'staff_id': staffId, ...jenis}, now);
       });
 
   /// Simpan penjualan (desain §6.2, §7.2): nomor struk dari `receipt_seq[tanggal lokal]`, baris `sales`,
@@ -201,8 +203,13 @@ extension SalesStore on Store {
   }
 
   /// Jumlah & total penjualan versi HP ikut dikirim supaya server bisa mencocokkannya (PRD K-30).
-  Future<void> closeShift({required Shift shift, required String staffId, required int countedCash, required DateTime now}) =>
+  /// [bottles]: hasil hitung botol per id menu; kosong = tidak dihitung.
+  Future<void> closeShift(
+          {required Shift shift, required String staffId, required int countedCash, Map<String, int> bottles = const {}, required DateTime now}) =>
       db.transaction((tx) async {
+        if (bottles.isNotEmpty) {
+          await addBottles('stock.counted', bottles, shiftId: shift.id, staffId: staffId, note: 'Tutup shift', now: now, tx: tx);
+        }
         final sold = (await tx.rawQuery(
                 "SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS total FROM sales WHERE shift_id = ? AND status = 'COMPLETED'",
                 [shift.id]))
diff --git a/mobile/lib/data/snapshot.dart b/mobile/lib/data/snapshot.dart
index d51c01e..c62d603 100644
--- a/mobile/lib/data/snapshot.dart
+++ b/mobile/lib/data/snapshot.dart
@@ -122,6 +122,9 @@ class Snapshot {
           for (final g in (j['modifier_groups'] as List).cast<Map<String, dynamic>>()) g['id'] as String: ModGroup(g),
         },
         paymentMethods = (j['payment_methods'] as List).cast<String>(),
+        expenseCategories = [
+          for (final c in ((j['expense_categories'] ?? const []) as List).cast<Map<String, dynamic>>()) (c['id'] as String, c['name'] as String),
+        ],
         cardBaseUrl = j['card_base_url'] as String? ?? '',
         stampRule = switch (j['stamp_rule']) { final Map<String, dynamic> r => StampRule(r), _ => null };
 
@@ -137,6 +140,7 @@ class Snapshot {
   final List<Product> products;
   final Map<String, ModGroup> groups;
   final List<String> paymentMethods;
+  final List<(String id, String nama)> expenseCategories; // jenis kas keluar; kosong = server versi lama, tidak ditanyakan
   final String cardBaseUrl;
   final StampRule? stampRule; // null = program stamp belum dimulai: app tidak menampilkan apa pun soal member
 
diff --git a/mobile/lib/print/receipt.dart b/mobile/lib/print/receipt.dart
index 23b82a4..7ccef0f 100644
--- a/mobile/lib/print/receipt.dart
+++ b/mobile/lib/print/receipt.dart
@@ -91,7 +91,12 @@ List<String> receiptLines(Map<String, dynamic> sale, Snapshot snap, {int width =
 
 /// Rekap tutup shift (PRD K-05). Kasir = pembuka shift, yang bertanggung jawab atas selisihnya (PRD K-03).
 List<String> shiftRecapLines(ShiftRecap r, Snapshot snap,
-    {required Shift shift, required String closedBy, required DateTime closedAt, required int counted, int width = 32}) {
+    {required Shift shift,
+    required String closedBy,
+    required DateTime closedAt,
+    required int counted,
+    Map<String, int> bottles = const {}, // hasil hitung botol per id menu; selisihnya dihitung server
+    int width = 32}) {
   final tz = snap.outlet.timezone;
   final rule = '-' * width;
   return [
@@ -111,5 +116,11 @@ List<String> shiftRecapLines(ShiftRecap r, Snapshot snap,
     _fit('Kas seharusnya', ribuan(r.expected), width),
     _fit('Kas fisik', ribuan(counted), width),
     _fit('Selisih', ribuan(counted - r.expected), width),
+    if (bottles.isNotEmpty) ...[
+      rule,
+      'Botol dihitung',
+      for (final p in snap.products)
+        if (bottles[p.id] case final qty?) _fit(p.name, ribuan(qty), width),
+    ],
   ];
 }
diff --git a/mobile/lib/ui/shift_pages.dart b/mobile/lib/ui/shift_pages.dart
index e29f8f9..42270e6 100644
--- a/mobile/lib/ui/shift_pages.dart
+++ b/mobile/lib/ui/shift_pages.dart
@@ -2,20 +2,26 @@ import 'package:material_ui/material_ui.dart';
 
 import '../app/app_state.dart';
 import '../core/format.dart';
+import '../crash.dart';
 import '../print/receipt.dart';
+import 'bottles.dart';
+import 'theme.dart';
 import 'widgets.dart';
 
 /// Kas masuk/keluar selama shift, mis. beli es batu (PRD K-04).
 Future<void> askCashMove(BuildContext context, AppState state) async {
-  final result = await showDialog<(String, int, String)>(context: context, builder: (_) => const _CashMoveDialog());
+  final result = await showDialog<(String, int, String, Map<String, String>)>(
+      context: context, builder: (_) => _CashMoveDialog(state.snapshot!.expenseCategories));
   if (result == null) return;
-  final (direction, amount, note) = result;
-  await state.moveCash(direction, amount, note);
+  final (direction, amount, note, jenis) = result;
+  await state.moveCash(direction, amount, note, jenis);
   if (context.mounted) snack(context, '${direction == 'IN' ? 'Kas masuk' : 'Kas keluar'} ${rp(amount)} tercatat');
 }
 
 class _CashMoveDialog extends StatefulWidget {
-  const _CashMoveDialog();
+  const _CashMoveDialog(this.kategori);
+
+  final List<(String id, String nama)> kategori;
 
   @override
   State<_CashMoveDialog> createState() => _CashMoveDialogState();
@@ -25,11 +31,24 @@ class _CashMoveDialogState extends State<_CashMoveDialog> {
   final _amount = TextEditingController();
   final _note = TextEditingController();
   var _direction = 'OUT';
+  Map<String, String>? _jenis; // null = belum dijawab; kosong = kasir tidak tahu
+
+  /// Sekali saja: dropdown mencocokkan pilihan dengan objek yang sama.
+  late final _pilihan = [
+    for (final (nama, jenis) in [
+      for (final (id, nama) in widget.kategori) (nama, {'purpose': 'EXPENSE', 'category_id': id}),
+      ('Beli bahan', {'purpose': 'PURCHASE'}),
+      ('Setoran ke owner', {'purpose': 'DEPOSIT'}),
+      ('Tidak tahu', <String, String>{}),
+    ])
+      DropdownMenuItem(value: jenis, child: Text(nama, overflow: TextOverflow.ellipsis)),
+  ];
 
   @override
   Widget build(BuildContext context) {
     final amount = parseMoney(_amount.text);
     final note = _note.text.trim();
+    final tanyaJenis = _direction == 'OUT' && widget.kategori.isNotEmpty;
     return AlertDialog(
       scrollable: true, // isian tetap terjangkau saat keyboard terbuka
       title: const Text('Kas masuk / keluar'),
@@ -42,7 +61,18 @@ class _CashMoveDialogState extends State<_CashMoveDialog> {
             onSelectionChanged: (s) => setState(() => _direction = s.first),
           ),
           const SizedBox(height: 8),
-          MoneyField(controller: _amount, label: 'Jumlah', autofocus: true, aksiKeyboard: TextInputAction.next, onChanged: (_) => setState(() {})),
+          if (tanyaJenis) ...[
+            DropdownButtonFormField<Map<String, String>>(
+              initialValue: _jenis,
+              isExpanded: true,
+              decoration: const InputDecoration(labelText: 'Untuk apa'),
+              items: _pilihan,
+              onChanged: (jenis) => setState(() => _jenis = jenis),
+            ),
+            const SizedBox(height: 8),
+          ],
+          // Pertanyaan pertama dijawab tanpa keyboard, supaya tidak tertutup.
+          MoneyField(controller: _amount, label: 'Jumlah', autofocus: !tanyaJenis, aksiKeyboard: TextInputAction.next, onChanged: (_) => setState(() {})),
           const SizedBox(height: 8),
           TextField(
             controller: _note,
@@ -55,7 +85,9 @@ class _CashMoveDialogState extends State<_CashMoveDialog> {
       actions: [
         TextButton(onPressed: () => Navigator.pop(context), child: const Text('Batal')),
         FilledButton(
-          onPressed: amount > 0 && note.isNotEmpty ? () => Navigator.pop(context, (_direction, amount, note)) : null,
+          onPressed: amount > 0 && note.isNotEmpty && !(tanyaJenis && _jenis == null)
+              ? () => Navigator.pop(context, (_direction, amount, note, tanyaJenis ? _jenis! : const <String, String>{}))
+              : null,
           child: const Text('Simpan'),
         ),
       ],
@@ -76,6 +108,8 @@ class CloseShiftPage extends StatefulWidget {
 
 class _CloseShiftPageState extends State<CloseShiftPage> {
   final _counted = TextEditingController();
+  final _botol = <String, int>{};
+  late final _menu = widget.state.stockedProducts; // sync bisa mengubahnya; daftar yang sedang diisi tidak boleh bergeser
   var _busy = false;
 
   @override
@@ -83,7 +117,18 @@ class _CloseShiftPageState extends State<CloseShiftPage> {
         konteks: 'Tutup shift',
         judul: 'Hitung uang tunai',
         penjelasan: 'Semua uang di laci atau kantong, termasuk modal awal. Kas seharusnya dan selisihnya tampil setelah shift ditutup.',
-        isi: [MoneyField(controller: _counted, label: 'Uang fisik dihitung', onChanged: (_) => setState(() {}))],
+        isi: [
+          MoneyField(controller: _counted, label: 'Uang fisik dihitung', onChanged: (_) => setState(() {})),
+          if (_menu.isNotEmpty) ...[
+            const SizedBox(height: 32),
+            Text('Hitung botol', style: Theme.of(context).textTheme.titleLarge),
+            const SizedBox(height: 4),
+            Text('Botol yang benar-benar ada sekarang. Isi 0 kalau habis. Yang dikosongkan dianggap tidak dihitung.',
+                style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: Warna.teksRedup)),
+            const SizedBox(height: 12),
+            IsianBotol(_menu, _botol, onChanged: () => setState(() {})),
+          ],
+        ],
         bawah: [
           TombolUtama(
             icon: Icons.lock_clock,
@@ -95,14 +140,23 @@ class _CloseShiftPageState extends State<CloseShiftPage> {
 
   Future<void> _close() async {
     final counted = parseMoney(_counted.text);
+    final botol = _menu.isEmpty ? '' : 'Botol dihitung: ${_botol.length} dari ${_menu.length} menu. ';
     final ok = await confirm(context, 'Tutup shift?',
-        'Uang fisik ${rp(counted)}. Setelah ditutup, angka ini tidak bisa diubah dan shift tidak bisa dibuka lagi.');
+        'Uang fisik ${rp(counted)}. ${botol}Setelah ditutup, angka ini tidak bisa diubah dan shift tidak bisa dibuka lagi.');
     if (!ok || !mounted) return;
     setState(() => _busy = true);
     final state = widget.state;
-    final lines = shiftRecapLines(await state.recap(), state.snapshot!,
-        shift: state.shift!, closedBy: state.staff!.name, closedAt: state.now(), counted: counted, width: state.printer.width);
-    await state.closeShift(counted);
+    final List<String> lines;
+    try {
+      lines = shiftRecapLines(await state.recap(), state.snapshot!,
+          shift: state.shift!, closedBy: state.staff!.name, closedAt: state.now(), counted: counted, bottles: _botol, width: state.printer.width);
+      await state.closeShift(counted, _botol);
+    } catch (e, st) {
+      reportError(e, st);
+      if (!mounted) return;
+      setState(() => _busy = false);
+      return snack(context, 'Shift gagal ditutup: $e');
+    }
     if (!mounted) return;
     Navigator.of(context).pushReplacement(MaterialPageRoute<void>(builder: (_) => ShiftClosedPage(state, lines)));
   }
diff --git a/mobile/pubspec.yaml b/mobile/pubspec.yaml
index 16e5018..64908e5 100644
--- a/mobile/pubspec.yaml
+++ b/mobile/pubspec.yaml
@@ -16,7 +16,7 @@ publish_to: 'none' # Remove this line if you wish to publish to pub.dev
 # https://developer.apple.com/library/archive/documentation/General/Reference/InfoPlistKeyReference/Articles/CoreFoundationKeys.html
 # In Windows, build-name is used as the major, minor, and patch parts
 # of the product and file versions while build-number is used as the build suffix.
-version: 1.0.0+2
+version: 1.1.0+3
 
 environment:
   sdk: ^3.14.0
diff --git a/mobile/test/bottles_test.dart b/mobile/test/bottles_test.dart
index 67989d5..2f3d5b1 100644
--- a/mobile/test/bottles_test.dart
+++ b/mobile/test/bottles_test.dart
@@ -1,9 +1,11 @@
 import 'package:flutter_test/flutter_test.dart';
 import 'package:kasir/app/app_state.dart';
+import 'package:kasir/data/sales_store.dart';
 import 'package:kasir/sync/api.dart';
 import 'package:kasir/ui/bottles.dart';
 import 'package:kasir/ui/history_page.dart';
 import 'package:kasir/ui/pos_page.dart';
+import 'package:kasir/ui/shift_pages.dart';
 import 'package:kasir/ui/theme.dart';
 import 'package:kasir/ui/widgets.dart';
 import 'package:material_ui/material_ui.dart';
@@ -120,6 +122,62 @@ void main() {
     }
   });
 
+  testWidgets('tutup shift: hanya menu yang diisi yang dihitung, tercatat sebelum shift ditutup', (tester) async {
+    final state = await kasir(tester, stock: const {'p-eskopi': 9, 'p-americano': 5});
+    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: CloseShiftPage(state)));
+    await tester.enterText(find.byType(TextField).first, '100000');
+    await tester.enterText(find.bySemanticsLabel('Jumlah Es Kopi Susu'), '4');
+    await tester.enterText(find.bySemanticsLabel('Jumlah Es Kopi Susu'), ''); // batal diisi
+    await tester.enterText(find.bySemanticsLabel('Jumlah Americano'), '0');
+    await tester.pump();
+    state.stock = {}; // sync menghapus sisanya saat kasir sedang mengetik: isiannya tetap ada
+    await tester.tap(find.byType(TombolUtama));
+    await tester.pumpAndSettle();
+    expect(find.textContaining('Botol dihitung: 1 dari 2 menu.'), findsOneWidget);
+    await tester.tap(find.text('Ya'));
+    await tunggu(tester, () => find.byType(ShiftClosedPage).evaluate().isNotEmpty);
+
+    final events = (await tester.runAsync(() => state.store.pendingBatch(100)))!.map((e) => e.toEvent()).toList();
+    expect([for (final e in events) e['type']], ['shift.opened', 'stock.counted', 'shift.closed']);
+    expect((events[1]['data'] as Map)['lines'], [{'product_id': 'p-americano', 'qty': 0}]);
+    expect((events[1]['data'] as Map)['note'], 'Tutup shift');
+    expect(state.stock, {'p-eskopi': 9, 'p-americano': 0});
+  });
+
+  testWidgets('tutup shift tanpa menghitung botol tetap bisa, dan tidak ada hitungan yang dikirim', (tester) async {
+    for (final stock in [const {'p-americano': 5}, const <String, int>{}]) {
+      final state = await kasir(tester, stock: stock);
+      await tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), home: CloseShiftPage(state)));
+      expect(find.text('Hitung botol').evaluate().length, stock.length);
+      await tester.enterText(find.byType(TextField).first, '100000');
+      await tester.pump();
+      await tester.tap(find.byType(TombolUtama));
+      await tester.pumpAndSettle();
+      expect(find.textContaining('Botol dihitung').evaluate().length, stock.length);
+      await tester.tap(find.text('Ya'));
+      await tunggu(tester, () => find.byType(ShiftClosedPage).evaluate().isNotEmpty);
+      final events = (await tester.runAsync(() => state.store.pendingBatch(100)))!;
+      expect([for (final e in events) e.type], ['shift.opened', 'shift.closed']);
+    }
+  });
+
+  testWidgets('tutup shift gagal disimpan: hitungannya ikut batal, dan bisa dicoba lagi', (tester) async {
+    final state = await kasir(tester);
+    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: CloseShiftPage(state)));
+    await tester.enterText(find.byType(TextField).first, '100000');
+    await tester.enterText(find.bySemanticsLabel('Jumlah Americano'), '4');
+    await tester.pump();
+    await tester.runAsync(() => state.store.db.execute(
+        "CREATE TRIGGER gagal BEFORE INSERT ON outbox WHEN NEW.type = 'shift.closed' BEGIN SELECT RAISE(ABORT, 'penuh'); END"));
+    await tester.tap(find.byType(TombolUtama));
+    await tester.pumpAndSettle();
+    await tester.tap(find.text('Ya'));
+    await tunggu(tester, () => find.textContaining('Shift gagal ditutup').evaluate().isNotEmpty);
+    expect(tombol(tester), isNotNull);
+    expect((await eventTerakhir(tester, state))['type'], 'shift.opened');
+    expect(await tester.runAsync(() => state.store.openShift()), isNotNull);
+  });
+
   testWidgets('tanpa menu yang dihitung stoknya, Barang rusak tidak ada di menu', (tester) async {
     final state = await kasir(tester, stock: const {'p-lain': 3}); // tidak dijual di outlet ini
     await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: PosPage(state)));
diff --git a/mobile/test/fixtures.dart b/mobile/test/fixtures.dart
index 7b3bc04..bb454bf 100644
--- a/mobile/test/fixtures.dart
+++ b/mobile/test/fixtures.dart
@@ -62,6 +62,10 @@ Map<String, dynamic> snapshotJson({bool taxEnabled = false, bool voidNeedsManage
         ]},
       ],
       'payment_methods': ['CASH', 'QRIS', 'TRANSFER', 'EWALLET'],
+      'expense_categories': [
+        {'id': 'k-gas', 'name': 'Listrik, air, dan gas untuk gerobak dan tempat racik'},
+        {'id': 'k-lain', 'name': 'Lain-lain'},
+      ],
       'card_base_url': 'https://card.uji',
       'stamp_rule': null,
     };
diff --git a/mobile/test/pages_test.dart b/mobile/test/pages_test.dart
index bee391f..fd9424c 100644
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -85,9 +85,63 @@ void main() {
         body: Builder(builder: (context) => TextButton(onPressed: () => askCashMove(context, state), child: const Text('buka'))))));
     await tester.tap(find.text('buka'));
     await tester.pumpAndSettle();
+    await tester.showKeyboard(find.byType(TextField).first);
     expect(tester.testTextInput.setClientArgs!['inputAction'], 'TextInputAction.next');
   });
 
+  testWidgets('kas keluar menanyakan untuk apa; kas masuk dan server versi lama tidak', (tester) async {
+    final state = await _state(tester);
+    await tester.runAsync(() async {
+      await state.store.saveSnapshot(1, snapshotJson());
+      state.snapshot = await state.store.loadSnapshot();
+      await state.openShift(0);
+    });
+
+    /// Isi dialognya, pilih [jenis] (null = tidak ditanya), lalu kembalikan data event-nya.
+    Future<Map<String, dynamic>> catat(String? jenis, {bool lamaLaluMasuk = false}) async {
+      await tester.pumpWidget(_app(Scaffold(
+          key: UniqueKey(),
+          body: Builder(builder: (context) => TextButton(onPressed: () => askCashMove(context, state), child: const Text('buka'))))));
+      await tester.tap(find.text('buka'));
+      await tester.pumpAndSettle();
+      await tester.enterText(find.byType(TextField).first, '15000');
+      await tester.enterText(find.byType(TextField).last, 'es batu');
+      await tester.pump();
+      bool bisa() => tester.widget<FilledButton>(find.widgetWithText(FilledButton, 'Simpan')).onPressed != null;
+      if (jenis == null) {
+        expect(find.text('Untuk apa'), findsNothing);
+      } else {
+        expect(bisa(), isFalse); // belum dijawab
+        await tester.tap(find.text('Untuk apa'));
+        await tester.pumpAndSettle();
+        await tester.tap(find.text(jenis).last);
+        await tester.pumpAndSettle();
+      }
+      if (lamaLaluMasuk) {
+        await tester.tap(find.text('Masuk'));
+        await tester.pumpAndSettle();
+        expect(find.text('Untuk apa'), findsNothing);
+      }
+      expect(bisa(), isTrue);
+      final sebelum = state.pending;
+      await tester.tap(find.text('Simpan'));
+      for (var i = 0; i < 100 && state.pending == sebelum; i++) {
+        await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
+        await tester.pump(const Duration(milliseconds: 50));
+      }
+      return (await tester.runAsync(() => state.store.pendingBatch(100)))!.last.toEvent()['data'] as Map<String, dynamic>;
+    }
+
+    List<Object?> isi(Map<String, dynamic> d) => [d['direction'], d['amount'], d['purpose'], d['category_id']];
+    expect(isi(await catat('Lain-lain')), ['OUT', 15000, 'EXPENSE', 'k-lain']);
+    expect(isi(await catat('Beli bahan')), ['OUT', 15000, 'PURCHASE', null]);
+    expect(isi(await catat('Setoran ke owner')), ['OUT', 15000, 'DEPOSIT', null]);
+    expect(isi(await catat('Tidak tahu')), ['OUT', 15000, null, null]);
+    expect(isi(await catat('Lain-lain', lamaLaluMasuk: true)), ['IN', 15000, null, null]);
+    state.snapshot = Snapshot(2, snapshotJson()..remove('expense_categories'));
+    expect(isi(await catat(null)), ['OUT', 15000, null, null]);
+  });
+
   testWidgets('aktivasi gagal: keyboard ditutup supaya pesan error di bawah kolom terlihat', (tester) async {
     final store = (await tester.runAsync(memoryStore))!;
     final state = AppState(store: store, api: Api('http://server/api/v1', client: FakeServer().client), autoSync: false);
diff --git a/mobile/test/receipt_test.dart b/mobile/test/receipt_test.dart
index 536c9fd..444d515 100644
--- a/mobile/test/receipt_test.dart
+++ b/mobile/test/receipt_test.dart
@@ -76,5 +76,12 @@ void main() {
           row('Kas fisik', '120.000'),
           row('Selisih', '-1.000'),
         ]));
+    expect(lines.join(), isNot(contains('Botol')));
+
+    // Yang dihitung nol tetap tercetak; yang tidak dihitung tidak.
+    final botol = shiftRecapLines(r, snap,
+        shift: shift, closedBy: 'Bu Sari', closedAt: DateTime.utc(2026, 11, 19, 10), counted: 120000, bottles: {'p-americano': 0});
+    expect(botol, containsAllInOrder([row('Selisih', '-1.000'), 'Botol dihitung', row('Americano', '0')]));
+    expect(botol.join(), isNot(contains('Es Kopi Susu')));
   });
 }
diff --git a/mobile/test/store_test.dart b/mobile/test/store_test.dart
index 03de19f..3ca17a4 100644
--- a/mobile/test/store_test.dart
+++ b/mobile/test/store_test.dart
@@ -48,9 +48,10 @@ void main() {
 
     (json['business'] as Map).removeWhere((key, _) => ['contact', 'color', 'logo'].contains(key));
     (json['products'] as List).first.remove('photo');
+    json.remove('expense_categories');
     await store.saveSnapshot(2, json);
     final old = (await store.loadSnapshot())!;
-    expect([old.businessContact, old.businessLogo, old.products.first.photo], ['', null, null]);
+    expect([old.businessContact, old.businessLogo, old.products.first.photo, old.expenseCategories], ['', null, null, isEmpty]);
   });
 
   test('database versi 1 naik ke versi 2 tanpa kehilangan data', () async {
diff --git a/mobile/test/sync_engine_test.dart b/mobile/test/sync_engine_test.dart
index 3b47e90..9de23dc 100644
--- a/mobile/test/sync_engine_test.dart
+++ b/mobile/test/sync_engine_test.dart
@@ -1,4 +1,6 @@
 import 'package:flutter_test/flutter_test.dart';
+import 'package:kasir/config.dart';
+import 'package:kasir/data/sales_store.dart';
 import 'package:kasir/data/store.dart';
 import 'package:kasir/sync/api.dart';
 import 'package:kasir/sync/sync_engine.dart';
@@ -35,7 +37,19 @@ void main() {
     expect(await store.meta('last_sync_at'), '2026-11-19T03:00:10.000Z');
     expect(await store.meta('clock_skew_ms'), '-10000');
     expect(server.requests.first.headers['Authorization'], 'Bearer token-uji');
-    expect(server.requests.first.headers['X-App-Version'], '1.0.0');
+    expect(server.requests.first.headers['X-App-Version'], appVersion);
+  });
+
+  test('jaringan putus tepat sesudah kirim: sisa botol dari jawabannya sudah tersimpan', () async {
+    server
+      ..stock = {'p-americano': 4}
+      ..statusFor = (_) {
+        server.offline = true;
+        return 'ok';
+      };
+    await addEvents(1);
+    expect(await engine.sync(), SyncOutcome.offline);
+    expect([await store.pendingCount(), await store.stock()], [0, {'p-americano': 4}]);
   });
 
   test('semua hasil retry: berhenti tanpa mengulang, data tetap antre', () async {
diff --git a/mobile/test/tampilan_test.dart b/mobile/test/tampilan_test.dart
index ba2c7a4..e6db1b0 100644
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -112,13 +112,13 @@ void main() {
         tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
         tester.view.viewInsets = FakeViewPadding.zero;
         await tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), builder: keepAboveSystemBars, home: buat()));
-        await tester.tap(find.byType(TextField));
+        await tester.tap(find.byType(TextField).first);
         tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
         tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
         await tester.pumpAndSettle();
         expect(tester.takeException(), isNull, reason: label);
         final tombol = tester.getRect(find.widgetWithText(TombolUtama, label));
-        final kolom = tester.getRect(find.byType(EditableText));
+        final kolom = tester.getRect(find.byType(EditableText).first);
         expect(tombol.bottom, lessThanOrEqualTo(340), reason: '$label di atas keyboard');
         expect(kolom.bottom, lessThanOrEqualTo(tombol.top), reason: '$label tidak menutupi isian');
         expect(kolom.top, greaterThanOrEqualTo(tester.getRect(find.byType(AppBar)).bottom), reason: 'isian layar $label');
```
