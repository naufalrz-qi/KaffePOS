# T35: Beranda menonjolkan omzet, dan peringatan jadi satu kotak

- Kotak: B
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T34

## Tujuan

Begitu dibuka di HP, owner langsung melihat omzet hari ini, tiga angka lain, dan diagram per jam tanpa menggulir. Peringatan ada di satu kotak paling atas dan hilang kalau tidak ada masalah.

## Wajib dibaca

- `docs/RENCANA-UI.md`: bagian 2 dan "Paket 5"
- `backend/reports/templates/reports/beranda.html`
- `backend/reports/views.py`: `Beranda`
- `backend/reports/queries.py`: `device_status` dan `stale_shifts`
- `backend/tests/test_dashboard_tampilan.py`: `test_angka_laporan_rata_kanan`

## Boleh diubah

- `backend/reports/templates/reports/beranda.html` (ubah)
- `backend/reports/views.py` (ubah)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Angka utama ada di `<dl class="ringkas">`. Yang pertama besar: di HP satu baris penuh dengan tiga angka lain di bawahnya, di layar 768 px ke atas berjajar empat.
- `<div class="peringatan">` hanya ada kalau `shift_lama` atau `hp_telat` berisi. Syarat 24 jam tidak berubah.
- `views.py` hanya menambah `hp_telat`, yaitu device yang `telat`. Query-nya tetap satu kali untuk device.
- Tabel Per outlet, Metode bayar, Produk terlaris, dan Device ada di kartu putih, dua kolom di layar lebar.
- Kalimat di bawah sapaan memuat tanggal hari ini. Angka dan rumusnya tidak berubah.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T35-beranda.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/reports/templates/reports/beranda.html`**: susunan baru beranda.

```diff
diff --git a/backend/reports/templates/reports/beranda.html b/backend/reports/templates/reports/beranda.html
index 001c6b9..559fa04 100644
--- a/backend/reports/templates/reports/beranda.html
+++ b/backend/reports/templates/reports/beranda.html
@@ -2,32 +2,38 @@
 {% block content %}
 <h2>Halo, {{ user.display_name }}</h2>
 {% if not outlets %}<p>Belum ada outlet yang ditugaskan. Minta owner menambahkan outlet di halaman Staf.</p>{% else %}
-<p><small>Hari ini per zona waktu outlet. Angka mencakup data sampai sync terakhir tiap HP.</small></p>
-{% for sh in shift_lama %}<p><mark>Shift {{ sh.staff.display_name }} di {{ sh.outlet.name }} terbuka lebih dari 24 jam.</mark></p>{% endfor %}
-{% for d in devices %}{% if d.telat %}<p><mark>{{ d.nama }} ({{ d.outlet }}) belum sync lebih dari 24 jam. Saat sync terakhir ada {{ d.menunggu }} data menunggu.</mark></p>{% endif %}{% endfor %}
-<div class="grid">
-  <article><small>Omzet</small><h3>Rp{{ s.omzet|rupiah }}</h3></article>
-  <article><small>Transaksi</small><h3>{{ s.transaksi }}</h3></article>
-  <article><small>Item terjual</small><h3>{{ s.item }}</h3></article>
-  <article><small>Rata-rata</small><h3>Rp{{ s.rata_rata|rupiah }}</h3></article>
-</div>
-<article><h4>Per jam</h4>
-{% include "reports/_per_jam.html" %}</article>
-<h4>Per outlet</h4>
+<p><small>{% now "l, j F Y" %}, per zona waktu outlet. Angka mencakup data sampai sync terakhir tiap HP.</small></p>
+{% if shift_lama or hp_telat %}<div class="peringatan">
+  {% for sh in shift_lama %}<p>Shift {{ sh.staff.display_name }} di {{ sh.outlet.name }} terbuka lebih dari 24 jam.</p>{% endfor %}
+  {% for d in hp_telat %}<p>{{ d.nama }} ({{ d.outlet }}) belum sync lebih dari 24 jam. Saat sync terakhir ada {{ d.menunggu }} data menunggu.</p>{% endfor %}
+</div>{% endif %}
+<article>
+  <dl class="ringkas">
+    <div><dt>Omzet hari ini</dt><dd>Rp{{ s.omzet|rupiah }}</dd></div>
+    <div><dt>Transaksi</dt><dd>{{ s.transaksi }}</dd></div>
+    <div><dt>Item terjual</dt><dd>{{ s.item }}</dd></div>
+    <div><dt>Rata-rata</dt><dd>Rp{{ s.rata_rata|rupiah }}</dd></div>
+  </dl>
+  <h4>Per jam</h4>
+  {% include "reports/_per_jam.html" %}
+</article>
+<div class="dua">
+<article><h4>Per outlet</h4>
 <div class="overflow-auto"><table><thead><tr><th>Outlet</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
 {% for r in per_outlet %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Metode bayar</h4>
+</tbody></table></div></article>
+<article><h4>Metode bayar</h4>
 <div class="overflow-auto"><table><thead><tr><th>Metode</th><th class="angka">Transaksi</th><th class="angka">Jumlah</th></tr></thead><tbody>
 {% for r in per_metode %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Produk terlaris</h4>
+</tbody></table></div></article>
+<article><h4>Produk terlaris</h4>
 <div class="overflow-auto"><table><thead><tr><th>Produk</th><th class="angka">Qty</th><th class="angka">Nilai item</th></tr></thead><tbody>
 {% for r in terlaris %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
-</tbody></table></div>
-<h4>Device</h4>
+</tbody></table></div></article>
+<article><h4>Device</h4>
 <div class="overflow-auto"><table><thead><tr><th>Device</th><th>Outlet</th><th>Sync terakhir</th><th class="angka">Data menunggu (saat sync terakhir)</th><th>Versi</th></tr></thead><tbody>
 {% for d in devices %}<tr><td>{{ d.nama }}</td><td>{{ d.outlet }}</td><td>{{ d.sync|date:"d/m/y H:i"|default:"Belum pernah" }}</td><td class="angka">{{ d.menunggu }}</td><td>{{ d.versi }}</td></tr>{% empty %}<tr><td colspan="5">Belum ada device aktif.</td></tr>{% endfor %}
-</tbody></table></div>
+</tbody></table></div></article>
+</div>
 {% endif %}
 {% endblock %}
```

**`backend/reports/views.py`**: menambah `hp_telat`.

```diff
diff --git a/backend/reports/views.py b/backend/reports/views.py
index 7c1ec81..e3a8cad 100644
--- a/backend/reports/views.py
+++ b/backend/reports/views.py
@@ -43,10 +43,10 @@ class Beranda(ReportAccess, TemplateView):
         ctx = super().get_context_data(**kwargs)
         outlets = list(allowed_outlets(self.request.user))
         ids = [o.pk for o in outlets]
-        sales = q.sales_today(outlets)
+        sales, devices = q.sales_today(outlets), q.device_status(ids)
         ctx.update(outlets=outlets, s=q.summary(sales), per_outlet=q.by_outlet(sales), per_metode=q.by_method(sales),
-                   per_jam=q.by_hour(sales), terlaris=q.by_product(sales)[:5], devices=q.device_status(ids),
-                   shift_lama=q.stale_shifts(ids))
+                   per_jam=q.by_hour(sales), terlaris=q.by_product(sales)[:5], devices=devices,
+                   hp_telat=[d for d in devices if d["telat"]], shift_lama=q.stale_shifts(ids))
         return ctx
 
 
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: gaya angka utama, kotak peringatan, dan tabel di dalam kartu.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 628fb8a..8cec0d6 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -23,6 +23,14 @@
   article, .overflow-auto { margin-bottom: 24px; border-radius: 16px; background: #fff }
   article { padding: 24px }
   article > :last-child, article form > :last-child { margin-bottom: 0 }
+  article .overflow-auto { margin: 0; padding: 0; border-radius: 0 } article :is(td, th):first-child { padding-left: 0 } article :is(td, th):last-child { padding-right: 0 }
+  .dua { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 440px), 1fr)); align-items: start; gap: 0 16px }
+  .peringatan { margin-bottom: 16px; padding: 14px 20px; border-radius: 16px; background: #fef3c7 } .peringatan p { margin: 0; color: #78350f } .peringatan p + p { margin-top: 8px }
+
+  .ringkas { display: grid; grid-template-columns: repeat(3, auto); justify-content: space-between; gap: 16px; margin-bottom: 32px }
+  .ringkas dt, .ringkas dd { margin: 0 } .ringkas dt { color: #475569; font-size: .875rem; font-weight: 400 }
+  .ringkas dt + dd { font-size: 1.25rem; font-weight: 600; line-height: 1.25 }
+  .ringkas > :first-child { grid-column: 1 / -1 } .ringkas > :first-child dt + dd { font-size: clamp(2rem, 10vw, 2.5rem); font-weight: 700; line-height: 1.15 }
 
   .ramai { margin-bottom: 12px }
   .per-jam { display: flex; position: relative; margin: 0; padding: 0 }
@@ -78,7 +86,10 @@
     .lebar .kelola { position: absolute; z-index: 2; top: calc(100% + 8px); left: 0; grid-template-columns: repeat(3, 1fr); width: 480px; padding: 12px; border: 1px solid #cbd5e1; border-radius: 16px; background: #fff }
     .atas .lebar .nama { flex: 1; overflow: hidden; padding: 0; text-align: right; text-overflow: ellipsis; white-space: nowrap }
   }
-  @media (min-width: 48rem) { .container { padding-inline: 24px } }
+  @media (min-width: 48rem) {
+    .container { padding-inline: 24px }
+    .ringkas { grid-template-columns: 1.6fr 1fr 1fr 1fr; gap: 24px } .ringkas > :first-child { grid-column: auto } .ringkas dt + dd { font-size: 1.75rem }
+  }
   @media (max-width: 47.99rem) { article { padding: 16px } .per-jam:has(> :nth-child(13)) > :nth-child(even) > small:last-child { color: transparent } }
   @media (prefers-reduced-motion: no-preference) {
     @view-transition { navigation: auto }
```

**`backend/tests/test_dashboard_tampilan.py`**: test kotak peringatan.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index ce72ccf..9625a21 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -1,5 +1,6 @@
 """Tampilan dashboard: gaya, menu, dan tabel (docs/RENCANA-UI.md, Paket 4)."""
 import re
+from datetime import timedelta
 
 import pytest
 from django.urls import reverse
@@ -10,7 +11,7 @@ from core.audit import record
 from core.models import AuditLog, Device
 from loyalty.models import Member
 from loyalty.stamps import post
-from sales.models import Sale
+from sales.models import Sale, Shift
 from tests.factories import make_sale, make_shift, make_staff
 
 
@@ -125,3 +126,19 @@ def test_diagram_per_jam_bisa_dibaca_sebagai_teks(owner_client, tctx, outlet, ha
         "08:00 · 1 transaksi · Rp30.000", "09:00 · 0 transaksi · Rp0", "10:00 · 0 transaksi · Rp0", "11:00 · 1 transaksi · Rp60.000"]
     assert re.findall(r"--persen: (\d+)", html) == ["50", "100"]  # jam kosong tidak punya batang
     assert "Paling ramai 11:00 · Rp60.000" in html
+
+
+def test_peringatan_beranda_satu_kotak_dan_hilang_kalau_kosong(owner_client, tctx, outlet):
+    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate(), closed=False)
+    make_sale(shift, 30000)
+    kini = timezone.now()
+    Device.objects.update(activated_at=kini, last_sync_at=kini)
+    Shift.objects.update(opened_at=kini)
+    html = owner_client.get("/").content.decode()
+    assert 'class="peringatan"' not in html and "<dt>Omzet hari ini</dt><dd>Rp30.000</dd>" in html
+    Device.objects.update(last_sync_at=kini - timedelta(hours=30), pending_count=3)
+    Shift.objects.update(opened_at=kini - timedelta(hours=25))
+    html = owner_client.get("/").content.decode()
+    assert html.count('class="peringatan"') == 1
+    kotak = html.split('<div class="peringatan">')[1].split("</div>")[0]
+    assert "Shift Andi" in kotak and "ada 3 data menunggu" in kotak
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Semua HP baru sync dan tidak ada shift lama | Tidak ada kotak peringatan |
| Satu shift terbuka 25 jam dan satu HP belum sync 30 jam | Satu kotak berisi dua kalimat |
| Omzet Rp1.563.681.000 di layar 320 px | Satu baris, tidak terpotong |
| Belum ada penjualan hari ini | `Rp0`, `0`, `0`, `Rp0`, tanpa error |

## Kriteria selesai

- [ ] Test `test_peringatan_beranda_satu_kotak_dan_hilang_kalau_kosong` lulus.
- [ ] Di `views.py` hanya `Beranda.get_context_data` yang berubah.
- [ ] Test lama tidak berubah. Di `test_dashboard_tampilan.py`, dua baris `import` bertambah atau berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py)
grep -c 'class="peringatan"' backend/reports/templates/reports/beranda.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `51 passed`, lalu `1`, lalu hanya `test_dashboard_tampilan.py`, lalu hanya empat file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
