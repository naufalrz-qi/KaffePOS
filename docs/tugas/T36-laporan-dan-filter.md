# T36: Filter laporan satu baris dengan pilihan cepat di atas

- Kotak: B
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T35

## Tujuan

Owner dan manager memilih `Hari ini`, `Kemarin`, `7 hari`, atau `Bulan ini` dengan satu ketukan, dan tahu mana yang sedang dipakai. Isi filter lain ada dalam satu baris di layar lebar.

## Wajib dibaca

- `docs/RENCANA-UI.md`: "Paket 5"
- `backend/reports/templates/reports/_filter.html`, `backend/reports/templates/reports/laporan.html`, dan `backend/reports/templates/reports/audit.html`
- `backend/reports/views.py`: `Transaksi`, `Laporan`, dan `presets`
- `backend/dashboard/templates/dashboard/_gaya.html`: `nav` dan `.ringkas` dari T35

## Boleh diubah

- `backend/reports/templates/reports/_filter.html` (ubah)
- `backend/reports/templates/reports/laporan.html` (ubah)
- `backend/reports/templates/reports/audit.html` (ubah)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Pilihan cepat ada di atas isian. Yang rentangnya sama dengan tanggal yang sedang dipakai diberi `aria-current="true"`. Tanggal 1, `Hari ini` dan `Bulan ini` sama-sama ditandai karena rentangnya memang sama.
- Pilihan cepat membawa filter outlet dan staf, seperti sebelumnya.
- `Tampilkan` tombol utama. `Unduh Excel` tombol kedua di sebelahnya, dan tetap tidak ada di halaman Transaksi.
- Angka ringkasan laporan memakai `.ringkas` yang sama dengan beranda. Void ditulis `Rp36.000` dengan `2 transaksi` di bawahnya.
- Tiap tabel laporan ada di kartu putih. Laporan Penjualan dan Produk dua kolom di layar lebar.
- Audit log memakai susunan isian yang sama.
- Nama kolom form, URL, dan isi tabel tidak berubah.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T36-laporan-dan-filter.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/reports/templates/reports/_filter.html`**: pilihan cepat di atas, isian dan tombol dalam satu baris.

```diff
diff --git a/backend/reports/templates/reports/_filter.html b/backend/reports/templates/reports/_filter.html
index 99be0af..edc6d76 100644
--- a/backend/reports/templates/reports/_filter.html
+++ b/backend/reports/templates/reports/_filter.html
@@ -1,18 +1,13 @@
 <form method="get">
+  <nav aria-label="Pilihan cepat"><ul>{% for label, dari, sampai in presets %}<li><a href="?dari={{ dari|date:'Y-m-d' }}&amp;sampai={{ sampai|date:'Y-m-d' }}{% if form.outlet.value %}&amp;outlet={{ form.outlet.value|urlencode }}{% endif %}{% if form.staf.value %}&amp;staf={{ form.staf.value|urlencode }}{% endif %}"{% if form.dari.value == dari|date:'Y-m-d' and form.sampai.value == sampai|date:'Y-m-d' %} aria-current="true"{% endif %}>{{ label }}</a></li>{% endfor %}</ul></nav>
   {{ form.non_field_errors }}
-  <div class="grid">
+  <div class="isian">
     <label>Dari {{ form.dari }}{{ form.dari.errors }}</label>
     <label>Sampai {{ form.sampai }}{{ form.sampai.errors }}</label>
     <label>Outlet {{ form.outlet }}{{ form.outlet.errors }}</label>
     <label>Staf {{ form.staf }}{{ form.staf.errors }}</label>
+    {% if form.struk %}<label>No struk <small>(semua tanggal)</small> {{ form.struk }}</label>
+    <label>{{ form.tinjau }} {{ form.tinjau.label }}</label>{% endif %}
+    <div class="aksi"><button type="submit">Tampilkan</button>{% if not form.struk %} <a role="button" class="secondary" href="{% url 'laporan_excel' %}?{{ query }}">Unduh Excel</a>{% endif %}</div>
   </div>
-  {% if form.struk %}
-  <label>No struk {{ form.struk }}<small>Pencarian no struk tidak dibatasi tanggal.</small></label>
-  <label>{{ form.tinjau }} {{ form.tinjau.label }}</label>
-  {% endif %}
-  <p>
-    <button type="submit">Tampilkan</button>
-    {% if not form.struk %}<a role="button" class="secondary" href="{% url 'laporan_excel' %}?{{ query }}">Unduh Excel</a>{% endif %}
-  </p>
-  <p>{% for label, dari, sampai in presets %}<a href="?dari={{ dari|date:'Y-m-d' }}&amp;sampai={{ sampai|date:'Y-m-d' }}{% if form.outlet.value %}&amp;outlet={{ form.outlet.value|urlencode }}{% endif %}{% if form.staf.value %}&amp;staf={{ form.staf.value|urlencode }}{% endif %}">{{ label }}</a>{% if not forloop.last %} · {% endif %}{% endfor %}</p>
 </form>
```

**`backend/reports/templates/reports/laporan.html`**: ringkasan dan tabel di dalam kartu.

```diff
diff --git a/backend/reports/templates/reports/laporan.html b/backend/reports/templates/reports/laporan.html
index 83619a3..319d530 100644
--- a/backend/reports/templates/reports/laporan.html
+++ b/backend/reports/templates/reports/laporan.html
@@ -6,49 +6,55 @@
 {% if not has_outlets %}<p>Belum ada outlet yang ditugaskan. Minta owner menambahkan outlet di halaman Staf.</p>
 {% elif s %}
 <p><small>Angka mencakup data sampai sync terakhir tiap HP.</small></p>
-<div class="grid">
-  <article><small>Omzet</small><h3>Rp{{ s.omzet|rupiah }}</h3><small>Sebelum pajak Rp{{ s.sebelum_pajak|rupiah }}<br>Pajak terkumpul Rp{{ s.pajak|rupiah }}</small></article>
-  <article><small>Transaksi</small><h3>{{ s.transaksi }}</h3>{% if s.member %}<small>Dari member {{ s.member }} ({{ s.member_persen }}%)</small>{% endif %}</article>
-  <article><small>Diskon</small><h3>Rp{{ s.diskon|rupiah }}</h3></article>
-  <article><small>Void</small><h3>{{ s.void_jumlah }} · Rp{{ s.void_nilai|rupiah }}</h3></article>
-</div>
+<article>
+  <dl class="ringkas">
+    <div><dt>Omzet</dt><dd>Rp{{ s.omzet|rupiah }}</dd><dd><small>Sebelum pajak Rp{{ s.sebelum_pajak|rupiah }}<br>Pajak terkumpul Rp{{ s.pajak|rupiah }}</small></dd></div>
+    <div><dt>Transaksi</dt><dd>{{ s.transaksi }}</dd>{% if s.member %}<dd><small>Dari member {{ s.member }} ({{ s.member_persen }}%)</small></dd>{% endif %}</div>
+    <div><dt>Diskon</dt><dd>Rp{{ s.diskon|rupiah }}</dd></div>
+    <div><dt>Void</dt><dd>Rp{{ s.void_nilai|rupiah }}</dd><dd><small>{{ s.void_jumlah }} transaksi</small></dd></div>
+  </dl>
+</article>
 
 {% if tab == "laporan" %}
-<h4>Per hari</h4>
+<div class="dua">
+<article><h4>Per hari</h4>
 <div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
 {% for r in harian %}<tr><td>{{ r.label|date:"d/m/Y" }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Per outlet</h4>
+</tbody></table></div></article>
+<article><h4>Per outlet</h4>
 <div class="overflow-auto"><table><thead><tr><th>Outlet</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
 {% for r in per_outlet %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Per metode bayar</h4>
+</tbody></table></div></article>
+<article><h4>Per metode bayar</h4>
 <div class="overflow-auto"><table><thead><tr><th>Metode</th><th class="angka">Transaksi</th><th class="angka">Jumlah</th></tr></thead><tbody>
 {% for r in per_metode %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Per staf</h4>
+</tbody></table></div></article>
+<article><h4>Per staf</h4>
 <div class="overflow-auto"><table><thead><tr><th>Staf</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
 {% for r in per_staf %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
+</tbody></table></div></article>
 <article><h4>Per jam</h4>
 {% include "reports/_per_jam.html" %}</article>
+</div>
 
 {% elif tab == "laporan_produk" %}
-<h4>Per produk</h4>
+<div class="dua">
+<article><h4>Per produk</h4>
 <div class="overflow-auto"><table><thead><tr><th>Produk</th><th class="angka">Qty</th><th class="angka">Nilai item</th></tr></thead><tbody>
 {% for r in produk %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Per kategori</h4>
+</tbody></table></div></article>
+<article><h4>Per kategori</h4>
 <div class="overflow-auto"><table><thead><tr><th>Kategori</th><th class="angka">Qty</th><th class="angka">Nilai item</th></tr></thead><tbody>
 {% for r in kategori %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Per modifier</h4>
+</tbody></table></div></article>
+<article><h4>Per modifier</h4>
 <div class="overflow-auto"><table><thead><tr><th>Modifier</th><th class="angka">Qty</th><th class="angka">Nilai item</th></tr></thead><tbody>
 {% for r in modifier %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
+</tbody></table></div></article>
+</div>
 
 {% elif tab == "laporan_shift" %}
-<h4>Shift</h4>
+<article><h4>Shift</h4>
 <p><small>Selisih kas menjadi tanggung jawab staf yang membuka shift. "Data lengkap" membandingkan jumlah &amp; total penjualan versi HP saat shift ditutup dengan yang diterima server.</small></p>
 <div class="overflow-auto"><table><thead><tr><th>Outlet</th><th>Dibuka oleh</th><th>Buka</th><th>Tutup</th><th>Ditutup oleh</th><th class="angka">Modal</th><th class="angka">Kas seharusnya</th><th class="angka">Kas fisik</th><th class="angka">Selisih</th><th>Data lengkap</th></tr></thead><tbody>
 {% for r in shifts %}<tr><td>{{ r.outlet }}</td><td>{{ r.staf }}</td><td>{{ r.buka|date:"d/m/y H:i" }}</td>
@@ -58,17 +64,17 @@
 <td class="angka">{% if r.selisih is None %}-{% elif r.selisih < 0 %}<mark>{{ r.selisih|rupiah }}</mark>{% else %}{{ r.selisih|rupiah }}{% endif %}</td>
 <td>{% if r.cocok %}Ya{% elif r.cocok is None %}-{% else %}<mark>Tidak: HP {{ r.hp.0 }} struk, Rp{{ r.hp.1|rupiah }} · server {{ r.server.0 }} struk, Rp{{ r.server.1|rupiah }}</mark>{% endif %}</td></tr>
 {% empty %}<tr><td colspan="10">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
+</tbody></table></div></article>
 
 {% else %}
-<h4>Void</h4>
+<article><h4>Void</h4>
 <div class="overflow-auto"><table><thead><tr><th>No struk</th><th>Waktu</th><th class="angka">Nilai</th><th>Alasan</th><th>Pelaku</th><th>Penyetuju</th></tr></thead><tbody>
 {% for r in voids %}<tr><td><a href="{% url 'transaksi_detail' r.pk %}">{{ r.struk }}</a></td><td>{{ r.waktu|date:"d/m/y H:i" }}</td><td class="angka">{{ r.nilai|rupiah }}</td><td>{{ r.alasan|default:"-" }}</td><td>{{ r.oleh }}</td><td>{{ r.disetujui }}</td></tr>{% empty %}<tr><td colspan="6">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Diskon</h4>
+</tbody></table></div></article>
+<article><h4>Diskon</h4>
 <div class="overflow-auto"><table><thead><tr><th>No struk</th><th>Waktu</th><th class="angka">Nilai</th><th>Alasan</th><th>Kasir</th><th>Penyetuju</th></tr></thead><tbody>
 {% for r in discounts %}<tr><td><a href="{% url 'transaksi_detail' r.pk %}">{{ r.struk }}</a></td><td>{{ r.waktu|date:"d/m/y H:i" }}</td><td class="angka">{{ r.nilai|rupiah }}</td><td>{{ r.alasan|default:"-" }}</td><td>{{ r.oleh }}</td><td>{{ r.disetujui }}</td></tr>{% empty %}<tr><td colspan="6">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
+</tbody></table></div></article>
 {% endif %}
 {% endif %}
 {% endblock %}
```

**`backend/reports/templates/reports/audit.html`**: isian dan tombol dalam satu baris.

```diff
diff --git a/backend/reports/templates/reports/audit.html b/backend/reports/templates/reports/audit.html
index b3eda81..ff61e15 100644
--- a/backend/reports/templates/reports/audit.html
+++ b/backend/reports/templates/reports/audit.html
@@ -2,14 +2,14 @@
 {% block content %}
 <h2>Audit log</h2>
 <form method="get">
-  <div class="grid">
+  <div class="isian">
     <label>Aksi <select name="aksi"><option value="">Semua aksi</option>
       {% for value, label in actions %}<option value="{{ value }}" {% if value == aksi %}selected{% endif %}>{{ label }}</option>{% endfor %}
     </select></label>
     <label>Dari <input type="date" name="dari" value="{{ dari }}"></label>
     <label>Sampai <input type="date" name="sampai" value="{{ sampai }}"></label>
+    <div class="aksi"><button type="submit">Tampilkan</button></div>
   </div>
-  <button type="submit">Tampilkan</button>
 </form>
 <div class="overflow-auto"><table><thead><tr><th>Waktu (WIB)</th><th>Pelaku</th><th>Aksi</th><th>Objek</th><th>Rincian</th></tr></thead><tbody>
 {% for log in object_list %}<tr><td>{{ log.at|date:"d/m/y H:i" }}</td>
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: gaya isian, tombol, dan pilihan cepat.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 8cec0d6..898193d 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -40,6 +40,9 @@
   .nilai { position: absolute; inset: -36px 0 auto; padding-bottom: 8px; background: #fff; opacity: 0; pointer-events: none }
   .per-jam li:is(:hover, :focus) .nilai { opacity: 1 } .per-jam:has(li:is(:hover, :focus)) li:not(:hover, :focus) .batang { opacity: .35 }
 
+  .isian { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 0 12px } .isian > label { flex: 1 1 140px; min-width: 0; margin: 0 } .isian > label:has(> [type=search]) { flex-basis: 175px } .isian > label:has(> [type=checkbox]) { flex-wrap: nowrap; margin-bottom: 16px }
+  .aksi { margin-bottom: 16px; white-space: nowrap } .aksi > * { margin: 0 }
+
   .overflow-auto { padding: 4px 8px }
   table { margin: 0 }
   td, th { padding: 12px; background: none }
@@ -63,7 +66,7 @@
   div > [type=checkbox] { order: -1 } div:has(> [type=checkbox]) > label { flex: 1; margin: 0; padding: 12px 0 }
   div:has(> [type=checkbox]) > :is(.helptext, .errorlist) { order: 1; flex-basis: 100% }
 
-  nav, nav ul { flex-wrap: wrap }
+  nav, nav ul { flex-wrap: wrap } main nav { margin-bottom: 16px } main nav li { padding: 0 } main nav a { margin: 0 }
   nav :is(a, summary, button) { padding: 12px 14px; border: 0; border-radius: 999px; background: none; color: #0f172a; font-weight: 400; line-height: 1.5; text-decoration: none }
   nav :is(a, summary, button):hover { background: #e2e8f0; color: #0f172a }
   nav [aria-current] { background: #e0f2fe; color: #075985 }
@@ -90,7 +93,7 @@
     .container { padding-inline: 24px }
     .ringkas { grid-template-columns: 1.6fr 1fr 1fr 1fr; gap: 24px } .ringkas > :first-child { grid-column: auto } .ringkas dt + dd { font-size: 1.75rem }
   }
-  @media (max-width: 47.99rem) { article { padding: 16px } .per-jam:has(> :nth-child(13)) > :nth-child(even) > small:last-child { color: transparent } }
+  @media (max-width: 47.99rem) { article { padding: 16px } main nav a { padding-inline: 10px } .per-jam:has(> :nth-child(13)) > :nth-child(even) > small:last-child { color: transparent } }
   @media (prefers-reduced-motion: no-preference) {
     @view-transition { navigation: auto }
     .batang { transform-origin: bottom; animation: tumbuh .3s ease-out } @keyframes tumbuh { from { transform: scaleY(0) } }
```

**`backend/tests/test_dashboard_tampilan.py`**: test pilihan cepat dan ringkasan.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 9625a21..74d2a92 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -142,3 +142,22 @@ def test_peringatan_beranda_satu_kotak_dan_hilang_kalau_kosong(owner_client, tct
     assert html.count('class="peringatan"') == 1
     kotak = html.split('<div class="peringatan">')[1].split("</div>")[0]
     assert "Shift Andi" in kotak and "ada 3 data menunggu" in kotak
+
+
+def test_pilihan_cepat_ditandai_dan_membawa_filter(owner_client, tctx, outlet):
+    hari = timezone.localdate()
+    html = owner_client.get(reverse("laporan")).content.decode()
+    assert re.findall(r'aria-current="true">([^<]+)</a>', html) == ["Hari ini"] + (["Bulan ini"] if hari.day == 1 else [])
+    assert "Unduh Excel" in html
+    kemarin = hari - timedelta(1)
+    html = owner_client.get(reverse("transaksi"), {"dari": kemarin, "sampai": kemarin, "outlet": outlet.pk}).content.decode()
+    assert re.findall(r'aria-current="true">([^<]+)</a>', html) == ["Kemarin"]
+    assert html.count(f"&amp;outlet={outlet.pk}") == 4 and "Unduh Excel" not in html
+    html = owner_client.get(reverse("laporan"), {"dari": "2026-11-21", "sampai": "2026-11-01"}).content.decode()
+    assert "harus sebelum" in html and 'aria-current="true"' not in html
+
+
+def test_ringkasan_laporan(owner_client, penjualan):
+    html = owner_client.get(reverse("laporan")).content.decode()
+    assert "<dt>Omzet</dt><dd>Rp18.000</dd>" in html and "<dt>Diskon</dt><dd>Rp2.000</dd>" in html
+    assert "<dt>Void</dt><dd>Rp20.000</dd><dd><small>1 transaksi</small></dd>" in html
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Laporan dibuka tanpa filter | `Hari ini` ditandai |
| Transaksi kemarin dengan satu outlet | `Kemarin` ditandai, dan keempat pilihan cepat tetap membawa outlet itu |
| Tanggal `dari` sesudah `sampai` (salah) | Pesan `Tanggal 'dari' harus sebelum 'sampai'.` dan tidak ada pilihan yang ditandai |
| Satu void senilai 20000 | `Rp20.000` dengan `1 transaksi` di bawahnya |

## Kriteria selesai

- [ ] Test `test_pilihan_cepat_ditandai_dan_membawa_filter` dan `test_ringkasan_laporan` lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py tests/test_transaksi.py tests/test_audit.py)
grep -c 'class="grid"' backend/reports/templates/reports/_filter.html backend/reports/templates/reports/laporan.html backend/reports/templates/reports/audit.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `69 passed`, lalu tiga baris berakhiran `:0`, lalu hanya `test_dashboard_tampilan.py` yang bertambah barisnya, lalu hanya lima file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
