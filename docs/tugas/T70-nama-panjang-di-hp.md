# T70: Nama yang panjang tidak mendorong angka stok keluar layar HP

- Kotak: A
- Fitur: Gudang (Paket 8)
- Bergantung pada: T69

## Tujuan

Kolom nama di tabel stok punya batas lebar, jadi nama yang sangat panjang dipecah ke baris berikutnya dan angka pertamanya tetap terlihat tanpa digeser. Tombol pilihan menu juga dipecah (saran B3 Gerbang T67).

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Catatan, saran B3
- `backend/dashboard/templates/dashboard/_gaya.html`: bagian tabel dan `.pilihan`

## Boleh diubah

- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/stock/templates/stock/bahan_list.html` (ubah)
- `backend/stock/templates/stock/botol_list.html` (ubah)
- `backend/stock/templates/stock/resep_list.html` (ubah)
- `backend/stock/templates/stock/catatan.html` (ubah)
- `backend/stock/templates/stock/racik_list.html` (ubah)
- `backend/stock/templates/stock/racik_form.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `.barang` memecah nama di mana saja kalau tidak muat, dengan lebar minimal 8,5rem supaya nama biasa tidak terpotong di tengah kata.
- Judul kolom (`th`) dan isinya (`td`) memakai kelas yang sama.
- Isi halaman, urutan kolom, dan teksnya tidak berubah.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T70-nama-panjang-di-hp.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/templates/dashboard/_gaya.html`**: kelas `barang`, dan `.pilihan` yang memecah kata panjang.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index d3e6dc9..51238f1 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -43,12 +43,12 @@
 
   .struk { max-width: 480px } .struk td { overflow-wrap: anywhere } .struk .total td { padding-top: 16px; font-size: 1.25rem; font-weight: 600 }
   .isian { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 0 12px } .isian > label { flex: 1 1 140px; min-width: 0; margin: 0 } .isian > label:has(> [type=search]) { flex-basis: 175px } .isian > label:has(> [type=checkbox]) { flex-wrap: nowrap; margin-bottom: 16px }
-  .pilihan { display: flex; flex-wrap: wrap; gap: 8px }
+  .pilihan { display: flex; flex-wrap: wrap; gap: 8px; overflow-wrap: anywhere }
   .aksi { margin-bottom: 16px; white-space: nowrap } .aksi > * { margin: 0 }
 
   .overflow-auto { padding: 4px 8px }
   table { margin: 0 }
-  td, th { padding: 12px; background: none } td > input[inputmode] { min-width: 7rem; margin: 0 } form td { overflow-wrap: anywhere }
+  td, th { padding: 12px; background: none } td > input[inputmode] { min-width: 7rem; margin: 0 } form td, .barang { overflow-wrap: anywhere } .barang { min-width: 8.5rem }
   thead th, tfoot td { --pico-border-width: 1px; --pico-font-weight: 400 }
   thead th { --pico-color: #475569; font-size: .875rem }
   tbody tr:last-child > * { border-bottom: 0 }
```

**`backend/stock/templates/stock/bahan_list.html`**: kelas `barang` di kolom nama, termasuk judulnya.

```diff
diff --git a/backend/stock/templates/stock/bahan_list.html b/backend/stock/templates/stock/bahan_list.html
index f642bf6..e0eaa0d 100644
--- a/backend/stock/templates/stock/bahan_list.html
+++ b/backend/stock/templates/stock/bahan_list.html
@@ -2,8 +2,8 @@
 {% block isi %}
 <h2>Stok bahan</h2>
 <p><a href="{% url 'bahan_create' %}" role="button">Tambah bahan</a></p>
-<div class="overflow-auto"><table><thead><tr><th>Nama</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th><th class="angka">Nilai stok</th><th></th></tr></thead><tbody>
-{% for b in object_list %}<tr><td><a href="{% url 'bahan_stok' b.pk %}">{{ b.name }}</a>{% if not b.is_active %} <mark class="info">Nonaktif</mark>{% endif %}{% if b.qty < 0 %} <mark class="bahaya">Minus</mark>{% elif b.is_low and b.is_active %} <mark>Menipis</mark>{% endif %}</td>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Nama</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th><th class="angka">Nilai stok</th><th></th></tr></thead><tbody>
+{% for b in object_list %}<tr><td class="barang"><a href="{% url 'bahan_stok' b.pk %}">{{ b.name }}</a>{% if not b.is_active %} <mark class="info">Nonaktif</mark>{% endif %}{% if b.qty < 0 %} <mark class="bahaya">Minus</mark>{% elif b.is_low and b.is_active %} <mark>Menipis</mark>{% endif %}</td>
 <td class="angka">{% if b.qty < 0 %}<mark class="bahaya">{{ b.qty|rupiah }} {{ b.unit }}</mark>{% else %}{{ b.qty|rupiah }} {{ b.unit }}{% endif %}</td>
 <td class="angka">{{ b.cost_label }}</td><td class="angka">{{ b.value|rupiah }}</td><td><a href="{% url 'bahan_update' b.pk %}">Ubah</a></td></tr>
 {% empty %}<tr><td colspan="5">Belum ada bahan. Tambahkan yang dipakai di resep, termasuk botol kosong, tutup, dan label.</td></tr>{% endfor %}
```

**`backend/stock/templates/stock/botol_list.html`**: kelas `barang` di kolom nama, termasuk judulnya.

```diff
diff --git a/backend/stock/templates/stock/botol_list.html b/backend/stock/templates/stock/botol_list.html
index 04eacf2..d88667e 100644
--- a/backend/stock/templates/stock/botol_list.html
+++ b/backend/stock/templates/stock/botol_list.html
@@ -2,8 +2,8 @@
 {% block isi %}
 <h2>Stok botol</h2>
 <p><small>Buka menunya untuk mengisi stok awal di gudang, atau angka di outlet untuk melihat riwayatnya.</small></p>
-<div class="overflow-auto"><table><thead><tr><th>Menu</th><th class="angka">Gudang</th>{% for o in outlets %}<th class="angka">{{ o.name }}</th>{% endfor %}<th class="angka">HPP di gudang</th><th class="angka">Harga jual</th></tr></thead><tbody>
-{% for menu, gudang, lokasi in rows %}<tr><td><a href="{% url 'botol' menu.pk %}">{{ menu.name }}</a>{% if not menu.is_active %} <mark class="info">Nonaktif</mark>{% endif %}{% if gudang.qty < 0 %} <mark class="bahaya">Minus</mark>{% endif %}</td>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th><th class="angka">Gudang</th>{% for o in outlets %}<th class="angka">{{ o.name }}</th>{% endfor %}<th class="angka">HPP di gudang</th><th class="angka">Harga jual</th></tr></thead><tbody>
+{% for menu, gudang, lokasi in rows %}<tr><td class="barang"><a href="{% url 'botol' menu.pk %}">{{ menu.name }}</a>{% if not menu.is_active %} <mark class="info">Nonaktif</mark>{% endif %}{% if gudang.qty < 0 %} <mark class="bahaya">Minus</mark>{% endif %}</td>
 <td class="angka">{% if gudang.qty < 0 %}<mark class="bahaya">{{ gudang.qty|rupiah }}</mark>{% else %}{{ gudang.qty|default:0|rupiah }}{% endif %}</td>
 {% for i in lokasi %}<td class="angka">{% if i %}<a href="{% url 'bahan_stok' i.pk %}">{% if i.qty < 0 %}<mark class="bahaya">{{ i.qty|rupiah }}</mark>{% else %}{{ i.qty|rupiah }}{% endif %}</a>{% else %}0{% endif %}</td>{% endfor %}
 <td class="angka">{{ gudang.cost_label|default:"-" }}</td><td class="angka">{{ menu.price|rupiah }}</td></tr>
```

**`backend/stock/templates/stock/resep_list.html`**: kelas `barang` di kolom nama, termasuk judulnya.

```diff
diff --git a/backend/stock/templates/stock/resep_list.html b/backend/stock/templates/stock/resep_list.html
index 5b81a02..819d5b0 100644
--- a/backend/stock/templates/stock/resep_list.html
+++ b/backend/stock/templates/stock/resep_list.html
@@ -2,8 +2,8 @@
 {% block isi %}
 <h2>Resep</h2>
 <p><small>HPP di sini adalah perkiraan dengan harga bahan sekarang. Selisihnya dihitung dari harga jual, sebelum diskon dan pajak.</small></p>
-<div class="overflow-auto"><table><thead><tr><th>Menu</th><th class="angka">Sekali racik</th><th class="angka">Perkiraan HPP</th><th class="angka">Harga jual</th><th class="angka">Selisih</th></tr></thead><tbody>
-{% for menu, resep, hpp, selisih, persen in rows %}<tr><td><a href="{% url 'resep' menu.pk %}">{{ menu.name }}</a>{% if not resep %} <mark class="info">Belum ada resep</mark>{% endif %}</td>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th><th class="angka">Sekali racik</th><th class="angka">Perkiraan HPP</th><th class="angka">Harga jual</th><th class="angka">Selisih</th></tr></thead><tbody>
+{% for menu, resep, hpp, selisih, persen in rows %}<tr><td class="barang"><a href="{% url 'resep' menu.pk %}">{{ menu.name }}</a>{% if not resep %} <mark class="info">Belum ada resep</mark>{% endif %}</td>
 <td class="angka">{% if resep %}{{ resep.yield_qty|rupiah }} botol{% else %}-{% endif %}</td><td class="angka">{{ hpp|rupiah }}</td><td class="angka">{{ menu.price|rupiah }}</td>
 <td class="angka">{% if selisih is None %}-{% elif selisih < 0 %}<mark class="bahaya">{{ selisih|rupiah }}</mark>{% else %}{{ selisih|rupiah }} ({{ persen }}%){% endif %}</td></tr>
 {% empty %}<tr><td colspan="5">Belum ada menu. Tambahkan dulu di Kelola, Produk.</td></tr>{% endfor %}
```

**`backend/stock/templates/stock/catatan.html`**: kelas `barang` di kolom nama, termasuk judulnya.

```diff
diff --git a/backend/stock/templates/stock/catatan.html b/backend/stock/templates/stock/catatan.html
index 84b1a78..3330673 100644
--- a/backend/stock/templates/stock/catatan.html
+++ b/backend/stock/templates/stock/catatan.html
@@ -11,8 +11,8 @@ Jadi: <strong>{{ doc.masuk|rupiah }} botol</strong><br>HPP per botol: <strong>{{
 {% if doc.note %}Catatan: <strong>{{ doc.note }}</strong><br>{% endif %}
 Dicatat oleh {{ doc.actor.display_name }}, {{ doc.at|date:"d/m/Y H:i" }}
 </p>
-<div class="overflow-auto"><table><thead><tr><th>Barang</th><th class="angka">Jumlah</th><th class="angka">Nilai</th><th class="angka">Per satuan</th></tr></thead><tbody>
-{% for e in entries %}<tr><td><a href="{% url 'bahan_stok' e.item_id %}">{{ e.item }}</a>{% if e.item.qty < 0 %} <mark class="bahaya">Stok minus</mark>{% endif %}</td>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th><th class="angka">Jumlah</th><th class="angka">Nilai</th><th class="angka">Per satuan</th></tr></thead><tbody>
+{% for e in entries %}<tr><td class="barang"><a href="{% url 'bahan_stok' e.item_id %}">{{ e.item }}</a>{% if e.item.qty < 0 %} <mark class="bahaya">Stok minus</mark>{% endif %}</td>
 <td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty|rupiah }} {{ e.item.unit }}</td><td class="angka">{% if e.value > 0 %}+{% endif %}{{ e.value|rupiah }}</td><td class="angka">{{ e.price_label }}</td></tr>{% endfor %}
 </tbody></table></div>
 {% if not doc.cancelled_at %}
```

**`backend/stock/templates/stock/racik_list.html`**: kelas `barang` di kolom nama, termasuk judulnya.

```diff
diff --git a/backend/stock/templates/stock/racik_list.html b/backend/stock/templates/stock/racik_list.html
index 4db2c66..24b5628 100644
--- a/backend/stock/templates/stock/racik_list.html
+++ b/backend/stock/templates/stock/racik_list.html
@@ -4,8 +4,8 @@
 {% if recipes %}<p>Racik apa hari ini?</p>
 <p class="pilihan">{% for r in recipes %}<a href="{% url 'racik_create' r.product_id %}" role="button">{{ r.product.name }}</a>{% endfor %}</p>
 {% else %}<p>Belum ada resep. Susun dulu di halaman <a href="{% url 'resep_list' %}">Resep</a>.</p>{% endif %}
-<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th>Menu</th><th class="angka">Takaran</th><th class="angka">Jadi</th><th class="angka">HPP per botol</th></tr></thead><tbody>
-{% for d in object_list %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td>{{ d.product.name }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="barang">Menu</th><th class="angka">Takaran</th><th class="angka">Jadi</th><th class="angka">HPP per botol</th></tr></thead><tbody>
+{% for d in object_list %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td class="barang">{{ d.product.name }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
 <td class="angka">{{ d.planned|rupiah }}</td><td class="angka">{{ d.masuk|rupiah }}</td><td class="angka">{{ d.bottle_cost|rupiah }}</td></tr>
 {% empty %}<tr><td colspan="5">Belum ada racik yang dicatat.</td></tr>{% endfor %}
 </tbody></table></div>
```

**`backend/stock/templates/stock/racik_form.html`**: kelas `barang` di kolom nama, termasuk judulnya.

```diff
diff --git a/backend/stock/templates/stock/racik_form.html b/backend/stock/templates/stock/racik_form.html
index a16a617..a547dae 100644
--- a/backend/stock/templates/stock/racik_form.html
+++ b/backend/stock/templates/stock/racik_form.html
@@ -1,8 +1,8 @@
 {% extends "stock/base.html" %}{% load rupiah %}
 {% block isi %}
 <h2>Racik {{ recipe.product.name }}</h2>
-<div class="overflow-auto"><table><thead><tr><th>Bahan</th><th class="angka">Untuk {{ recipe.yield_qty|rupiah }} botol</th><th class="angka">Stok sekarang</th></tr></thead><tbody>
-{% for b in recipe.lines.all %}<tr><td>{{ b.item.name }}</td><td class="angka">{{ b.qty|rupiah }} {{ b.item.unit }}</td><td class="angka">{% if b.item.qty < b.qty %}<mark class="bahaya">{{ b.item.qty|rupiah }} {{ b.item.unit }}</mark>{% else %}{{ b.item.qty|rupiah }} {{ b.item.unit }}{% endif %}</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th class="barang">Bahan</th><th class="angka">Untuk {{ recipe.yield_qty|rupiah }} botol</th><th class="angka">Stok sekarang</th></tr></thead><tbody>
+{% for b in recipe.lines.all %}<tr><td class="barang">{{ b.item.name }}</td><td class="angka">{{ b.qty|rupiah }} {{ b.item.unit }}</td><td class="angka">{% if b.item.qty < b.qty %}<mark class="bahaya">{{ b.item.qty|rupiah }} {{ b.item.unit }}</mark>{% else %}{{ b.item.qty|rupiah }} {{ b.item.unit }}{% endif %}</td></tr>{% endfor %}
 </tbody></table></div>
 <form method="post">{% csrf_token %}{% include "stock/_isian.html" %}
 <button type="submit">Simpan racik</button></form>
```

**`backend/tests/test_stock_pages.py`**: satu test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index acbc48d..82be169 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -440,3 +440,11 @@ def test_racik_tanpa_biaya_ditolak(owner_client, kopi, es):
     r = owner_client.post(url, racik(1, 1))  # 0,4 g dibulatkan menjadi 0
     assert r.status_code == 200 and "Biaya bahannya menjadi Rp0" in r.content.decode() and not StockDoc.objects.exists()
     assert owner_client.post(url, racik(2, 2)).status_code == 302 and Item.bottle(es).value == 180
+
+
+def test_nama_panjang_dipecah_supaya_angkanya_terlihat_di_hp(owner_client, resep, es):
+    """Kolom nama bertanda `barang` (lihat _gaya.html), sama seperti judulnya."""
+    catatan = owner_client.post(resep, racik(20, 20)).url
+    for url in (*map(reverse, ("bahan_list", "botol_list", "resep_list", "racik_list")), resep, catatan):
+        html = owner_client.get(url).content.decode()
+        assert html.count('<th class="barang">') == 1 and html.count('<td class="barang">') == html.count("<tr>") - 1 > 0, url
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Menu bernama 64 huruf tanpa spasi, layar 375 px, halaman Botol | Namanya menjadi beberapa baris, kolom Gudang terlihat tanpa digeser |
| Menu yang sama punya resep, halaman Racik | Tombolnya dua baris, halaman tidak melebar |
| `Es Kopi Susu` | Tetap satu baris |
| Layar 1280 px | Tidak berubah |

## Kriteria selesai

- [ ] Setiap tabel di keenam halaman punya satu judul `barang`, dan setiap barisnya satu isi `barang`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_tampilan.py)
git status --porcelain
```

Hasil yang diharapkan: `107 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
