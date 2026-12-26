# T37: Detail transaksi disusun seperti struk

- Kotak: B
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T36

## Tujuan

Owner membaca detail transaksi seperti membaca struk: item, rincian, lalu pembayaran. Di HP tabelnya tidak perlu digeser ke samping.

## Wajib dibaca

- `docs/RENCANA-UI.md`: "Paket 5"
- `backend/reports/templates/reports/transaksi_detail.html`
- `backend/tests/test_dashboard_tampilan.py`: `test_detail_transaksi_rata_kanan_dan_void_merah`
- `backend/tests/test_transaksi.py`: teks yang diperiksa di halaman detail

## Boleh diubah

- `backend/reports/templates/reports/transaksi_detail.html` (ubah)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Tabelnya dua kolom: `Item` dan `Jumlah`. Jumlah barang dan harga satuan pindah ke bawah nama item, misalnya `2 × 18.000`.
- Diskon item hanya ditulis kalau ada, sebagai `Diskon item -2.000`. `Total diskon` juga ditulis dengan tanda minus.
- `Total` lebih besar dari baris lain. Pembayaran ada di bawahnya.
- Lebar struk paling besar 480 px. Form void dan siapa yang boleh memakainya tidak berubah.
- Satu harapan di test lama memang berubah: kolom rata kanan di halaman ini tinggal `Jumlah`, karena kolom Qty, Harga, dan Diskon sudah tidak ada. Penggantinya memeriksa seluruh isi struk.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T37-detail-transaksi.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/reports/templates/reports/transaksi_detail.html`**: susunan struk.

```diff
diff --git a/backend/reports/templates/reports/transaksi_detail.html b/backend/reports/templates/reports/transaksi_detail.html
index c46963d..28516a3 100644
--- a/backend/reports/templates/reports/transaksi_detail.html
+++ b/backend/reports/templates/reports/transaksi_detail.html
@@ -8,17 +8,19 @@
 <p>{{ sale.created_at|date:"d/m/Y H:i" }} WIB · {{ sale.outlet.name }} · {{ sale.device.name }} · kasir {{ sale.staff.display_name }}{% if sale.customer_label %} · pelanggan {{ sale.customer_label }}{% endif %}</p>
 {% if sale.member %}<p>Member: {% if is_owner %}<a href="{% url 'member_detail' sale.member_id %}">{{ sale.member.username|default:"(sudah dihapus)" }}</a>{% else %}{{ sale.member.username|default:"(sudah dihapus)" }}{% endif %} · +{{ sale.stamps_earned }} stamp</p>
 {% elif sale.member_ref %}<p>Member tidak ditemukan: {{ sale.member_ref }}</p>{% endif %}
-<div class="overflow-auto"><table><thead><tr><th>Item</th><th class="angka">Qty</th><th class="angka">Harga</th><th class="angka">Diskon</th><th class="angka">Jumlah</th></tr></thead><tbody>
-{% for i in items %}<tr><td>{{ i.name }}{% if i.is_reward %} <small>(reward)</small>{% endif %}{% for m in i.modifiers.all %}<br><small>{{ m.name }}{% if m.price_delta %} +{{ m.price_delta|rupiah }}{% endif %}</small>{% endfor %}{% if i.note %}<br><small>Catatan: {{ i.note }}</small>{% endif %}</td>
-<td class="angka">{{ i.qty }}</td><td class="angka">{{ i.unit_price|rupiah }}</td><td class="angka">{{ i.discount|rupiah }}</td><td class="angka">{{ i.line_total|rupiah }}</td></tr>{% endfor %}
+<article class="struk"><div class="overflow-auto"><table><thead><tr><th>Item</th><th class="angka">Jumlah</th></tr></thead><tbody>
+{% for i in items %}<tr><td>{{ i.name }}{% if i.is_reward %} <small>(reward)</small>{% endif %}
+  <br><small>{{ i.qty }} × {{ i.unit_price|rupiah }}</small>{% for m in i.modifiers.all %}<br><small>{{ m.name }}{% if m.price_delta %} +{{ m.price_delta|rupiah }}{% endif %}</small>{% endfor %}
+  {% if i.discount %}<br><small>Diskon item -{{ i.discount|rupiah }}</small>{% endif %}{% if i.note %}<br><small>Catatan: {{ i.note }}</small>{% endif %}</td>
+<td class="angka">{{ i.line_total|rupiah }}</td></tr>{% endfor %}
 </tbody><tfoot>
-<tr><td colspan="4">Subtotal</td><td class="angka">{{ sale.subtotal|rupiah }}</td></tr>
-{% if sale.discount_total %}<tr><td colspan="4">Total diskon, termasuk diskon item{% if sale.discount_reason %} ({{ sale.discount_reason }}){% endif %}{% if sale.discount_approved_by %}, disetujui {{ sale.discount_approved_by.display_name }}{% endif %}</td><td class="angka">{{ sale.discount_total|rupiah }}</td></tr>{% endif %}
-{% if sale.tax_enabled %}<tr><td colspan="4">Pajak{% if sale.tax_inclusive %} (sudah termasuk di harga){% endif %}</td><td class="angka">{{ sale.tax_total|rupiah }}</td></tr>{% endif %}
-{% if sale.rounding %}<tr><td colspan="4">Pembulatan</td><td class="angka">{{ sale.rounding|rupiah }}</td></tr>{% endif %}
-<tr><td colspan="4"><strong>Total</strong></td><td class="angka"><strong>{{ sale.total|rupiah }}</strong></td></tr>
-{% for p in payments %}<tr><td colspan="4">{{ p.get_method_display }}{% if p.reference %} · {{ p.reference }}{% endif %}{% if p.change_amount %} · diterima {{ p.tendered|rupiah }}, kembali {{ p.change_amount|rupiah }}{% endif %}</td><td class="angka">{{ p.amount|rupiah }}</td></tr>{% endfor %}
-</tfoot></table></div>
+<tr><td>Subtotal</td><td class="angka">{{ sale.subtotal|rupiah }}</td></tr>
+{% if sale.discount_total %}<tr><td>Total diskon, termasuk diskon item{% if sale.discount_reason %} ({{ sale.discount_reason }}){% endif %}{% if sale.discount_approved_by %}, disetujui {{ sale.discount_approved_by.display_name }}{% endif %}</td><td class="angka">-{{ sale.discount_total|rupiah }}</td></tr>{% endif %}
+{% if sale.tax_enabled %}<tr><td>Pajak{% if sale.tax_inclusive %} (sudah termasuk di harga){% endif %}</td><td class="angka">{{ sale.tax_total|rupiah }}</td></tr>{% endif %}
+{% if sale.rounding %}<tr><td>Pembulatan</td><td class="angka">{{ sale.rounding|rupiah }}</td></tr>{% endif %}
+<tr class="total"><td>Total</td><td class="angka">{{ sale.total|rupiah }}</td></tr>
+{% for p in payments %}<tr><td>{{ p.get_method_display }}{% if p.reference %} · {{ p.reference }}{% endif %}{% if p.change_amount %} · diterima {{ p.tendered|rupiah }}, kembali {{ p.change_amount|rupiah }}{% endif %}</td><td class="angka">{{ p.amount|rupiah }}</td></tr>{% endfor %}
+</tfoot></table></div></article>
 {% if is_owner and sale.status == "COMPLETED" %}
 <h4>Void</h4>
 {% if sale.voidable %}
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: lebar struk dan ukuran Total.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 898193d..67191ff 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -40,6 +40,7 @@
   .nilai { position: absolute; inset: -36px 0 auto; padding-bottom: 8px; background: #fff; opacity: 0; pointer-events: none }
   .per-jam li:is(:hover, :focus) .nilai { opacity: 1 } .per-jam:has(li:is(:hover, :focus)) li:not(:hover, :focus) .batang { opacity: .35 }
 
+  .struk { max-width: 480px } .struk .total td { padding-top: 16px; font-size: 1.25rem; font-weight: 600 }
   .isian { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 0 12px } .isian > label { flex: 1 1 140px; min-width: 0; margin: 0 } .isian > label:has(> [type=search]) { flex-basis: 175px } .isian > label:has(> [type=checkbox]) { flex-wrap: nowrap; margin-bottom: 16px }
   .aksi { margin-bottom: 16px; white-space: nowrap } .aksi > * { margin: 0 }
 
```

**`backend/tests/test_dashboard_tampilan.py`**: harapan baru untuk isi struk.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 74d2a92..b9a2f03 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -99,7 +99,10 @@ def test_angka_laporan_rata_kanan(owner_client, penjualan, halaman, angka):
 def test_detail_transaksi_rata_kanan_dan_void_merah(owner_client, penjualan):
     normal, batal = Sale.objects.order_by("total")
     html = owner_client.get(reverse("transaksi_detail", args=[normal.pk])).content.decode()
-    assert kolom_angka(html) == {"Qty", "Harga", "Diskon", "Jumlah"} and 'class="bahaya"' not in html
+    assert kolom_angka(html) == {"Jumlah"} and 'class="bahaya"' not in html
+    struk = " ".join(re.sub(r"<[^>]+>", " ", html.split('<article class="struk">')[1].split("</article>")[0]).split())
+    assert struk == ("Item Jumlah Es Kopi Susu 1 × 18.000 Besar +5.000 18.000 Subtotal 20.000 "
+                     "Total diskon, termasuk diskon item -2.000 Total 18.000 Tunai 18.000")
     html = owner_client.get(reverse("transaksi_detail", args=[batal.pk])).content.decode()
     assert '<mark class="bahaya">Dibatalkan' in html
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Es Kopi Susu 1 × 18.000 dengan `Besar +5.000` | Dua baris kecil di bawah nama item, `18.000` di kanan |
| Transaksi tanpa diskon | Tidak ada baris diskon |
| Transaksi yang di-void | Lencana merah `Dibatalkan oleh …` seperti sebelumnya |
| Void tanpa alasan (salah) | Tetap ditolak seperti sebelumnya |

## Kriteria selesai

- [ ] Test `test_detail_transaksi_rata_kanan_dan_void_merah` lulus.
- [ ] Tidak ada `colspan` lagi di `transaksi_detail.html`.
- [ ] Test lama lain tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_transaksi.py)
grep -c "colspan" backend/reports/templates/reports/transaksi_detail.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `43 passed`, lalu `0`, lalu hanya `test_dashboard_tampilan.py` dengan satu baris diganti dan tiga baris bertambah, lalu hanya tiga file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
