# T46: Petunjuk pasang dilipat, dan stamp muncul berurutan

- Kotak: A
- Fitur: Kartu member (Paket 6)
- Bergantung pada: T45

## Tujuan

Pelanggan lama tidak lagi melewati petunjuk pasang yang panjang setiap membuka kartu. Pelanggan yang baru membuka kartunya tetap diarahkan memasangnya di layar utama (PRD C-07). Stamp yang terisi muncul berurutan sekali.

## Wajib dibaca

- `backend/card/templates/card/kartu.html`: seluruh file
- `backend/card/templates/card/base.html`: `.box`, `summary`, `.slots`, dan `@media (display-mode: standalone)`
- `backend/card/views.py`: fungsi `card`
- `backend/loyalty/members.py`: `activate_card`
- `backend/tests/test_card.py`: `opened` dan fixture `member`

## Boleh diubah

- `backend/card/templates/card/kartu.html` (ubah)
- `backend/card/views.py` (ubah)
- `backend/tests/test_card.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Petunjuk pasang menjadi `<details class="box install">` dengan judul `Simpan kartu di layar utama`. Isinya terbuka (`open`) selama 15 menit setelah kartu diaktifkan, sesudah itu tertutup.
- Kalimat `Alamat halaman ini khusus untuk kartu kamu, jadi jangan dibagikan.` pindah ke keterangan di bawah kartu. Tujuannya supaya tetap terlihat saat petunjuk dilipat, dan saat kartu dibuka dari layar utama.
- Tiap stamp terisi muncul 200 ms. Jedanya dibagi rata, jadi seluruhnya selesai paling lama 400 ms, juga untuk aturan 50 stamp.
- Kalau HP disetel mengurangi gerak (`prefers-reduced-motion`), tidak ada gerak.
- `<li class="on">` tidak ditambah atribut apa pun, karena dihitung oleh test lama. Jedanya ditulis di blok `<style>`.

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
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T46-petunjuk-dan-gerak-stamp.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/card/templates/card/kartu.html`**: petunjuk dilipat, satu kalimat pindah, dan gerak stamp.

```diff
diff --git a/backend/card/templates/card/kartu.html b/backend/card/templates/card/kartu.html
index b29fdbc..1da1584 100644
--- a/backend/card/templates/card/kartu.html
+++ b/backend/card/templates/card/kartu.html
@@ -3,6 +3,13 @@
   <link rel="manifest" href="{% url 'card_manifest' key %}">
   <link rel="apple-touch-icon" href="{% url 'card_icon' tenant.pk 180 %}">
   <meta name="apple-mobile-web-app-title" content="{{ tenant.name }}">
+  <style>
+    .box.install { padding-block: 4px } .box.install[open] { padding-bottom: 16px }
+    @media (prefers-reduced-motion: no-preference) {
+      .slots li.on { animation: stamp .2s ease-out backwards } @keyframes stamp { from { opacity: 0; scale: .5 } }
+      {% for on in slots %}{% if on %}.slots li.on:nth-child({{ forloop.counter }}) { animation-delay: {% widthratio forloop.counter0 filled 200 %}ms } {% endif %}{% endfor %}
+    }
+  </style>
 {% endblock %}
 {% block content %}
 <div class="card">
@@ -17,14 +24,13 @@
   {% if member.stamp_balance < 0 %}<p class="ready">Saldo kamu {{ member.stamp_balance }} stamp karena ada transaksi yang dibatalkan.</p>{% endif %}
   {% if expires %}<p><small>Stamp hangus {{ expires|date:"j F Y" }} kalau tidak ada transaksi sampai tanggal itu.</small></p>{% endif %}
 </div>
-<p class="muted">Tunjukkan QR ini ke kasir setiap beli. Diperbarui {{ now|date:"j M, H:i" }} WIB.</p>
-<div class="box install">
-  <h2>Simpan kartu di layar utama</h2>
+<p class="muted">Tunjukkan QR ini ke kasir setiap beli. Diperbarui {{ now|date:"j M, H:i" }} WIB. Alamat halaman ini khusus untuk kartu kamu, jadi jangan dibagikan.</p>
+<details class="box install"{% if baru %} open{% endif %}><summary>Simpan kartu di layar utama</summary>
   <p>Biar tidak perlu scan QR lagi:</p>
   <p><strong>iPhone</strong> (Safari): ketuk tombol Bagikan, lalu "Tambah ke Layar Utama".<br>
      <strong>Android</strong> (Chrome): ketuk menu ⋮, lalu "Tambahkan ke layar utama".</p>
-  <p class="muted">Menunya tidak ada? Buka halaman ini di Safari atau Chrome dulu. Alamat halaman ini khusus untuk kartu kamu, jadi jangan dibagikan.</p>
-</div>
+  <p class="muted">Menunya tidak ada? Buka halaman ini di Safari atau Chrome dulu.</p>
+</details>
 <nav><a href="{% url 'card_history' key %}">Riwayat stamp</a><a href="{% url 'card_privacy' %}">Privasi</a><a href="{% url 'card_delete' key %}">Hapus data saya</a></nav>
 <script>
   if ("serviceWorker" in navigator) {
```

**`backend/card/views.py`**: `baru` untuk membuka petunjuk setelah aktivasi.

```diff
diff --git a/backend/card/views.py b/backend/card/views.py
index df1b5f7..cd77970 100644
--- a/backend/card/views.py
+++ b/backend/card/views.py
@@ -1,5 +1,6 @@
 """Kartu member untuk pelanggan (PRD §8.6, desain §8.2)."""
 import io
+from datetime import timedelta
 from functools import wraps
 
 import segno
@@ -93,6 +94,7 @@ def card(request, member):
     per = rule.stamps_per_reward if rule else 0
     filled = balance % per if per else 0
     page = _page(request, "kartu", member.tenant, member=member, key=request.card_key, now=timezone.now(),
+                 baru=timezone.now() - member.card_activated_at < timedelta(minutes=15),  # petunjuk pasang terbuka (PRD C-07)
                  qr=mark_safe(segno.make(f"KP1:{member.code}", micro=False).svg_inline(border=2, light="#fff", omitsize=True)),
                  per=per, filled=filled, left=per - filled, slots=[n < filled for n in range(per)],
                  rewards=balance // per if per else 0,
```

**`backend/tests/test_card.py`**: dua test baru.

```diff
diff --git a/backend/tests/test_card.py b/backend/tests/test_card.py
index 55af354..feb3e7e 100644
--- a/backend/tests/test_card.py
+++ b/backend/tests/test_card.py
@@ -148,3 +148,23 @@ def test_layar_pembuka_sewarna_dengan_halaman(web, member):
     url = opened(web)
     latar = re.search(r"body { margin: 0; background: (#\w+);", web.get(url).content.decode())[1]
     assert json.loads(web.get(f"{url}manifest.webmanifest").content)["background_color"] == latar
+
+
+def test_petunjuk_pasang_terbuka_hanya_setelah_aktivasi(web, member):
+    url = opened(web)
+    assert '<details class="box install" open>' in web.get(url).content.decode()
+    Member.objects.update(card_activated_at=timezone.now() - timedelta(minutes=16))
+    page = web.get(url).content.decode()
+    assert '<details class="box install"><summary>Simpan kartu di layar utama</summary>' in page
+    assert "jangan dibagikan" in page.split("<details")[0]
+
+
+@pytest.mark.parametrize("per, isi", [(10, 9), (50, 49), (1, 0)])
+def test_stamp_muncul_berurutan_paling_lama_400_ms(web, member, per, isi):
+    StampRule.objects.update(stamps_per_reward=per)
+    url = opened(web)
+    Member.objects.update(stamp_balance=isi)
+    page = web.get(url).content.decode()
+    jeda = [int(n) for n in re.findall(r"animation-delay: (\d+)ms", page)]
+    assert len(jeda) == isi == page.count('<li class="on">') and jeda == sorted(set(jeda))
+    assert max(jeda, default=0) + 200 <= 400 and "stamp .2s" in page
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Kartu dibuka 1 menit setelah aktivasi | Petunjuk terbuka |
| Kartu dibuka 16 menit setelah aktivasi | Petunjuk tertutup, larangan membagikan alamat tetap terlihat |
| 9 dari 10 stamp | Jeda 0 sampai 178 ms, selesai di 378 ms |
| 0 stamp | Tidak ada gerak dan tidak ada error |
| QR aktivasi yang sudah dipakai dibuka di HP lain (salah) | Status 410 seperti sekarang |

## Kriteria selesai

- [ ] `test_petunjuk_pasang_terbuka_hanya_setelah_aktivasi` lulus.
- [ ] Tiga kasus `test_stamp_muncul_berurutan_paling_lama_400_ms` lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_card.py)
grep -c '<li{% if on %} class="on"{% endif %}></li>' backend/card/templates/card/kartu.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `22 passed`, lalu `1`, lalu hanya `test_card.py` yang bertambah barisnya, lalu hanya tiga file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
