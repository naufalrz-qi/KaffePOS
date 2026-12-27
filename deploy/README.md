# Server KaffePOS

Satu paket Docker Compose untuk staging dan produksi: SQL Server Express, Django, HTTPS, dan backup harian. Alasannya ada di
`docs/DESAIN-TEKNIS.md` §10. Semua perintah dijalankan dari folder `deploy/` ini.

## 1. Siapkan server (PRD Q2: server sendiri + Cloudflare Tunnel)

Alamat dashboard & API: `kaffe.dearunika.my.id`; kartu member: `cardkaffe.dearunika.my.id` (PRD Q5). Kalau diganti, tetap pakai subdomain **satu tingkat**: sertifikat gratis Cloudflare
tidak mencakup dua tingkat seperti `app.kaffe.dearunika.my.id`.

1. PC atau mini-PC x86_64 (bukan ARM), RAM ≥ 4 GB, SSD kosong ≥ 40 GB, dan menyala terus. Linux dengan
   [Docker Engine](https://docs.docker.com/engine/install/) paling aman, karena nyala sendiri setelah listrik mati.
   Kalau Windows + Docker Desktop: aktifkan *Start Docker Desktop when you sign in to your computer*, matikan sleep, dan ingat
   bahwa setelah listrik mati atau Windows Update, server baru hidup lagi **setelah ada yang login ke Windows**.
2. Domainnya sudah memakai DNS Cloudflare. Di [dashboard Cloudflare → Networking → Tunnels](https://dash.cloudflare.com/?to=/:account/tunnels):
   buat tunnel baru, lalu salin token-nya saja (teks panjang di ujung perintah instalasi). Perintah instalasinya sendiri tidak dijalankan.
3. Di tunnel itu, tab **Routes** → **Add route** → **Published application**: isi `kaffe.dearunika.my.id`, Service URL `http://web:8000`.
   Ulangi sekali lagi untuk `cardkaffe.dearunika.my.id` dengan Service URL yang sama.

**PC servernya sudah menjalankan `cloudflared`** (mis. sebagai service Windows)? Pakai tunnel itu saja: lewati langkah 2, buat dua route
tadi dengan Service URL `http://127.0.0.1:8020`, dan kosongkan `COMPOSE_PROFILES` di `.env`. Port itu hanya bisa dibuka dari PC itu sendiri.

Kalau server mati atau internetnya putus, kasir tetap bisa berjualan; data terkirim setelah server hidup lagi. Yang tidak bisa
dibuka selama itu hanya dashboard.

<details><summary>Kalau nanti pindah ke VPS</summary>

Isi `COMPOSE_PROFILES=caddy`, arahkan record A `kaffe.dearunika.my.id` dan `cardkaffe.dearunika.my.id` ke IP VPS, dan buka port 22, 80, dan 443. HTTPS-nya diurus Caddy. Kalau
DNS-nya di Cloudflare, pilih **DNS only** (awan abu-abu): batas salah login dihitung per IP, dan lewat awan oranye semua orang
terlihat memakai IP Cloudflare. Datanya dipindahkan dengan backup & restore (bagian 5).
</details>

## 2. Pasang pertama kali

1. Clone repo ini di server.
2. Salin `.env.example` menjadi `.env`, lalu isi. Tiga rahasianya dibuat dengan perintah ini; tempel hasilnya ke `.env`:
   ```
   docker run --rm python:3.14-slim python -c "import secrets; [print(f'{k}={secrets.token_hex(24)}Aa1') for k in ('DJANGO_SECRET_KEY', 'DB_PASSWORD', 'MSSQL_SA_PASSWORD')]"
   ```
3. Jalankan. Pertama kali butuh beberapa menit; selesai kalau `web` dan `db` berstatus `healthy`:
   ```
   docker compose up -d --build
   docker compose ps
   ```
4. Buat usaha dan akun owner (password-nya ditanyakan):
   ```
   docker compose exec web python manage.py setup_tenant --name "Nama Usaha" --username owner --pin 123456
   ```
5. Buka `https://kaffe.dearunika.my.id/login/`, lalu `https://cardkaffe.dearunika.my.id/` (harus muncul "Belum ada kartu di sini").

Paket yang sama dipakai untuk staging: pasang, coba semuanya dengan data karangan, lalu kosongkan **sebelum ada transaksi asli**
dengan `docker compose down -v` (menghapus seluruh database) dan ulangi langkah 3–4.

## 3. Backup

Service `backup` jalan sendiri tiap hari mulai jam 02:00: backup penuh, dipulihkan ke database percobaan dan diperiksa, dikompres
ke `deploy/backup/` (disimpan 7 hari), lalu disalin ke luar server (disimpan 30 hari). Lihat hasilnya:
```
docker compose logs backup
```

Kalau server mati jam 02:00, backup jalan begitu server menyala. Kalau internet putus, penyalinannya dicoba lagi tiap 10 menit.

**Wajib sebelum pilot: isi `BACKUP_REMOTE`.** Tanpa itu, backup ikut hilang kalau servernya rusak. Contoh Google Drive terenkripsi:
1. Di PC yang punya browser, pasang [rclone](https://rclone.org/downloads/), lalu jalankan `rclone config`:
   buat remote `gdrive` ([drive](https://rclone.org/drive/), scope `drive.file`), lalu remote `gdrive-enkripsi`
   ([crypt](https://rclone.org/crypt/)) yang menunjuk ke `gdrive:kaffepos-backup`.
2. Salin file yang ditunjukkan `rclone config file` ke `deploy/rclone/rclone.conf` di server.
3. Isi `BACKUP_REMOTE=gdrive-enkripsi:`, jalankan `docker compose up -d`, lalu coba (hasilnya harus `BACKUP OK`):
   ```
   docker compose exec backup bash /backup.sh
   ```

Simpan salinan `.env` dan `rclone.conf` di password manager. Tanpa `rclone.conf`, backup terenkripsi tidak bisa dibuka siapa pun.

`BACKUP_PING_URL` (boleh kosong) dipanggil setiap backup berhasil, supaya ada yang mengabari kalau backup berhenti. Bisa memakai
[Cron Monitor di Sentry](https://docs.sentry.io/product/monitors-and-alerts/monitors/crons/getting-started/http/): jadwal harian,
alamat check-in-nya diakhiri `?status=ok`.

**Setiap selesai menambah HP, staf, atau outlet, jalankan backup sekali** dengan perintah di langkah 3. Yang ditambahkan sesudah
backup terakhir tidak dikenal server setelah restore: HP-nya harus di-reset (transaksinya ikut hilang), dan transaksi staf baru ditolak.

## 4. Update versi

```
docker compose exec backup bash /backup.sh
git pull
docker compose up -d --build
```
Perubahan skema database dijalankan otomatis saat `web` menyala.

## 5. Restore

Di server baru: pasang seperti bagian 2 memakai `.env` lama (langkah 4 dilewati), taruh file backup-nya di `deploy/backup/`, lalu:
```
docker compose stop web
docker compose exec backup bash /backup.sh restore kaffepos-20270104-020000.bak.gz
docker compose up -d
docker compose exec web python manage.py request_resend
```
1. Isi database sebelum restore otomatis di-backup dulu, kalau masih terbaca.
2. `request_resend` meminta setiap HP mengirim ulang semua transaksi yang masih disimpannya (7 hari). Yang sudah ada di server
   dilewati, jadi aman diulang.
3. Tunggu semua HP sync (dashboard → Device). Transaksi sesudah backup kembali lengkap.
4. Yang tidak ikut kembali dan harus diulang di dashboard, sesudah backup itu: perubahan menu, staf, dan outlet; void oleh owner;
   koreksi stamp, blokir, dan QR kartu baru dari dashboard.
5. Member yang datanya dihapus sesudah backup itu muncul lagi. Hapus ulang; ini kewajiban UU PDP, jadi jangan dilewati.
6. Reward yang ditukar sesudah backup itu bertanda "Reward tanpa potong stamp" di halaman Transaksi. Kurangi stamp-nya lewat Koreksi stamp.

Latih bagian ini sekali di staging sebelum pilot.

## 6. Kartu member: uji dulu sebelum dibagikan

Program stamp baru jalan setelah aturannya disimpan di dashboard → **Stamp**. Sebelum itu app kasir tidak menampilkan menu member.
Uji ini di staging, di satu iPhone (Safari) dan satu Android (Chrome):
1. Daftarkan member dari app kasir, scan QR-nya pakai kamera HP, setujui, dan kartunya terbuka.
2. Tambahkan ke layar utama, lalu **buka dari ikonnya**: kartu harus langsung tampil, tanpa diminta scan lagi (PRD C-07).
3. Tutup, tunggu sehari, buka lagi dari ikon. Lalu nyalakan mode pesawat dan buka lagi: kartu terakhir tetap tampil.
4. Buat QR kartu baru dari app kasir, scan di HP lain: kartu di HP pertama harus berhenti berlaku.

Kalau langkah 2 gagal di iPhone, jangan bagikan kartu ke pelanggan dulu.

## 7. Kalau ada masalah

| Gejala | Periksa |
|---|---|
| Dashboard tidak terbuka | `docker compose ps`, lalu `docker compose logs --tail 50 web` (atau `caddy` / `cloudflared`) |
| Ada error 500 | Sentry, atau `docker compose logs web`. Isi datanya hanya ada di log server, tidak dikirim ke Sentry |
| HP selalu offline, padahal dashboard terbuka | Cloudflare mungkin mengira app itu bot. Lihat Security → Events di dashboard Cloudflare, lalu kecualikan `kaffe.dearunika.my.id/api/` |
| HP bilang transaksi ditolak server | `docker compose logs web` lalu cari `ditolak` |
| Stamp hangus atau data member lama tidak terhapus | `docker compose logs jobs` |
| Disk hampir penuh | `docker system df`, lalu `docker image prune` |
