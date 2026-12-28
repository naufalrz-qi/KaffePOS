# T90: Kolom nama tidak lagi patah per huruf, dan petunjuk biaya ganda

- Kotak: A
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: -

## Tujuan

Dua saran dari Gerbang T89. Di HP, nama outlet di Kas keluar patah setiap dua atau tiga huruf, jadi satu baris bisa setinggi 385 px. Kolom nama di Laba rugi juga bisa menjadi 38 px di tablet. Selain itu, form pengeluaran belum mengingatkan bahwa belanja untuk menu ber-HPP manual bisa terhitung dua kali.

## Wajib dibaca

- `docs/tugas/PAPAN-PAKET-10.md`: saran S1 dan S2 di bagian Catatan

## Boleh diubah

- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/finance/templates/finance/kas_keluar.html` (ubah)
- `backend/finance/templates/finance/pengeluaran_form.html` (ubah)
- `backend/tests/test_finance.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Hanya tampilan dan teks. Tidak ada perhitungan, alamat, atau data yang berubah.
- Kelas `barang` dan `tempat` sekarang selalu punya lebar minimum. Tabel yang tidak muat digulir di dalam kotaknya sendiri, seperti sebelumnya.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T90-kolom-nama-dan-petunjuk.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/dashboard/templates/dashboard/_gaya.html`**: lebar minimum 9rem untuk `.barang` dan `.tempat`. Di layar HP, `.barang` tetap memakai aturan 6rem yang sudah ada di bawahnya.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index c9100d7..a6a5ba6 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -48,7 +48,7 @@
 
   .overflow-auto { padding: 4px 8px }
   table { margin: 0 }
-  td, th { padding: 12px; background: none } td > input[inputmode] { min-width: 7rem; margin: 0 } td > select { min-width: 11rem; margin: 0 } form td, .barang { overflow-wrap: anywhere }
+  td, th { padding: 12px; background: none } td > input[inputmode] { min-width: 7rem; margin: 0 } td > select { min-width: 11rem; margin: 0 } form td, .barang { overflow-wrap: anywhere } .barang, .tempat { min-width: 9rem }
   thead th, tfoot td { --pico-border-width: 1px; --pico-font-weight: 400 }
   thead th { --pico-color: #475569; font-size: .875rem }
   tbody tr:last-child > * { border-bottom: 0 }
```

**`backend/finance/templates/finance/kas_keluar.html`**: kelas `tempat` di kolom Dari.

```diff
diff --git a/backend/finance/templates/finance/kas_keluar.html b/backend/finance/templates/finance/kas_keluar.html
index 843e39f..d483f33 100644
--- a/backend/finance/templates/finance/kas_keluar.html
+++ b/backend/finance/templates/finance/kas_keluar.html
@@ -6,9 +6,9 @@
 {% if kinds.rows %}
 {% if more %}<p><small>Baru {{ kinds.rows|length }} kas keluar terbaru yang tampil. Persempit tanggalnya untuk melihat yang lain.</small></p>{% endif %}
 <form method="post">{% csrf_token %}
-<div class="overflow-auto"><table><thead><tr><th class="barang">Catatan</th><th class="angka">Jumlah</th><th>Jenis</th><th>Dari</th></tr></thead><tbody>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Catatan</th><th class="angka">Jumlah</th><th>Jenis</th><th class="tempat">Dari</th></tr></thead><tbody>
 {% for m, jenis in kinds.rows %}<tr><td class="barang">{{ m.note|default:"-" }}</td><td class="angka">{{ m.amount|rupiah }}</td><td>{{ jenis }}{{ jenis.errors }}</td>
-<td>{{ m.shift.outlet.name }}<br><small>{{ m.staff.display_name }}, {{ m.at|date:"d/m/Y H:i" }}</small></td></tr>{% endfor %}
+<td class="tempat">{{ m.shift.outlet.name }}<br><small>{{ m.staff.display_name }}, {{ m.at|date:"d/m/Y H:i" }}</small></td></tr>{% endfor %}
 </tbody></table></div>
 <button type="submit">Simpan</button></form>
 {% elif kinds %}<p>{% if form.belum.value %}Semua kas keluar di tanggal ini sudah dipilih jenisnya.{% else %}Belum ada kas keluar di tanggal ini.{% endif %}</p>{% endif %}
```

**`backend/finance/templates/finance/pengeluaran_form.html`**: satu kalimat petunjuk.

```diff
diff --git a/backend/finance/templates/finance/pengeluaran_form.html b/backend/finance/templates/finance/pengeluaran_form.html
index 716e7b9..9c5d074 100644
--- a/backend/finance/templates/finance/pengeluaran_form.html
+++ b/backend/finance/templates/finance/pengeluaran_form.html
@@ -1,6 +1,6 @@
 {% extends "finance/base.html" %}
 {% block isi %}
 <h2>Catat pengeluaran</h2>
-<p><small>Beli bahan dicatat di <a href="{% url 'pembelian_create' %}">Pembelian</a>, bukan di sini, supaya biayanya tidak terhitung dua kali.</small></p>
+<p><small>Beli bahan dicatat di <a href="{% url 'pembelian_create' %}">Pembelian</a>, bukan di sini, supaya biayanya tidak terhitung dua kali. Belanja untuk menu yang memakai HPP manual dicatat di sini dengan kategori yang tidak masuk laba rugi, karena HPP-nya sudah dihitung saat terjual.</small></p>
 <form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit">Simpan</button></form>
 {% endblock %}
```

**`backend/tests/test_finance.py`**: satu test baru, dan satu pemeriksaan tambahan di test lama.

```diff
diff --git a/backend/tests/test_finance.py b/backend/tests/test_finance.py
index 4dbfe67..3158b06 100644
--- a/backend/tests/test_finance.py
+++ b/backend/tests/test_finance.py
@@ -89,6 +89,11 @@ def test_isian_yang_salah_ditolak(owner_client, ubah, pesan):
     assert r.status_code == 200 and pesan in teks(r) and not Expense.objects.exists()
 
 
+def test_form_mengingatkan_biaya_yang_bisa_terhitung_dua_kali(owner_client):
+    isi = teks(owner_client.get(reverse("pengeluaran_create")))
+    assert "Beli bahan dicatat di Pembelian" in isi and "HPP manual dicatat di sini dengan kategori yang tidak masuk laba rugi" in isi
+
+
 def test_kategori_nonaktif_tidak_bisa_dipilih(owner_client):
     data = isian("Gaji")
     ExpenseCategory.objects.filter(name="Gaji").update(is_active=False)
@@ -158,6 +163,7 @@ def test_owner_memilih_jenis_kas_keluar(owner_client, ambil):
     ambil(9_000, "tukar receh", "IN")
     lain = str(ExpenseCategory.ready().get(name="Lain-lain").pk)
     html = owner_client.get(reverse("kas_keluar")).content.decode()
+    assert html.count('class="tempat"') == 4  # judul dan tiga baris: tanpa lebar minimum, nama outlet patah per huruf di HP
     assert "tukar receh" not in html and html.count('<option value="" selected>Belum dipilih</option>') == 3
     assert "3 kas keluar disimpan." in pilih(owner_client, (es, "", lain), (setor, "", "DEPOSIT"), (susu, "", "PURCHASE"))
     assert [(m.purpose, m.category and m.category.name) for m in (es, setor, susu)] == [("EXPENSE", "Lain-lain"), ("DEPOSIT", None), ("PURCHASE", None)]
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Kas keluar di layar 375 px, outlet `Gerobak Sudirman` | Kolom Dari 144 px, sebelumnya 49 px |
| Laba rugi tiga outlet di layar 768 px | Kolom nama baris 144 px, sebelumnya 38 px |
| Membuka form Catat pengeluaran | Ada kalimat tentang menu yang memakai HPP manual |

## Kriteria selesai

- [ ] Test baru lulus, dan test lama tidak dilonggarkan.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_tampilan.py)
git status --porcelain
```

Hasil yang diharapkan: `106 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
