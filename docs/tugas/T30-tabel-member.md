# T30: Stamp rata kanan, member diblokir dan saldo minus ditandai merah

- Kotak: A
- Fitur: Fondasi dashboard (Paket 4)
- Bergantung pada: T29

## Tujuan

Owner langsung melihat member yang diblokir dan yang saldo stamp-nya minus.

## Wajib dibaca

- `backend/loyalty/templates/loyalty/member_list.html` dan `backend/loyalty/templates/loyalty/member_detail.html`
- `backend/tests/test_dashboard_tampilan.py`: `kolom_angka` dari T28

## Boleh diubah

- `backend/loyalty/templates/loyalty/member_detail.html` (ubah)
- `backend/loyalty/templates/loyalty/member_list.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)


File lain tidak boleh diubah.

## Kontrak

- Yang ditambahkan hanya `class="angka"` di kolom Stamp dan `class="bahaya"` di lencana `Diblokir` dan saldo minus.
- Kalimat `… member saldonya minus` di atas daftar tetap kuning, karena itu peringatan untuk ditinjau.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, `urls.py`, dan `views.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T30-tabel-member.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/loyalty/templates/loyalty/member_detail.html`**: lencana merah dan kolom Stamp rata kanan.

```diff
diff --git a/backend/loyalty/templates/loyalty/member_detail.html b/backend/loyalty/templates/loyalty/member_detail.html
index 6885191..bef45c2 100644
--- a/backend/loyalty/templates/loyalty/member_detail.html
+++ b/backend/loyalty/templates/loyalty/member_detail.html
@@ -5,11 +5,11 @@
 <p>Data pribadinya dihapus {{ member.anonymized_at|date:"d/m/Y" }}.</p>
 {% else %}
 <h2>{{ member.username }}</h2>
-{% if member.is_blocked %}<p><mark>Diblokir: tidak dapat stamp dan tidak bisa menukar reward.</mark></p>{% endif %}
+{% if member.is_blocked %}<p><mark class="bahaya">Diblokir: tidak dapat stamp dan tidak bisa menukar reward.</mark></p>{% endif %}
 <p>{{ member.phone }} · kode {{ member.code }} · {% if member.card_activated_at %}kartu dibuka {{ member.card_activated_at|date:"d/m/Y" }}{% else %}kartu belum dibuka{% endif %}</p>
 <p><small>Setuju saat daftar di kasir {{ member.consent_at|date:"d/m/Y H:i" }} (versi {{ member.consent_version }}){% if member.self_consent_at %}; setuju sendiri di kartu {{ member.self_consent_at|date:"d/m/Y H:i" }} (versi {{ member.self_consent_version }}){% endif %}.</small></p>
 {% endif %}
-<p>Saldo stamp: {% if member.stamp_balance < 0 %}<mark><strong>{{ member.stamp_balance }}</strong></mark>{% else %}<strong>{{ member.stamp_balance }}</strong>{% endif %}</p>
+<p>Saldo stamp: {% if member.stamp_balance < 0 %}<mark class="bahaya"><strong>{{ member.stamp_balance }}</strong></mark>{% else %}<strong>{{ member.stamp_balance }}</strong>{% endif %}</p>
 {% if not member.anonymized_at %}
 <details{% if form.errors %} open{% endif %}><summary role="button" class="outline">Koreksi stamp</summary>
 <form method="post">{% csrf_token %}{{ form.as_div }}<button name="adjust" value="1">Simpan koreksi</button></form></details>
@@ -20,10 +20,10 @@
 </div>
 {% endif %}
 <h4>Riwayat stamp</h4>
-<div class="overflow-auto"><table><thead><tr><th>Waktu (WIB)</th><th>Kejadian</th><th>Stamp</th><th>Outlet</th><th>Keterangan</th></tr></thead><tbody>
+<div class="overflow-auto"><table><thead><tr><th>Waktu (WIB)</th><th>Kejadian</th><th class="angka">Stamp</th><th>Outlet</th><th>Keterangan</th></tr></thead><tbody>
 {% for e in ledger %}<tr><td>{{ e.at|date:"d/m/y H:i" }}</td>
 <td>{% if e.kind == "EARN" %}<a href="{% url 'transaksi_detail' e.sale_id %}">{{ e.get_kind_display }}</a>{% else %}{{ e.get_kind_display }}{% endif %}</td>
-<td>{% if e.qty > 0 %}+{% endif %}{{ e.qty }}</td><td>{{ e.outlet.name|default:"-" }}</td><td>{{ e.reason }}{% if e.actor %} ({{ e.actor.display_name }}){% endif %}</td></tr>
+<td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty }}</td><td>{{ e.outlet.name|default:"-" }}</td><td>{{ e.reason }}{% if e.actor %} ({{ e.actor.display_name }}){% endif %}</td></tr>
 {% empty %}<tr><td colspan="5">Belum ada stamp.</td></tr>{% endfor %}
 </tbody></table></div>
 {% endblock %}
```

**`backend/loyalty/templates/loyalty/member_list.html`**: lencana merah dan kolom Stamp rata kanan.

```diff
diff --git a/backend/loyalty/templates/loyalty/member_list.html b/backend/loyalty/templates/loyalty/member_list.html
index f70c220..a22941f 100644
--- a/backend/loyalty/templates/loyalty/member_list.html
+++ b/backend/loyalty/templates/loyalty/member_list.html
@@ -7,9 +7,9 @@
 </form>
 {% if minus and not query %}<p><mark>{{ minus }} member saldonya minus</mark> karena transaksinya dibatalkan setelah stamp ditukar. <a href="?minus=1">Tinjau</a></p>{% endif %}
 {% if query or term %}<p><a href="{% url 'member_list' %}">Tampilkan semua member</a></p>{% endif %}
-<div class="overflow-auto"><table><thead><tr><th>Username</th><th>No HP</th><th>Stamp</th><th>Transaksi terakhir</th><th>Kartu</th></tr></thead><tbody>
-{% for m in object_list %}<tr><td><a href="{% url 'member_detail' m.pk %}">{{ m.username }}</a>{% if m.is_blocked %} <mark>Diblokir</mark>{% endif %}</td><td>{{ m.phone }}</td>
-<td>{% if m.stamp_balance < 0 %}<mark>{{ m.stamp_balance }}</mark>{% else %}{{ m.stamp_balance }}{% endif %}</td><td>{{ m.last_activity_at|date:"d/m/y" }}</td>
+<div class="overflow-auto"><table><thead><tr><th>Username</th><th>No HP</th><th class="angka">Stamp</th><th>Transaksi terakhir</th><th>Kartu</th></tr></thead><tbody>
+{% for m in object_list %}<tr><td><a href="{% url 'member_detail' m.pk %}">{{ m.username }}</a>{% if m.is_blocked %} <mark class="bahaya">Diblokir</mark>{% endif %}</td><td>{{ m.phone }}</td>
+<td class="angka">{% if m.stamp_balance < 0 %}<mark class="bahaya">{{ m.stamp_balance }}</mark>{% else %}{{ m.stamp_balance }}{% endif %}</td><td>{{ m.last_activity_at|date:"d/m/y" }}</td>
 <td>{% if m.card_activated_at %}Aktif{% else %}Belum dibuka{% endif %}</td></tr>
 {% empty %}<tr><td colspan="5">{% if term %}Tidak ada yang cocok.{% else %}Belum ada member.{% endif %}</td></tr>{% endfor %}
 </tbody></table></div>
```

**`backend/tests/test_dashboard_tampilan.py`**: test member.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 16a4fb5..a680f0e 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -8,6 +8,8 @@ from django.utils import timezone
 from catalog.models import Category, Product
 from core.audit import record
 from core.models import AuditLog, Device
+from loyalty.models import Member
+from loyalty.stamps import post
 from sales.models import Sale
 from tests.factories import make_sale, make_shift, make_staff
 
@@ -99,3 +101,14 @@ def test_detail_transaksi_rata_kanan_dan_void_merah(owner_client, penjualan):
     assert kolom_angka(html) == {"Qty", "Harga", "Diskon", "Jumlah"} and 'class="bahaya"' not in html
     html = owner_client.get(reverse("transaksi_detail", args=[batal.pk])).content.decode()
     assert '<mark class="bahaya">Dibatalkan' in html
+
+
+def test_member_rata_kanan_dan_yang_bermasalah_merah(owner_client, tctx):
+    member = Member.objects.create(code="AB12CD34", phone="+6281234567890", username="budikopi", is_blocked=True,
+                                   consent_at=timezone.now(), consent_version="2026-12")
+    post(member, "ADJUST", -3, reason="salah hitung")
+    html = owner_client.get(reverse("member_list")).content.decode()
+    assert kolom_angka(html) == {"Stamp"} and "budikopi" in html
+    html = owner_client.get(reverse("member_detail", args=[member.pk])).content.decode()
+    assert kolom_angka(html) == {"Stamp"} and '<mark class="bahaya"><strong>-3</strong></mark>' in html
+    assert '<mark class="bahaya">Diblokir' in html
```


## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Member dengan saldo 5 | `5` rata kanan tanpa lencana |
| Member dengan saldo -3 | `-3` di lencana merah |
| Member diblokir | `Diblokir` di lencana merah |
| Koreksi stamp sampai saldo di bawah nol (salah) | Tetap ditolak seperti sebelumnya |

## Kriteria selesai

- [ ] Test `test_member_rata_kanan_dan_yang_bermasalah_merah` lulus.
- [ ] Tanpa `class="angka"` dan `class="bahaya"`, isi kedua template sama dengan sebelum kartu ini.
- [ ] Tidak ada test lama yang berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_dashboard_member.py tests/test_loyalty.py)
for f in member_detail member_list; do diff <(git show "HEAD:backend/loyalty/templates/loyalty/$f.html" | tr -d '\r') <(sed 's/ class="angka"//g; s/ class="bahaya"//g' "backend/loyalty/templates/loyalty/$f.html" | tr -d '\r') && echo "$f sama"; done
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `72 passed`, lalu dua baris berakhiran `sama`, lalu hanya `test_dashboard_tampilan.py` dengan 13 baris tambahan, lalu hanya tiga file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test lama gagal. Test lama tidak boleh diubah.
- Perintah pembanding mengeluarkan baris apa pun selain dua baris berakhiran `sama`.
