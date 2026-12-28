# Status Pengembangan KaffePOS

Per 25 Desember 2026; bagian tampilan diperbarui 28 Desember 2026. Ringkasan untuk pemilik proyek: apa yang sudah jadi, apa yang belum, dan kekurangan yang perlu diketahui.
Rincian kebutuhan ada di [PRD.md](PRD.md); rincian teknis di [DESAIN-TEKNIS.md](DESAIN-TEKNIS.md).

## 1. Gambaran singkat

KaffePOS adalah POS untuk satu usaha kopi (gerobak keliling dan outlet), dibangun siap dijadikan SaaS. Nama yang tampil di app
dan dashboard adalah **Arunika Kaffe**; KaffePOS tetap nama proyek dan kodenya.

| Bagian | Teknologi | Status |
|---|---|---|
| Server + API sync | Python/Django, SQL Server Express | Jalan di PC dev (`127.0.0.1:8010`). Paket servernya (`deploy/`) sudah dites di Docker lokal, belum dipasang di server asli |
| Dashboard web (owner/manager) | Django templates + Pico.css | Jalan di PC dev |
| App kasir Android | Flutter, SQLite (offline-first) | Jalan di HP uji (itel, Android 15) lewat kabel USB. APK rilis sudah bisa di-build, belum dicoba di HP |
| Kartu member web (pelanggan) | Django templates (PWA) | Jalan di PC dev; belum pernah dibuka di HP asli |

## 2. Posisi milestone

| Milestone | Isi | Status |
|---|---|---|
| M0 Fondasi | Django + SQL Server, model usaha/user/outlet/device | ✅ Selesai, kecuali **deploy staging** (paketnya siap, tinggal dipasang di server) |
| M1 Master data & API sync | Dashboard menu/outlet/staf/device; aktivasi, push, pull + test | ✅ Selesai |
| M2 App kasir offline | Transaksi, shift & kas, printer, outbox & auto-sync | ✅ Selesai; **printer belum diuji dengan alat asli** |
| M3 Loyalty | Member, stamp, reward, kartu web (PWA) | ✅ Kodenya selesai; **kartu belum diuji di iPhone & Android**, wajib sebelum dibagikan ke pelanggan |
| M4 Laporan | Beranda, laporan + Excel, daftar transaksi & void owner, audit log, akses manager | ✅ Selesai; 1 uji manual dari HP tersisa |
| M5 Pilot | Persiapan (staging, akun Android, printer, backup, laporan crash), lalu 2–3 gerobak + 1 outlet | 🔧 Persiapan di sisi kode selesai; sisanya dikerjakan pemilik (§4) |

Urutan dikerjakan: M0 → M1 → M2 → M4 → persiapan M5 → M3 (M4 didahulukan dari M3 atas keputusan owner, supaya penjualan bisa dilihat dulu).

Semua kebutuhan P0 di PRD v0.5 sudah dikode.

Angka saat ini (28 Desember 2026): 628 test backend dan 198 test app lulus; `flutter analyze` bersih. Sebelum M3, test backend juga lulus semua di image
Linux yang dipakai server (ODBC Driver 18, SQL Server 2025 Express); sejak M3 belum diulang di sana.

## 3. Yang sudah bisa dipakai

### Owner (dashboard web)
- Login username atau email + password; profil usaha (nama, logo, warna, kontak) dan metode bayar aktif.
- Kelola outlet/gerobak (termasuk gambar QRIS statis, pajak, pembulatan), kategori, produk (dengan foto), modifier, staf (peran, PIN, outlet, izin diskon). PIN manager untuk void otomatis aktif di outlet tetap baru.
- Device: buat kode aktivasi beserta QR-nya (15 menit, sekali pakai), cabut HP yang hilang, lihat sync terakhir & data menunggu.
- Menu di kiri pada layar lebar, tombol Menu di HP. Tata letaknya menurut [rencana-ui-modern.md](rencana-ui-modern.md).
- **Beranda** berbentuk ubin dalam satu layar: omzet, transaksi, item, rata-rata hari ini (per zona waktu outlet), per outlet, per metode bayar, per jam, 5 produk terlaris, status HP, dan **Perlu ditindak** (shift dan HP > 24 jam, kas keluar tanpa jenis, menu dan bahan menipis).
- **Laporan** dengan filter tanggal/outlet/staf: Penjualan (termasuk pajak terkumpul), Produk, Shift (kas, selisih, penutup, dan cocok/tidaknya data HP dengan server), Void & diskon; **unduh Excel** 12 sheet.
- **Transaksi:** cari nomor struk, filter, tanda untuk ditinjau, detail lengkap; owner bisa void setelah shift ditutup atau HP-nya dicabut, dan kas shift dihitung ulang.
- **Stamp & member:** atur jumlah stamp per reward, batas harian, masa hangus, dan pilihan reward; cari member, koreksi stamp (wajib alasan), QR kartu baru, blokir, hapus data.
- **Audit log:** perubahan data master, harga, staf, device, profil usaha, void, dan diskon (beserta penyetuju). Tidak bisa diubah/dihapus.

### Manager
- Melihat beranda, laporan, dan transaksi **hanya untuk outlet yang ditugaskan**; tidak bisa void dari dashboard, membuka menu Kelola, atau melihat audit log.
- Menyetujui void dan diskon di HP kasir dengan PIN (bisa offline).

### Kasir / rider (app Android)
- Aktivasi HP sekali dengan mengetik kode atau scan QR; login nama + PIN (bisa offline).
- Buka shift dengan modal, kas masuk/keluar, tutup shift dengan memasukkan uang fisik; kas seharusnya & selisih baru tampil setelah dikonfirmasi; rekap bisa dicetak/dibagikan. Shift > 24 jam wajib ditutup sebelum transaksi baru.
- Tiga tab di bawah: Jualan, Riwayat, dan Lainnya (kas, tutup shift, barang rusak, member, printer, masalah sync, ganti staf).
- Jualan: menu berfoto per kategori + cari, modifier wajib/opsional, catatan, diskon item/transaksi (wajib alasan), nama pelanggan, pajak & pembulatan otomatis.
- Tombol Bayar di layar Jualan langsung membuka layar Bayar; pesanan, member, dan diskon diubah dari sana. Bayar tunai (nominal cepat, kembalian), QRIS statis (gambar tampil), transfer, e-wallet.
- Nomor struk unik tanpa internet; struk dicetak (Bluetooth, dengan logo) atau dibagikan ke WhatsApp sebagai teks; riwayat lengkap 7 hari, cetak ulang, void.
- Tetap berjualan saat offline; sync otomatis saat online, status sync selalu terlihat, peringatan jam HP salah & data tertunda > 24 jam.
- Tampilan tema biru langit dengan huruf Plus Jakarta Sans, ikon app sendiri.

- Member: daftar dengan username + no HP (juga offline, wajib centang persetujuan), scan kartu atau ketik no HP, tukar reward saat online, QR kartu baru untuk yang ganti HP. Menunya baru muncul setelah owner menyimpan aturan stamp.

### Pelanggan (kartu web)
- Scan QR dari layar kasir atau struk, baca & setujui kebijakan privasi, lalu kartunya terbuka: QR member, stamp, reward, riwayat. Bisa dipasang di layar utama dan tetap tampil saat offline.
- Bisa menghapus datanya sendiri; data yang 24 bulan tidak bertransaksi terhapus otomatis.

### Developer
- `manage.py setup_tenant` membuat usaha + akun owner pertama; reset password owner dengan `manage.py changepassword`.
- Isolasi data antar-usaha dijaga dan dites (siap SaaS).
- Paket server `deploy/`: SQL Server, Django, HTTPS, dan backup harian yang setiap kali langsung dicoba dipulihkan.
- `manage.py request_resend` setelah restore: semua HP mengirim ulang transaksi 7 hari terakhir.
- Laporan crash server dan app lewat Sentry, tanpa isi transaksi atau data pelanggan.

## 4. Yang belum dibuat

### M5 Pilot & rilis
Kodenya siap. Yang tersisa butuh akun, alat, atau server milik pemilik:
- **Server:** beta sudah menyala sejak 27 Desember 2026 di PC pemilik, lewat `cloudflared` yang sudah terpasang di PC itu: `kaffe.dearunika.my.id` dan `cardkaffe.dearunika.my.id`. Sisa: isi tujuan salinan backup dan latih restore sekali ([deploy/README.md](../deploy/README.md) bagian 3 dan 5).
- **Rilis APK:** kunci rilis sudah dibuat dan beta 1 terbit di GitHub Releases (27 Desember 2026). Sisa: pastikan kuncinya punya 2 salinan. Akun developer Android boleh menyusul: APK yang dipasang langsung baru terkena aturannya pada 2027.
- **Laporan crash (K-31):** buat akun Sentry gratis, isi `SENTRY_DSN` di server dan di `rilis.json`.
- **Kartu member:** uji di 1 iPhone dan 1 Android ([deploy/README.md](../deploy/README.md) bagian 6) dan minta orang hukum mengecek teks privasinya (`backend/loyalty/terms.py` dan `backend/card/templates/card/_privasi.html`). Sampai keduanya beres, jangan simpan aturan stamp di server asli.
- **Printer:** cetak lembar tes bernomor di 2–3 printer, catat hasilnya di [printer.md](printer.md).
- Uji lapangan di 2–3 gerobak + 1 outlet selama 2–4 minggu.

### Fitur P1 / nanti (sengaja ditunda di PRD)
- Harga beda per outlet (M-07).
- Stok, resep, HPP, dan keuangan (S-01…S-08): sedang dikerjakan per paket menurut [RENCANA-STOK-KEUANGAN.md](RENCANA-STOK-KEUANGAN.md). Paket 7 (buku stok dan bahan) selesai 27 Desember 2026, tetapi belum dipasang di server beta.
- Open bill, split payment, QRIS dinamis, GPS transaksi (K-16…K-20).
- Tutup paksa shift dari dashboard (sekarang hanya peringatan; shift di HP hilang diatasi dengan mencabut device).
- Modul SaaS (registrasi usaha, paket, tagihan, super admin) — P2.

## 5. Kekurangan & hal yang belum terverifikasi

| Hal | Dampak | Langkah |
|---|---|---|
| Kartu member belum pernah dibuka dari layar utama iPhone/Android asli; baru di Chrome komputer | Kalau iPhone tidak membuka alamat pribadinya, pelanggan harus minta QR baru ke kasir | Uji sebelum kartu dibagikan. Kalau gagal: login no HP + PIN (C-08) |
| Tampilan baru (dashboard ubin, app 1.2.0) belum dipasang di server beta dan belum dicoba di HP asli; baru lewat test dan gambar | Ketebalan huruf dan kecepatan di HP kasir bisa beda | Pasang di 1 HP kasir, jual tunai, QRIS, dan tukar reward |
| Teks S&K dan kebijakan privasi masih draft, belum dicek orang hukum | Risiko UU PDP | Cek sebelum kartu dibagikan |
| Service `jobs` (stamp hangus, hapus data lama) belum pernah dijalankan di Docker; perintahnya sendiri sudah dites | Stamp tidak hangus otomatis kalau service-nya bermasalah | Lihat lognya sekali setelah server dipasang |
| Printer Bluetooth belum pernah diuji dengan printer asli; tabel hasil di [printer.md](printer.md) masih kosong | Cetak struk bisa gagal/berantakan di lapangan | Uji 2–3 printer 58/80 mm sebelum pilot |
| Scan QR aktivasi, foto menu, dan logo di struk baru terbukti lewat test, belum di HP & printer asli | Kamera atau cetakan logo bisa berperilaku beda | Pasang APK baru, scan 1 kode, cetak 1 struk berlogo |
| APK rilis belum pernah dijalankan di HP; baru diperiksa isinya | Kode di APK rilis dikecilkan (R8), bisa berperilaku beda dari versi debug | Pasang di 1 HP dan jual 1 transaksi sebelum dibagikan |
| Sync otomatis di latar belakang (WorkManager) dan pemicu saat sinyal kembali belum diuji di HP | Data mungkin baru terkirim saat app dibuka | Uji mode pesawat di HP |
| Uji diskon dari HP → nama manager penyetuju di audit log belum dilakukan | Hanya terbukti lewat test otomatis | Build ulang app, 1 transaksi diskon |
| Peringatan jam HP salah belum diuji di HP | — | Uji dengan jam HP diubah |
| Server beta jalan di PC pemilik (Windows + Docker Desktop) | Mati kalau PC-nya mati atau belum ada yang login ke Windows | Nyalakan *Start Docker Desktop when you sign in*; pindah ke mini-PC Linux kalau pilotnya lancar |
| Salinan backup ke Google Drive baru dites dengan tiruan lokal, dan `BACKUP_REMOTE` masih kosong | Backup ikut hilang kalau PC servernya rusak | Isi sebelum dipakai berjualan ([deploy/README.md](../deploy/README.md) bagian 3) |
| Server sendiri bergantung listrik & internet di lokasi | Dashboard mati selama putus; kasir tetap jalan dan mengirim belakangan | Linux menyala sendiri setelah listrik mati; Windows harus ada yang login dulu |
| App di HP uji masih memakai kunci debug | Beta tidak bisa menimpanya; data yang belum terkirim hilang | Sync, hapus app lama, lalu pasang beta |
| HP uji masih memakai app dengan nama paket lama (`id.kaffepos.kasir`); yang baru `arunika.kaffe` | App baru terpasang sebagai app terpisah, datanya tidak ikut pindah | Tutup shift & sync di app lama, hapus, lalu aktivasi app baru sebagai device baru |
| Pilihan staf di filter laporan menampilkan username, bukan nama | Kosmetik | Perbaikan kecil |
| Audit log hanya mencatat perubahan setelah fitur M4 dipasang | Riwayat lama tidak ada | — |
| Satu HP uji (itel, Android 15) | Perilaku di HP/Android lain belum dicek | Uji di 1–2 HP lain saat pilot |

## 6. Pertanyaan terbuka untuk owner (PRD §16)

| # | Pertanyaan | Kenapa penting |
|---|---|---|
| Q1 | Skala usaha (outlet/gerobak sekarang dan target 1 tahun) | Ukuran server |
| Q4 | QRIS dinamis (ada biaya) atau cukup statis | Ruang lingkup |
| Q6 | Gerobak/outlet mana yang jadi pilot | **Menghalangi M5** |
| Q7 | Lisensi SQL Server berbayar atau Express | Kapasitas (Express maks 50 GB) |
| Q8 | Cek hukum teks privasi & S&K member; pajak daerah | **Menghalangi kartu dibagikan ke pelanggan** |
| Q9 | Arunika Solutions sudah badan usaha resmi (PT/CV) atau belum | Jenis akun developer Android; badan usaha butuh nomor D-U-N-S, bisa sampai 28 hari. Tidak menahan pilot |

Sudah dijawab 25 Desember 2026: nama aplikasi Arunika Kaffe (Q1), server sendiri + Cloudflare Tunnel (Q2), dashboard & API
di `kaffe.dearunika.my.id` dan kartu member di `cardkaffe.dearunika.my.id` (Q5), data member hanya username + no HP dan dihapus setelah
24 bulan tidak bertransaksi (Q8), akun Android atas nama Arunika Solutions (Q9).

## 7. Saran urutan berikutnya

1. Pasang server: tunnel + subdomain, `.env`, salinan backup, lalu latih restore sekali.
2. Buat akun Sentry dan kunci rilis, build APK rilis, lalu coba di HP uji: scan QR, foto menu, tutup shift, diskon dengan persetujuan manager, dan mode pesawat.
3. Uji 2–3 printer.
4. Uji kartu member di 1 iPhone + 1 Android dan cek teks privasi, baru simpan aturan stamp di server asli.
5. Pilot di 2–3 gerobak + 1 outlet, lalu perbaikan.

## 8. Dokumen terkait

- [PRD.md](PRD.md) — kebutuhan produk.
- [DESAIN-TEKNIS.md](DESAIN-TEKNIS.md) — arsitektur, skema, API sync, deploy.
- [printer.md](printer.md) — cara menguji printer dan daftar yang sudah teruji.
- [deploy/README.md](../deploy/README.md) — memasang server, backup, update, dan restore.
- [mobile/README.md](../mobile/README.md) — cara menjalankan test, app di HP, dan rilis APK.
- `docs/superpowers/specs/` dan `docs/superpowers/plans/` — desain & rencana per milestone.
