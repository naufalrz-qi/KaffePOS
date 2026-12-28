# Rencana Perubahan UI KaffePOS

> Tata letak dan ukuran di dokumen ini diganti oleh [rencana-ui-modern.md](rencana-ui-modern.md) (28 Desember 2026).

Dibuat 25 Desember 2026. Status: **usulan, belum dikerjakan**.

Tujuan: tampilan yang modern, minimalis, bersih, dan terasa mengalir di tiga permukaan (app kasir, dashboard, kartu member), tanpa memperlambat kasir dan tanpa mengubah aturan bisnis.

## 1. Kondisi sekarang

Hasil membaca seluruh kode UI, ditambah render 8 layar kasir (360×760 dp, tanpa bar sistem) dan 5 halaman dashboard di browser (data contoh). Kartu member baru dibaca kodenya, belum dilihat di layar.

| Permukaan | Temuan | Dampak |
|---|---|---|
| Semua | Tiga gaya berbeda: kasir biru langit, dashboard Pico bawaan (ikut mode gelap HP/PC), kartu krem + warna usaha | Tidak terasa satu produk |
| Kasir | Biru dipakai untuk header, latar, garis kotak, bar status, ikon, harga, dan tombol sekaligus | Tombol utama tidak menonjol |
| Kasir | Di layar jualan, menu baru mulai di titik 208 dp dari 760 dp. Saat bar keranjang tampil, hanya 6 produk terlihat utuh | Kasir banyak menggulir |
| Kasir | Nominal cepat ("Uang pas", 100.000) berupa chip setinggi ±40 dp, padahal ini yang paling sering diketuk saat bayar tunai | Gampang meleset |
| Kasir | Di layar Berhasil, total lebih besar daripada kembalian | Angka yang dibutuhkan kasir saat itu justru kalah |
| Kasir | Tidak ada animasi atau getar buatan sendiri di `mobile/lib/ui`; bar keranjang dan kembalian muncul mendadak dan menggeser isi layar | Terasa kaku |
| Kasir | 8 ukuran huruf dan 3 radius sudut kotak ditulis langsung di tiap halaman | Sulit dibuat konsisten |
| Dashboard | Di HP, menu memakan 3 baris dan 4 kartu angka bertumpuk satu kolom, jadi satu layar penuh hanya berisi 4 angka | Owner harus menggulir untuk melihat apa pun |
| Dashboard | Tabel Device dan semua daftar Kelola (`device_list.html`, `list.html`) tidak dibungkus `overflow-auto`. Halaman Device melebar sampai 572 px di layar 375 px | Halaman bergeser ke samping |
| Dashboard | Tombol "Tampilkan" selebar layar, form selebar layar, checkbox terpisah dari labelnya, angka di tabel rata kiri | Terlihat mentah dan sulit dibaca |
| Dashboard | "Per jam" hanya memuat jam yang ada penjualannya, jadi jam 10 bisa langsung bersebelahan dengan jam 12 | Pola ramai-sepi terbaca salah |
| Kartu | Sudah rapi. Kurang: petunjuk pasang yang panjang selalu terbuka, stamp tampil tanpa gerak | Cukup dipoles |

## 2. Arah desain

1. **Satu aksen, sisanya netral.** Biru hanya untuk aksi utama dan pilihan aktif. Latar, garis, dan teks memakai abu netral.
2. **Jarak dan ukuran huruf menggantikan kotak.** Garis tepi dipakai hanya kalau tanpa garis isinya tertukar.
3. **Satu aksi utama per layar**, selalu di bawah, selalu di tempat yang sama.
4. **Tenang saat normal, jelas saat bermasalah.** Kuning dan merah hanya untuk hal yang perlu ditindak.
5. **Gerak menjelaskan perubahan.** Kasir tidak pernah menunggu animasi.

### Warna

Kontras sudah dihitung (WCAG AA minimal 4,5:1 untuk teks).

| Nama | Nilai | Dipakai untuk | Kontras |
|---|---|---|---|
| latar | `#F1F5F9` | Latar halaman dan header | – |
| permukaan | `#FFFFFF` | Tile, kolom isian, sheet | – |
| garis | `#CBD5E1` | Pemisah dan tepi hiasan | hiasan saja |
| garis isian | `#64748B` | Tepi kolom isian | 4,8 di putih |
| teks | `#0F172A` | Teks utama | 16,3 di latar |
| teks redup | `#475569` | Keterangan, harga satuan | 6,9 di latar |
| aksen | `#0369A1` | Tombol utama, pilihan aktif, link | 5,9 (teks putih di atasnya), 5,4 di latar |
| aksen lembut | `#E0F2FE` + teks `#075985` | Produk terpilih, lencana info | 6,6 |
| peringatan | `#FEF3C7` + teks `#78350F` | Offline, shift > 24 jam | 8,2 |
| bahaya | `#FEE2E2` + teks `#991B1B` | Ditolak server, void, saldo minus | 6,8 |
| sukses | `#DCFCE7` + teks `#166534` | Aktif, cocok | 6,5 |

Aksennya sama dengan warna tombol kasir sekarang, jadi identitas biru langit tetap terasa. Kartu member tetap memakai warna usaha dari dashboard (PRD A-01, C-01).

### Huruf, jarak, bentuk

- Font bawaan sistem (Roboto di Android, `system-ui` di web). Tidak menambah file font.
- Lima ukuran: 14 keterangan, 16 isi, 20 judul dan tombol utama, 28 angka penting, 40 angka terbesar di layar. Pengecualian: struk monospace tetap 13.
- Angka uang memakai angka selebar sama (`FontFeature.tabularFigures()` di Flutter, `font-variant-numeric: tabular-nums` di web) supaya tidak bergoyang saat berubah.
- Jarak kelipatan 4: 8, 12, 16, 24. Radius: 12 untuk isian dan tombol, 16 untuk tile dan sheet, penuh untuk pil.
- Tanpa bayangan besar dan tanpa blur. Keduanya berat di HP RAM 2 GB.

### Gerak

Memakai `Durations` dan `Easing` bawaan `material_ui`; tidak perlu paket baru.

| Kejadian | Gerak | Durasi |
|---|---|---|
| Ketuk produk | Lencana jumlah membesar sedikit + `HapticFeedback.selectionClick()` | 150 ms |
| Keranjang mulai terisi | Bar keranjang naik dari bawah | 200 ms |
| Total atau jumlah berubah | Angka berganti dengan pudar singkat | 150 ms |
| Ganti kategori | Grid memudar | 150 ms |
| Ganti metode bayar | Isi memudar, tinggi menyesuaikan halus | 200 ms |
| Berhasil | Centang membesar sekali | 250 ms |
| Pindah halaman app, sheet | Bawaan Android, tidak diubah | bawaan |
| Pindah halaman dashboard | `@view-transition { navigation: auto }`; browser yang belum mendukung mengabaikannya | ±200 ms |
| Diagram per jam | Batang tumbuh sekali saat dibuka | 300 ms |

Aturan wajib:
- Data berubah dulu, animasi menyusul. Ketukan cepat beruntun harus terhitung semua.
- Kalau "hapus animasi" aktif di HP atau browser, semua gerak buatan sendiri mati (`MediaQuery.disableAnimationsOf`, `prefers-reduced-motion`).
- Tidak ada animasi berulang tanpa henti selain indikator memuat.

## 3. Batasan

- Tidak mengubah hitungan uang, sync, PIN, hak akses, isi struk, API, atau skema database.
- Tidak menambah dependensi di Flutter maupun Python.
- PRD yang wajib tetap terpenuhi:
  - K-06: produk tanpa modifier wajib masuk keranjang dengan 1 ketukan.
  - K-26: sync bisa dipicu manual.
  - K-27: Online/Offline, jumlah menunggu, dan waktu sync terakhir **selalu terlihat**.
  - K-11: transaksi tersimpan sebelum layar Berhasil muncul.
  - §12: tombol besar, kontras tinggi, bisa satu tangan, jalan di Android 8 dengan RAM 2 GB.
- Penjualan tunai 1 produk sekarang butuh 6 ketukan: produk → bar keranjang → Bayar → Uang pas → Selesai → Transaksi baru. Jumlahnya tidak boleh bertambah.
- Target sentuh minimal 48 dp, aksi utama 56 dp.
- Teks tombol dan label yang dicari test tetap sama. Kalau memang harus berubah, test-nya diubah di kartu yang sama dan disebut jelas.

## 4. Paket kerja

Tiap paket berdiri sendiri dan bisa dirilis sendiri. Paket 2 dan 3 butuh Paket 1, Paket 5 butuh Paket 4, dan Paket 6 bisa kapan saja.

### Paket 1: Fondasi gaya app kasir

File: `mobile/lib/ui/theme.dart`, `widgets.dart`, `app.dart`, `mobile/test/theme_test.dart`, `mobile/test/tampilan_test.dart` (baru).

- Ganti isi `kasirTheme()` dengan warna, ukuran huruf (`textTheme`), radius, dan tinggi tombol dari bagian 2.
- Header datar sewarna latar dengan teks gelap. Setelah itu cek apakah `AnnotatedRegion` di `success_page.dart` masih diperlukan.
- Nama warna mengikuti fungsi (`latar`, `teksRedup`, `aksen`), menggantikan `Sky.cXXX` yang sekarang dipakai 35 kali di luar tema.
- Tombol utama 56 dp jadi satu widget di `widgets.dart`, menggantikan `Size.fromHeight(56)` yang tersebar di 6 file.
- Satu fungsi kecil untuk durasi gerak yang mengembalikan nol saat animasi dimatikan.

Selesai kalau:
- `theme_test.dart` memeriksa semua pasangan warna teks di bagian 2 dan lulus.
- `tampilan_test.dart` membuka layar utama di 360×640, 360×760, dan 800×1280 dengan skala huruf 1,0 dan 1,3 tanpa overflow.
- Tidak ada lagi `Sky.` di `mobile/lib/ui`.

### Paket 2: Alur jualan

File: `pos_page.dart`, `modifier_sheet.dart`, `cart_page.dart`, `payment_page.dart`, `success_page.dart`, `sync_status.dart` beserta test-nya.

**Jualan**
- Header dua baris: nama staf, lalu "Online · menunggu 0 · sync 10:05". Ketuk baris itu untuk sync. Bar status terpisah hilang; bar kuning/merah hanya muncul saat offline atau ada peringatan.
- `SyncStatusBar` dipecah menjadi baris status dan bar peringatan, tapi tetap ada sebagai gabungan keduanya untuk layar buka shift.
- Pencarian jadi ikon di header yang membuka kolom isian di tempat yang sama.
- Tile: nama di kiri atas, harga di kiri bawah, tanpa garis tepi. Tinggi tile mengikuti skala huruf, bukan rasio tetap. Tile berfoto lebih tinggi, dengan foto di atas.
- Produk yang punya opsi tidak wajib mendapat tombol kecil di pojok untuk membuka pilihan. Sekarang caranya hanya tekan lama, dan tidak ada petunjuknya.
- Bar keranjang melayang dengan sudut membulat.

**Modifier**
- Tombol "Tambah · Rp23.000" selebar layar, menempel di bawah, dan harganya ikut berubah. Pilihan setinggi minimal 48 dp.
- Tidak ada opsi yang dipilihkan otomatis, supaya pesanan tidak salah.

**Keranjang**
- Item, lalu satu kelompok "Member, nama pelanggan, diskon", lalu rincian. Rincian hanya tampil kalau ada diskon, pajak, atau pembulatan; selain itu total cukup di tombol Bayar.

**Pembayaran**
- Total 40 tanpa kotak. Nominal cepat jadi grid tombol 56 dp.
- Tempat kembalian selalu disediakan, jadi isi layar tidak bergeser.
- Hanya `build()` dan widget tampilan yang berubah. `_pay()` tidak disentuh.

**Berhasil**
- Kalau tunai, kembalian menjadi angka terbesar dan total di bawahnya. Selain tunai, total tetap terbesar.

Selesai kalau:
- Di 360×760 dp tanpa bar sistem, minimal 10 produk tanpa foto terlihat utuh saat bar keranjang tampil (sekarang 6). Dibuktikan lewat widget test.
- Penjualan tunai 1 produk tetap 6 ketukan. Dibuktikan lewat widget test.
- Ketukan beruntun 5 kali tanpa jeda menghasilkan jumlah 5.
- Status sync terlihat di layar jualan saat online, offline, dan ada peringatan.

### Paket 3: Layar pendukung kasir

File: `start_pages.dart`, `shift_pages.dart`, `history_page.dart`, `member_page.dart`, `printer_page.dart`, dan dialog di `widgets.dart`.

- Aktivasi, login, buka shift, dan tutup shift: judul besar, satu kalimat penjelas, satu isian, satu tombol di bawah.
- PIN: sheet dari bawah dengan 6 titik dan tombol angka besar. `askPin()` tetap mengembalikan PIN atau null, jadi tiga pemakainya tidak berubah.
- Riwayat: kelompok per hari, nominal rata kanan, transaksi void dicoret dan diberi label.
- Member dan printer: mengikuti gaya baru, alur tetap.

Selesai kalau semua test lama lulus dan `tampilan_test.dart` mencakup semua layar di paket ini.

### Paket 4: Fondasi dashboard

File: `backend/dashboard/templates/dashboard/base.html`, `_gaya.html` (baru), `login.html`, `list.html`, `device_list.html`, `form.html`, `image_input.html`.

- Tetap memakai Pico, dikunci ke versi 2.1.1 lengkap dengan `integrity`. Gaya sendiri menimpa variabel `--pico-*`.
- `_gaya.html` ditulis langsung di halaman (`<style>`), seperti kartu member. Alasannya, server produksi belum menyajikan file statis: Caddy hanya meneruskan ke Django.
- `data-theme="light"` supaya warnanya sama dengan app kasir.
- Menu: satu baris yang menempel di atas pada layar lebar, satu tombol "Menu" (`<details>`) di HP. Halaman aktif ditandai.
- 11 isi "Kelola" dikelompokkan: **Katalog** (Produk, Kategori, Modifier, Opsi), **Orang** (Staf, Member, Stamp), **Toko** (Usaha, Outlet, Device, Audit log). Manager tetap tidak melihatnya.
- Form maksimal 640 px, checkbox sejajar dengan labelnya, tombol Simpan selebar isinya.
- Semua tabel dibungkus `overflow-auto`, angka rata kanan.
- `<mark>` jadi lencana lembut (info, peringatan, bahaya).

Selesai kalau:
- Di layar 375 px, tidak ada halaman yang lebih lebar dari layarnya.
- Menu di HP cukup satu baris saat tertutup dan bisa dipakai dengan keyboard.
- `pytest` lulus. Perhatikan `test_transaksi.py:23`, yang menghitung teks persis `<td><a href=`.

### Paket 5: Beranda dan laporan

File: template di `backend/reports/templates/reports/` dan `backend/loyalty/templates/loyalty/`, serta `by_hour()` di `backend/reports/queries.py`.

- Beranda: omzet hari ini sebagai angka utama, tiga angka lain di sampingnya. Di HP, omzet satu baris penuh dan tiga angka lain sebaris di bawahnya.
- Peringatan (shift > 24 jam, HP belum sync) dikumpulkan dalam satu kotak di paling atas dan hilang kalau kosong.
- "Per jam" jadi diagram batang tegak dari HTML dan CSS. `by_hour()` mengisi jam kosong di antara jam pertama dan terakhir dengan 0. Nilainya tetap terbaca sebagai teks untuk pembaca layar.
- Filter: pilihan cepat (Hari ini, Kemarin, 7 hari, Bulan ini) sebagai chip di atas, isian tanggal/outlet/staf sebaris, "Unduh Excel" sebagai aksi kedua.
- Detail transaksi disusun seperti struk: item, rincian, pembayaran.

Selesai kalau:
- Di 375×812, omzet, tiga angka lain, dan awal diagram per jam terlihat tanpa menggulir saat tidak ada peringatan.
- Total di beranda, laporan, dan Excel sama dengan sebelum perubahan. Sheet "Per jam" di Excel ikut mendapat baris jam kosong bernilai 0, karena memakai `by_hour()` yang sama.
- Test baru: penjualan jam 8 dan 11 menghasilkan baris jam 8, 9, 10, 11 dengan nilai 0 di tengah.

### Paket 6: Kartu member

File: `backend/card/templates/card/base.html`, `kartu.html`, `riwayat.html`.

- Latar netral, jarak dan radius disamakan. Warna usaha tetap jadi warna kartu.
- Petunjuk "Simpan di layar utama" dilipat (`<details>`).
- Stamp terisi muncul berurutan sekali saat kartu dibuka, total maksimal 400 ms.

Batasan khusus:
- CSS tetap di dalam halaman, karena service worker hanya menyimpan halaman `/k/…`. File CSS terpisah akan hilang saat offline.
- Teks privasi dan persetujuan tidak diubah. Kalau berubah, `VERSION` di `loyalty/terms.py` harus naik.
- `<li class="on">` dan `--ink` tetap ada karena dicek `test_card.py`.

Selesai kalau `test_card.py` lulus, kartu tetap tampil utuh saat offline, dan QR tidak lebih kecil dari sekarang (maksimal 260 px).

## 5. Pemeriksaan

Setiap paket ditutup kartu Gerbang:

```powershell
cd mobile; flutter analyze; flutter test
```
```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest
```

Yang tidak bisa dibuktikan test, dicek di HP uji:
- Kelancaran: `flutter run --profile`, lalu gulir menu, ketuk produk cepat, dan buka pembayaran. Hampir semua frame harus di bawah 16 ms.
- Keterbacaan di luar ruangan pada siang hari, terutama teks redup dan header baru.
- Pemakaian satu tangan: semua aksi utama terjangkau jempol.
- 2–3 kasir mencoba penjualan tunai tanpa diberi petunjuk.

Setelah dipakai, pantau median durasi transaksi (K-30). Targetnya tetap ≤ 30 detik dan tidak boleh lebih lambat dari sebelumnya.

## 6. Urutan yang disarankan

1. Buat contoh visual 4 layar (jualan, bayar, berhasil, beranda dashboard) dan setujui dulu. Mengubah gambar lebih murah daripada mengubah kode.
2. Paket 1, 2, 3 sebelum APK pilot dibagikan, supaya kasir tidak belajar dua tampilan dan angka K-30 tidak tercampur.
3. Paket 4 dan 5 boleh menyusul kapan saja, karena cukup diperbarui di server.
4. Paket 6 sebelum kartu dibagikan ke pelanggan, sekalian dengan uji di iPhone dan Android.

Kalau pilot harus segera jalan, tunda Paket 1–3 sampai pilot selesai. Jangan mengganti tampilan kasir di tengah pilot.

Untuk memecah jadi kartu: `/pecah-tugas docs/RENCANA-UI.md "Paket 1"`, satu paket sekali jalan.

## 7. Keputusan yang perlu dikonfirmasi

| # | Pertanyaan | Usulan |
|---|---|---|
| U1 | Warna aksen | Tetap biru langit, tapi hanya untuk aksi dan pilihan aktif |
| U2 | Mode gelap | Tidak ada dulu. Dashboard yang sekarang ikut mode gelap perangkat jadi selalu terang |
| U3 | Paket 1–3 sebelum atau sesudah pilot | Sebelum |

## 8. Sengaja tidak dikerjakan

| Hal | Tambahkan kalau |
|---|---|
| Font khusus, ilustrasi, animasi Lottie | Ada identitas merek resmi |
| Tampilan dua kolom untuk tablet | Ada outlet yang memakai tablet |
| HTMX, SPA, atau library grafik di dashboard | Ada halaman yang benar-benar butuh interaksi langsung |
| Tombol "Urungkan" setelah hapus item | Kasir sering salah hapus saat pilot; butuh perubahan di `core/cart.dart` |
| PIN salah tampil langsung di sheet PIN | Diminta; ini mengubah alur login, jadi perlu paket tersendiri |
