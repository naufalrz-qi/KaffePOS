# Desain Teknis — KaffePOS

| | |
|---|---|
| Versi | 0.4 — dicocokkan dengan kode (M0–M4, persiapan pilot) & PRD v0.6 |
| Tanggal | 27 Desember 2026 |
| Dasar | [PRD v0.6](PRD.md) |

## 0. Ringkasan Keputusan

- **Satu aplikasi Django** melayani tiga permukaan: API mobile & dashboard di `app.<domain>`, kartu member di `card.<domain>`.
- **SQL Server 2025 Express** (gratis, database maks **50 GB**; versi 2022 hanya 10 GB) lewat `mssql-django`.
- **ID = UUIDv7.** `mssql-django` menyimpan UUID sebagai `char(32)`. Karena UUIDv7 berurutan waktu, insert tetap rapi di index. Data transaksi diberi ID di HP.
- **Master data di HP = satu snapshot JSON**, diganti utuh saat nomor versinya berubah. Tidak ada tabel master per entitas di HP.
- **Transaksi dikirim sebagai event lewat outbox.** Setiap event idempotent lewat kunci entitasnya, jadi server tidak perlu tabel log event.
- **Penjualan tidak pernah ditolak karena aturan bisnis.** Penjualan diterima lalu diberi tanda (flag) untuk ditinjau. Penolakan hanya untuk data rusak; event yang belum bisa diproses karena urutan akan dicoba ulang.
- **Uang = integer Rupiah**, dengan satu rumus total yang identik di Dart & Python, dijaga oleh file test vector bersama.
- **Tanpa Redis, Celery, atau antrean job**: cukup loop kecil di container + Django management command; cache untuk rate-limit pakai tabel database.

## 1. Kebutuhan, Batasan, Estimasi Beban

Kebutuhan fungsional & non-fungsional ada di PRD §8 dan §12. Batasan yang membentuk desain:
- SQL Server Express: maks 1 socket/4 core, buffer pool ±1,4 GB, database maks 50 GB (versi 2025).
- Tanpa layanan berbayar per pemakaian (PRD §4).
- Satu tenant sekarang, struktur siap multi-tenant (PRD A-02).
- Tim: Python (backend) dan Flutter (mobile).

| Besaran (batas atas PRD: 50 device, 10 ribu transaksi/hari) | Estimasi |
|---|---|
| Request ke server | Puncak < 5 request/detik (push per transaksi + cek master tiap 5 menit per device) |
| Ukuran 1 penjualan di database | ±2 KB (item, modifier, pembayaran, ledger stamp, index) |
| Pertumbuhan database | 2 ribu transaksi/hari ≈ 1,5 GB/tahun; 10 ribu ≈ 7 GB/tahun → batas 50 GB aman bertahun-tahun |
| Snapshot master per outlet | 100 produk + modifier + staf ≈ 30–60 KB JSON, ditambah logo dan gambar QRIS (≤ 300 KB). Foto produk tidak ikut (§6.3) |

## 2. Arsitektur

```
HP kasir (Flutter + SQLite) ─┐
Browser owner/manager ───────┼─HTTPS─► Caddy atau ──────► Django + Gunicorn ─► SQL Server 2025 Express ◄─ service backup
HP pelanggan (PWA) ──────────┘         Cloudflare Tunnel   ├─ /api/v1            app.<domain>            (tiap malam)
                                                           ├─ dashboard          app.<domain>
                                                           └─ kartu member       card.<domain>
```

**Struktur repo (monorepo)**
```
KaffePOS/
├─ docs/                     PRD.md, DESAIN-TEKNIS.md
├─ shared/                   totals_cases.json (rumus total) & phone_cases.json (no HP), dipakai pytest & dart test
├─ backend/
│  ├─ kaffepos/              settings, urls, middleware (host → urlconf, tenant aktif)
│  ├─ core/                  Tenant, User, Outlet, Device, AuditLog, scoping tenant, versi master
│  ├─ catalog/               Category, Product, ModifierGroup, ModifierOption
│  ├─ sales/                 Shift, CashMovement, Sale, SaleItem, SaleItemModifier, Payment, totals.py, shifts.py (kas & void)
│  ├─ reports/               beranda, laporan, transaksi, Excel, audit log
│  ├─ stock/                 buku stok, pembelian, resep, racik, kirim, hitung stok, barang rusak, laporan stok
│  ├─ finance/               pengeluaran, jenis kas keluar, laba rugi, arus kas, margin
│  ├─ loyalty/               Member, CardActivation, StampRule, StampLedger, stamps.py, members.py, daily_jobs
│  ├─ api/                   Django Ninja: device, sync, members, loyalty
│  ├─ dashboard/             view & template owner/manager
│  ├─ card/                  view & template kartu member, manifest, service worker
│  └─ Dockerfile
├─ mobile/                   aplikasi Flutter
└─ deploy/                   docker-compose.yml, Caddyfile, init.sql, backup.sh, .env.example, README.md (cara pasang & restore)
```

## 3. Backend (Django)

### 3.1 Konfigurasi penting

| Setting | Nilai | Alasan |
|---|---|---|
| `AUTH_USER_MODEL` | `core.User`, sejak migrasi pertama | Mengganti model user setelah ada data itu sulit |
| `USE_TZ` / `TIME_ZONE` | `True` / `Asia/Jakarta` | Database menyimpan UTC; tampilan default WIB |
| `ATOMIC_REQUESTS` | `True` | Setiap request = satu transaksi; perubahan master & kenaikan versinya commit bersama |
| `CACHES` | `DatabaseCache` | Rate-limit berlaku lintas worker tanpa Redis |
| `DATABASES` | engine `core.mssql` (`mssql-django` + UUID sebagai `char(32)`, §4), driver "ODBC Driver 18 for SQL Server" | Di dalam jaringan Docker pakai `TrustServerCertificate=yes` |
| `DEBUG` mati (produksi) | HTTPS wajib, cookie `Secure`, HSTS 30 hari, error 500 ditulis ke log container | Bawaan Django tidak menulis error 500 ke mana pun saat `DEBUG` mati |
| Opsi database | `READ_COMMITTED_SNAPSHOT ON` | Pembaca tidak memblokir penulis (perilaku seperti PostgreSQL), jadi dashboard tidak mengganggu sync |

### 3.2 Scoping tenant
- Model abstrak `TenantScoped`: kolom `tenant`, manager `objects` (otomatis difilter), dan `all_tenants` (tanpa filter, khusus job/admin).
- Tenant aktif disimpan di `contextvars`. Diisi oleh middleware dashboard (dari user login), auth API (dari device), dan view kartu (dari kunci kartu/aktivasi). Job memakai `with tenant_context(t):`.
- **Fail closed**: query lewat `objects` tanpa tenant aktif → error, bukan data semua tenant.
- `save()` mengisi `tenant` dari konteks jika kosong.
- Tabel M2M otomatis Django tidak punya `tenant_id`. Ini aman karena tabel itu hanya diakses lewat induknya yang sudah ber-tenant.

### 3.3 Autentikasi

| Permukaan | Mekanisme |
|---|---|
| Dashboard | Session Django, masuk dengan username atau email. Hanya role OWNER/MANAGER yang boleh login. Email staf tidak boleh sama dengan email atau username staf lain, supaya satu isian selalu menunjuk satu akun. Gagal login 5× dalam 15 menit per akun+IP → ditahan sementara. Dihitung per akun yang ketemu di database, bukan per ejaan: SQL Server menganggap `owner`, `OWNER`, dan `owner` + karakter tak terlihat sama |
| API mobile | `Authorization: Bearer <token device>`. Server menyimpan SHA-256 token. Device dicabut → 401 `device_revoked` |
| Kartu member | Kunci pribadi di alamat `/k/<kunci>/`: `member_id` + `card_epoch` yang ditandatangani server (`Signer`), tanpa sesi. Tidak kedaluwarsa, tapi mati begitu `card_epoch` naik atau akun dihapus. Alasannya: di iPhone, ikon layar utama tidak berbagi cookie dengan Safari, jadi bekal satu-satunya adalah alamat di ikon. Cookie `kartu` hanya supaya alamat pendek ikut membuka kartu |
| PIN staf (diverifikasi offline di HP) | PBKDF2-SHA256 format Django `pbkdf2_sha256$iterasi$salt$hash` dengan iterasi rendah (awal 20.000). Jumlah iterasi adalah kenop kalibrasi: setel di HP termurah supaya verifikasi < 300 ms. PIN terpisah dari password dashboard |

### 3.4 Versi master data
- `Tenant.master_version` (bigint) naik +1 setiap kali data master berubah: profil usaha, Outlet, Category, Product, ModifierGroup, ModifierOption, staf (User), StampRule, kategori pengeluaran, termasuk relasi M2M-nya.
- Satu receiver sinyal (`post_save`, `post_delete`, `m2m_changed`) untuk daftar model tersebut menjalankan `UPDATE … SET master_version = master_version + 1`. Karena `ATOMIC_REQUESTS`, kenaikan versi commit bersama perubahannya.
- Penyimpanan yang hanya mengubah `last_login` diabaikan.
- Aturan: jangan memakai `QuerySet.update()`/`bulk_update()` pada model master, karena keduanya tidak memicu sinyal.

## 4. Skema Database

**Konvensi**
- PK `id` = UUIDv7, tersimpan sebagai `char(32)`. Data transaksi diberi ID di HP. Data master diberi ID oleh server dengan `uuid.uuid7()` bawaan Python 3.14; ID member diturunkan dari token pendaftarannya (§7.4). Pengecualian: `stock_stockentry` memakai `bigint` identity, karena urutannya harus sama persis dengan urutan kejadian (§7.6).
- ID dicari lewat Index Seek berkat backend database sendiri, `backend/core/mssql` (turunan `mssql-django`). `mssql-django` mengirim semua teks sebagai `nvarchar`; dengan collation `SQL_Latin1_General_CP1_CI_AS`, SQL Server lalu mengonversi kolom `char(32)` di setiap baris, jadi setiap pencarian lewat ID menelusuri seluruh tabel. Backend ini mengirim UUID sebagai `char(32)`; teks lain tetap `nvarchar`, jadi nama dan emoji aman. Tipe kolom dan migrasi tidak berubah.
  - Hasil ukur dengan 200.000 baris per tabel: ambil satu barang lewat ID 48,6 → 0,6 ms, filter FK 34,7 → 0,6 ms, `/sync/push` berisi 100 transaksi 28,3 → 1,5–2 detik. Di tabel kecil waktunya sama saja, tetapi kuncinya tidak: dulu mengunci satu barang menunggu barang lain yang sedang dikunci, sekarang tidak.
  - SQL mentah yang membandingkan kolom ID cukup memakai `id.hex` sebagai parameter. `tests/test_database.py` gagal kalau pencarian lewat ID kembali menjadi scan.
- `tenant_id` ada di semua tabel, kecuali `core_tenant` dan tabel M2M otomatis.
- Uang `bigint` Rupiah; persentase `int` basis poin (1000 = 10,00%); waktu `datetime2` UTC.
- Teks `nvarchar(n)`: n dihitung dalam unit UTF-16 (satu emoji = 2), berbeda dari `len()` Python dan batas di Flutter. `core/text.py` menyamakannya: form dashboard menolak teks yang kepanjangan, sedangkan teks dari HP dan audit log dipotong. Opsi `setdecoding` di `settings.py` membuat pembacaan pesan error database toleran, karena pesan yang memotong emoji di tengah membuat pyodbc mematikan proses server.
- Enum = `varchar` pendek (CharField + choices).
- **Tidak dipakai**: trigger, unique/index bersyarat (filtered), kolom JSON yang di-query, fungsi zona waktu database, dan unique pada kolom yang boleh NULL (SQL Server hanya mengizinkan satu NULL).
- Master data yang sudah dipakai transaksi tidak dihapus permanen; cukup `is_active = false`.

**core**

| Tabel | Kolom utama | Kunci / index |
|---|---|---|
| `core_tenant` | name, logo (PNG ≤ 384×200 di database), primary_color (`#RRGGBB`), contact, receipt_footer, payment_methods (mis. `CASH,QRIS`), master_version, next_device_no, resend_requested_at | — |
| `core_user` | (AbstractUser, termasuk email) + role (OWNER/MANAGER/CASHIER), display_name, pin_hash, can_discount; M2M `outlets` | username unik |
| `core_outlet` | code, name, type (OUTLET/MOBILE), timezone, tax_enabled, tax_rate_bp, tax_inclusive, rounding_unit (0/100/500/1000), void_needs_manager, qris_image (biner PNG/JPG ≤ 300 KB, ikut backup database), receipt_header, receipt_footer, is_active | unik (tenant, code) |
| `core_device` | outlet_id, number, name, activation_code, activation_expires_at, token_hash, activated_at, revoked_at, last_sync_at, pending_count, app_version | unik (tenant, number); index token_hash, activation_code |
| `core_auditlog` | at, actor_id, device_id, action, object_type, object_id, detail | index (tenant, at) |

**catalog**

| Tabel | Kolom utama | Kunci / index |
|---|---|---|
| `catalog_category` | name, sort, is_active | — |
| `catalog_product` | category_id, name, price, photo (JPEG ≤ 480×480 di database), photo_hash (16 digit pertama SHA-256), earns_stamp, track_stock (mati = tanpa stok), cost (HPP manual, hanya dipakai kalau tanpa stok), is_active, sort; M2M `modifier_groups`; M2M `available_outlets` (kosong = semua outlet) | index (tenant, category_id) |
| `catalog_modifiergroup` | name, required, multi, sort | — |
| `catalog_modifieroption` | group_id, name, price_delta, cost (tambahan HPP, NULL = 0), sort, is_active | index group_id |

**sales** (ID dari HP)

| Tabel | Kolom utama | Kunci / index |
|---|---|---|
| `sales_shift` | outlet_id, device_id, staff_id, opened_at, opening_cash, business_date, closed_at, closed_by_id, counted_cash, expected_cash, reported_count & reported_total (jumlah & total penjualan versi HP), received_at | index (tenant, business_date) |
| `sales_cashmovement` | shift_id, staff_id, at, direction (IN/OUT), amount, note, purpose (kas keluar: EXPENSE/DEPOSIT/PURCHASE, kosong = belum dipilih), category_id (hanya EXPENSE) | index shift_id |
| `sales_sale` | outlet_id, device_id, shift_id, staff_id, receipt_no, created_at, received_at, business_date, local_hour, customer_label, member_id, member_ref, subtotal, discount_total, discount_reason, tax_total, rounding, total, tax_enabled, tax_rate_bp, tax_inclusive, rounding_unit, status (COMPLETED/VOIDED), voided_at, voided_by_id, void_approved_by_id, void_reason, voided_on_dashboard, discount_approved_by_id, stamps_earned, flags, duration_s, online | index (tenant, business_date, outlet_id), shift_id, receipt_no, member_id |
| `sales_saleitem` | sale_id, product_id (tanpa FK), name, category_name, qty, unit_price, modifiers_total, discount, line_total, cost (HPP seluruh qty saat diterima, NULL = belum diketahui), is_reward, earns_stamp, note | index sale_id |
| `sales_saleitemmodifier` | sale_item_id, option_id (tanpa FK), group_name, name, price_delta | index sale_item_id |
| `sales_payment` | sale_id, method (CASH/QRIS/TRANSFER/EWALLET), amount, tendered, change_amount, reference | index sale_id |

`product_id` & `option_id` sengaja tanpa foreign key. Detail transaksi adalah snapshot, jadi event dari HP tidak pernah gagal hanya karena referensi ke master data. Laporan memakai nama dari snapshot.

**loyalty**

| Tabel | Kolom utama | Kunci / index |
|---|---|---|
| `loyalty_member` | code, username, phone (E.164), stamp_balance, last_activity_at, consent_at, consent_version (PRD K-22), self_consent_at, self_consent_version (PRD C-06), card_epoch, card_activated_at, is_blocked, anonymized_at, created_at | unik (tenant, code); unik (tenant, phone) |
| `loyalty_cardactivation` | member_id, token_hash, source (POS/DASHBOARD), created_at, expires_at, used_at, revoked_at, revoke_reason | index token_hash |
| `loyalty_stamprule` | version, effective_from, stamps_per_reward, daily_cap, expiry_months; M2M `reward_products` | unik (tenant, version) |
| `loyalty_stampledger` | member_id, at, business_date, kind, qty (+/−), sale_id, ref, reason, actor_id | unik (tenant, ref); index (member_id, business_date) |

- `kind`: EARN, REDEEM, REVERSE_EARN, REVERSE_REDEEM, ADJUST, EXPIRE.
- `ref` membuat ledger idempotent tanpa unique bersyarat: `"{kind}:{sale_id}"` untuk entri yang terkait penjualan, UUID acak untuk ADJUST/EXPIRE.
- Anonimisasi member: username → kosong, phone → `deleted:<id>` (tetap unik), saldo dihanguskan, `customer_label` di penjualannya dikosongkan, `card_epoch` naik, isi `anonymized_at`. Baris aktivasinya tetap ada, supaya pendaftaran yang dikirim ulang HP tidak menghidupkan datanya lagi.

**stock**

| Tabel | Kolom utama | Kunci / index |
|---|---|---|
| `stock_item` | name, unit (g/ml/pcs), min_qty, is_active, product_id & outlet_id (hanya botol jadi; outlet NULL = gudang), qty, value (Rupiah), unit_cost (HPP per satuan, `decimal(18,6)`, NULL = belum diketahui) | index product_id, outlet_id |
| `stock_stockentry` | item_id, doc_id (NULL untuk stok awal dan penjualan), sale_id (penjualan), at, business_date, kind, qty (+/−), value (+/−), counted (hanya hitung stok), ref, actor_id | unik (tenant, ref); index item_id, doc_id, sale_id |
| `stock_stockdoc` | kind (PURCHASE/COOK/SEND/RETURN/COUNT/WASTE), business_date, at, actor_id, note, supplier, paid_on (NULL = belum dibayar), product_id, planned, outlet_id, device_id (HP yang mencatat, NULL = dashboard), cancelled_at | index (tenant, kind, business_date) |
| `stock_recipe` | product_id, yield_qty | unik product_id |
| `stock_recipeline` | recipe_id, item_id, qty | unik (recipe_id, item_id) |
| `stock_stockbook` | tenant_id (PK), version (naik setiap kali stok berubah) | — |

- `kind`: OPENING, PURCHASE, USE, COOK, SEND, RETURN, CANCEL, COST_FIX.
- ID botol = UUIDv5 dari `product_id` dan `outlet_id`, jadi satu menu di satu lokasi hanya bisa punya satu baris tanpa unique pada kolom NULL.
- `ref`: `"CANCEL:{id entri}"` membuat satu entri hanya bisa dibatalkan sekali; UUID acak untuk yang lain.

**finance** (hanya owner)

| Tabel | Kolom utama | Kunci / index |
|---|---|---|
| `finance_expensecategory` | name, in_profit (mati = hanya masuk arus kas), for_cashier (muncul di HP kasir), is_active | — |
| `finance_expense` | business_date, category_id, outlet_id (NULL = Umum), amount, note, actor_id, at, cancelled_at | index (tenant, business_date) |

Kategori awal dibuat saat halaman Keuangan pertama kali dibuka, dengan ID = UUIDv5 dari ID usaha dan namanya.

Ditambah tabel bawaan Django: session, cache (`DatabaseCache`), auth/permission, dan migrasi.

Gambar (QRIS, logo, foto produk) disimpan di database, bukan di disk, jadi satu backup sudah mencakup semuanya dan server web tidak butuh volume media. Daftar & laporan memakai `defer()` supaya kolom gambar tidak ikut terbaca.

## 5. Kontrak API Mobile (`/api/v1`)

**Aturan umum**
- Base URL `https://app.<domain>/api/v1`, JSON UTF-8. Semua endpoint kecuali `device/activate` butuh `Authorization: Bearer <token>`. Header `X-App-Version` wajib.
- Waktu dalam ISO-8601 UTC (`2026-11-19T03:15:00.123Z`); uang integer Rupiah; ID berupa string UUID.
- Format error: `{"error": "<kode>", "message": "<teks untuk manusia>"}`.

| HTTP | `error` | Arti |
|---|---|---|
| 400 | `invalid_request`, `invalid_code` | Body tidak valid / kode aktivasi salah, kedaluwarsa, atau sudah dipakai |
| 401 | `invalid_token`, `device_revoked` | Token salah / device dicabut |
| 404 | `not_found` | Produk tidak punya foto |
| 409 | `insufficient_stamps`, `reward_not_allowed`, `member_blocked`, `member_unknown` | Tukar reward ditolak |
| 429 | `rate_limited` | Terlalu sering |

### POST /device/activate
Tanpa token; maks 10 percobaan/jam per IP.
```json
{"code": "K7F3X9QA", "app_version": "1.0.0"}
```
Response 200:
```json
{"token": "<43 karakter>", "device": {"id": "…", "number": 3},
 "outlet": {"id": "…", "code": "GRB01", "name": "Gerobak Sudirman"}}
```

### GET /sync/master?version=41
Jika tidak berubah: `{"changed": false, "version": 41, "server_time": "…", "min_app_version": "1.0.0", "stock": {"<product_id>": 12}}`. Jika berubah:
```json
{"changed": true, "version": 42, "server_time": "…", "min_app_version": "1.0.0", "stock": {"<product_id>": 12}, "snapshot": {
  "card_base_url": "https://card.contoh.id",
  "resend_requested_at": null,
  "business": {"name": "Kopi Contoh", "receipt_footer": "IG @kopicontoh", "contact": "WA 0812…",
               "color": "#6f4e37", "logo": "<base64 PNG atau null>"},
  "outlet": {"id": "…", "code": "GRB01", "name": "Gerobak Sudirman", "type": "MOBILE",
             "timezone": "Asia/Jakarta", "tax_enabled": false, "tax_rate_bp": 1000,
             "tax_inclusive": true, "rounding_unit": 0, "void_needs_manager": false,
             "qris_image": "<base64 PNG/JPG atau null>", "receipt_header": "…", "receipt_footer": "…"},
  "device": {"id": "…", "number": 3},
  "staff": [{"id": "…", "name": "Andi", "role": "CASHIER",
             "pin_hash": "pbkdf2_sha256$20000$…", "can_discount": false}],
  "categories": [{"id": "…", "name": "Kopi", "sort": 1}],
  "products": [{"id": "…", "category_id": "…", "name": "Es Kopi Susu", "price": 18000,
                "earns_stamp": true, "photo": "<hash atau null>", "modifier_group_ids": ["…"], "sort": 1}],
  "modifier_groups": [{"id": "…", "name": "Ukuran", "required": true, "multi": false, "sort": 1,
                       "options": [{"id": "…", "name": "Regular", "price_delta": 0},
                                   {"id": "…", "name": "Large", "price_delta": 5000}]}],
  "expense_categories": [{"id": "…", "name": "Bensin dan parkir"}],
  "payment_methods": ["CASH", "QRIS", "TRANSFER", "EWALLET"],
  "stamp_rule": {"version": 3, "stamps_per_reward": 10, "daily_cap": 10,
                 "reward_product_ids": ["…"],
                 "terms_version": "2026-12-25", "terms_summary": "Kami menyimpan username dan no HP …"}
}}
```
- Isinya hanya produk aktif yang tersedia di outlet itu, dan staf aktif yang punya akses ke outlet itu (owner selalu ikut).
- `expense_categories` = kategori pengeluaran aktif yang ditandai "Bisa dipilih kasir", untuk jenis kas keluar. Awalnya hanya operasional; gaji, sewa, promosi, dan yang bukan biaya usaha tidak dikirim.
- `payment_methods` = metode aktif dari profil usaha (PRD M-06). `outlet.qris_image` dan `business.logo` ikut snapshot sebagai base64 supaya tetap tampil saat offline; jika snapshot membesar, pindahkan seperti foto produk.
- `products[].photo` hanya hash isi fotonya. Byte-nya diambil lewat `GET /products/{id}/photo`, dan hanya untuk hash yang belum ada di HP.
- Server membaca `master_version` **sebelum** mengambil data. Jika ada perubahan di antara keduanya, HP mendapat data yang lebih baru dengan label versi lama, lalu mengunduh ulang di siklus berikutnya. Jadi tidak ada perubahan yang terlewat.
- `resend_requested_at` diisi `manage.py request_resend` setelah restore backup (§10.4).
- `stamp_rule` = `null` berarti owner belum mengatur stamp; app tidak menampilkan apa pun soal member. `terms_*` = ringkasan S&K yang dibacakan kasir (`loyalty/terms.py`).
- `min_app_version` ada di setiap balasan, bukan di snapshot, karena ini setting server yang tidak menaikkan versi master.
- `stock` = sisa botol di outlet HP itu, per ID menu, dan boleh minus. Juga ada di setiap balasan, termasuk balasan `POST /sync/push`, karena perubahan stok tidak menaikkan versi master. Isinya hanya menu aktif yang pakai stok dan pernah tercatat masuk di outlet itu. HPP tidak pernah dikirim ke HP.

### GET /products/{id}/photo
Isi foto produk (`image/jpeg`, ≤ 480×480). 404 `not_found` jika produknya tidak punya foto.

### POST /sync/push
Maks 100 event, urut sesuai outbox:
```json
{"pending_after": 0, "events": [{"id": "<uuid event>", "type": "sale.completed", "data": {}}]}
```
Response:
```json
{"results": [{"id": "…", "status": "ok"},
             {"id": "…", "status": "duplicate"},
             {"id": "…", "status": "retry", "reason": "shift_unknown"},
             {"id": "…", "status": "rejected", "reason": "invalid_payload: items[0].qty"}],
 "server_time": "…", "master_version": 42, "stock": {"<product_id>": 11}}
```

| Status | Arti | Tindakan HP |
|---|---|---|
| `ok` | Diproses | Tandai terkirim |
| `duplicate` | Sudah pernah diproses | Tandai terkirim |
| `retry` | Ketergantungan belum ada (mis. shift belum diterima), atau event gagal disimpan (`server_error`, rinciannya di log server) | Biarkan antre, kirim lagi di siklus berikutnya. Kecuali void yang penjualannya sudah ditolak: ikut ditandai ditolak (`sale_rejected`), karena penjualannya tidak akan pernah ada di server |
| `rejected` | Data rusak (bug) | Tandai ditolak, tampilkan di "Masalah sync" |

Server memproses event berurutan, masing-masing dalam savepoint sendiri, jadi satu event yang gagal tidak menahan event lain. Setelah itu server memperbarui `last_sync_at`, `pending_count` (`pending_after` + jumlah `retry`), dan `app_version` device. Jika database membatalkan seluruh transaksi (mis. deadlock), push dijawab 500 dan HP mengirim ulang semuanya. Teks bebas yang lebih panjang dari kolomnya dipotong, tidak ditolak.

**Jenis event**

| `type` | Isi `data` | Kunci idempotensi | `retry` jika |
|---|---|---|---|
| `shift.opened` | shift_id, staff_id, opened_at, opening_cash | shift_id | — |
| `cash.moved` | id, shift_id, staff_id, at, direction, amount, note, purpose (kas keluar: EXPENSE/DEPOSIT/PURCHASE atau kosong), category_id (hanya EXPENSE). Dua yang terakhir opsional; jenis yang tidak dikenal menjadi "Belum dipilih", tidak ditolak | id | shift belum ada |
| `sale.completed` | lihat contoh di bawah | sale_id | shift belum ada |
| `sale.voided` | sale_id, staff_id, approved_by_id, voided_at, reason | status sale sudah VOIDED | sale belum ada |
| `shift.closed` | shift_id, staff_id (penutup), closed_at, counted_cash, sales_count, sales_total | closed_at sudah terisi | shift belum ada |
| `member.registered` | phone, username, registered_at, consent_version, activation_token | hash token | — |
| `card.issued` | member_code, staff_id, issued_at, activation_token | hash token | — |
| `redeem.cancelled` | sale_id: stamp sudah dipotong tapi transaksinya tidak jadi | sudah ada REVERSE_REDEEM | — |
| `stock.wasted` | id, shift_id, staff_id, at, note (alasan), lines: [{product_id, qty}] | id | shift belum ada |
| `stock.counted` | sama dengan `stock.wasted`, tetapi `note` boleh kosong dan `qty` = hasil hitung (0 = habis) | id | shift belum ada |

Contoh `sale.completed`:
```json
{
  "sale_id": "…", "shift_id": "…", "staff_id": "…",
  "receipt_no": "GRB01-3-261119-0042", "created_at": "2026-11-19T03:15:00.123Z",
  "duration_s": 25, "online": true,
  "customer_label": "Budi",
  "member": {"code": "K7F3X9QA"},
  "pricing": {"tax_enabled": false, "tax_rate_bp": 1000, "tax_inclusive": true, "rounding_unit": 0},
  "items": [{
    "id": "…", "product_id": "…", "name": "Es Kopi Susu", "category_name": "Kopi",
    "qty": 2, "unit_price": 18000, "discount": 0, "earns_stamp": true, "is_reward": false,
    "note": "", "modifiers": [{"option_id": "…", "group_name": "Ukuran",
                               "name": "Large", "price_delta": 5000}]
  }],
  "order_discount": 0, "discount_reason": null,
  "subtotal": 46000, "tax_total": 0, "rounding": 0, "total": 46000,
  "payments": [{"id": "…", "method": "CASH", "amount": 46000,
                "tendered": 50000, "change": 4000, "reference": null}]
}
```
- `member` berisi `{"code": …}` (QR di-scan / hasil lookup), `{"phone": "+62…"}` (diketik atau member baru), atau `null`.
- `discount_approved_by_id` (opsional) = staf yang menyetujui diskon; disimpan di `sales_sale` dan tampil di laporan Void & diskon.
- Data ukur pilot (PRD K-30): `duration_s` = detik sejak item pertama masuk keranjang, `online` = status sync terakhir di HP, `sales_count` & `sales_total` di `shift.closed` = penjualan yang tidak di-void versi HP. Semuanya opsional: nilai yang hilang atau tidak masuk akal disimpan kosong, transaksinya tetap diterima.
- `pricing` adalah setting pajak & pembulatan yang dipakai HP saat transaksi. Dengan begitu server tetap bisa memeriksa hitungan walaupun setting outlet sudah berubah sejak itu.

**Tanda (flag) pada penjualan.** Penjualan tetap diterima, tandanya muncul di dashboard:

| Flag | Kapan |
|---|---|
| `total_mismatch` | Hitung ulang server (dengan `pricing` dari event) ≠ total dari HP |
| `reward_unverified` | Ada item reward tanpa REDEEM yang cocok |
| `member_unknown` | Kode/no HP member tidak ditemukan; penjualan disimpan tanpa member. No HP-nya hanya disimpan 4 digit terakhir (`member_ref`), karena orangnya belum memberi persetujuan |
| `duplicate_receipt_no` | Nomor struk sudah dipakai penjualan lain |
| `clock_ahead` | `created_at` lebih dari 5 menit di depan jam server |
| `unknown_approver` | Penyetuju diskon atau void tidak ditemukan di data staf |
| `stock_failed` | Stoknya gagal dihitung (rinciannya di log server), jadi stok botolnya tidak ikut berubah |

### POST /members/lookup
Isi: `{"code": "K7F3X9QA"}` atau `{"phone": "+62…"}`. Sengaja POST, supaya no HP tidak tercatat di log akses server & Cloudflare. Maks 60/jam per device.
```json
{"found": true, "member": {"code": "K7F3X9QA", "username": "budikopi", "stamp_balance": 12,
                           "rewards_available": 1, "card_active": true, "blocked": false}}
```
Atau `{"found": false}`.

### POST /loyalty/redeem
```json
{"sale_id": "…", "member_code": "K7F3X9QA", "product_id": "…"}
```
- 200 `{"ok": true, "stamps_used": 10, "stamp_balance": 2}`. Panggilan ulang dengan `sale_id` yang sama → jawaban sama (idempotent).
- 409 `insufficient_stamps` (disertai `stamp_balance`), `reward_not_allowed`, atau `member_blocked`.
- Maksimal 1 reward per transaksi di MVP.

## 6. Aplikasi Kasir (Flutter)

### 6.1 Paket

| Kebutuhan | Paket |
|---|---|
| Database lokal | `sqflite` |
| HTTP | `http` |
| Simpan token device | `flutter_secure_storage` |
| UUIDv7 | `uuid` |
| Deteksi perubahan jaringan | `connectivity_plus` |
| Sync di background | `workmanager` |
| Scan QR | `mobile_scanner` dengan ML Kit bawaan APK, jadi tidak bergantung pada Google Play Services. Untuk kode aktivasi (K-01) dan kartu member |
| Tampilkan QR di layar | `qr_flutter` |
| Bagikan struk | `share_plus` |
| PBKDF2 untuk PIN | `crypto` (HMAC-SHA256 resmi dart-lang) + loop PBKDF2 ±15 baris, dijalankan di `Isolate.run` |
| Printer ESC/POS Bluetooth | Tanpa paket: MethodChannel Kotlin (Bluetooth Classic SPP) + perintah ESC/POS buatan sendiri (§13). Printer yang sudah diuji dicatat di `docs/printer.md` |
| Laporan crash (K-31) | `sentry_flutter`. Dipilih daripada Crashlytics karena cukup satu DSN, bisa dipakai app & server, dan bisa pindah ke server sendiri (GlitchTip) tanpa ganti kode |
| Test di PC | `sqflite_common_ffi` (SQLite in-memory), `package:http/testing.dart` |

State memakai `ChangeNotifier` + `ListenableBuilder` bawaan Flutter, tanpa library state management. URL server dan DSN Sentry diset saat build (`--dart-define-from-file=rilis.json`, lihat `mobile/README.md`).

### 6.2 Skema SQLite

| Tabel | Isi |
|---|---|
| `meta` (key, value) | stock (sisa botol dari server), last_sync_at, clock_skew_ms, min_app_version, revoked, last_error, status kunci PIN (pin_fails, pin_locked_until), setting printer (printer_address, printer_name, paper_width, auto_print), resend_applied (M5). Token device ada di `flutter_secure_storage`; nomor device & outlet dibaca dari snapshot |
| `master_snapshot` (version, json) | 1 baris: snapshot master utuh, dimuat ke memori saat app dibuka. `version` adalah versi master yang dikirim ke `GET /sync/master` |
| `shifts` | id, staff_id, opened_at, opening_cash, closed_at, counted_cash (`business_date` dihitung server) |
| `cash_movements` | id, shift_id, at, direction, amount, note |
| `sales` | id, shift_id, receipt_no, created_at, total, status, payload (JSON `sale.completed`) |
| `outbox` | seq (autoincrement), event_id (unik), type, payload, created_at, status (PENDING/SENT/REJECTED), attempts, last_error |
| `receipt_seq` | date (PK), last |
| `photos` (sejak versi skema 2) | hash (PK), bytes: foto menu yang sudah terunduh |

- Menyelesaikan penjualan = **satu transaksi SQLite**: naikkan `receipt_seq`, insert `sales`, insert `outbox`. Layar "Berhasil" dan cetak struk baru jalan setelah commit.
- Saat app dibuka, baris `sales` dan `outbox` berstatus SENT yang lebih tua dari 7 hari dihapus. Penjualan shift yang masih terbuka tetap disimpan. Riwayat menampilkan seluruh isi `sales`, tanpa batas jumlah.

### 6.3 Mesin sync
```
sync():
  if sedang_sync: return
  sedang_sync = true
  try:
    loop:
      batch = outbox PENDING urut seq, maks 100
      if batch kosong: break
      res = POST /sync/push
      ok/duplicate → SENT · rejected → REJECTED (+alasan) · retry → attempts += 1; simpan res.stock (1 transaksi)
      if semua hasil batch = retry: break        # tidak ada kemajuan, tunggu siklus berikutnya
    res = GET /sync/master?version=meta.master_version
    if res.changed: ganti master_snapshot (1 transaksi), muat ulang ke memori
    simpan res.stock, last_sync_at, min_app_version & selisih jam (server_time − jam HP)
  catch error jaringan: diam, coba lagi di pemicu berikutnya
  finally: sedang_sync = false
```
- **Pemicu**: setelah transaksi selesai, perubahan jaringan (`connectivity_plus`), timer 5 menit selama app terbuka, `workmanager` ±15 menit di background, dan tombol "Sync sekarang".
- Sync foreground dan background kadang jalan bersamaan dan mengirim event yang sama. Ini aman karena server idempotent, jadi tidak perlu kunci antar-isolate.
- **Foto menu** diunduh setelah sync berhasil, di luar `sync()`, supaya internet lambat tidak menahan pengiriman transaksi. Yang diambil hanya hash yang belum ada di `photos`; hash yang tidak dipakai lagi dihapus. Unduhan yang gagal dicoba lagi setelah sync berikutnya, dan selama itu tile menu tampil tanpa foto.
- **Sisa botol** di layar = angka terakhir dari server, lalu semua event PENDING di HP ini diterapkan berurutan: penjualan dan barang rusak mengurangi, void mengembalikan, hitungan menggantikan. Angka server disimpan dalam transaksi yang sama dengan perubahan status event, jadi tidak ada yang terhitung dua kali. Penjualan HP lain di outlet yang sama baru terlihat setelah sync.
- Jika `snapshot.resend_requested_at` berbeda dari `meta.resend_applied`, server baru dipulihkan dari backup: **semua** event SENT yang masih disimpan (7 hari) kembali ke PENDING, dan `resend_applied` diperbarui di transaksi yang sama. Bukan hanya event sesudah waktu backup, karena HP yang sempat offline bisa mengirim event lama sesudah backup itu.
- Error yang bukan gangguan jaringan dilaporkan sekali per gangguan (§9), tidak tiap siklus sync, supaya kuota gratisnya tidak habis.
- Jika versi app < `min_app_version`: sync & tutup shift tetap boleh, tapi buka shift baru diblokir.

### 6.4 Login staf, struk, member
- Aktivasi: kode diketik atau di-scan. QR di dashboard berisi kode 8 karakter itu apa adanya; QR lain diabaikan.
- Login: pilih nama staf → PIN 6 digit → dicocokkan dengan `pin_hash` dari snapshot. Salah 5× → terkunci 5 menit.
- Struk 58 mm = 32 karakter/baris, 80 mm = 48. Logo usaha dicetak sebagai raster hitam-putih (`GS v 0`) di atas struk; di layar, struk juga memakai warna usaha. "Bagikan" mengirim teks, tanpa logo. Untuk member baru, struk memuat QR aktivasi `{card_base_url}/a/{token}`.
- Token aktivasi kartu: 32 byte dari `Random.secure()`, base64url. Dibuat di HP supaya bisa offline; server hanya menyimpan hash-nya.
- Terbit ulang QR (PRD K-25): lookup online → kasir cocokkan username → buat token baru → event `card.issued` → sync langsung.
- Tukar reward: stamp dipotong saat tombol bayar ditekan, sebelum layar pembayaran. `sale_id`-nya dicatat dulu di `meta.redeem_open`; kalau pembayaran batal, jawaban server hilang, atau app mati, HP mengirim `redeem.cancelled` dan stamp kembali.

## 7. Algoritma Inti

### 7.1 Total transaksi (identik di Dart & Python, hanya integer)
```
half_up(a, b) = (2a + b) // 2b                          # a ≥ 0, b > 0
line_gross    = (unit_price + Σ price_delta) × qty     # item reward: unit_price = 0
line_total    = line_gross − discount_item
subtotal      = Σ line_total
net           = subtotal − order_discount
tax           = 0                                        jika pajak nonaktif
              = half_up(net × rate_bp, 10000)            jika eksklusif
              = half_up(net × rate_bp, 10000 + rate_bp)  jika inklusif (sudah termasuk di net)
sebelum_bulat = net + tax (eksklusif) atau net (inklusif/nonaktif)
total         = (sebelum_bulat // unit) × unit           jika unit > 0; selalu ke bawah, tidak merugikan pembeli
rounding      = total − sebelum_bulat                    # ≤ 0
```
Diskon persen diubah jadi nominal di HP: `basis × pct_bp // 10000`, dihitung ulang setiap isi keranjang berubah. Diskon nominal tetap, dan hanya dibatasi sebesar basisnya. `discount_total` di tabel = Σ diskon item + diskon transaksi.

Contoh berikut juga menjadi isi awal `shared/totals_cases.json`:

| # | Input | Subtotal | Pajak | Pembulatan | Total |
|---|---|---|---|---|---|
| 1 | 2× Es Kopi Susu 18.000 + Large 5.000; tanpa pajak | 46.000 | 0 | 0 | 46.000 |
| 2 | Kasus 1 + pajak eksklusif 10% | 46.000 | 4.600 | 0 | 50.600 |
| 3 | Americano 15.000, diskon item 1.450; pajak eksklusif 11%; bulat Rp100 | 13.550 | 1.491 (1.490,5 dibulatkan naik) | −41 | 15.000 |
| 4 | Es Kopi Susu 18.000; pajak inklusif 10% | 18.000 | 1.636 (sudah termasuk) | 0 | 18.000 |
| 5 | Reward Es Kopi Susu + Large, ditambah 1 Es Kopi Susu Regular berbayar | 23.000 | 0 | 0 | 23.000 |

### 7.2 Nomor struk
Format `{KODE_OUTLET}-{NO_DEVICE}-{YYMMDD}-{URUT 4 digit}`. YYMMDD = tanggal lokal outlet; URUT diambil dari `receipt_seq[tanggal]` dalam transaksi yang sama dengan penjualan. Jika jam HP mundur ke tanggal yang sudah lewat, urutan melanjutkan angka terakhir tanggal itu, jadi tidak ada nomor ganda. Di server `receipt_no` hanya di-index (tidak unik); nomor ganda diberi flag.

### 7.3 Stamp
- **EARN** (saat memproses `sale.completed` yang punya member):
  1. Kunci baris member dengan `UPDATE` yang tidak mengubah apa-apa. Kuncinya bertahan sampai commit, dan cara ini portabel tanpa `select_for_update`. `last_activity_at` maju ke waktu transaksi (bukan waktu sync, dan tidak melewati jam server).
  2. `eligible` = Σ qty item yang `earns_stamp` dan bukan reward (nilai snapshot dari event).
  3. Aturan = StampRule dengan `effective_from ≤ created_at` yang paling baru.
  4. `earn = min(eligible, max(0, daily_cap − stamp member itu di business_date yang sama))`; stamp yang sudah dibalik karena void tidak dihitung. Member yang diblokir mendapat 0.
  5. Jika `earn > 0`: insert ledger (`ref = EARN:{sale_id}`), `stamp_balance += earn`, `sale.stamps_earned = earn`.
- **REDEEM** (online): kunci member → ambil aturan terbaru → cek produk termasuk reward, saldo ≥ `stamps_per_reward`, dan member tidak diblokir → insert ledger (`ref = REDEEM:{sale_id}`) → kurangi saldo. Jika `ref` sudah ada → kembalikan hasil sebelumnya.
- **VOID**: insert REVERSE_EARN dan/atau REVERSE_REDEEM (`ref` per sale), lalu perbarui saldo. Saldo negatif ditandai di dashboard.
- **Reward tidak jadi**: `redeem.cancelled`, atau penjualan yang datang tanpa item reward → REVERSE_REDEEM.
- **EXPIRE** (job harian, jika `expiry_months` diisi): member dengan saldo > 0 yang `last_activity_at`-nya lebih lama dari N bulan → ledger EXPIRE sebesar −saldo.
- **Redeem yatim** (job harian): REDEEM yang penjualannya belum diterima setelah 7 hari → REVERSE_REDEEM otomatis + audit log. Biasanya terjadi karena app mati tepat setelah redeem.

### 7.4 Member & aktivasi kartu
- Normalisasi no HP: buang spasi/tanda baca; `08…`, `8…`, `628…` → `+628…`; nomor luar negeri harus diawali `+`. Kasusnya di `shared/phone_cases.json`, dijalankan di Python dan Dart.
- Kode member: 8 karakter Crockford base32 (tanpa I, L, O, U). ID dan kode diturunkan dari hash token pendaftaran, bukan diacak: kalau server dipulihkan dari backup dan HP mengirim ulang pendaftarannya, membernya kembali dengan kode yang sama. QR di kartu berisi `KP1:<kode>` supaya HP kasir bisa membedakannya dari QR lain.
- Persetujuan (PRD K-22): kasir mencentang "pelanggan setuju" sebelum data disimpan. Waktu persetujuan dan versi S&K ikut di event `member.registered`.
- `member.registered`:
  - Nomor baru → buat member + simpan aktivasi.
  - Nomor sudah terdaftar → isi username jika masih kosong. Jika member **belum pernah** mengaktifkan kartu, aktivasi disimpan seperti biasa. Jika sudah pernah, aktivasi disimpan dalam keadaan dicabut (`revoke_reason = needs_reissue`), dan halamannya menyuruh pelanggan minta terbit ulang ke kasir. Ini mencegah orang lain mengambil alih kartu hanya dengan menyebut nomor HP.
- `card.issued`: cabut semua aktivasi yang belum dipakai, `card_epoch += 1` (kartu yang masih terbuka di HP lain langsung mati), lalu simpan aktivasi baru.
- Halaman `/a/<token>`:
  - Token tidak ditemukan → "Kartu sedang diproses, buka lagi link ini sebentar lagi" (HP kasir mungkin belum sync).
  - Kedaluwarsa, sudah dipakai, atau dicabut → pesan sesuai + arahan minta QR baru.
  - Valid → persetujuan S&K → isi `used_at`, `card_activated_at`, `self_consent_*` → cookie → halaman kartu `/k/<kunci>/`. Menolak = datanya langsung dihapus, kecuali member itu dulu sudah pernah menyetujui sendiri.
- Di setiap request kartu: tanda tangan kunci salah, `card_epoch` berbeda, atau member sudah dianonimkan → 410, dan service worker ikut membuang salinan offline-nya.
- **Retensi** (job harian): member yang 24 bulan tidak bertransaksi dianonimkan otomatis + audit log (`RETENTION_MONTHS`).

### 7.5 Shift, tanggal bisnis, kas
- `business_date` shift = tanggal lokal (zona waktu outlet) saat shift dibuka. Penjualan mengikuti `business_date` shift-nya; `local_hour` = jam lokal saat transaksi. Keduanya dihitung server dengan `zoneinfo` saat event diterima, bukan dengan fungsi SQL.
- Kas seharusnya = `opening_cash + Σ pembayaran CASH (penjualan COMPLETED) + Σ kas IN − Σ kas OUT`; selisih = `counted_cash − kas seharusnya`. Dihitung di HP untuk rekap, lalu dihitung ulang server saat `shift.closed` dan setiap kali data shift yang sudah ditutup berubah (event terlambat atau void dari dashboard).
- Di layar tutup shift, kasir hanya memasukkan uang fisik. Kas seharusnya & selisih baru tampil di rekap, setelah angkanya dikonfirmasi. Penutup shift (`closed_by_id`) boleh berbeda dari pembukanya; selisih tetap milik pembuka shift.
- Shift yang terbuka > 24 jam: HP menahan transaksi baru sampai shift ditutup, tetapi keranjang yang sudah terisi boleh diselesaikan. Beranda dashboard ikut memberi peringatan.
- Void selama shift berjalan dilakukan di HP. Setelah shift ditutup, atau HP-nya dicabut, hanya owner yang bisa, dari `/transaksi/<id>/` (PRD W-07). HP tidak diberi tahu, jadi penjualan itu tetap dihitung saat angka shift dari HP dicocokkan dengan server.
- Shift di HP yang hilang atau di-install ulang tidak akan pernah ditutup. Cabut device-nya: peringatannya berhenti dan transaksinya bisa di-void owner. Tutup paksa dari dashboard belum dibuat.

### 7.6 Buku stok & HPP rata-rata
Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan `cancel()`; ketiganya memegang satu kunci per usaha (`StockBook.lock()`) sampai commit. Racik dan kirim mengubah beberapa barang sekaligus, jadi mengunci per barang bisa membuat dua perubahan saling menunggu. Di catatan gudang, kunci itu diambil sebelum isian diperiksa.

- Barang menyimpan `qty`, `value`, dan `unit_cost`. Selalu berlaku: `qty = Σ entri.qty` dan `value = Σ entri.value`. Stok 0 selalu bernilai 0. Ketiga kolom itu hanya ditulis `ledger.py`: menyimpan form barang memegang kunci yang sama, lalu menulis kolom milik form saja.
- **Masuk**: `qty` dan `value` bertambah, lalu `unit_cost = value / qty`.
- **Keluar**: nilai yang keluar = `value × jumlah keluar / qty`, setengah dibulatkan ke atas. Bagian yang melebihi stok dinilai dengan `unit_cost`, jadi stok boleh minus. Kalau `unit_cost` belum diketahui, nilainya 0.
- **Masuk saat stok minus**: seluruh stok dinilai ulang dengan harga yang baru datang. Bedanya ditulis sebagai entri COST_FIX (`qty` 0) dengan tanggal dan pencatat yang sama.
- **Batal**: entri kebalikan dengan nilai yang sama. Lalu `qty`, `value`, dan `unit_cost` dihitung ulang dari semua entri yang masih berlaku, menurut urutannya, seolah-olah entri yang dibatalkan tidak pernah ada. Entri lama tidak diubah, jadi bedanya menjadi COST_FIX. Entri CANCEL dan COST_FIX sendiri tidak bisa dibatalkan. Karena itu nilai stok tidak pernah melebihi total harga barang masuk yang masih berlaku.
- **Botol jadi** memakai tabel dan rumus yang sama dengan bahan, satu baris per menu dan lokasi. Karena itu HPP botol bisa berbeda di tiap lokasi.
- **Catatan gudang** (`StockDoc`, kode: `stock/warehouse.py`) mengumpulkan beberapa entri dari satu kejadian. Racik, kirim, dan retur hanya memindahkan nilai: jumlah `value` entrinya selalu 0, di luar COST_FIX yang muncul kalau stok tujuannya sedang minus. Membatalkan catatan membatalkan semua entrinya. Urutan catatan HP terhadap hitungan stok ditentukan dari jamnya (at) saja, karena tanggalnya mengikuti shift. Catatan dashboard juga melihat tanggalnya, karena jamnya hanya jam mencatat.
- **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
- **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
- **Hitung stok** (COUNT) menyamakan stok dengan hasil hitung fisik di satu lokasi. Bedanya ditulis dengan HPP saat itu, dan yang cocok ditulis dengan `qty` 0 sebagai tanda sudah dihitung. Barang yang `unit_cost`-nya belum diketahui dicatat sebagai stok awal (OPENING), bukan selisih, dengan HPP gudang atau perkiraan dari resepnya. Dengan begitu yang terlanjur terjual tetap menjadi biaya lewat COST_FIX.
- **Data yang terlambat sampai.** Penjualan atau void yang terjadi sebelum hitung stok, tetapi baru diterima sesudahnya, sudah ikut terhitung di hasil hitungnya. Server menulis entri biasa untuk kejadian itu, lalu entri kebalikannya di catatan hitung stok pertama sesudah kejadian. Stoknya tetap sama dengan hasil hitung, dan yang berubah hanya selisihnya. Waktunya memakai jam HP (`created_at`, `voided_at`, `at`), atau jam server untuk yang dicatat di dashboard.
- **Hitungan yang terlambat sampai** (`stock.counted`, dihitung kasir saat tutup shift) disamakan dengan stok pada jam hitungannya, bukan stok sekarang. Yang terjadi sesudahnya tetapi lebih dulu diterima, misalnya kiriman pagi berikutnya, tetap berlaku di atas hasil hitung itu. Catatan dashboard yang tanggalnya sebelum hitungan dianggap sudah ikut terhitung. Kalau sudah ada hitungan lain sesudahnya, hitungan yang terakhir tetap berlaku dan hanya pembagian selisihnya yang berubah.
- Hitung stok yang barangnya sudah dihitung lagi sesudahnya tidak bisa dibatalkan. Catatan lain yang tanggalnya sebelum hitung stok tetap bisa disimpan atau dibatalkan, dengan peringatan untuk menghitung ulang.
- **Barang rusak** (WASTE) mengurangi stok di satu lokasi dan wajib berisi alasan. Melebihi stok boleh, seperti penjualan. Kasir mencatatnya di HP (`stock.wasted`): tanggalnya mengikuti shift, waktunya memakai jam HP tetapi tidak pernah melewati jam server, dan yang terlambat sampai diperlakukan sama seperti penjualan. Menu yang stoknya sudah dimatikan dilewati. Layarnya hanya muncul kalau server mengirim sisa botol untuk menu di outlet itu, jadi server versi lama tidak pernah menerima event ini.
- Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
- Form resep membawa isi resep saat dibuka (`seen`). Kalau resepnya sudah berubah sejak itu, simpanannya ditolak dan isi terbarunya ditampilkan, supaya dua tab tidak saling membuang bahan. Isian yang sama persis dengan yang tersimpan tetap dianggap berhasil.
- ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
- Jumlah dan nilai satu barang selalu di bawah 10^12 (`LIMIT`). Perubahan yang melewatinya, termasuk pembatalan, ditolak dengan pesan tanpa menyimpan apa pun. Begitu juga racik yang biayanya menjadi Rp0.
- **Penjualan** (kode: `stock/selling.py`): setiap item transaksi yang diterima server mengurangi stok botol di outletnya, walaupun menjadi minus, lalu HPP-nya disalin ke `sales_saleitem.cost`. Tambahan HPP dari modifier ikut dihitung di sana, tetapi tidak di buku stok. Menu tanpa stok memakai HPP manual. HPP yang belum diketahui disimpan NULL, dan biayanya masuk COST_FIX saat kiriman pertamanya dicatat.
- **Void**, dari HP maupun dashboard, membatalkan entri penjualannya, jadi botolnya kembali dengan nilai semula. Entri batalnya memakai tanggal bisnis penjualannya, karena laporan hari itu juga tidak menghitungnya lagi. Botol yang terbuka atau tumpah dicatat sebagai barang rusak.
- Transaksi dan void tidak pernah ditolak karena stok. Kalau hitungan stoknya gagal, transaksinya tetap diterima, diberi tanda `stock_failed`, dan stoknya tidak berubah sama sekali.
- Push yang berisi penjualan, void, barang rusak, atau hitungan mengambil kunci usaha sebelum event pertama diproses, dan void dari dashboard mengambilnya sebelum mengubah transaksinya. Jadi semuanya bergantian, bukan saling menunggu.
- **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
- `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).

### 7.7 Laba rugi dan arus kas
Kode: `finance/queries.py`. Tidak ada tabel ringkasan: angkanya selalu dihitung dari transaksi, buku stok, shift, dan pengeluaran. Jadi void atau pembatalan yang dilakukan belakangan mengubah laba di tanggal aslinya.

| Baris | Asal | Kolom |
|---|---|---|
| Penjualan bersih | `total − tax_total` transaksi selesai, sama dengan omzet sebelum pajak (PRD §8.4) | Outlet |
| HPP terjual | `sales_saleitem.cost` transaksi selesai. Yang NULL dihitung 0, dan jumlah itemnya disebutkan | Outlet |
| Rusak dan selisih stok | Entri WASTE dan COUNT dari catatan yang tidak dibatalkan. OPENING dari hitungan pertama tidak ikut | Lokasi barang, gudang = Umum |
| Koreksi HPP | Semua entri COST_FIX | Lokasi barang, gudang = Umum |
| Selisih kas shift | `counted_cash − expected_cash` shift yang sudah ditutup | Outlet |
| Pengeluaran per kategori | `finance_expense` yang tidak dibatalkan, ditambah kas keluar berjenis EXPENSE. Hanya kategori yang masuk laba rugi | Outlet, tanpa outlet = Umum |

- Tanggalnya selalu tanggal bisnis. Kas keluar mengikuti tanggal shift-nya.
- Setoran ke owner dan beli bahan tidak pernah masuk. Biaya bahan baru muncul sebagai HPP saat botolnya terjual, atau sebagai rusak dan selisih.
- Kas keluar yang jenisnya belum dipilih tidak dihitung, dan disebutkan jumlahnya.
- **Margin per menu dan kategori**: penjualan bersih satu transaksi dibagi ke itemnya menurut `line_total`, dengan pecahan Rupiah terbawa ke item berikutnya. Jadi jumlah laba kotor semua menu selalu sama dengan laba kotor di laba rugi. Menu dan kategori memakai nama saat transaksi.
- **Arus kas** menghitung uang yang benar-benar masuk dan keluar. Masuk: pembayaran transaksi selesai per metode, termasuk pajak, dan selisih kas shift. Keluar: pembelian yang tidak dibatalkan menurut `paid_on`, di kolom Umum, dan semua kategori pengeluaran, juga yang di luar laba rugi.
- Yang hanya berpindah tempat tidak dihitung di arus kas, tetapi disebutkan jumlahnya: kas masuk dan setoran ke owner. Kas keluar berjenis beli bahan dihitung lewat `paid_on` pembeliannya. Kalau jumlahnya melebihi pembelian yang dibayar di rentang itu, halamannya memperingatkan.
- Hubungan keduanya: `arus bersih − laba bersih = pajak − pengeluaran di luar laba rugi − pembelian dibayar + HPP + rusak + selisih stok + koreksi`, dengan empat biaya terakhir dihitung positif.
- Pemeriksaan silang: selama tidak ada HPP manual dan tambahan HPP modifier, `HPP + rusak + selisih + koreksi = stok awal + pembelian − nilai stok sekarang`.

### 7.8 Laporan stok
Kode: `stock/reports.py`. Semuanya dihitung langsung dari buku stok, tanpa tabel ringkasan, dan tanggalnya selalu tanggal bisnis.

- **Yang dibatalkan tidak dihitung**, sama dengan laba rugi. `live()` membuang isi catatan yang dibatalkan beserta entri pembatalnya, tetapi tetap memakai COST_FIX-nya. Dua entri yang dibuang itu saling meniadakan, jadi jumlah semua entri di `live()` tetap sama dengan stok sekarang.
- **Batasnya:** barang yang terlanjur terpakai dengan harga yang salah baru dikoreksi di tanggal pembatalannya. Sebelum tanggal itu nilai stoknya meleset, bahkan bisa minus, dan harga rata-rata yang minus ditampilkan `-`. Botol yang diracik darinya tetap memakai harga yang salah sampai habis, juga yang sudah dikirim. Kalau semua catatan racik, kirim, dan rusak yang memakainya ikut dibatalkan lalu dicatat ulang, semua tanggal menjadi benar. Yang sudah terjual tidak bisa dicatat ulang: nilai stok hari ini benar, tetapi di antara tanggal jual dan tanggal pembatalan tetap meleset. Halamannya menjelaskan ini.
- **Nilai stok** di akhir satu tanggal = jumlah `value` entri `live()` sampai tanggal itu. Karena itu, di rentang mana pun, `nilai awal + stok awal yang diisi + pembelian − HPP − rusak − selisih − koreksi = nilai akhir`, selama tidak ada HPP manual dan tambahan HPP modifier.
- **Kartu stok** satu barang memakai aturan yang sama, jadi sisa akhirnya sama dengan nilai stok di tanggal itu. Catatan yang dibatalkan tetap tampil dengan tanda, tanpa mengubah sisa. Urutannya tanggal bisnis lalu urutan masuk, sedangkan riwayat di `/bahan/<id>/stok/` memakai urutan masuk saja.
- **Pembelian dan racik** milik gudang, jadi laporannya tidak punya filter outlet. Pembelian dihitung di tanggal belinya, sedangkan arus kas memakai tanggal bayarnya. Nama pemasok yang hanya beda huruf besar-kecil dianggap sama. HPP racik diambil dari nilai entri COOK, jadi koreksi HPP yang datang belakangan tidak mengubahnya.
- **Rusak dan selisih** dan baris Rusak dan selisih stok di laba rugi memakai saringan yang sama, `losses()`, jadi totalnya selalu sama. Koreksi HPP tidak termasuk; barisnya sendiri di laba rugi.

## 8. Web

### 8.1 Dashboard (`app.<domain>`)
Django templates + satu file CSS ringan tanpa proses build (Pico.css 2.1.1). Filenya disimpan di `backend/dashboard/` dan disajikan server sendiri di `/pico-2.1.1.css`: tanpa login, tersimpan setahun di browser. Ganti versi berarti ganti nama file, alamat, dan hash di test-nya. Halaman tidak memuat CSS atau script dari domain lain. Tanpa HTMX dan library grafik; belum ada halaman yang membutuhkannya.

| Halaman | Isi |
|---|---|
| `/` | Ringkasan hari ini + status device |
| `/laporan/…` | Penjualan (termasuk pajak terkumpul & omzet sebelum pajak), produk & modifier, kategori, metode bayar, staf, shift, void & diskon; ekspor `.xlsx` |
| `/transaksi/`, `/transaksi/<id>/` | Cari no struk, filter, hanya yang perlu ditinjau; detail transaksi; void oleh owner (§7.5) |
| `/bahan/`, `/bahan/<id>/stok/` | Stok bahan, stok awal, dan riwayatnya (§7.6). Penjualan di riwayat botol diringkas per hari; hanya owner |
| `/pembelian/`, `/pembelian/baru/` | Pembelian bahan dan menu yang dibeli jadi, termasuk yang belum dibayar; hanya owner |
| `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner. Manager hanya hitung stok dan barang rusak di outletnya, tanpa nilai rupiah |
| `/resep/`, `/resep/<id produk>/` | Takaran sekali racik dan perkiraan HPP per menu; perubahannya masuk audit log; hanya owner |
| `/racik/`, `/racik/baru/<id produk>/` | Racik satu menu menurut resep, hasil yang jadi, dan HPP per botol; hanya owner |
| `/botol/`, `/botol/<id produk>/` | Stok sekarang: bahan yang menipis atau minus, lalu botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner. Manager hanya melihat jumlah botol di outletnya, tanpa nilai rupiah |
| `/botol/minimum/`, `/botol/minimum/<id outlet>/` | Stok minimum botol di gudang atau satu outlet; perubahannya masuk audit log; hanya owner |
| `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
| `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
| `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
| `/bahan/<id>/kartu/` | Kartu stok satu barang di satu rentang tanggal: sisa awal, setiap kejadian beserta sisanya dan pencatatnya, dan sisa akhir (§7.8); hanya owner |
| `/stok/laporan/` | Nilai stok di akhir satu tanggal, per bahan dan per menu di setiap lokasi (§7.8); hanya owner |
| `/stok/laporan/pembelian/`, `/stok/laporan/racik/` | Belanja per barang (dengan harga termurah, termahal, dan terakhir) dan per pemasok; hasil racik per menu dibanding takarannya, beserta HPP per botolnya; hanya owner |
| `/stok/laporan/rusak/` | Barang rusak dan selisih hitung stok, per lokasi dan per barang; hanya owner |
| `/keuangan/excel/`, `/stok/laporan/excel/`, `/bahan/<id>/kartu/excel/` | Unduhan Excel halaman Keuangan, laporan stok, dan satu kartu stok, dengan filter yang sama; hanya owner |
| `/keuangan/` | Laba rugi per outlet dan Umum (§7.7), dengan peringatan kas keluar yang belum dipilih jenisnya dan item tanpa HPP; hanya owner |
| `/keuangan/arus-kas/` | Uang masuk per metode bayar, uang keluar, dan pembelian yang belum dibayar sampai sekarang (§7.7); hanya owner |
| `/keuangan/margin/` | Penjualan bersih, HPP, laba kotor, dan margin per menu dan per kategori; hanya owner |
| `/pengeluaran/`, `/pengeluaran/baru/`, `/pengeluaran/<id>/batal/` | Pengeluaran per tanggal dan outlet. Salah catat dibatalkan, dan pembatalannya masuk audit log; hanya owner |
| `/kas-keluar/` | Memilih jenis tiap kas keluar dari HP: satu kategori pengeluaran, setoran ke owner, atau beli bahan; perubahannya masuk audit log; hanya owner |
| `/biaya/`, `/biaya/baru/`, `/biaya/<id>/` | Kategori pengeluaran, dan mana yang masuk laba rugi; perubahannya masuk audit log; hanya owner |
| `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |

- Laporan dihitung langsung dari tabel penjualan (GROUP BY `business_date`, outlet, staf, produk). Tabel ringkasan baru ditambah kalau laporan mulai lambat.
- Ekspor pakai `.xlsx` (`openpyxl`), bukan CSV. Excel dengan setting regional Indonesia memakai `;` sebagai pemisah, jadi CSV berkoma akan terbuka berantakan.
- **Diimplementasi di M4** (app Django `reports`, tanpa model: `filters.py`, `queries.py`, `excel.py`, view + template). URL: `/` (beranda), `/laporan/` (ringkasan), `/laporan/produk/`, `/laporan/shift/`, `/laporan/void-diskon/`, `/laporan/excel/`, `/audit/`. Tema Pico: `pico.blue.min.css`.
- Akses: owner melihat semua outlet; manager hanya outlet di `User.outlets` (outlet lain → 404); halaman Kelola & audit untuk selain owner → 403.
- Laporan shift membandingkan jumlah & total penjualan versi HP (`reported_*`) dengan yang diterima server dan menandai yang tidak cocok (PRD K-30).
- Excel (`openpyxl`) berisi 12 sheet, termasuk sheet Void dan Diskon terpisah. Sel teks yang diawali `=`, `+`, `-`, atau `@` disimpan sebagai teks (cegah formula injection).
- Halaman device: tombol "Tambah device" menampilkan kode aktivasi (teks + QR SVG dari `segno`) yang berlaku 15 menit.
- Logo & foto produk di-encode ulang di server dengan Pillow: PNG/JPG/WebP maks 10 MB dikecilkan, diputar sesuai EXIF, dan metadatanya (termasuk lokasi GPS) dibuang. Gambar QRIS sengaja disimpan apa adanya, karena dipakai untuk membayar.

### 8.2 Kartu member (`card.<domain>`)

| Halaman | Isi |
|---|---|
| `/a/<token>` | Aktivasi + persetujuan S&K |
| `/k/<kunci>/` | Kartu: QR member (SVG dibuat server dengan `segno`), grid stamp, reward |
| `/k/<kunci>/riwayat/` | Riwayat stamp |
| `/k/<kunci>/hapus/`, `/privasi/` | Hapus akun = anonimisasi; kebijakan privasi |
| `/k/<kunci>/manifest.webmanifest`, `/sw.js` | PWA: `start_url` = alamat pribadi kartu; service worker network-first untuk halaman kartu, sehingga kartu terakhir tetap tampil saat offline |
| `/` | Membuka kartu dari cookie; tanpa cookie → arahan minta QR ke kasir |

Middleware memilih `urlconf` berdasarkan host: host dari `CARD_BASE_URL` → URL kartu, selain itu → dashboard & API.

## 9. Keamanan
- HTTPS di semua host (Caddy, HSTS). Cookie `Secure`, `HttpOnly`, `SameSite=Lax`.
- CSRF Django untuk semua form. API memakai Bearer tanpa cookie, jadi tidak perlu CSRF.
- Token device & token aktivasi kartu: 32 byte acak; server hanya menyimpan SHA-256-nya. Di HP, token device disimpan di `flutter_secure_storage`.
- Kode aktivasi device: 8 karakter, berlaku 15 menit, sekali pakai, rate-limit per IP.
- Otorisasi: semua query lewat manager tenant; izin per role dicek di setiap view; device hanya boleh mengirim data untuk outlet-nya sendiri (selain itu → `rejected: forbidden`).
- SQL Server: login khusus aplikasi (bukan `sa`); port 1433 hanya di jaringan Docker, tidak dibuka ke internet.
- Rahasia disimpan di `.env` (tidak di-commit); repo hanya berisi `.env.example`. Kunci tanda tangan APK disimpan di luar repo.
- **Laporan error (K-31)** ke Sentry hanya berisi jenis error, lokasinya di kode, versi app/server, dan tipe HP. Pesan error, isi request, parameter SQL, variabel, cookie, dan data user dibuang (`core/crash.py`, `lib/crash.dart`); test memeriksa paket yang benar-benar akan dikirim. Event yang ditolak server juga dilaporkan, karena transaksinya tidak akan masuk laporan. Tanpa DSN, tidak ada yang dikirim.
- Kunci kartu ada di alamat, jadi alamatnya diperlakukan seperti password: halaman kartu tidak mengirim `Referer` ke situs lain, tidak diindeks mesin pencari, tidak menampilkan no HP, dan kuncinya dibuang dari laporan error. Yang masih memuatnya hanya log akses di server sendiri.
- Lookup member dibatasi 60/jam per device, supaya token device curian tidak bisa dipakai menyedot data member.

## 10. Deploy & Operasional

### 10.1 Docker Compose (staging & produksi)

Isi paketnya di `deploy/`; langkah pasang, update, dan restore di `deploy/README.md`.

| Service | Image | Catatan |
|---|---|---|
| `db` | `mcr.microsoft.com/mssql/server:2025-latest` | Edisi Express, memori dibatasi 2 GB, tidak di-expose |
| `db-init` | sama | Sekali jalan tiap `up`: database, RCSI, `RECOVERY SIMPLE`, dan login aplikasi yang hanya berkuasa di database itu |
| `web` | build dari `backend/` (`python:3.14-slim` + ODBC Driver 18) | Saat menyala: `migrate`, `createcachetable`, `clearsessions`, lalu Gunicorn 3 worker × 4 thread. Pakai thread supaya satu HP bersinyal jelek yang mengirim pelan tidak menahan satu worker |
| `jobs` | sama dengan `web` | `manage.py daily_jobs` saat menyala, lalu tiap 24 jam (§10.3) |
| `backup` | image `db` + `rclone` | §10.3 |
| `cloudflared` | `cloudflare/cloudflared` | Yang dipakai (PRD Q2): Cloudflare Tunnel langsung ke `web:8000`; HTTPS-nya di Cloudflare, tanpa port yang dibuka. Kalau `cloudflared` sudah terpasang di PC server, service ini tidak dipakai dan route-nya ke `127.0.0.1:8020` |
| `caddy` | `caddy:2` | Hanya kalau pindah ke VPS: HTTPS otomatis (Let's Encrypt) |

`COMPOSE_PROFILES` di `.env` memilih `tunnel` (server sendiri), `caddy` (VPS), atau kosong (`cloudflared` di luar Docker). Server harus **x86_64** (SQL Server untuk Linux tidak tersedia di ARM), RAM ≥ 4 GB, SSD ≥ 40 GB. Versi paket Python dikunci di `backend/constraints.txt`, sama dengan yang dites. Tidak ada penyaji file statis: CSS disajikan Django lewat view kecil (`dashboard.views.pico`), gambar di database.

IP klien untuk rate-limit diambil dari `X-Forwarded-For` paling kanan. Caddy dan Cloudflare Tunnel sama-sama mengisinya dengan IP asli. Kalau Caddy ditaruh di belakang proxy Cloudflare (awan oranye), yang terbaca IP Cloudflare; jadi DNS-nya harus "DNS only".

### 10.2 Setup database
Otomatis lewat `db-init` dan saat `web` menyala. Yang manual hanya `manage.py setup_tenant` (usaha + akun owner), sekali.

### 10.3 Pekerjaan terjadwal

| Jadwal | Tugas |
|---|---|
| Harian, mulai 02:00 | Service `backup` (`deploy/backup.sh`): `BACKUP DATABASE` → pulihkan ke `kaffepos_ujirestore` + `DBCC CHECKDB` → gzip (Express tidak mendukung backup compression) → salin ke penyimpanan lain lewat `rclone` → hapus salinan lokal > 7 hari dan remote > 30 hari → panggil `BACKUP_PING_URL`. Kalau server mati jam 02:00, jalan begitu menyala; kalau gagal, dicoba lagi tiap 10 menit (membuat dan menyalin dicoba terpisah, jadi internet putus tidak menumpuk backup). `flock` mencegah backup otomatis bertabrakan dengan restore manual |
| Saat `web` menyala | `manage.py clearsessions` |
| Tiap 24 jam sejak `jobs` menyala | `manage.py daily_jobs`: stamp hangus, redeem yatim, hapus data member yang 24 bulan tidak bertransaksi. Aman dijalankan berulang |

Loop di container dipilih daripada cron di host supaya sama di Linux dan di Docker Desktop (Windows).

### 10.4 Restore
1. Pulihkan backup terakhir dengan `deploy/backup.sh restore`. Isi database saat itu di-backup dulu kalau masih terbaca.
2. `manage.py request_resend` mengisi `resend_requested_at` dan menaikkan versi master 1000 angka, supaya nomornya tidak bentrok dengan versi sesudah backup yang sudah pernah diunduh HP. Setiap HP lalu mengirim ulang semua event yang masih disimpannya (§6.3). Aman karena idempotent.
3. Yang tidak ikut kembali: perubahan lewat dashboard sesudah backup (menu, staf, outlet, void owner), dan HP/staf/outlet yang baru ditambahkan sesudahnya. Karena itu backup dijalankan sekali lagi setiap selesai menambah HP, staf, atau outlet.

### 10.5 Development di Windows
- SQL Server 2025 Express/Developer (gratis), dipasang langsung atau pakai image yang sama lewat Docker Desktop.
- ODBC Driver 18 for SQL Server, Python 3.14, Flutter SDK + Android Studio.
- Uji app di HP Android nyata, karena printer Bluetooth tidak bisa diuji di emulator.

### 10.6 Metrik pilot (PRD §13)
Kecocokan jumlah & total per shift ada di laporan shift. Dua angka lain cukup lewat query:
```sql
-- transaksi yang dibuat saat online dan diterima server dalam 5 menit (target ≥ 99%)
SELECT COUNT(*) AS transaksi,
       100.0 * SUM(CASE WHEN DATEDIFF(second, created_at, received_at) <= 300 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) AS persen
FROM sales_sale WHERE online = 1 AND business_date BETWEEN '2027-01-04' AND '2027-01-10';

-- median durasi transaksi (target ≤ 30 detik)
SELECT DISTINCT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY duration_s) OVER () AS median_detik
FROM sales_sale WHERE duration_s IS NOT NULL AND business_date BETWEEN '2027-01-04' AND '2027-01-10';
```
`created_at` memakai jam HP, jadi jam HP yang meleset ikut memengaruhi angka pertama.

## 11. Strategi Testing (sesuai risiko)

| Area | Test |
|---|---|
| Rumus total | `shared/totals_cases.json` dijalankan di pytest dan `dart test`; hasilnya harus identik |
| Sync server | Push batch yang sama 2× → tidak ada duplikat; event tidak berurutan → `retry` lalu `ok`; total salah → diterima + flag |
| Isolasi tenant | Fixture 2 tenant; semua URL dashboard & endpoint API dicek tidak pernah mengembalikan data tenant lain |
| Stamp | Earn + batas harian; redeem idempotent; saldo kurang → 409; void membalik; expire |
| Stok & HPP | Rata-rata, stok minus, batal, dan urutan acak: jumlah buku stok selalu sama dengan stok, dan HPP selalu di antara harga beli yang sah |
| Member & kartu | Normalisasi no HP (`shared/phone_cases.json`) sama di Python & Dart; kartu aktif tidak bisa diambil alih lewat pendaftaran ulang; kunci lama mati setelah QR baru; hapus akun |
| Versi master | Ubah produk/staf/relasi M2M → versi naik; snapshot hanya berisi data outlet itu |
| Void & kas shift | Void oleh owner setelah shift ditutup, void ganda, event terlambat → kas seharusnya dihitung ulang; manager & outlet lain ditolak |
| App | Outbox & `receipt_seq` (sqflite in-memory di desktop via `sqflite_common_ffi`); mesin sync dengan API palsu |
| Lapangan (manual) | Mode pesawat 200 transaksi → online; app dimatikan saat bayar; printer dicabut; 2 HP menukar reward yang sama |

Test backend dijalankan terhadap SQL Server (engine yang sama dengan produksi) supaya keanehan `mssql-django` ketahuan sejak awal.

## 12. Trade-off & Kapan Ditinjau Ulang

| Keputusan sekarang | Batasnya | Ganti ke |
|---|---|---|
| Snapshot master utuh | Ribuan produk / snapshot > ±1 MB | Sync per baris dengan versi per baris |
| Laporan langsung dari tabel transaksi | Laporan > 2–3 detik | Tabel ringkasan harian yang diisi job |
| Satu server, satu instance database | Butuh uptime tinggi | Database managed + 2 instance app |
| SQL Server Express | 50 GB, 4 core, buffer ±1,4 GB | PostgreSQL (kode portabel) atau edisi berbayar |
| Loop di container, tanpa antrean job | Job berat / notifikasi massal | Antrean job (mis. RQ/Celery + Redis) |
| Tidak ada cache member di HP | Perlu lihat saldo saat offline | Cache member terbatas (kode, username, saldo) |
| Kartu terikat ke alamat pribadinya | Pelanggan sering ganti HP | Login no HP + PIN (PRD C-08) |
| Satu tenant | Jadi SaaS | Modul SaaS (PRD A-05) + Row-Level Security + routing per tenant |

## 13. Spike & Keputusan Terbuka

| Item | Kapan | Kriteria |
|---|---|---|
| Paket printer Bluetooth | M2 (Task 12) | Keputusan: tanpa plugin. MethodChannel Kotlin dengan socket SPP (secure, jatuh ke insecure untuk printer murah) + ESC/POS buatan sendiri; izin Android 12+ `BLUETOOTH_CONNECT`. Spike = uji teks, potong kertas, QR `GS ( k`, dan sambung ulang di 2–3 printer 58/80 mm; hasilnya di `docs/printer.md`. Printer yang gagal QR → fallback QR raster di M3 |
| Hosting (PRD Q2) | Persiapan pilot (Des 2026) | Keputusan: server sendiri + Cloudflare Tunnel. Paket `deploy/` yang sama bisa pindah ke VPS lewat `COMPOSE_PROFILES` |
| Domain (PRD Q5) | Persiapan pilot (Des 2026) | Keputusan: dashboard & API di `kaffe.dearunika.my.id` (yang ditulis `app.<domain>` di dokumen ini). Kartu member di `cardkaffe.dearunika.my.id` (`card.<domain>`): host terpisah supaya cookie & service worker-nya tidak bercampur dengan dashboard, dan tetap satu tingkat supaya tercakup sertifikat gratis Cloudflare |
| Foto produk | Langkah gap P0 (Des 2026) | Keputusan: tanpa `cached_network_image`. Byte-nya disimpan di SQLite HP per hash (§6.3), pola yang sama dengan QRIS & logo |
| Kartu di layar utama iPhone (PRD C-07) | Sebelum kartu dibagikan ke pelanggan | Ikon membuka kartu langsung, juga setelah Safari ditutup dan saat offline. Belum diuji: tidak ada iPhone. Jika gagal → login no HP + PIN (PRD C-08) naik ke P0 |
