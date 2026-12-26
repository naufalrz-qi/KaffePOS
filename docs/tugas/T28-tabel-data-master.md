# T28: Daftar Kelola tidak melebar dari layar HP dan angkanya rata kanan

- Kotak: B
- Fitur: Fondasi dashboard (Paket 4)
- Bergantung pada: T27

## Tujuan

Di HP, daftar Produk, Staf, Device, dan daftar Kelola lain digulir di dalam tabelnya, bukan menggeser seluruh halaman. Harga tampil dengan titik ribuan dan rata kanan.

## Wajib dibaca

- `backend/dashboard/templates/dashboard/list.html` dan `backend/dashboard/templates/dashboard/device_list.html`
- `backend/dashboard/crud.py`: `display` dan `List.get_context_data`
- `backend/reports/templatetags/rupiah.py`: filter `rupiah`
- `backend/tests/test_transaksi.py` baris 23: menghitung teks persis `<td><a href=`

## Boleh diubah

- `backend/dashboard/crud.py` (ubah)
- `backend/dashboard/templates/dashboard/list.html` (ubah)
- `backend/dashboard/templates/dashboard/device_list.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)


File lain tidak boleh diubah.

## Kontrak

- Di `crud.py`, `headers` berisi pasangan `(nama kolom, angka)`, dan tiap sel berisi `(isi, angka)`. `angka` bernilai `True` kalau field-nya `IntegerField`. `list.html` satu-satunya pemakainya.
- Kolom angka memakai `class="angka"` di `<th>` dan `<td>`, dan isinya lewat filter `rupiah`: `1250000` menjadi `1.250.000`.
- Setiap tabel dibungkus persis `<div class="overflow-auto"><table>`.
- Sel dan link lain tidak berubah.
- Hak akses (`OwnerRequired`) dan urutan data tidak berubah.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, `urls.py`, dan `views.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T28-tabel-data-master.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/crud.py`**: tiap kolom membawa tanda angka.

```diff
diff --git a/backend/dashboard/crud.py b/backend/dashboard/crud.py
index fe495c1..3ae1d23 100644
--- a/backend/dashboard/crud.py
+++ b/backend/dashboard/crud.py
@@ -1,6 +1,6 @@
 """Halaman daftar/tambah/ubah generik untuk data master. Semua query lewat manager ber-tenant,
 jadi objek usaha lain otomatis 404 dan tidak muncul di pilihan form."""
-from django.db.models import BinaryField
+from django.db.models import BinaryField, IntegerField
 from django.forms import ModelForm, modelform_factory
 from django.urls import path, reverse_lazy
 from django.views.generic import CreateView, ListView, UpdateView
@@ -34,10 +34,12 @@ def crud(model_cls, form_fields, columns, prefix, title, manager="objects", form
 
         def get_context_data(self, **kwargs):
             ctx = super().get_context_data(**kwargs)
+            fields = [model_cls._meta.get_field(c) for c in columns]
+            numeric = [isinstance(f, IntegerField) for f in fields]  # rata kanan di tabel
             ctx.update(
                 title=title, prefix=prefix,
-                headers=[model_cls._meta.get_field(c).verbose_name for c in columns],
-                rows=[(o.pk, [display(o, c) for c in columns]) for o in ctx["object_list"]],
+                headers=[(f.verbose_name, n) for f, n in zip(fields, numeric)],
+                rows=[(o.pk, [(display(o, c), n) for c, n in zip(columns, numeric)]) for o in ctx["object_list"]],
             )
             return ctx
 
```

**`backend/dashboard/templates/dashboard/list.html`**: tabel dibungkus, kolom angka rata kanan.

```diff
diff --git a/backend/dashboard/templates/dashboard/list.html b/backend/dashboard/templates/dashboard/list.html
index 7f854e3..4a1367d 100644
--- a/backend/dashboard/templates/dashboard/list.html
+++ b/backend/dashboard/templates/dashboard/list.html
@@ -1,15 +1,15 @@
-{% extends "dashboard/base.html" %}
+{% extends "dashboard/base.html" %}{% load rupiah %}
 {% block content %}
 <h2>{{ title }}</h2>
 <p><a href="{% url prefix|add:'_create' %}" role="button">Tambah</a></p>
-<table>
-  <thead><tr>{% for h in headers %}<th>{{ h|capfirst }}</th>{% endfor %}<th></th></tr></thead>
+<div class="overflow-auto"><table>
+  <thead><tr>{% for h, angka in headers %}<th{% if angka %} class="angka"{% endif %}>{{ h|capfirst }}</th>{% endfor %}<th></th></tr></thead>
   <tbody>
   {% for pk, cells in rows %}
-    <tr>{% for c in cells %}<td>{{ c }}</td>{% endfor %}<td><a href="{% url prefix|add:'_update' pk %}">Ubah</a></td></tr>
+    <tr>{% for c, angka in cells %}{% if angka %}<td class="angka">{{ c|rupiah }}</td>{% else %}<td>{{ c }}</td>{% endif %}{% endfor %}<td><a href="{% url prefix|add:'_update' pk %}">Ubah</a></td></tr>
   {% empty %}
     <tr><td colspan="99">Belum ada data.</td></tr>
   {% endfor %}
   </tbody>
-</table>
+</table></div>
 {% endblock %}
```

**`backend/dashboard/templates/dashboard/device_list.html`**: tabel dibungkus, `Data menunggu` rata kanan.

```diff
diff --git a/backend/dashboard/templates/dashboard/device_list.html b/backend/dashboard/templates/dashboard/device_list.html
index 67f691c..aada933 100644
--- a/backend/dashboard/templates/dashboard/device_list.html
+++ b/backend/dashboard/templates/dashboard/device_list.html
@@ -2,8 +2,8 @@
 {% block content %}
 <h2>Device</h2>
 <p><a href="{% url 'device_create' %}" role="button">Tambah device</a></p>
-<table>
-  <thead><tr><th>No</th><th>Nama</th><th>Outlet</th><th>Status</th><th>Sync terakhir</th><th>Data menunggu (saat sync terakhir)</th><th>Versi app</th></tr></thead>
+<div class="overflow-auto"><table>
+  <thead><tr><th>No</th><th>Nama</th><th>Outlet</th><th>Status</th><th>Sync terakhir</th><th class="angka">Data menunggu (saat sync terakhir)</th><th>Versi app</th></tr></thead>
   <tbody>
   {% for d in object_list %}
     <tr>
@@ -12,12 +12,12 @@
       <td>{{ d.outlet.code }}</td>
       <td>{% if d.revoked_at %}Dicabut{% elif d.activated_at %}Aktif{% else %}Belum aktif{% endif %}</td>
       <td>{{ d.last_sync_at|date:"d M H:i"|default:"-" }}</td>
-      <td>{{ d.pending_count }}</td>
+      <td class="angka">{{ d.pending_count }}</td>
       <td>{{ d.app_version|default:"-" }}</td>
     </tr>
   {% empty %}
     <tr><td colspan="7">Belum ada device.</td></tr>
   {% endfor %}
   </tbody>
-</table>
+</table></div>
 {% endblock %}
```

**`backend/tests/test_dashboard_tampilan.py`**: test tabel. `kolom_angka` dipakai lagi di T29 dan T30.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 2aa4ed4..4471df6 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -4,6 +4,8 @@ import re
 import pytest
 from django.urls import reverse
 
+from catalog.models import Category, Product
+from core.models import Device
 from tests.factories import make_staff
 
 
@@ -38,3 +40,32 @@ def test_menu_tetap_milik_owner_saat_mengubah_kasir(owner_client, tctx, outlet):
     html = menu(owner_client, reverse("staf_update", args=[kasir.pk]))
     assert html.count(">Kelola</summary>") == 2
     assert html.count('<small class="nama">Pak Owner</small>') == 2 and "Andi" not in html
+
+
+def kolom_angka(html):
+    """Judul kolom yang rata kanan. Sekaligus memastikan tiap tabel bisa digulir dan isinya sejajar dengan judulnya."""
+    assert html.count("<table") == html.count('<div class="overflow-auto"><table>') > 0
+    judul_angka = set()
+    for tabel in re.findall(r"<table>.*?</table>", html, re.S):
+        judul = re.findall(r"<th( [^>]*)?>(.*?)</th>", tabel)
+        for baris in re.findall(r"<tr>\s*<td.*?</tr>", tabel, re.S):
+            sel = re.findall(r"<td( [^>]*)?>", baris)
+            if "colspan" not in baris:
+                assert [a for a, _ in judul] == sel, baris
+            elif len(sel) == 2:  # baris jumlah di bawah tabel
+                assert sel[1] == ' class="angka"', baris
+        judul_angka |= {isi for atribut, isi in judul if atribut == ' class="angka"'}
+    return judul_angka
+
+
+@pytest.mark.parametrize("halaman, angka", [
+    ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
+    ("device_list", {"Data menunggu (saat sync terakhir)"})])
+def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halaman, angka):
+    kopi = Category.objects.create(name="Kopi", sort=1000)
+    Product.objects.create(category=kopi, name="Biji Kopi 1 kg", price=1250000)
+    Device.objects.create(outlet=outlet, name="HP Kasir 1")
+    html = owner_client.get(reverse(halaman)).content.decode()
+    assert kolom_angka(html) == angka
+    if halaman == "produk_list":
+        assert '<td class="angka">1.250.000</td>' in html
```


## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Produk seharga 1250000 | `1.250.000`, rata kanan |
| Kategori dengan urutan 1000 | Kolom `Urutan` rata kanan |
| Daftar Outlet dan Staf | Tidak ada kolom rata kanan |
| Kolom angka di judul tetapi tidak di isi (salah) | `kolom_angka` gagal dan mencetak barisnya |

## Kriteria selesai

- [ ] Kelima kasus `test_daftar_bisa_digulir_dan_angkanya_rata_kanan` lulus.
- [ ] Tidak ada `<table>` tanpa pembungkus di `list.html` dan `device_list.html`.
- [ ] Tidak ada test lama yang berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_dashboard_crud.py tests/test_dashboard_staff_device.py tests/test_images.py tests/test_transaksi.py)
grep -c '<div class="overflow-auto"><table>' backend/dashboard/templates/dashboard/list.html backend/dashboard/templates/dashboard/device_list.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `47 passed`, lalu dua baris berakhiran `:1`, lalu hanya `test_dashboard_tampilan.py` dengan 31 baris tambahan, lalu hanya empat file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test lama gagal. Test lama tidak boleh diubah.
