# T27: Menu dashboard satu baris, dikelompokkan, dan menandai halaman aktif

- Kotak: B
- Fitur: Fondasi dashboard (Paket 4)
- Bergantung pada: T26

## Tujuan

Di layar lebar menu menempel di atas dalam satu baris. Di HP cukup satu tombol `Menu`. Owner langsung tahu sedang di halaman mana, dan 11 isi Kelola terbagi tiga kelompok.

## Wajib dibaca

- `docs/RENCANA-UI.md`: "Paket 4"
- `backend/dashboard/templates/dashboard/base.html`: menu yang sekarang
- `backend/dashboard/templates/dashboard/_gaya.html`: dari T26
- `backend/dashboard/urls.py` dan `backend/reports/urls.py`: nama URL
- `backend/tests/test_reports_views.py`: pemeriksaan teks `Kelola` untuk manager

## Boleh diubah

- `backend/dashboard/templates/dashboard/_menu.html` (baru)
- `backend/dashboard/templates/dashboard/base.html` (ubah)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)


File lain tidak boleh diubah.

## Kontrak

- Isi menu ada di satu file, `_menu.html`, dan dipakai dua kali di `base.html`: `nav.lebar` untuk layar 960 px ke atas, dan di dalam `details.sempit` untuk layar yang lebih sempit. CSS menampilkan salah satunya.
- Kelompok Kelola: **Katalog** (Produk, Kategori, Modifier, Opsi), **Orang** (Staf, Member, Stamp), **Toko** (Usaha, Outlet, Device, Audit log).
- Halaman aktif: `aria-current="page"` di link-nya. Kalau halamannya ada di dalam Kelola, `<summary>` Kelola memakai `aria-current="true"`.
- Halaman tambah, ubah, dan detail menandai bagian yang sama dengan daftarnya. Semua halaman `laporan…` menandai Laporan.
- Peran dan nama diambil dari `request.user`, bukan `user`. Halaman ubah staf mengirim variabel `user` berisi staf yang sedang diubah, jadi `user` di menu akan salah orang.
- Kelola hanya untuk `OWNER`. Kata `Kelola` tidak boleh ada di halaman manager.
- Tanpa login, tidak ada menu sama sekali.
- Menu dibuka dan ditutup dengan `<details>`, tanpa JavaScript.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, `urls.py`, dan `views.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T27-menu-dashboard.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/templates/dashboard/_menu.html`**: isi menu.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
new file mode 100644
index 0000000..a275a88
--- /dev/null
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -0,0 +1,31 @@
+{# Isi menu. Dipakai dua kali di base.html: sebaris di layar lebar, dan di dalam tombol Menu di HP (terbuka=True). #}
+{% with bagian=request.resolver_match.url_name|cut:"_list"|cut:"_create"|cut:"_update"|cut:"_detail" %}
+<a href="{% url 'home' %}"{% if bagian == "home" %} aria-current="page"{% endif %}>Beranda</a>
+<a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
+<a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
+{% if request.user.role == "OWNER" %}
+<details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
+  <div class="kelola">
+    <div><small>Katalog</small>
+      <a href="{% url 'produk_list' %}"{% if bagian == "produk" %} aria-current="page"{% endif %}>Produk</a>
+      <a href="{% url 'kategori_list' %}"{% if bagian == "kategori" %} aria-current="page"{% endif %}>Kategori</a>
+      <a href="{% url 'modifier_list' %}"{% if bagian == "modifier" %} aria-current="page"{% endif %}>Modifier</a>
+      <a href="{% url 'opsi_list' %}"{% if bagian == "opsi" %} aria-current="page"{% endif %}>Opsi</a>
+    </div>
+    <div><small>Orang</small>
+      <a href="{% url 'staf_list' %}"{% if bagian == "staf" %} aria-current="page"{% endif %}>Staf</a>
+      <a href="{% url 'member_list' %}"{% if bagian == "member" %} aria-current="page"{% endif %}>Member</a>
+      <a href="{% url 'stamp' %}"{% if bagian == "stamp" %} aria-current="page"{% endif %}>Stamp</a>
+    </div>
+    <div><small>Toko</small>
+      <a href="{% url 'usaha' %}"{% if bagian == "usaha" %} aria-current="page"{% endif %}>Usaha</a>
+      <a href="{% url 'outlet_list' %}"{% if bagian == "outlet" %} aria-current="page"{% endif %}>Outlet</a>
+      <a href="{% url 'device_list' %}"{% if bagian == "device" %} aria-current="page"{% endif %}>Device</a>
+      <a href="{% url 'audit' %}"{% if bagian == "audit" %} aria-current="page"{% endif %}>Audit log</a>
+    </div>
+  </div>
+</details>
+{% endif %}
+{% endwith %}
+<small class="nama">{{ request.user.display_name }}</small>
+<form method="post" action="{% url 'logout' %}">{% csrf_token %}<button>Keluar</button></form>
```

**`backend/dashboard/templates/dashboard/base.html`**: menu lama diganti header baru di luar `<main>`.

```diff
diff --git a/backend/dashboard/templates/dashboard/base.html b/backend/dashboard/templates/dashboard/base.html
index 064ae7c..9d8ed9e 100644
--- a/backend/dashboard/templates/dashboard/base.html
+++ b/backend/dashboard/templates/dashboard/base.html
@@ -8,33 +8,14 @@
   {% include "dashboard/_gaya.html" %}
 </head>
 <body>
+{% if request.user.is_authenticated %}
+<header class="atas"><div class="container">
+  <strong>Arunika Kaffe</strong>
+  <nav class="lebar" aria-label="Menu utama">{% include "dashboard/_menu.html" %}</nav>
+  <details class="sempit"><summary>Menu</summary><nav aria-label="Menu utama">{% include "dashboard/_menu.html" with terbuka=True %}</nav></details>
+</div></header>
+{% endif %}
 <main class="container">
-  {% if user.is_authenticated %}
-  <nav>
-    <ul><li><strong>Arunika Kaffe</strong></li></ul>
-    <ul>
-      <li><a href="{% url 'home' %}">Beranda</a></li>
-      <li><a href="{% url 'transaksi' %}">Transaksi</a></li>
-      <li><a href="{% url 'laporan' %}">Laporan</a></li>
-      {% if user.role == "OWNER" %}
-      <li><details class="dropdown"><summary>Kelola</summary><ul dir="rtl">
-        <li><a href="{% url 'usaha' %}">Usaha</a></li>
-        <li><a href="{% url 'outlet_list' %}">Outlet</a></li>
-        <li><a href="{% url 'kategori_list' %}">Kategori</a></li>
-        <li><a href="{% url 'produk_list' %}">Produk</a></li>
-        <li><a href="{% url 'modifier_list' %}">Modifier</a></li>
-        <li><a href="{% url 'opsi_list' %}">Opsi</a></li>
-        <li><a href="{% url 'member_list' %}">Member</a></li>
-        <li><a href="{% url 'stamp' %}">Stamp</a></li>
-        <li><a href="{% url 'staf_list' %}">Staf</a></li>
-        <li><a href="{% url 'device_list' %}">Device</a></li>
-        <li><a href="{% url 'audit' %}">Audit log</a></li>
-      </ul></details></li>
-      {% endif %}
-      <li><form method="post" action="{% url 'logout' %}">{% csrf_token %}<button class="outline">Keluar</button></form></li>
-    </ul>
-  </nav>
-  {% endif %}
   {% for message in messages %}<p role="status"><mark class="info">{{ message }}</mark></p>{% endfor %}
   {% block content %}{% endblock %}
 </main>
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: gaya menu.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 06696ba..9bb5a98 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -48,6 +48,28 @@
   div:has(> [type=checkbox]) > :is(.helptext, .errorlist) { order: 1; flex-basis: 100% }
 
   nav, nav ul { flex-wrap: wrap }
+  nav :is(a, summary, button) { padding: 12px 14px; border: 0; border-radius: 999px; background: none; color: #0f172a; font-weight: 400; line-height: 1.5; text-decoration: none }
+  nav :is(a, summary, button):hover { background: #e2e8f0; color: #0f172a }
+  nav [aria-current] { background: #e0f2fe; color: #075985 }
+
+  .atas { padding: 8px 0; background: #f1f5f9 }
+  .atas .container { display: flex; position: relative; align-items: center; justify-content: space-between; gap: 24px; min-height: 48px }
+  .atas :is(nav, details, form), .atas details > summary { margin: 0 }
+  .atas summary::after { height: 24px; transform: none }
+  .lebar { display: none }
+  .sempit > summary { padding: 12px 14px; font-weight: 600; line-height: 1.5 }
+  .sempit > nav { display: block; position: absolute; z-index: 2; inset: 100% 16px auto; padding: 12px; border: 1px solid #cbd5e1; border-radius: 16px; background: #fff }
+  .sempit nav :is(a, button, summary), .kelola a { display: block; padding: 10px 12px; border-radius: 12px }
+  .atas .nama { display: block; padding: 12px 12px 0 }
+  .kelola { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px 8px } .kelola small { display: block; padding: 4px 12px }
+  .sempit[open] > summary::before, .lebar details[open] > summary::before { position: fixed; z-index: 1; inset: 0; content: "" }
+  @media (min-width: 60rem) {
+    .atas { position: sticky; z-index: 3; top: 0 }
+    .sempit { display: none } .lebar { display: flex; flex: 1; align-items: center; justify-content: flex-start; gap: 4px; min-width: 0 }
+    .lebar details { position: relative }
+    .lebar .kelola { position: absolute; z-index: 2; top: calc(100% + 8px); left: 0; grid-template-columns: repeat(3, 1fr); width: 480px; padding: 12px; border: 1px solid #cbd5e1; border-radius: 16px; background: #fff }
+    .atas .lebar .nama { flex: 1; overflow: hidden; padding: 0; text-align: right; text-overflow: ellipsis; white-space: nowrap }
+  }
   @media (min-width: 48rem) { .container { padding-inline: 24px } }
   @media (prefers-reduced-motion: no-preference) { @view-transition { navigation: auto } }
 </style>
```

**`backend/tests/test_dashboard_tampilan.py`**: test menu.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 03d7a18..2aa4ed4 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -1,4 +1,10 @@
 """Tampilan dashboard: gaya, menu, dan tabel (docs/RENCANA-UI.md, Paket 4)."""
+import re
+
+import pytest
+from django.urls import reverse
+
+from tests.factories import make_staff
 
 
 def test_pico_dikunci_dan_selalu_terang(client, db):
@@ -7,3 +13,28 @@ def test_pico_dikunci_dan_selalu_terang(client, db):
     assert ('/pico@2.1.1/css/pico.blue.min.css" integrity="sha384-pY1aH5nN4z9hXcKYWYs2q6ehemCEbSaOocJJYvhCOLn9dDxuToTCHVNPGS4baLpI"'
             ' crossorigin="anonymous">') in html
     assert "--pico-primary: #0369a1" in html and "{#" not in html
+
+
+def menu(client, url):
+    """Bagian menu saja, tanpa isi halaman."""
+    return client.get(url).content.decode().split("<main")[0]
+
+
+@pytest.mark.parametrize("halaman, label", [
+    ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"),
+    ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
+    ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
+    ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
+def test_menu_menandai_halaman_yang_dibuka(owner_client, halaman, label):
+    html = menu(owner_client, reverse(halaman))
+    # Menu ada dua: sebaris untuk layar lebar, dan di dalam tombol Menu untuk HP
+    assert re.findall(r'aria-current="page">([^<]+)</a>', html) == [label, label]
+    kelola = label not in ("Beranda", "Transaksi", "Laporan")
+    assert html.count('<summary aria-current="true">Kelola</summary>') == (2 if kelola else 0)
+
+
+def test_menu_tetap_milik_owner_saat_mengubah_kasir(owner_client, tctx, outlet):
+    kasir = make_staff(tctx, outlet, "Andi")
+    html = menu(owner_client, reverse("staf_update", args=[kasir.pk]))
+    assert html.count(">Kelola</summary>") == 2
+    assert html.count('<small class="nama">Pak Owner</small>') == 2 and "Andi" not in html
```


## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Owner membuka `/produk/baru/` | `Produk` dan `Kelola` ditandai aktif |
| Owner membuka `/laporan/produk/` | Hanya `Laporan` yang aktif, bukan `Produk` |
| Owner mengubah staf berperan Kasir | Kelola tetap ada, dan nama di menu tetap nama owner |
| Manager membuka `/` | Tidak ada `Kelola` |
| Manager membuka `/produk/` langsung (salah) | Tetap ditolak seperti sebelumnya; menu hanya menyembunyikan |
| Belum login (salah) | Halaman masuk tanpa menu |

## Kriteria selesai

- [ ] Ke-16 kasus `test_menu_menandai_halaman_yang_dibuka` lulus.
- [ ] Test `test_menu_tetap_milik_owner_saat_mengubah_kasir` lulus.
- [ ] Ke-11 halaman Kelola ada di `_menu.html`, dalam tiga kelompok.
- [ ] Tidak ada `user.` tanpa awalan `request.` di `_menu.html` dan `base.html`.
- [ ] Tidak ada test lama yang berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_dashboard_auth.py tests/test_dashboard_staff_device.py tests/test_reports_views.py tests/test_isolation.py)
grep -c "_list' %}\|'stamp' %}\|'usaha' %}\|'audit' %}" backend/dashboard/templates/dashboard/_menu.html
grep -nE "(^|[^.])user\." backend/dashboard/templates/dashboard/_menu.html backend/dashboard/templates/dashboard/base.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `52 passed`, lalu `11`, lalu hanya `test_dashboard_tampilan.py` dengan 31 baris tambahan, lalu hanya empat file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test lama gagal. Test lama tidak boleh diubah.
