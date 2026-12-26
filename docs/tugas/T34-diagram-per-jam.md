# T34: Penjualan per jam tampil sebagai diagram batang

- Kotak: B
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T33

## Tujuan

Owner melihat jam ramai dan jam sepi sekali pandang, di beranda dan di laporan Penjualan. Angka tiap jam tetap bisa dibaca.

## Wajib dibaca

- `docs/RENCANA-UI.md`: bagian 2 dan "Paket 5"
- `backend/reports/templates/reports/beranda.html` dan `backend/reports/templates/reports/laporan.html`: bagian `Per jam`
- `backend/dashboard/templates/dashboard/_gaya.html`: `article`, garis fokus, dan aturan `prefers-reduced-motion`

## Boleh diubah

- `backend/reports/templates/reports/_per_jam.html` (baru)
- `backend/reports/templates/reports/beranda.html` (ubah)
- `backend/reports/templates/reports/laporan.html` (ubah)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Diagram ada di satu file, `_per_jam.html`, dan dipakai dua halaman lewat `include`.
- Bentuknya `<ol>` biasa dengan CSS, tanpa JavaScript dan tanpa gambar.
- Angka tiap jam selalu ada sebagai teks di `<small class="nilai">`, jadi pembaca layar membacanya. Di layar, angka itu muncul menggantikan kalimat `Paling ramai …` saat batangnya ditunjuk, disentuh, atau difokus dengan Tab.
- Tinggi batang berasal dari `persen`. Batang terkecil setinggi 2 px. Jam tanpa penjualan tidak punya batang.
- Di HP, kalau batangnya 13 atau lebih, label jam ditampilkan berselang satu supaya tidak bertumpuk.
- Batang tumbuh sekali selama 300 ms saat halaman dibuka, dan diam kalau perangkat meminta gerak dikurangi.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T34-diagram-per-jam.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/reports/templates/reports/_per_jam.html`**: isi diagram.

```diff
diff --git a/backend/reports/templates/reports/_per_jam.html b/backend/reports/templates/reports/_per_jam.html
new file mode 100644
index 0000000..d3ce620
--- /dev/null
+++ b/backend/reports/templates/reports/_per_jam.html
@@ -0,0 +1,8 @@
+{# Diagram batang per jam. Angka tiap jam selalu ada sebagai teks; di layar tampil saat batangnya disentuh, ditunjuk, atau difokus. #}
+{% load rupiah %}{% if per_jam %}
+{% with ramai=per_jam|dictsortreversed:"omzet"|first %}<p class="ramai"><small>Paling ramai {{ ramai.label|stringformat:"02d" }}:00 · Rp{{ ramai.omzet|rupiah }}</small></p>{% endwith %}
+<ol class="per-jam">
+  {% for r in per_jam %}<li tabindex="0"><small class="nilai">{{ r.label|stringformat:"02d" }}:00 · {{ r.transaksi }} transaksi · Rp{{ r.omzet|rupiah }}</small><span class="batang"{% if r.omzet %} style="--persen: {{ r.persen }}"{% endif %}></span><small aria-hidden="true">{{ r.label|stringformat:"02d" }}</small></li>
+  {% endfor %}
+</ol>
+{% else %}<p>Belum ada penjualan.</p>{% endif %}
```

**`backend/reports/templates/reports/beranda.html`**: daftar batang lama diganti diagram.

```diff
diff --git a/backend/reports/templates/reports/beranda.html b/backend/reports/templates/reports/beranda.html
index bcd00a6..001c6b9 100644
--- a/backend/reports/templates/reports/beranda.html
+++ b/backend/reports/templates/reports/beranda.html
@@ -11,8 +11,8 @@
   <article><small>Item terjual</small><h3>{{ s.item }}</h3></article>
   <article><small>Rata-rata</small><h3>Rp{{ s.rata_rata|rupiah }}</h3></article>
 </div>
-<h4>Per jam</h4>
-{% for r in per_jam %}<label>{{ r.label|stringformat:"02d" }}:00 · Rp{{ r.omzet|rupiah }}<progress value="{{ r.persen }}" max="100"></progress></label>{% empty %}<p>Belum ada penjualan hari ini.</p>{% endfor %}
+<article><h4>Per jam</h4>
+{% include "reports/_per_jam.html" %}</article>
 <h4>Per outlet</h4>
 <div class="overflow-auto"><table><thead><tr><th>Outlet</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
 {% for r in per_outlet %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
```

**`backend/reports/templates/reports/laporan.html`**: daftar batang lama diganti diagram.

```diff
diff --git a/backend/reports/templates/reports/laporan.html b/backend/reports/templates/reports/laporan.html
index 55cb0e1..83619a3 100644
--- a/backend/reports/templates/reports/laporan.html
+++ b/backend/reports/templates/reports/laporan.html
@@ -30,8 +30,8 @@
 <div class="overflow-auto"><table><thead><tr><th>Staf</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
 {% for r in per_staf %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
-<h4>Per jam</h4>
-{% for r in per_jam %}<label>{{ r.label|stringformat:"02d" }}:00 · {{ r.transaksi }} transaksi · Rp{{ r.omzet|rupiah }}<progress value="{{ r.persen }}" max="100"></progress></label>{% empty %}<p>Belum ada data.</p>{% endfor %}
+<article><h4>Per jam</h4>
+{% include "reports/_per_jam.html" %}</article>
 
 {% elif tab == "laporan_produk" %}
 <h4>Per produk</h4>
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: gaya diagram, dan garis fokus untuk batangnya.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 423b41d..628fb8a 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -18,12 +18,20 @@
   small { color: #475569; font-size: .875rem }
   .container { max-width: 1168px; padding-inline: 16px }
   svg { max-width: 100%; height: auto }
-  :is(a, button, summary, [type=checkbox]):focus-visible { outline: 3px solid #0369a1; outline-offset: 2px }
+  :is(a, button, summary, [type=checkbox], [tabindex]):focus-visible { outline: 3px solid #0369a1; outline-offset: 2px }
 
   article, .overflow-auto { margin-bottom: 24px; border-radius: 16px; background: #fff }
   article { padding: 24px }
   article > :last-child, article form > :last-child { margin-bottom: 0 }
 
+  .ramai { margin-bottom: 12px }
+  .per-jam { display: flex; position: relative; margin: 0; padding: 0 }
+  .per-jam li { display: flex; flex: 1; flex-direction: column; align-items: center; justify-content: flex-end; min-width: 0; height: 192px; margin: 0; border-radius: 8px; list-style: none }
+  .per-jam li > small:last-child { display: flex; justify-content: center; width: 100%; padding-top: 6px; border-top: 1px solid #cbd5e1; white-space: nowrap }
+  .batang { width: 56%; max-width: 40px; height: calc(var(--persen, 0) * 1.6px); border-radius: 4px 4px 0 0; background: #0369a1 } .batang[style] { min-height: 2px }
+  .nilai { position: absolute; inset: -36px 0 auto; padding-bottom: 8px; background: #fff; opacity: 0; pointer-events: none }
+  .per-jam li:is(:hover, :focus) .nilai { opacity: 1 } .per-jam:has(li:is(:hover, :focus)) li:not(:hover, :focus) .batang { opacity: .35 }
+
   .overflow-auto { padding: 4px 8px }
   table { margin: 0 }
   td, th { padding: 12px; background: none }
@@ -71,5 +79,9 @@
     .atas .lebar .nama { flex: 1; overflow: hidden; padding: 0; text-align: right; text-overflow: ellipsis; white-space: nowrap }
   }
   @media (min-width: 48rem) { .container { padding-inline: 24px } }
-  @media (prefers-reduced-motion: no-preference) { @view-transition { navigation: auto } }
+  @media (max-width: 47.99rem) { article { padding: 16px } .per-jam:has(> :nth-child(13)) > :nth-child(even) > small:last-child { color: transparent } }
+  @media (prefers-reduced-motion: no-preference) {
+    @view-transition { navigation: auto }
+    .batang { transform-origin: bottom; animation: tumbuh .3s ease-out } @keyframes tumbuh { from { transform: scaleY(0) } }
+  }
 </style>
```

**`backend/tests/test_dashboard_tampilan.py`**: test diagram.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index a680f0e..ce72ccf 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -112,3 +112,16 @@ def test_member_rata_kanan_dan_yang_bermasalah_merah(owner_client, tctx):
     html = owner_client.get(reverse("member_detail", args=[member.pk])).content.decode()
     assert kolom_angka(html) == {"Stamp"} and '<mark class="bahaya"><strong>-3</strong></mark>' in html
     assert '<mark class="bahaya">Diblokir' in html
+
+
+@pytest.mark.parametrize("halaman", ["home", "laporan"])
+def test_diagram_per_jam_bisa_dibaca_sebagai_teks(owner_client, tctx, outlet, halaman):
+    assert "Belum ada penjualan." in owner_client.get(reverse(halaman)).content.decode()
+    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate())
+    make_sale(shift, 30000, hour=8)
+    make_sale(shift, 60000, hour=11)
+    html = owner_client.get(reverse(halaman)).content.decode()
+    assert re.findall(r'<small class="nilai">(.*?)</small>', html) == [
+        "08:00 · 1 transaksi · Rp30.000", "09:00 · 0 transaksi · Rp0", "10:00 · 0 transaksi · Rp0", "11:00 · 1 transaksi · Rp60.000"]
+    assert re.findall(r"--persen: (\d+)", html) == ["50", "100"]  # jam kosong tidak punya batang
+    assert "Paling ramai 11:00 · Rp60.000" in html
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Penjualan jam 8 dan 11 | Empat jam, dua batang, dan `Paling ramai 11:00 · Rp60.000` |
| Batang jam 9 difokus | `09:00 · 0 transaksi · Rp0` |
| Belum ada penjualan | `Belum ada penjualan.`, tanpa diagram dan tanpa error |

## Kriteria selesai

- [ ] Kedua kasus `test_diagram_per_jam_bisa_dibaca_sebagai_teks` lulus.
- [ ] Tidak ada `<progress` lagi di `beranda.html` dan `laporan.html`.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py)
grep -c "<progress" backend/reports/templates/reports/beranda.html backend/reports/templates/reports/laporan.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `50 passed`, lalu dua baris berakhiran `:0`, lalu hanya `test_dashboard_tampilan.py` yang bertambah barisnya, lalu hanya lima file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
