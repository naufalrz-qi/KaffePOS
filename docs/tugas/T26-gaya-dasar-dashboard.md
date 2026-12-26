# T26: Dashboard memakai warna dan huruf yang sama dengan app kasir

- Kotak: B
- Fitur: Fondasi dashboard (Paket 4)
- Bergantung pada: T24

## Tujuan

Owner dan manager melihat dashboard yang bersih: latar abu muda, kartu putih, satu warna biru, dan form yang tidak selebar layar. Warnanya selalu terang, tidak ikut mode gelap HP atau PC.

## Wajib dibaca

- `docs/RENCANA-UI.md`: bagian 2 dan "Paket 4"
- `backend/dashboard/templates/dashboard/base.html` dan `backend/dashboard/templates/dashboard/login.html`
- `backend/dashboard/templates/dashboard/form.html`: letak label, checkbox, dan tombol. File ini tidak diubah

## Boleh diubah

- `backend/dashboard/templates/dashboard/_gaya.html` (baru)
- `backend/dashboard/templates/dashboard/base.html` (ubah)
- `backend/dashboard/templates/dashboard/login.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (baru)


File lain tidak boleh diubah.

## Kontrak

- Pico dikunci ke versi 2.1.1 lengkap dengan `integrity` dan `crossorigin="anonymous"`. Nilai `integrity` disalin persis dari diff; satu huruf saja salah membuat browser menolak file itu.
- `<html lang="id" data-theme="light">`.
- Gaya sendiri ada di `_gaya.html` sebagai `<style>` di halaman, karena server produksi belum menyajikan file statis.
- Lencana `<mark>`: kuning untuk peringatan (bawaan), `class="info"` biru, `class="bahaya"` merah.
- Menu belum berubah di kartu ini. Menu baru ada di T27.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, `urls.py`, dan `views.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T26-gaya-dasar-dashboard.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/templates/dashboard/_gaya.html`**: semua warna, ukuran, dan bentuk dashboard.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
new file mode 100644
index 0000000..06696ba
--- /dev/null
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -0,0 +1,53 @@
+{# Gaya dashboard, menimpa Pico (docs/RENCANA-UI.md bagian 2). Ditulis di halaman karena server produksi belum menyajikan file statis. #}
+<style>
+  :root[data-theme=light] {
+    --pico-font-size: 100%; --pico-border-radius: 12px;
+    --pico-background-color: #f1f5f9; --pico-color: #0f172a; --pico-muted-color: #475569; --pico-muted-border-color: #cbd5e1;
+    --pico-h2-color: #0f172a; --pico-h3-color: #0f172a; --pico-h4-color: #0f172a;
+    --pico-primary: #0369a1; --pico-primary-background: #0369a1; --pico-primary-hover: #075985; --pico-primary-hover-background: #075985;
+    --pico-primary-underline: #0369a180; --pico-primary-focus: transparent;
+    --pico-secondary-background: #fff; --pico-secondary-border: #64748b; --pico-secondary-inverse: #0f172a;
+    --pico-secondary-hover-background: #e2e8f0; --pico-secondary-hover-border: #64748b; --pico-secondary-focus: transparent;
+    --pico-form-element-background-color: #fff; --pico-form-element-border-color: #64748b; --pico-form-element-color: #0f172a;
+    --pico-card-background-color: #fff; --pico-card-box-shadow: none;
+    --pico-mark-background-color: #fef3c7; --pico-mark-color: #78350f; --pico-progress-background-color: #e2e8f0;
+    --pico-accordion-open-summary-color: #0f172a; --pico-accordion-active-summary-color: #0f172a;
+  }
+  body { font-variant-numeric: tabular-nums; overflow-wrap: break-word }
+  h2, h3 { --pico-font-size: 1.75rem; --pico-font-weight: 600 } h4 { --pico-font-weight: 600 } h2 { --pico-typography-spacing-top: 0 }
+  small { color: #475569; font-size: .875rem }
+  .container { max-width: 1168px; padding-inline: 16px }
+  svg { max-width: 100%; height: auto }
+  :is(a, button, summary, [type=checkbox]):focus-visible { outline: 3px solid #0369a1; outline-offset: 2px }
+
+  article, .overflow-auto { margin-bottom: 24px; border-radius: 16px; background: #fff }
+  article { padding: 24px }
+  article > :last-child, article form > :last-child { margin-bottom: 0 }
+
+  .overflow-auto { padding: 4px 8px }
+  table { margin: 0 }
+  td, th { padding: 12px; background: none }
+  thead th, tfoot td { --pico-border-width: 1px; --pico-font-weight: 400 }
+  thead th { --pico-color: #475569; font-size: .875rem }
+  tbody tr:last-child > * { border-bottom: 0 }
+  .angka { text-align: right; white-space: nowrap }
+
+  mark { display: inline-block; padding: 2px 10px; border-radius: 12px }
+  mark.info { background: #e0f2fe; color: #075985 } mark.bahaya { background: #fee2e2; color: #991b1b }
+  td mark { font-size: .875rem }
+
+  form[method=post] { max-width: 640px }
+  button[type=submit], details summary[role=button] { width: fit-content } form { margin-bottom: 16px } .grid > form { margin-bottom: 0 }
+  [role=search] > [type=search] { border-radius: 999px 0 0 999px !important }
+  .helptext { margin-bottom: 6px; color: #475569; font-size: .875rem }
+  .errorlist { margin-bottom: 6px; padding: 0; color: #991b1b } .errorlist li { color: inherit; list-style: none }
+  [type=checkbox] { flex: none; width: 24px; height: 24px; margin: 0; border-radius: 6px }
+  label:has(> [type=checkbox]), form div:has(> [type=checkbox]) { display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; margin-bottom: 8px }
+  label:has(> [type=checkbox]) { min-height: 48px; margin: 0 }
+  div > [type=checkbox] { order: -1 } div:has(> [type=checkbox]) > label { flex: 1; margin: 0; padding: 12px 0 }
+  div:has(> [type=checkbox]) > :is(.helptext, .errorlist) { order: 1; flex-basis: 100% }
+
+  nav, nav ul { flex-wrap: wrap }
+  @media (min-width: 48rem) { .container { padding-inline: 24px } }
+  @media (prefers-reduced-motion: no-preference) { @view-transition { navigation: auto } }
+</style>
```

**`backend/dashboard/templates/dashboard/base.html`**: Pico dikunci, tema terang, dan pesan berhasil memakai lencana biru.

```diff
diff --git a/backend/dashboard/templates/dashboard/base.html b/backend/dashboard/templates/dashboard/base.html
index 9cb8824..064ae7c 100644
--- a/backend/dashboard/templates/dashboard/base.html
+++ b/backend/dashboard/templates/dashboard/base.html
@@ -1,11 +1,11 @@
 <!doctype html>
-<html lang="id">
+<html lang="id" data-theme="light">
 <head>
   <meta charset="utf-8">
   <meta name="viewport" content="width=device-width, initial-scale=1">
   <title>{% block title %}Arunika Kaffe{% endblock %}</title>
-  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.blue.min.css">
-  <style>nav, nav > ul { flex-wrap: wrap }</style>  {# menu tidak keluar layar di HP #}
+  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@picocss/pico@2.1.1/css/pico.blue.min.css" integrity="sha384-pY1aH5nN4z9hXcKYWYs2q6ehemCEbSaOocJJYvhCOLn9dDxuToTCHVNPGS4baLpI" crossorigin="anonymous">
+  {% include "dashboard/_gaya.html" %}
 </head>
 <body>
 <main class="container">
@@ -35,7 +35,7 @@
     </ul>
   </nav>
   {% endif %}
-  {% for message in messages %}<p role="status"><mark>{{ message }}</mark></p>{% endfor %}
+  {% for message in messages %}<p role="status"><mark class="info">{{ message }}</mark></p>{% endfor %}
   {% block content %}{% endblock %}
 </main>
 </body>
```

**`backend/dashboard/templates/dashboard/login.html`**: nama toko di atas judul, dan tombol Masuk selebar kartunya.

```diff
diff --git a/backend/dashboard/templates/dashboard/login.html b/backend/dashboard/templates/dashboard/login.html
index d5e50b6..ab712cf 100644
--- a/backend/dashboard/templates/dashboard/login.html
+++ b/backend/dashboard/templates/dashboard/login.html
@@ -1,10 +1,11 @@
 {% extends "dashboard/base.html" %}
 {% block content %}
 <article style="max-width: 420px; margin: 4rem auto">
+  <p><strong>Arunika Kaffe</strong></p>
   <h2>Masuk</h2>
   <form method="post">{% csrf_token %}
     {{ form.as_div }}
-    <button type="submit">Masuk</button>
+    <button type="submit" style="width: 100%">Masuk</button>
   </form>
 </article>
 {% endblock %}
```

**`backend/tests/test_dashboard_tampilan.py`**: test baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
new file mode 100644
index 0000000..03d7a18
--- /dev/null
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -0,0 +1,9 @@
+"""Tampilan dashboard: gaya, menu, dan tabel (docs/RENCANA-UI.md, Paket 4)."""
+
+
+def test_pico_dikunci_dan_selalu_terang(client, db):
+    html = client.get("/login/").content.decode()
+    assert '<html lang="id" data-theme="light">' in html
+    assert ('/pico@2.1.1/css/pico.blue.min.css" integrity="sha384-pY1aH5nN4z9hXcKYWYs2q6ehemCEbSaOocJJYvhCOLn9dDxuToTCHVNPGS4baLpI"'
+            ' crossorigin="anonymous">') in html
+    assert "--pico-primary: #0369a1" in html and "{#" not in html
```


## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Halaman `/login/` di PC bermode gelap | Tetap terang |
| Login dengan sandi yang salah (salah) | Pesan error merah di atas kolom, username tetap terisi |
| Form Outlet di layar lebar | Kolom paling lebar 640 px, kotak centang di samping labelnya |
| Form dengan kolom wajib kosong (salah) | `Bidang ini tidak boleh kosong.` merah di atas kolomnya |

## Kriteria selesai

- [ ] Test `test_pico_dikunci_dan_selalu_terang` lulus.
- [ ] `pico@2/` tidak ada lagi di `base.html`.
- [ ] Tidak ada test lama yang berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_dashboard_auth.py tests/test_dashboard_crud.py tests/test_reports_views.py)
grep -c "pico@2/" backend/dashboard/templates/dashboard/base.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `29 passed`, lalu `0`, lalu hanya empat file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test lama gagal. Test lama tidak boleh diubah.
