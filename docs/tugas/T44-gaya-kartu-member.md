# T44: Halaman kartu member memakai latar netral, dengan jarak dan sudut yang seragam

- Kotak: A
- Fitur: Kartu member (Paket 6)
- Bergantung pada: -

## Tujuan

Pelanggan melihat kartu dengan warna usaha di atas latar abu netral, sama dengan app kasir dan dashboard. Isi halamannya tidak berubah.

## Wajib dibaca

- `docs/RENCANA-UI.md`: bagian 2 dan "Paket 6"
- `backend/card/templates/card/base.html`: blok `<style>`
- `backend/card/templates/card/kartu.html` dan `backend/card/templates/card/riwayat.html`: atribut `style="…"`
- `backend/card/templates/card/aktivasi.html`: `<details>` di dalam `.box`

## Boleh diubah

- `backend/card/templates/card/base.html` (ubah)
- `backend/card/templates/card/kartu.html` (ubah)
- `backend/card/templates/card/riwayat.html` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Warna: latar `#f1f5f9`, teks `#0f172a`, teks redup `#475569`, garis `#cbd5e1`, tombol hapus `#991b1b`, garis fokus `#0369a1`. Warna kartu dan tombol utama tetap warna usaha (`--brand`).
- Ukuran huruf: 14 keterangan, 16 isi, 20 judul dan tombol utama. Jarak kelipatan 4. Radius 16 untuk kartu dan kotak, 12 untuk isinya dan tombol.
- Tombol setinggi 56 px. Tautan di bawah dan baris `<summary>` setinggi 48 px.
- QR tidak lebih kecil dari sebelumnya, dan tetap paling lebar 260 px.
- Kata panjang tanpa spasi (nama usaha, kontak, nama menu, outlet) turun baris dan tidak melebarkan halaman. Kode member tidak pernah terpotong.
- `<li class="on">` dan `--ink` tetap ada.

Aturan proyek yang berlaku:

- Semua CSS tetap ditulis di dalam halaman. Service worker hanya menyimpan alamat `/k/…`, jadi file CSS terpisah hilang saat offline. Tidak ada JavaScript dan paket baru.
- Teks privasi dan persetujuan (`_privasi.html`, `aktivasi.html`, `loyalty/terms.py`) tidak berubah. Kalau berubah, `VERSION` di `loyalty/terms.py` harus naik.
- Teks lain ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T44-gaya-kartu-member.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/card/templates/card/base.html`**: warna, ukuran huruf, jarak, dan radius.

```diff
diff --git a/backend/card/templates/card/base.html b/backend/card/templates/card/base.html
index dac0e6d..a2cac45 100644
--- a/backend/card/templates/card/base.html
+++ b/backend/card/templates/card/base.html
@@ -11,33 +11,34 @@
   <style>
     :root { --brand: {{ tenant.primary_color|default:"#6f4e37" }}; --ink: {{ ink }}; color-scheme: light }
     * { box-sizing: border-box }
-    body { margin: 0; background: #faf6f0; color: #2b211c; font: 17px/1.5 system-ui, sans-serif;
+    body { margin: 0; background: #f1f5f9; color: #0f172a; overflow-wrap: anywhere; font: 16px/1.5 system-ui, sans-serif;
            padding: max(16px, env(safe-area-inset-top)) 16px max(24px, env(safe-area-inset-bottom)) }
     main { max-width: 420px; margin: auto }
-    h1 { font-size: 1.4rem; line-height: 1.25; margin: 0 0 .5rem } h2 { font-size: 1.05rem; margin: 1.5rem 0 .25rem }
+    h1 { font-size: 1.25rem; line-height: 1.25; margin: 0 0 8px } h2 { font-size: 1rem; margin: 24px 0 4px }
     a { color: inherit }
-    .brand { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; font-weight: 650 }
+    .brand { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; font-weight: 600 }
     .brand img { max-height: 44px; max-width: 120px }
-    .card { background: var(--brand); color: var(--ink); border-radius: 22px; padding: 20px; margin-bottom: 16px }
+    .card { background: var(--brand); color: var(--ink); border-radius: 16px; padding: 16px; margin-bottom: 16px } .card p { margin: 12px 0 0 }
     .who { display: flex; justify-content: space-between; align-items: baseline; gap: 12px }
-    .who strong { font-size: 1.25rem; overflow-wrap: anywhere }
-    .code { font-family: ui-monospace, monospace; letter-spacing: .12em }
-    .qr { background: #fff; border-radius: 14px; margin: 14px 0; padding: 10px; text-align: center }
+    .who strong { font-size: 1.25rem }
+    .code { font-family: ui-monospace, monospace; letter-spacing: .12em; white-space: nowrap }
+    .qr { background: #fff; border-radius: 12px; margin: 12px 0; padding: 12px; text-align: center }
     .qr svg { width: 100%; max-width: 260px; height: auto; display: block; margin: auto }
-    .slots { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; list-style: none; margin: 12px 0; padding: 0 }
+    .slots { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; list-style: none; margin: 12px 0; padding: 0 }
     .slots li { aspect-ratio: 1; border: 2px dashed currentColor; border-radius: 50%; opacity: .45 }
     .slots li.on { background: var(--ink); border-style: solid; opacity: 1; display: grid; place-items: center }
     .slots li.on::after { content: ""; width: 34%; height: 58%; background: var(--brand); border-radius: 50%; rotate: 28deg }
-    .ready { background: #fff; color: #2b211c; border-radius: 14px; padding: 12px 14px; margin: 14px 0 0 }
+    .ready { background: #fff; color: #0f172a; border-radius: 12px; padding: 12px 16px }
     .box { background: #fff; border-radius: 16px; padding: 16px; margin-bottom: 16px }
     .box > :first-child { margin-top: 0 } .box > :last-child { margin-bottom: 0 }
-    .rows { list-style: none; padding: 0 } .rows li { display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; border-bottom: 1px solid #eee4d8 }
-    .rows b { white-space: nowrap } small, .muted { color: #6d5d53; font-size: .875rem } .card small { color: inherit; opacity: .85 }
-    label { display: flex; gap: 10px; margin: 16px 0 } input[type=checkbox] { width: 24px; height: 24px; flex: none; accent-color: var(--brand) }
-    button, .button { display: block; width: 100%; min-height: 50px; padding: 12px; border: 0; border-radius: 14px; background: var(--brand); color: var(--ink); font: 650 1.05rem system-ui, sans-serif; text-align: center; text-decoration: none; cursor: pointer }
-    .plain { background: none; color: #6d5d53; font-weight: 400; text-decoration: underline } .danger { background: #b3261e; color: #fff }
-    :focus-visible { outline: 3px solid #1a73e8; outline-offset: 2px }
-    nav { display: flex; flex-wrap: wrap; gap: 4px 20px; margin-top: 16px } nav a { padding: 10px 0 }
+    .rows { list-style: none; margin: 0; padding: 0 } .rows li { display: flex; justify-content: space-between; gap: 12px; padding: 12px 0 } .rows li + li { border-top: 1px solid #cbd5e1 }
+    .rows b { white-space: nowrap; font-variant-numeric: tabular-nums } small, .muted { color: #475569; font-size: .875rem } .card small { color: inherit }
+    summary { padding: 12px 0; font-weight: 600; cursor: pointer }
+    label { display: flex; gap: 12px; margin: 16px 0 } input[type=checkbox] { width: 24px; height: 24px; flex: none; accent-color: var(--brand) }
+    button, .button { display: block; width: 100%; min-height: 56px; padding: 12px; border: 0; border-radius: 12px; background: var(--brand); color: var(--ink); font: 600 1.25rem system-ui, sans-serif; text-align: center; text-decoration: none; cursor: pointer }
+    .plain { background: none; color: #475569; font-size: 1rem; font-weight: 400; text-decoration: underline } .danger { background: #991b1b; color: #fff }
+    :focus-visible { outline: 3px solid #0369a1; outline-offset: 2px }
+    nav { display: flex; flex-wrap: wrap; gap: 4px 20px; margin-top: 16px } nav a { padding: 12px 0 }
     @media (display-mode: standalone) { .install { display: none } }
   </style>
 </head>
```

**`backend/card/templates/card/kartu.html`**: dua `style` di paragraf diganti aturan `.card p`.

```diff
diff --git a/backend/card/templates/card/kartu.html b/backend/card/templates/card/kartu.html
index 588af81..b29fdbc 100644
--- a/backend/card/templates/card/kartu.html
+++ b/backend/card/templates/card/kartu.html
@@ -11,11 +11,11 @@
   {% if member.is_blocked %}<p class="ready">Kartu ini sedang diblokir. Tanyakan ke kasir.</p>
   {% elif per %}
   {% if rewards %}<p class="ready"><strong>{{ rewards }} menu gratis siap ditukar!</strong><br>Bilang ke kasir sebelum bayar. Pilihannya: {% for p in choices %}{{ p.name }}{% if not forloop.last %}, {% endif %}{% endfor %}.</p>{% endif %}
-  <p style="margin:14px 0 0"><strong>{{ filled }} dari {{ per }} stamp</strong><br>{{ left }} stamp lagi untuk 1 menu gratis{% if rewards %} berikutnya{% endif %}</p>
+  <p><strong>{{ filled }} dari {{ per }} stamp</strong><br>{{ left }} stamp lagi untuk 1 menu gratis{% if rewards %} berikutnya{% endif %}</p>
   <ul class="slots" aria-hidden="true">{% for on in slots %}<li{% if on %} class="on"{% endif %}></li>{% endfor %}</ul>
   {% endif %}
   {% if member.stamp_balance < 0 %}<p class="ready">Saldo kamu {{ member.stamp_balance }} stamp karena ada transaksi yang dibatalkan.</p>{% endif %}
-  {% if expires %}<p style="margin:12px 0 0"><small>Stamp hangus {{ expires|date:"j F Y" }} kalau tidak ada transaksi sampai tanggal itu.</small></p>{% endif %}
+  {% if expires %}<p><small>Stamp hangus {{ expires|date:"j F Y" }} kalau tidak ada transaksi sampai tanggal itu.</small></p>{% endif %}
 </div>
 <p class="muted">Tunjukkan QR ini ke kasir setiap beli. Diperbarui {{ now|date:"j M, H:i" }} WIB.</p>
 <div class="box install">
```

**`backend/card/templates/card/riwayat.html`**: `style` di daftar diganti aturan `.rows`.

```diff
diff --git a/backend/card/templates/card/riwayat.html b/backend/card/templates/card/riwayat.html
index ab0b205..e67e9f6 100644
--- a/backend/card/templates/card/riwayat.html
+++ b/backend/card/templates/card/riwayat.html
@@ -1,7 +1,7 @@
 {% extends "card/base.html" %}
 {% block content %}
 <h1>Riwayat stamp</h1>
-<div class="box"><ul class="rows" style="margin:0">
+<div class="box"><ul class="rows">
 {% for e in entries %}<li><span>{{ e.get_kind_display }}<br><small>{{ e.business_date|date:"j M Y" }}{% if e.outlet %} · {{ e.outlet.name }}{% endif %}</small></span><b>{% if e.qty > 0 %}+{% endif %}{{ e.qty }}</b></li>
 {% empty %}<li>Belum ada stamp.</li>{% endfor %}
 </ul></div>
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Kartu di layar 320 px | QR 232 px (sebelumnya 228 px), halaman tidak melebar |
| Username 30 huruf tanpa spasi | Turun baris, kode member tetap terlihat |
| Nama usaha 120 huruf tanpa spasi di layar 320 px | Turun baris, halaman tetap 320 px (sebelumnya melebar) |
| Riwayat dengan 1 baris | Tanpa garis di bawah baris terakhir |
| Alamat kartu palsu, `/k/x/` (salah) | Status 410 dengan pesan `Kartu ini sudah tidak berlaku`, memakai gaya yang sama |

## Kriteria selesai

- [ ] Tidak ada lagi `#faf6f0`, `#2b211c`, dan `#6d5d53` di `base.html`.
- [ ] Tidak ada atribut `style="…"` di `kartu.html` dan `riwayat.html`.
- [ ] Semua test lama lulus dan tidak ada yang berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_card.py)
grep -c "faf6f0\|2b211c\|6d5d53" backend/card/templates/card/base.html
cat backend/card/templates/card/kartu.html backend/card/templates/card/riwayat.html | grep -c 'style="'
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `10 passed`, lalu dua kali `0`, lalu tidak ada file test yang berubah, lalu hanya tiga file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
