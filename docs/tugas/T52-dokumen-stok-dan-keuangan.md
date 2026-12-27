# T52: PRD dan desain teknis memuat stok, HPP, dan keuangan

- Kotak: A
- Fitur: Buku stok (Paket 7)
- Bergantung pada: -

## Tujuan

PRD sekarang masih menyebut HPP dan gudang sebagai hal yang tidak dibuat. Setelah kartu ini, PRD dan desain teknis cocok dengan rencana yang sudah disetujui, jadi kartu berikutnya punya acuan.

## Wajib dibaca

- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 2, 3, dan 6

## Boleh diubah

- `docs/PRD.md` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)
- `docs/RENCANA-STOK-KEUANGAN.md` (ubah)
- `docs/STATUS-PENGEMBANGAN.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Hanya dokumen yang berubah. Tidak ada kode, test, atau migration.
- Kebutuhan baru bernomor S-01 sampai S-08. M-08 dan K-19 dihapus karena digantikan, dan W-06 hanya menyisakan peta gerobak.
- Nomor kebutuhan lain tidak berubah.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T52-dokumen-stok-dan-keuangan.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`docs/PRD.md`**: versi 0.6, bagian baru §8.7, dan baris lama yang digantikan.

```diff
diff --git a/docs/PRD.md b/docs/PRD.md
index daa8b27..35b83d8 100644
--- a/docs/PRD.md
+++ b/docs/PRD.md
@@ -3,8 +3,8 @@
 
 | | |
 |---|---|
-| Versi | 0.5 — draft untuk review |
-| Tanggal | 25 Desember 2026 |
+| Versi | 0.6 — draft untuk review |
+| Tanggal | 27 Desember 2026 |
 | Produk | App Kasir (Flutter, offline-first) · Web Dashboard · Web Loyalty Card |
 | Stack | Flutter + SQLite · Python/Django + Django Ninja · Microsoft SQL Server 2025 Express |
 | Desain teknis | [DESAIN-TEKNIS.md](DESAIN-TEKNIS.md) |
@@ -18,6 +18,7 @@
 | 0.3 | Diselaraskan dengan desain teknis: SQL Server 2025 Express (database maks 50 GB), SQLite di HP via `sqflite`, path API `/api/v1`, Python 3.14 |
 | 0.4 | Dicocokkan dengan kode yang sudah jadi (M0–M2, M4). **Baru:** daftar transaksi & void oleh owner setelah shift ditutup (W-07), data ukur pilot (K-30), laporan crash (K-31). **Diperjelas:** definisi tanggal bisnis, omzet & pajak terkumpul; target sync ≤ 5 menit hanya selama app terbuka; tanggung jawab kas & batas 24 jam per shift; persetujuan member; QR untuk kartu yang sudah aktif; kartu di iPhone; arti data pending. **Lainnya:** signing key rilis & akun developer Android jadi syarat sebelum pilot, Q5 jadi blocking, Q9 baru, HTMX & Django Admin dihapus karena tidak dipakai. Nomor kebutuhan lama tidak berubah. **Dijawab:** nama aplikasi (Q1), hosting (Q2), domain (Q5), akun Android (Q9) |
 | 0.5 | M3 dibuat. **Dijawab:** alamat kartu member (Q5) dan data member (Q8): hanya username & no HP, tanpa nama asli; dihapus otomatis setelah 24 bulan tidak bertransaksi. **Berubah:** uji kartu di iPhone pindah dari syarat sebelum M3 menjadi syarat sebelum kartu dibagikan ke pelanggan, karena belum ada iPhone untuk menguji; kartu dirancang supaya tidak bergantung pada sesi Safari (C-02, C-07) |
+| 0.6 | **Baru:** stok bahan dan botol, resep, HPP, pengeluaran, dan laba rugi (§8.7), menggantikan M-08, K-19, dan bagian stok di W-06. Sebelumnya HPP dan gudang sengaja tidak dibuat |
 
 ## 1. Ringkasan
 
@@ -57,8 +58,8 @@ Tiga produk, satu backend:
 | Pendaftaran member mandiri dari web | Tanpa OTP, no HP tidak bisa diverifikasi. Member didaftarkan di kasir (tatap muka) |
 | App native untuk pelanggan | Web/PWA cukup untuk kartu stamp |
 | Pesan online/delivery, integrasi GoFood/GrabFood | Inisiatif terpisah; v1 fokus penjualan langsung |
-| Akuntansi penuh (jurnal, neraca, laporan pajak) | Cukup ekspor laporan |
-| Inventori penuh (pembelian, supplier, gudang, HPP) | Cukup kontrol stok bawaan per shift (P1) |
+| Akuntansi penuh (jurnal, neraca, penyusutan, laporan pajak) | Cukup laba rugi, arus kas, dan ekspor laporan (§8.7) |
+| Lebih dari satu gudang, pemesanan otomatis ke pemasok, tanggal kedaluwarsa per racikan | Satu gudang cukup untuk skala sekarang (§8.7) |
 | App kasir iOS | Rider mayoritas Android; Flutter memungkinkan iOS menyusul |
 | Absensi & payroll | Di luar inti POS |
 
@@ -80,11 +81,11 @@ Developer merawat sistem lewat perintah admin di server (`manage.py`), tanpa hal
 | Area | P0 (MVP) | P1 | P2 |
 |---|---|---|---|
 | Kesiapan SaaS | `tenant_id` di semua data usaha (1 tenant), filter tenant otomatis, test dengan 2 tenant | — | Registrasi tenant, paket & tagihan, panel super admin, routing per tenant, Row-Level Security |
-| App Kasir | Transaksi offline, modifier, diskon manual, struk Bluetooth, shift & kas, void, daftar member + QR aktivasi kartu, data ukur pilot & laporan crash | Kontrol stok cup/bahan per shift, open bill, split payment, promo otomatis (happy hour, bundling), simpan lokasi GPS transaksi | App kasir iOS |
+| App Kasir | Transaksi offline, modifier, diskon manual, struk Bluetooth, shift & kas, void, daftar member + QR aktivasi kartu, data ukur pilot & laporan crash | Sisa stok di menu & hitung botol saat tutup shift, open bill, split payment, promo otomatis (happy hour, bundling), simpan lokasi GPS transaksi | App kasir iOS |
 | Pembayaran | Tunai, QRIS statis (konfirmasi manual), transfer/e-wallet manual | QRIS dinamis via payment gateway (opsional, ada biaya per transaksi) | EDC/kartu |
 | Sync | Auto-sync dua arah, idempotent, status sync selalu terlihat | Alert device tidak sync > 24 jam | — |
 | Loyalty | Stamp digital, reward 1 item gratis, kartu web aktif lewat QR dari kasir (tanpa OTP) | Login kartu dengan no HP + PIN, klaim stamp via QR struk, bonus stamp (ulang tahun, double stamp) | Google/Apple Wallet, tier member, dompet kartu lintas brand (setelah SaaS) |
-| Laporan | Dashboard harian, penjualan per produk/outlet/staf/metode bayar/jam, pajak terkumpul, daftar transaksi + void oleh owner, laporan shift, ekspor Excel | Laporan stok & selisih, posisi terakhir gerobak (peta OpenStreetMap) | Heatmap lokasi jualan, "gerobak terdekat" untuk pelanggan |
+| Laporan | Dashboard harian, penjualan per produk/outlet/staf/metode bayar/jam, pajak terkumpul, daftar transaksi + void oleh owner, laporan shift, ekspor Excel | Laba rugi, margin, arus kas, laporan stok (§8.7), posisi terakhir gerobak (peta OpenStreetMap) | Heatmap lokasi jualan, "gerobak terdekat" untuk pelanggan |
 
 ## 7. User Stories (prioritas tertinggi di atas)
 
@@ -137,7 +138,6 @@ Developer merawat sistem lewat perintah admin di server (`manage.py`), tanpa hal
 | M-05 | P0 | Staf: nama, peran, PIN 6 digit untuk app kasir, outlet yang boleh diakses, izin diskon | PIN tidak pernah tersimpan/tampil dalam teks asli; owner bisa reset PIN |
 | M-06 | P0 | Metode pembayaran aktif: Tunai, QRIS statis, Transfer, E-wallet | — |
 | M-07 | P1 | Harga berbeda per outlet | — |
-| M-08 | P1 | Bahan terlacak & resep sederhana (produk/opsi → bahan + jumlah), mis. opsi Large memakai 1 Cup 22oz | — |
 
 ### 8.3 App Kasir (Flutter)
 
@@ -173,7 +173,6 @@ Developer merawat sistem lewat perintah admin di server (`manage.py`), tanpa hal
 | K-16 | P1 | Open bill / simpan pesanan (outlet) | — |
 | K-17 | P1 | Split payment (mis. tunai + QRIS) | — |
 | K-18 | P1 | QRIS dinamis via payment gateway (butuh online, auto-konfirmasi, ada biaya per transaksi) | — |
-| K-19 | P1 | Kontrol stok per shift: stok bawaan saat buka, sisa saat tutup; sistem hitung pemakaian dari penjualan × resep dan tampilkan selisih | — |
 | K-20 | P1 | Simpan koordinat GPS saat transaksi (jika izin diberikan; tidak menghambat transaksi) | — |
 
 **Member & stamp**
@@ -217,7 +216,7 @@ Developer merawat sistem lewat perintah admin di server (`manage.py`), tanpa hal
 | W-03 | P0 | Pengaturan stamp (lihat §8.5) | — |
 | W-04 | P0 | Member: cari, riwayat stamp, koreksi stamp manual (wajib alasan), terbitkan ulang QR aktivasi, blokir | Koreksi & terbit ulang QR tercatat di audit log |
 | W-05 | P0 | Audit log: perubahan harga/menu, void, diskon, koreksi stamp, terbit ulang QR aktivasi, perubahan staf/device | Tidak bisa diubah/dihapus dari UI |
-| W-06 | P1 | Laporan stok & selisih per shift; posisi terakhir gerobak di peta (OpenStreetMap, gratis) | — |
+| W-06 | P1 | Posisi terakhir gerobak di peta (OpenStreetMap, gratis) | — |
 | W-07 | P0 | Daftar & detail transaksi: cari no struk, filter tanggal/outlet/staf, tanda untuk ditinjau (mis. total tidak cocok, no struk ganda, jam HP di depan server, penyetuju tidak dikenal). Owner bisa void transaksi dari shift yang sudah ditutup, atau dari HP yang sudah dicabut (mis. hilang, sehingga shift-nya tidak pernah ditutup), wajib alasan | Manager hanya melihat outlet-nya dan tidak bisa void dari sini. Selama shift masih berjalan, void dilakukan di HP (K-14). Setelah void: kas seharusnya & selisih shift dihitung ulang, stamp dibalik seperti K-14, tercatat di audit log |
 
 ### 8.5 Loyalty: Stamp Digital
@@ -248,6 +247,23 @@ Developer merawat sistem lewat perintah admin di server (`manage.py`), tanpa hal
 | C-09 | P1 | Klaim stamp dari QR struk (L-06); info promo usaha | — |
 | C-10 | P2 | Gerobak terdekat (real-time), pre-order | — |
 
+### 8.7 Stok & Keuangan
+
+Bahan diracik di gudang menjadi botol, lalu botolnya dikirim ke outlet. Alur, aturan angka, dan urutan kerjanya ada di [RENCANA-STOK-KEUANGAN.md](RENCANA-STOK-KEUANGAN.md).
+
+| ID | P | Kebutuhan | Kriteria penerimaan |
+|---|---|---|---|
+| S-01 | P1 | Bahan (nama, satuan, stok minimum) dengan stok, harga rata-rata, dan riwayatnya; stok awal | Jumlah semua gerakan di buku stok selalu sama dengan stok sekarang. Salah isi dibatalkan, tidak dihapus |
+| S-02 | P1 | Pembelian, termasuk yang belum dibayar | HPP menjadi rata-rata stok lama dan yang baru dibeli |
+| S-03 | P1 | Resep dan racik: bahan berkurang, stok botol di gudang bertambah | HPP per botol = biaya bahan dibagi hasil yang benar-benar jadi |
+| S-04 | P1 | Kirim dan retur botol antara gudang dan outlet; hitung stok; barang rusak | — |
+| S-05 | P1 | Penjualan dan void menggerakkan stok outlet, dan HPP disalin ke transaksi | Transaksi tidak pernah ditolak karena stok. Perubahan harga bahan tidak mengubah laba transaksi lama |
+| S-06 | P1 | Pengeluaran per kategori dan outlet; jenis kas keluar | Beli bahan dan setoran ke owner tidak dihitung sebagai pengeluaran |
+| S-07 | P1 | Laba rugi, margin per menu, arus kas, nilai stok, dan laporan stok; ekspor Excel | Jumlah laba kotor per menu = laba kotor usaha. Item tanpa HPP disebutkan jumlahnya |
+| S-08 | P1 | App kasir: sisa stok di menu, hitung botol saat tutup shift, catat rusak | Tetap jalan saat offline |
+
+Harga modal dan laba hanya terlihat oleh Owner. Manager hanya melihat jumlah stok botol di outletnya.
+
 ## 9. Offline & Sinkronisasi
 
 **Prinsip**
@@ -427,7 +443,7 @@ Semua tabel di bawah, kecuali `Tenant`, punya `tenant_id`.
 |---|---|---|---|
 | Q1 | Nama brand & skala usaha (jumlah outlet/gerobak sekarang dan target 1 tahun)? **Sebagian dijawab (25 Des 2026):** nama aplikasi Arunika Kaffe. Skala usaha belum | Owner produk | Skala: ya, untuk sizing |
 | Q2 | Hosting: VPS (± Rp150–400 ribu/bulan) atau server milik sendiri + Cloudflare Tunnel (gratis, tapi bergantung listrik & internet di lokasi)? **Dijawab (25 Des 2026):** server sendiri + Cloudflare Tunnel | Owner produk | Terjawab |
-| Q3 | Kontrol stok cup per shift cukup P1, atau wajib MVP? | Owner produk + pemilik usaha | Tidak |
+| Q3 | Kontrol stok cup per shift cukup P1, atau wajib MVP? **Dijawab (27 Des 2026):** diperluas menjadi stok bahan di gudang dan stok botol per lokasi, sampai laba rugi (§8.7). Tidak menahan pilot | Owner produk + pemilik usaha | Terjawab |
 | Q4 | Perlu QRIS dinamis (ada biaya per transaksi), atau cukup QRIS statis? | Owner produk | Tidak |
 | Q5 | Domain untuk dashboard & kartu member? **Dashboard & API dijawab (25 Des 2026):** `kaffe.dearunika.my.id`; kartu member: `cardkaffe.dearunika.my.id` | Owner produk | Sudah dijawab |
 | Q6 | Gerobak/outlet mana yang jadi pilot (2–3 gerobak + 1 outlet)? | Owner produk | Ya, untuk validasi |
@@ -445,6 +461,7 @@ Semua tabel di bawah, kecuali `Tenant`, punya `tenant_id`.
 | M3 Loyalty | Stamp di kasir & server, QR aktivasi kartu, web Loyalty Card (PWA). Kodenya selesai; sebelum kartu dibagikan ke pelanggan: uji kartu di iPhone & Android (C-07) dan cek hukum teks privasi (Q8) |
 | M4 Laporan | Dashboard, laporan & ekspor, audit log, daftar transaksi & void oleh owner (W-07) |
 | M5 Pilot | Persiapan (signing key rilis & akun developer Android, uji printer, backup & uji restore, K-30, K-31) → 2–3 gerobak + 1 outlet selama 2–4 minggu → perbaikan → rilis APK |
+| M6 Stok & keuangan | S-01…S-08 (§8.7), dikerjakan per paket menurut [RENCANA-STOK-KEUANGAN.md](RENCANA-STOK-KEUANGAN.md). Berjalan di samping M5 |
 
 Estimasi kasar: ±3–4 bulan sampai pilot untuk 2 developer (1 Django, 1 Flutter), atau ±6–8 bulan jika dikerjakan 1 orang. Lebih cepat dari v0.1 karena tanpa modul SaaS & OTP. Angka ini dihitung ulang setelah desain teknis.
 
```

**`docs/DESAIN-TEKNIS.md`**: tabel `stock`, §7.6 buku stok dan HPP, halaman, dan test.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index e9da367..3209faf 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -2,9 +2,9 @@
 
 | | |
 |---|---|
-| Versi | 0.3 — dicocokkan dengan kode (M0–M2, M4, persiapan pilot) & PRD v0.4 |
-| Tanggal | 25 Desember 2026 |
-| Dasar | [PRD v0.4](PRD.md) |
+| Versi | 0.4 — dicocokkan dengan kode (M0–M4, persiapan pilot) & PRD v0.6 |
+| Tanggal | 27 Desember 2026 |
+| Dasar | [PRD v0.6](PRD.md) |
 
 ## 0. Ringkasan Keputusan
 
@@ -101,7 +101,7 @@ KaffePOS/
 ## 4. Skema Database
 
 **Konvensi**
-- PK `id` = UUIDv7, tersimpan sebagai `char(32)`. Data transaksi diberi ID di HP. Data master diberi ID oleh server dengan `uuid.uuid7()` bawaan Python 3.14; ID member diturunkan dari token pendaftarannya (§7.4).
+- PK `id` = UUIDv7, tersimpan sebagai `char(32)`. Data transaksi diberi ID di HP. Data master diberi ID oleh server dengan `uuid.uuid7()` bawaan Python 3.14; ID member diturunkan dari token pendaftarannya (§7.4). Pengecualian: `stock_stockentry` memakai `bigint` identity, karena urutannya harus sama persis dengan urutan kejadian (§7.6).
 - `tenant_id` ada di semua tabel, kecuali `core_tenant` dan tabel M2M otomatis.
 - Uang `bigint` Rupiah; persentase `int` basis poin (1000 = 10,00%); waktu `datetime2` UTC.
 - Teks `nvarchar(n)`: n dihitung dalam unit UTF-16 (satu emoji = 2), berbeda dari `len()` Python dan batas di Flutter. `core/text.py` menyamakannya: form dashboard menolak teks yang kepanjangan, sedangkan teks dari HP dan audit log dipotong. Opsi `setdecoding` di `settings.py` membuat pembacaan pesan error database toleran, karena pesan yang memotong emoji di tengah membuat pyodbc mematikan proses server.
@@ -154,6 +154,16 @@ KaffePOS/
 - `ref` membuat ledger idempotent tanpa unique bersyarat: `"{kind}:{sale_id}"` untuk entri yang terkait penjualan, UUID acak untuk ADJUST/EXPIRE.
 - Anonimisasi member: username → kosong, phone → `deleted:<id>` (tetap unik), saldo dihanguskan, `customer_label` di penjualannya dikosongkan, `card_epoch` naik, isi `anonymized_at`. Baris aktivasinya tetap ada, supaya pendaftaran yang dikirim ulang HP tidak menghidupkan datanya lagi.
 
+**stock**
+
+| Tabel | Kolom utama | Kunci / index |
+|---|---|---|
+| `stock_item` | name, unit (g/ml/pcs), min_qty, is_active, qty, value (Rupiah), unit_cost (HPP per satuan, `decimal(18,6)`, NULL = belum diketahui) | — |
+| `stock_stockentry` | item_id, at, business_date, kind, qty (+/−), value (+/−), ref, actor_id | unik (tenant, ref); index item_id |
+
+- `kind`: OPENING, PURCHASE, USE, CANCEL, COST_FIX.
+- `ref`: `"CANCEL:{id entri}"` membuat satu entri hanya bisa dibatalkan sekali; UUID acak untuk yang lain.
+
 Ditambah tabel bawaan Django: session, cache (`DatabaseCache`), auth/permission, dan migrasi.
 
 Gambar (QRIS, logo, foto produk) disimpan di database, bukan di disk, jadi satu backup sudah mencakup semuanya dan server web tidak butuh volume media. Daftar & laporan memakai `defer()` supaya kolom gambar tidak ikut terbaca.
@@ -449,6 +459,16 @@ Format `{KODE_OUTLET}-{NO_DEVICE}-{YYMMDD}-{URUT 4 digit}`. YYMMDD = tanggal lok
 - Void selama shift berjalan dilakukan di HP. Setelah shift ditutup, atau HP-nya dicabut, hanya owner yang bisa, dari `/transaksi/<id>/` (PRD W-07). HP tidak diberi tahu, jadi penjualan itu tetap dihitung saat angka shift dari HP dicocokkan dengan server.
 - Shift di HP yang hilang atau di-install ulang tidak akan pernah ditutup. Cabut device-nya: peringatannya berhenti dan transaksinya bisa di-void owner. Tutup paksa dari dashboard belum dibuat.
 
+### 7.6 Buku stok & HPP rata-rata
+Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan `cancel()`; ketiganya mengunci baris barang seperti §7.3.
+
+- Barang menyimpan `qty`, `value`, dan `unit_cost`. Selalu berlaku: `qty = Σ entri.qty` dan `value = Σ entri.value`. Stok 0 selalu bernilai 0.
+- **Masuk**: `qty` dan `value` bertambah, lalu `unit_cost = value / qty`.
+- **Keluar**: nilai yang keluar = `value × jumlah keluar / qty`, setengah dibulatkan ke atas. Bagian yang melebihi stok dinilai dengan `unit_cost`, jadi stok boleh minus. Kalau `unit_cost` belum diketahui, nilainya 0.
+- **Masuk saat stok minus**: seluruh stok dinilai ulang dengan harga yang baru datang. Bedanya ditulis sebagai entri COST_FIX (`qty` 0).
+- **Batal**: entri kebalikan dengan nilai yang sama. Kalau sejak itu sudah ada barang keluar atau COST_FIX, atau stoknya minus, sisa stok dinilai ulang: untuk barang masuk dengan harga beli sah terakhir, untuk barang keluar dengan `unit_cost` sekarang. Bedanya menjadi COST_FIX.
+- `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
+
 ## 8. Web
 
 ### 8.1 Dashboard (`app.<domain>`)
@@ -459,6 +479,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/` | Ringkasan hari ini + status device |
 | `/laporan/…` | Penjualan (termasuk pajak terkumpul & omzet sebelum pajak), produk & modifier, kategori, metode bayar, staf, shift, void & diskon; ekspor `.xlsx` |
 | `/transaksi/`, `/transaksi/<id>/` | Cari no struk, filter, hanya yang perlu ditinjau; detail transaksi; void oleh owner (§7.5) |
+| `/bahan/`, `/bahan/<id>/stok/` | Stok bahan, stok awal, dan riwayatnya (§7.6); hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
 - Laporan dihitung langsung dari tabel penjualan (GROUP BY `business_date`, outlet, staf, produk). Tabel ringkasan baru ditambah kalau laporan mulai lambat.
@@ -560,6 +581,7 @@ FROM sales_sale WHERE duration_s IS NOT NULL AND business_date BETWEEN '2027-01-
 | Sync server | Push batch yang sama 2× → tidak ada duplikat; event tidak berurutan → `retry` lalu `ok`; total salah → diterima + flag |
 | Isolasi tenant | Fixture 2 tenant; semua URL dashboard & endpoint API dicek tidak pernah mengembalikan data tenant lain |
 | Stamp | Earn + batas harian; redeem idempotent; saldo kurang → 409; void membalik; expire |
+| Stok & HPP | Rata-rata, stok minus, batal, dan urutan acak: jumlah buku stok selalu sama dengan stok, dan HPP selalu di antara harga beli yang sah |
 | Member & kartu | Normalisasi no HP (`shared/phone_cases.json`) sama di Python & Dart; kartu aktif tidak bisa diambil alih lewat pendaftaran ulang; kunci lama mati setelah QR baru; hapus akun |
 | Versi master | Ubah produk/staf/relasi M2M → versi naik; snapshot hanya berisi data outlet itu |
 | Void & kas shift | Void oleh owner setelah shift ditutup, void ganda, event terlambat → kas seharusnya dihitung ulang; manager & outlet lain ditolak |
```

**`docs/RENCANA-STOK-KEUANGAN.md`**: status disetujui.

```diff
diff --git a/docs/RENCANA-STOK-KEUANGAN.md b/docs/RENCANA-STOK-KEUANGAN.md
index 77ed389..bab7170 100644
--- a/docs/RENCANA-STOK-KEUANGAN.md
+++ b/docs/RENCANA-STOK-KEUANGAN.md
@@ -1,6 +1,6 @@
 # Rencana Stok, HPP, dan Keuangan
 
-Dibuat 27 Desember 2026. Status: **usulan, belum dikerjakan**.
+Dibuat 27 Desember 2026. Status: **disetujui 27 Desember 2026**. Kartu tugasnya di [tugas/PAPAN.md](tugas/PAPAN.md).
 
 Tujuan: owner tahu stok bahan di gudang, stok botol di gudang dan tiap outlet, untung per menu, dan laba bersih usaha, tanpa menambah kerja kasir saat jualan.
 
@@ -36,7 +36,7 @@ Satu kali racik "Es Kopi Susu" jadi 20 botol:
 
 ## 2. Keputusan yang dipakai
 
-Ini anggapan awal. Yang tidak cocok bisa diganti sebelum dikerjakan.
+Disetujui 27 Desember 2026.
 
 | # | Keputusan | Alasan |
 |---|---|---|
```

**`docs/STATUS-PENGEMBANGAN.md`**: rujukan ke kebutuhan yang baru, dan Q3 yang sudah dijawab dihapus.

```diff
diff --git a/docs/STATUS-PENGEMBANGAN.md b/docs/STATUS-PENGEMBANGAN.md
index f13552a..ff99716 100644
--- a/docs/STATUS-PENGEMBANGAN.md
+++ b/docs/STATUS-PENGEMBANGAN.md
@@ -84,7 +84,7 @@ Kodenya siap. Yang tersisa butuh akun, alat, atau server milik pemilik:
 
 ### Fitur P1 / nanti (sengaja ditunda di PRD)
 - Harga beda per outlet (M-07).
-- Stok, resep, HPP, dan keuangan (M-08, K-19, W-06): usulan rencananya di [RENCANA-STOK-KEUANGAN.md](RENCANA-STOK-KEUANGAN.md), belum disetujui dan belum dikerjakan.
+- Stok, resep, HPP, dan keuangan (S-01…S-08): sedang dikerjakan per paket menurut [RENCANA-STOK-KEUANGAN.md](RENCANA-STOK-KEUANGAN.md).
 - Open bill, split payment, QRIS dinamis, GPS transaksi (K-16…K-20).
 - Tutup paksa shift dari dashboard (sekarang hanya peringatan; shift di HP hilang diatasi dengan mencabut device).
 - Modul SaaS (registrasi usaha, paket, tagihan, super admin) — P2.
@@ -116,7 +116,6 @@ Kodenya siap. Yang tersisa butuh akun, alat, atau server milik pemilik:
 | # | Pertanyaan | Kenapa penting |
 |---|---|---|
 | Q1 | Skala usaha (outlet/gerobak sekarang dan target 1 tahun) | Ukuran server |
-| Q3 | Kontrol stok cup: cukup P1 atau wajib sebelum pilot | Ruang lingkup |
 | Q4 | QRIS dinamis (ada biaya) atau cukup statis | Ruang lingkup |
 | Q6 | Gerobak/outlet mana yang jadi pilot | **Menghalangi M5** |
 | Q7 | Lisensi SQL Server berbayar atau Express | Kapasitas (Express maks 50 GB) |
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Mencari `S-05` di PRD | Satu baris kebutuhan di §8.7, dan satu rentang `S-01…S-08` di Milestone |
| Mencari `M-08` di PRD | Hanya disebut di riwayat revisi 0.6 |
| Membuka tautan `RENCANA-STOK-KEUANGAN.md` dari PRD | Filenya ada |

## Kriteria selesai

- [ ] PRD berversi 0.6 dan memuat §8.7 dengan delapan kebutuhan.
- [ ] Desain teknis memuat tabel `stock_item`, `stock_stockentry`, dan §7.6.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek.

```bash
grep -c "^| S-0[1-8] | P1 |" docs/PRD.md
grep -c "stock_item\|### 7.6 Buku stok" docs/DESAIN-TEKNIS.md
grep -c "^| M-08\|^| K-19" docs/PRD.md
git status --porcelain
```

Hasil yang diharapkan: `8`, lalu `3`, lalu `0`, lalu hanya empat file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Salah satu angka di "Cara cek" berbeda.
