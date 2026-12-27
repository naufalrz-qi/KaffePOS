# T73: Nama pemasok dan outlet yang panjang tidak mendorong angka keluar layar HP

- Kotak: A
- Fitur: Gudang (Paket 8)
- Bergantung pada: T72

## Tujuan

Kolom Beli di (Pembelian) dan kolom Outlet (Kirim) memakai kelas `barang` seperti tabel stok lainnya, jadi nama yang sangat panjang dipecah ke baris berikutnya (saran S2 Gerbang T67).

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Catatan, saran S2
- `backend/stock/templates/stock/botol_list.html`: contoh pemakaian kelas `barang`

## Boleh diubah

- `backend/stock/templates/stock/pembelian_list.html` (ubah)
- `backend/stock/templates/stock/kirim_list.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Judul kolom (`th`) dan isinya (`td`) memakai kelas yang sama.
- Isi halaman, urutan kolom, dan teksnya tidak berubah.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T73-nama-pemasok-dan-outlet.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/templates/stock/pembelian_list.html`**: kelas `barang` di kolom Beli di.

```diff
diff --git a/backend/stock/templates/stock/pembelian_list.html b/backend/stock/templates/stock/pembelian_list.html
index 0dcb2c9..a679099 100644
--- a/backend/stock/templates/stock/pembelian_list.html
+++ b/backend/stock/templates/stock/pembelian_list.html
@@ -2,9 +2,9 @@
 {% block isi %}
 <h2>Pembelian</h2>
 <p><a href="{% url 'pembelian_create' %}" role="button">Catat pembelian</a></p>
-<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th>Beli di</th><th class="angka">Total</th></tr></thead><tbody>
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="barang">Beli di</th><th class="angka">Total</th></tr></thead><tbody>
 {% for d in object_list %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td>
-<td>{{ d.supplier|default:"-" }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% elif not d.paid_on %} <mark>Belum dibayar</mark>{% endif %}</td><td class="angka">{{ d.nilai|rupiah }}</td></tr>
+<td class="barang">{{ d.supplier|default:"-" }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% elif not d.paid_on %} <mark>Belum dibayar</mark>{% endif %}</td><td class="angka">{{ d.nilai|rupiah }}</td></tr>
 {% empty %}<tr><td colspan="3">Belum ada pembelian.</td></tr>{% endfor %}
 </tbody></table></div>
 {% endblock %}
```

**`backend/stock/templates/stock/kirim_list.html`**: kelas `barang` di kolom Outlet, di kedua tabelnya.

```diff
diff --git a/backend/stock/templates/stock/kirim_list.html b/backend/stock/templates/stock/kirim_list.html
index 387e33b..66ccd97 100644
--- a/backend/stock/templates/stock/kirim_list.html
+++ b/backend/stock/templates/stock/kirim_list.html
@@ -1,13 +1,13 @@
 {% extends "stock/base.html" %}{% load rupiah %}
 {% block isi %}
 <h2>Kirim dan retur</h2>
-<div class="overflow-auto"><table><thead><tr><th>Outlet</th><th class="aksi"></th></tr></thead><tbody>
-{% for o in outlets %}<tr><td>{{ o.name }}</td><td class="aksi">{% if o.is_active %}<a href="{% url 'kirim_create' o.pk %}" role="button">Kirim</a> {% endif %}<a href="{% url 'retur_create' o.pk %}" role="button" class="secondary">Retur</a></td></tr>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Outlet</th><th class="aksi"></th></tr></thead><tbody>
+{% for o in outlets %}<tr><td class="barang">{{ o.name }}</td><td class="aksi">{% if o.is_active %}<a href="{% url 'kirim_create' o.pk %}" role="button">Kirim</a> {% endif %}<a href="{% url 'retur_create' o.pk %}" role="button" class="secondary">Retur</a></td></tr>
 {% empty %}<tr><td colspan="2">Belum ada outlet. Tambahkan dulu di Kelola, Outlet.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Catatan terakhir</h4>
-<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th>Outlet</th><th>Jenis</th><th class="angka">Botol</th><th class="angka">Nilai</th></tr></thead><tbody>
-{% for d in object_list %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td>{{ d.outlet.name }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="barang">Outlet</th><th>Jenis</th><th class="angka">Botol</th><th class="angka">Nilai</th></tr></thead><tbody>
+{% for d in object_list %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td class="barang">{{ d.outlet.name }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
 <td>{% if d.kind == "SEND" %}Kirim{% else %}Retur{% endif %}</td><td class="angka">{{ d.masuk|rupiah }}</td><td class="angka">{{ d.nilai|rupiah }}</td></tr>
 {% empty %}<tr><td colspan="5">Belum ada kiriman.</td></tr>{% endfor %}
 </tbody></table></div>
```

**`backend/tests/test_stock_pages.py`**: test nama panjang mencakup kedua halaman ini dan memeriksa setiap tabel.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 255e39a..1492187 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -449,12 +449,14 @@ def test_racik_tanpa_biaya_ditolak(owner_client, kopi, es):
     assert owner_client.post(url, racik(2, 2)).status_code == 302 and Item.bottle(es).value == 180
 
 
-def test_nama_panjang_dipecah_supaya_angkanya_terlihat_di_hp(owner_client, resep, es):
+def test_nama_panjang_dipecah_supaya_angkanya_terlihat_di_hp(owner_client, resep, es, outlet):
     """Kolom nama bertanda `barang` (lihat _gaya.html), sama seperti judulnya."""
     catatan = owner_client.post(resep, racik(20, 20)).url
-    for url in (*map(reverse, ("bahan_list", "botol_list", "resep_list", "racik_list")), resep, catatan):
-        html = owner_client.get(url).content.decode()
-        assert html.count('<th class="barang">') == 1 and html.count('<td class="barang">') == html.count("<tr>") - 1 > 0, url
+    owner_client.post(reverse("pembelian_create"), beli((Item.objects.get(name="Kopi"), 1, 1000, 180_000)))
+    owner_client.post(reverse("kirim_create", args=[outlet.pk]), pindah((es, 5)))
+    for url in (*map(reverse, ("bahan_list", "botol_list", "resep_list", "racik_list", "pembelian_list", "kirim_list")), resep, catatan):
+        for tabel in re.findall("<table>.*?</table>", owner_client.get(url).content.decode(), re.S):
+            assert tabel.count('<th class="barang">') == 1 and tabel.count('<td class="barang">') == tabel.count("<tr>") - 1 > 0, url
 
 
 def test_stok_awal_dan_pembatalan_dengan_angka_terlalu_besar_ditolak(owner_client, kopi, es):
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Pemasok bernama 60 huruf tanpa spasi, layar 375 px | Namanya menjadi beberapa baris, kolom Total terlihat tanpa digeser |
| Outlet bernama 60 huruf tanpa spasi, layar 375 px | Tombol Kirim dan Retur terlihat tanpa digeser |
| `Gerobak Sudirman` | Tidak berubah |

## Kriteria selesai

- [ ] Setiap tabel di kedelapan halaman yang diuji punya satu judul `barang`, dan setiap barisnya satu isi `barang`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_tampilan.py)
git status --porcelain
```

Hasil yang diharapkan: `109 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
