# T29: Angka di beranda, laporan, dan transaksi rata kanan

- Kotak: B
- Fitur: Fondasi dashboard (Paket 4)
- Bergantung pada: T28

## Tujuan

Owner dan manager membandingkan omzet, kas, dan selisih dengan mudah karena angkanya lurus di kanan. Transaksi yang dibatalkan ditandai merah.

## Wajib dibaca

- `backend/reports/templates/reports/beranda.html`, `backend/reports/templates/reports/laporan.html`, `backend/reports/templates/reports/transaksi.html`, dan `backend/reports/templates/reports/transaksi_detail.html`
- `backend/tests/test_dashboard_tampilan.py`: `kolom_angka` dari T28
- `backend/tests/factories.py`: `make_shift`, `make_sale`, dan `make_staff`

## Boleh diubah

- `backend/reports/templates/reports/beranda.html` (ubah)
- `backend/reports/templates/reports/laporan.html` (ubah)
- `backend/reports/templates/reports/transaksi.html` (ubah)
- `backend/reports/templates/reports/transaksi_detail.html` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)


File lain tidak boleh diubah.

## Kontrak

- Yang ditambahkan hanya `class="angka"` di `<th>` dan `<td>`, dan `class="bahaya"` di lencana void. Tidak ada angka, rumus, urutan kolom, atau teks yang berubah.
- Kolom yang rata kanan: Transaksi, Omzet, Jumlah, Qty, Nilai item, Nilai, Total, Harga, Diskon, Modal, Kas seharusnya, Kas fisik, Selisih, dan Data menunggu.
- Baris jumlah di bawah tabel rinciannya juga rata kanan.
- Tabel audit log tidak punya kolom angka dan filenya tidak berubah. Test ikut menjaga pembungkus tabelnya.

Aturan proyek yang berlaku:

- Dashboard tetap Django template dan Pico tanpa proses build. Tidak ada JavaScript, file statis, dan paket baru.
- Teks yang dilihat owner ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, `urls.py`, dan `views.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T29-tabel-laporan.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/reports/templates/reports/beranda.html`**: kolom angka rata kanan.

```diff
diff --git a/backend/reports/templates/reports/beranda.html b/backend/reports/templates/reports/beranda.html
index 88d5145..bcd00a6 100644
--- a/backend/reports/templates/reports/beranda.html
+++ b/backend/reports/templates/reports/beranda.html
@@ -14,20 +14,20 @@
 <h4>Per jam</h4>
 {% for r in per_jam %}<label>{{ r.label|stringformat:"02d" }}:00 · Rp{{ r.omzet|rupiah }}<progress value="{{ r.persen }}" max="100"></progress></label>{% empty %}<p>Belum ada penjualan hari ini.</p>{% endfor %}
 <h4>Per outlet</h4>
-<div class="overflow-auto"><table><thead><tr><th>Outlet</th><th>Transaksi</th><th>Omzet</th></tr></thead><tbody>
-{% for r in per_outlet %}<tr><td>{{ r.label }}</td><td>{{ r.transaksi }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Outlet</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
+{% for r in per_outlet %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Metode bayar</h4>
-<div class="overflow-auto"><table><thead><tr><th>Metode</th><th>Transaksi</th><th>Jumlah</th></tr></thead><tbody>
-{% for r in per_metode %}<tr><td>{{ r.label }}</td><td>{{ r.transaksi }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Metode</th><th class="angka">Transaksi</th><th class="angka">Jumlah</th></tr></thead><tbody>
+{% for r in per_metode %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Produk terlaris</h4>
-<div class="overflow-auto"><table><thead><tr><th>Produk</th><th>Qty</th><th>Nilai item</th></tr></thead><tbody>
-{% for r in terlaris %}<tr><td>{{ r.label }}</td><td>{{ r.qty }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Produk</th><th class="angka">Qty</th><th class="angka">Nilai item</th></tr></thead><tbody>
+{% for r in terlaris %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Device</h4>
-<div class="overflow-auto"><table><thead><tr><th>Device</th><th>Outlet</th><th>Sync terakhir</th><th>Data menunggu (saat sync terakhir)</th><th>Versi</th></tr></thead><tbody>
-{% for d in devices %}<tr><td>{{ d.nama }}</td><td>{{ d.outlet }}</td><td>{{ d.sync|date:"d/m/y H:i"|default:"Belum pernah" }}</td><td>{{ d.menunggu }}</td><td>{{ d.versi }}</td></tr>{% empty %}<tr><td colspan="5">Belum ada device aktif.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Device</th><th>Outlet</th><th>Sync terakhir</th><th class="angka">Data menunggu (saat sync terakhir)</th><th>Versi</th></tr></thead><tbody>
+{% for d in devices %}<tr><td>{{ d.nama }}</td><td>{{ d.outlet }}</td><td>{{ d.sync|date:"d/m/y H:i"|default:"Belum pernah" }}</td><td class="angka">{{ d.menunggu }}</td><td>{{ d.versi }}</td></tr>{% empty %}<tr><td colspan="5">Belum ada device aktif.</td></tr>{% endfor %}
 </tbody></table></div>
 {% endif %}
 {% endblock %}
```

**`backend/reports/templates/reports/laporan.html`**: kolom angka rata kanan di keempat laporan.

```diff
diff --git a/backend/reports/templates/reports/laporan.html b/backend/reports/templates/reports/laporan.html
index 00b77b8..55cb0e1 100644
--- a/backend/reports/templates/reports/laporan.html
+++ b/backend/reports/templates/reports/laporan.html
@@ -15,59 +15,59 @@
 
 {% if tab == "laporan" %}
 <h4>Per hari</h4>
-<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th>Transaksi</th><th>Omzet</th></tr></thead><tbody>
-{% for r in harian %}<tr><td>{{ r.label|date:"d/m/Y" }}</td><td>{{ r.transaksi }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
+{% for r in harian %}<tr><td>{{ r.label|date:"d/m/Y" }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Per outlet</h4>
-<div class="overflow-auto"><table><thead><tr><th>Outlet</th><th>Transaksi</th><th>Omzet</th></tr></thead><tbody>
-{% for r in per_outlet %}<tr><td>{{ r.label }}</td><td>{{ r.transaksi }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Outlet</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
+{% for r in per_outlet %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Per metode bayar</h4>
-<div class="overflow-auto"><table><thead><tr><th>Metode</th><th>Transaksi</th><th>Jumlah</th></tr></thead><tbody>
-{% for r in per_metode %}<tr><td>{{ r.label }}</td><td>{{ r.transaksi }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Metode</th><th class="angka">Transaksi</th><th class="angka">Jumlah</th></tr></thead><tbody>
+{% for r in per_metode %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Per staf</h4>
-<div class="overflow-auto"><table><thead><tr><th>Staf</th><th>Transaksi</th><th>Omzet</th></tr></thead><tbody>
-{% for r in per_staf %}<tr><td>{{ r.label }}</td><td>{{ r.transaksi }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Staf</th><th class="angka">Transaksi</th><th class="angka">Omzet</th></tr></thead><tbody>
+{% for r in per_staf %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.transaksi }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Per jam</h4>
 {% for r in per_jam %}<label>{{ r.label|stringformat:"02d" }}:00 · {{ r.transaksi }} transaksi · Rp{{ r.omzet|rupiah }}<progress value="{{ r.persen }}" max="100"></progress></label>{% empty %}<p>Belum ada data.</p>{% endfor %}
 
 {% elif tab == "laporan_produk" %}
 <h4>Per produk</h4>
-<div class="overflow-auto"><table><thead><tr><th>Produk</th><th>Qty</th><th>Nilai item</th></tr></thead><tbody>
-{% for r in produk %}<tr><td>{{ r.label }}</td><td>{{ r.qty }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Produk</th><th class="angka">Qty</th><th class="angka">Nilai item</th></tr></thead><tbody>
+{% for r in produk %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Per kategori</h4>
-<div class="overflow-auto"><table><thead><tr><th>Kategori</th><th>Qty</th><th>Nilai item</th></tr></thead><tbody>
-{% for r in kategori %}<tr><td>{{ r.label }}</td><td>{{ r.qty }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Kategori</th><th class="angka">Qty</th><th class="angka">Nilai item</th></tr></thead><tbody>
+{% for r in kategori %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Per modifier</h4>
-<div class="overflow-auto"><table><thead><tr><th>Modifier</th><th>Qty</th><th>Nilai item</th></tr></thead><tbody>
-{% for r in modifier %}<tr><td>{{ r.label }}</td><td>{{ r.qty }}</td><td>{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Modifier</th><th class="angka">Qty</th><th class="angka">Nilai item</th></tr></thead><tbody>
+{% for r in modifier %}<tr><td>{{ r.label }}</td><td class="angka">{{ r.qty }}</td><td class="angka">{{ r.omzet|rupiah }}</td></tr>{% empty %}<tr><td colspan="3">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 
 {% elif tab == "laporan_shift" %}
 <h4>Shift</h4>
 <p><small>Selisih kas menjadi tanggung jawab staf yang membuka shift. "Data lengkap" membandingkan jumlah &amp; total penjualan versi HP saat shift ditutup dengan yang diterima server.</small></p>
-<div class="overflow-auto"><table><thead><tr><th>Outlet</th><th>Dibuka oleh</th><th>Buka</th><th>Tutup</th><th>Ditutup oleh</th><th>Modal</th><th>Kas seharusnya</th><th>Kas fisik</th><th>Selisih</th><th>Data lengkap</th></tr></thead><tbody>
+<div class="overflow-auto"><table><thead><tr><th>Outlet</th><th>Dibuka oleh</th><th>Buka</th><th>Tutup</th><th>Ditutup oleh</th><th class="angka">Modal</th><th class="angka">Kas seharusnya</th><th class="angka">Kas fisik</th><th class="angka">Selisih</th><th>Data lengkap</th></tr></thead><tbody>
 {% for r in shifts %}<tr><td>{{ r.outlet }}</td><td>{{ r.staf }}</td><td>{{ r.buka|date:"d/m/y H:i" }}</td>
 <td>{% if r.tutup %}{{ r.tutup|date:"d/m/y H:i" }}{% elif r.dicabut %}Tidak ditutup (device dicabut){% elif r.lama %}<mark>Terbuka &gt; 24 jam</mark>{% else %}Masih buka{% endif %}</td>
 <td>{{ r.penutup }}</td>
-<td>{{ r.modal|rupiah }}</td><td>{{ r.seharusnya|rupiah }}</td><td>{{ r.fisik|rupiah }}</td>
-<td>{% if r.selisih is None %}-{% elif r.selisih < 0 %}<mark>{{ r.selisih|rupiah }}</mark>{% else %}{{ r.selisih|rupiah }}{% endif %}</td>
+<td class="angka">{{ r.modal|rupiah }}</td><td class="angka">{{ r.seharusnya|rupiah }}</td><td class="angka">{{ r.fisik|rupiah }}</td>
+<td class="angka">{% if r.selisih is None %}-{% elif r.selisih < 0 %}<mark>{{ r.selisih|rupiah }}</mark>{% else %}{{ r.selisih|rupiah }}{% endif %}</td>
 <td>{% if r.cocok %}Ya{% elif r.cocok is None %}-{% else %}<mark>Tidak: HP {{ r.hp.0 }} struk, Rp{{ r.hp.1|rupiah }} · server {{ r.server.0 }} struk, Rp{{ r.server.1|rupiah }}</mark>{% endif %}</td></tr>
 {% empty %}<tr><td colspan="10">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 
 {% else %}
 <h4>Void</h4>
-<div class="overflow-auto"><table><thead><tr><th>No struk</th><th>Waktu</th><th>Nilai</th><th>Alasan</th><th>Pelaku</th><th>Penyetuju</th></tr></thead><tbody>
-{% for r in voids %}<tr><td><a href="{% url 'transaksi_detail' r.pk %}">{{ r.struk }}</a></td><td>{{ r.waktu|date:"d/m/y H:i" }}</td><td>{{ r.nilai|rupiah }}</td><td>{{ r.alasan|default:"-" }}</td><td>{{ r.oleh }}</td><td>{{ r.disetujui }}</td></tr>{% empty %}<tr><td colspan="6">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>No struk</th><th>Waktu</th><th class="angka">Nilai</th><th>Alasan</th><th>Pelaku</th><th>Penyetuju</th></tr></thead><tbody>
+{% for r in voids %}<tr><td><a href="{% url 'transaksi_detail' r.pk %}">{{ r.struk }}</a></td><td>{{ r.waktu|date:"d/m/y H:i" }}</td><td class="angka">{{ r.nilai|rupiah }}</td><td>{{ r.alasan|default:"-" }}</td><td>{{ r.oleh }}</td><td>{{ r.disetujui }}</td></tr>{% empty %}<tr><td colspan="6">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 <h4>Diskon</h4>
-<div class="overflow-auto"><table><thead><tr><th>No struk</th><th>Waktu</th><th>Nilai</th><th>Alasan</th><th>Kasir</th><th>Penyetuju</th></tr></thead><tbody>
-{% for r in discounts %}<tr><td><a href="{% url 'transaksi_detail' r.pk %}">{{ r.struk }}</a></td><td>{{ r.waktu|date:"d/m/y H:i" }}</td><td>{{ r.nilai|rupiah }}</td><td>{{ r.alasan|default:"-" }}</td><td>{{ r.oleh }}</td><td>{{ r.disetujui }}</td></tr>{% empty %}<tr><td colspan="6">Belum ada data.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>No struk</th><th>Waktu</th><th class="angka">Nilai</th><th>Alasan</th><th>Kasir</th><th>Penyetuju</th></tr></thead><tbody>
+{% for r in discounts %}<tr><td><a href="{% url 'transaksi_detail' r.pk %}">{{ r.struk }}</a></td><td>{{ r.waktu|date:"d/m/y H:i" }}</td><td class="angka">{{ r.nilai|rupiah }}</td><td>{{ r.alasan|default:"-" }}</td><td>{{ r.oleh }}</td><td>{{ r.disetujui }}</td></tr>{% empty %}<tr><td colspan="6">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
 {% endif %}
 {% endif %}
```

**`backend/reports/templates/reports/transaksi.html`**: kolom Total rata kanan.

```diff
diff --git a/backend/reports/templates/reports/transaksi.html b/backend/reports/templates/reports/transaksi.html
index 0fe2230..c4ca03c 100644
--- a/backend/reports/templates/reports/transaksi.html
+++ b/backend/reports/templates/reports/transaksi.html
@@ -3,9 +3,9 @@
 <h2>Transaksi</h2>
 {% include "reports/_filter.html" %}
 <p><small>Berisi data sampai sync terakhir tiap HP.</small></p>
-<div class="overflow-auto"><table><thead><tr><th>No struk</th><th>Waktu (WIB)</th><th>Outlet</th><th>Kasir</th><th>Total</th><th>Status</th><th>Perlu ditinjau</th></tr></thead><tbody>
+<div class="overflow-auto"><table><thead><tr><th>No struk</th><th>Waktu (WIB)</th><th>Outlet</th><th>Kasir</th><th class="angka">Total</th><th>Status</th><th>Perlu ditinjau</th></tr></thead><tbody>
 {% for s in object_list %}<tr><td><a href="{% url 'transaksi_detail' s.pk %}">{{ s.receipt_no }}</a></td><td>{{ s.created_at|date:"d/m/y H:i" }}</td>
-<td>{{ s.outlet.name }}</td><td>{{ s.staff.display_name }}</td><td>{{ s.total|rupiah }}</td>
+<td>{{ s.outlet.name }}</td><td>{{ s.staff.display_name }}</td><td class="angka">{{ s.total|rupiah }}</td>
 <td>{{ s.get_status_display }}</td><td>{% for label in s.flag_labels %}<mark>{{ label }}</mark> {% endfor %}</td></tr>
 {% empty %}<tr><td colspan="7">Belum ada data.</td></tr>{% endfor %}
 </tbody></table></div>
```

**`backend/reports/templates/reports/transaksi_detail.html`**: kolom angka rata kanan, lencana void merah.

```diff
diff --git a/backend/reports/templates/reports/transaksi_detail.html b/backend/reports/templates/reports/transaksi_detail.html
index 80af0df..c46963d 100644
--- a/backend/reports/templates/reports/transaksi_detail.html
+++ b/backend/reports/templates/reports/transaksi_detail.html
@@ -3,21 +3,21 @@
 <h2>Struk {{ sale.receipt_no }}</h2>
 {% for label in sale.flag_labels %}<p><mark>Perlu ditinjau: {{ label }}</mark></p>{% endfor %}
 {% if sale.status == "VOIDED" %}
-<p><mark>Dibatalkan {{ sale.voided_at|date:"d/m/y H:i" }} oleh {{ sale.voided_by.display_name|default:"-" }}{% if sale.void_approved_by %}, disetujui {{ sale.void_approved_by.display_name }}{% endif %}{% if sale.voided_on_dashboard %} (dari dashboard){% endif %}: {{ sale.void_reason }}</mark></p>
+<p><mark class="bahaya">Dibatalkan {{ sale.voided_at|date:"d/m/y H:i" }} oleh {{ sale.voided_by.display_name|default:"-" }}{% if sale.void_approved_by %}, disetujui {{ sale.void_approved_by.display_name }}{% endif %}{% if sale.voided_on_dashboard %} (dari dashboard){% endif %}: {{ sale.void_reason }}</mark></p>
 {% endif %}
 <p>{{ sale.created_at|date:"d/m/Y H:i" }} WIB · {{ sale.outlet.name }} · {{ sale.device.name }} · kasir {{ sale.staff.display_name }}{% if sale.customer_label %} · pelanggan {{ sale.customer_label }}{% endif %}</p>
 {% if sale.member %}<p>Member: {% if is_owner %}<a href="{% url 'member_detail' sale.member_id %}">{{ sale.member.username|default:"(sudah dihapus)" }}</a>{% else %}{{ sale.member.username|default:"(sudah dihapus)" }}{% endif %} · +{{ sale.stamps_earned }} stamp</p>
 {% elif sale.member_ref %}<p>Member tidak ditemukan: {{ sale.member_ref }}</p>{% endif %}
-<div class="overflow-auto"><table><thead><tr><th>Item</th><th>Qty</th><th>Harga</th><th>Diskon</th><th>Jumlah</th></tr></thead><tbody>
+<div class="overflow-auto"><table><thead><tr><th>Item</th><th class="angka">Qty</th><th class="angka">Harga</th><th class="angka">Diskon</th><th class="angka">Jumlah</th></tr></thead><tbody>
 {% for i in items %}<tr><td>{{ i.name }}{% if i.is_reward %} <small>(reward)</small>{% endif %}{% for m in i.modifiers.all %}<br><small>{{ m.name }}{% if m.price_delta %} +{{ m.price_delta|rupiah }}{% endif %}</small>{% endfor %}{% if i.note %}<br><small>Catatan: {{ i.note }}</small>{% endif %}</td>
-<td>{{ i.qty }}</td><td>{{ i.unit_price|rupiah }}</td><td>{{ i.discount|rupiah }}</td><td>{{ i.line_total|rupiah }}</td></tr>{% endfor %}
+<td class="angka">{{ i.qty }}</td><td class="angka">{{ i.unit_price|rupiah }}</td><td class="angka">{{ i.discount|rupiah }}</td><td class="angka">{{ i.line_total|rupiah }}</td></tr>{% endfor %}
 </tbody><tfoot>
-<tr><td colspan="4">Subtotal</td><td>{{ sale.subtotal|rupiah }}</td></tr>
-{% if sale.discount_total %}<tr><td colspan="4">Total diskon, termasuk diskon item{% if sale.discount_reason %} ({{ sale.discount_reason }}){% endif %}{% if sale.discount_approved_by %}, disetujui {{ sale.discount_approved_by.display_name }}{% endif %}</td><td>{{ sale.discount_total|rupiah }}</td></tr>{% endif %}
-{% if sale.tax_enabled %}<tr><td colspan="4">Pajak{% if sale.tax_inclusive %} (sudah termasuk di harga){% endif %}</td><td>{{ sale.tax_total|rupiah }}</td></tr>{% endif %}
-{% if sale.rounding %}<tr><td colspan="4">Pembulatan</td><td>{{ sale.rounding|rupiah }}</td></tr>{% endif %}
-<tr><td colspan="4"><strong>Total</strong></td><td><strong>{{ sale.total|rupiah }}</strong></td></tr>
-{% for p in payments %}<tr><td colspan="4">{{ p.get_method_display }}{% if p.reference %} · {{ p.reference }}{% endif %}{% if p.change_amount %} · diterima {{ p.tendered|rupiah }}, kembali {{ p.change_amount|rupiah }}{% endif %}</td><td>{{ p.amount|rupiah }}</td></tr>{% endfor %}
+<tr><td colspan="4">Subtotal</td><td class="angka">{{ sale.subtotal|rupiah }}</td></tr>
+{% if sale.discount_total %}<tr><td colspan="4">Total diskon, termasuk diskon item{% if sale.discount_reason %} ({{ sale.discount_reason }}){% endif %}{% if sale.discount_approved_by %}, disetujui {{ sale.discount_approved_by.display_name }}{% endif %}</td><td class="angka">{{ sale.discount_total|rupiah }}</td></tr>{% endif %}
+{% if sale.tax_enabled %}<tr><td colspan="4">Pajak{% if sale.tax_inclusive %} (sudah termasuk di harga){% endif %}</td><td class="angka">{{ sale.tax_total|rupiah }}</td></tr>{% endif %}
+{% if sale.rounding %}<tr><td colspan="4">Pembulatan</td><td class="angka">{{ sale.rounding|rupiah }}</td></tr>{% endif %}
+<tr><td colspan="4"><strong>Total</strong></td><td class="angka"><strong>{{ sale.total|rupiah }}</strong></td></tr>
+{% for p in payments %}<tr><td colspan="4">{{ p.get_method_display }}{% if p.reference %} · {{ p.reference }}{% endif %}{% if p.change_amount %} · diterima {{ p.tendered|rupiah }}, kembali {{ p.change_amount|rupiah }}{% endif %}</td><td class="angka">{{ p.amount|rupiah }}</td></tr>{% endfor %}
 </tfoot></table></div>
 {% if is_owner and sale.status == "COMPLETED" %}
 <h4>Void</h4>
```

**`backend/tests/test_dashboard_tampilan.py`**: test laporan dan detail transaksi.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 4471df6..16a4fb5 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -3,10 +3,13 @@ import re
 
 import pytest
 from django.urls import reverse
+from django.utils import timezone
 
 from catalog.models import Category, Product
-from core.models import Device
-from tests.factories import make_staff
+from core.audit import record
+from core.models import AuditLog, Device
+from sales.models import Sale
+from tests.factories import make_sale, make_shift, make_staff
 
 
 def test_pico_dikunci_dan_selalu_terang(client, db):
@@ -69,3 +72,30 @@ def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halam
     assert kolom_angka(html) == angka
     if halaman == "produk_list":
         assert '<td class="angka">1.250.000</td>' in html
+
+
+@pytest.fixture
+def penjualan(tctx, outlet):
+    """Satu transaksi biasa, satu void, dan satu catatan audit, semuanya hari ini."""
+    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=timezone.localdate(), counted=95000, expected=100000)
+    make_sale(shift, 18000, discount=2000, modifier=("Ukuran", "Besar", 5000))
+    make_sale(shift, 20000, voided=True)
+    record(AuditLog.Action.UPDATE, outlet, "Aktif: Ya → Tidak", actor=shift.staff)
+
+
+@pytest.mark.parametrize("halaman, angka", [
+    ("home", {"Transaksi", "Omzet", "Jumlah", "Qty", "Nilai item", "Data menunggu (saat sync terakhir)"}),
+    ("laporan", {"Transaksi", "Omzet", "Jumlah"}), ("laporan_produk", {"Qty", "Nilai item"}),
+    ("laporan_shift", {"Modal", "Kas seharusnya", "Kas fisik", "Selisih"}), ("laporan_void", {"Nilai"}),
+    ("transaksi", {"Total"}), ("audit", set())])
+def test_angka_laporan_rata_kanan(owner_client, penjualan, halaman, angka):
+    html = owner_client.get(reverse(halaman)).content.decode()
+    assert kolom_angka(html) == angka and "<td>" in html
+
+
+def test_detail_transaksi_rata_kanan_dan_void_merah(owner_client, penjualan):
+    normal, batal = Sale.objects.order_by("total")
+    html = owner_client.get(reverse("transaksi_detail", args=[normal.pk])).content.decode()
+    assert kolom_angka(html) == {"Qty", "Harga", "Diskon", "Jumlah"} and 'class="bahaya"' not in html
+    html = owner_client.get(reverse("transaksi_detail", args=[batal.pk])).content.decode()
+    assert '<mark class="bahaya">Dibatalkan' in html
```


## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Laporan shift dengan kas fisik 95000 dan kas seharusnya 100000 | Modal, Kas seharusnya, Kas fisik, dan Selisih rata kanan |
| Detail transaksi biasa | Tidak ada lencana merah |
| Detail transaksi yang di-void | Lencana merah `Dibatalkan oleh …` |
| Laporan tanpa data | Satu sel kosong selebar tabel seperti sebelumnya |
| Judul kolom rata kanan tetapi isinya tidak (salah) | `kolom_angka` gagal dan mencetak barisnya |

## Kriteria selesai

- [ ] Ketujuh kasus `test_angka_laporan_rata_kanan` lulus.
- [ ] Test `test_detail_transaksi_rata_kanan_dan_void_merah` lulus.
- [ ] Tanpa `class="angka"` dan `class="bahaya"`, isi keempat template sama dengan sebelum kartu ini.
- [ ] Tidak ada test lama yang berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_tampilan.py tests/test_reports_views.py tests/test_transaksi.py tests/test_audit.py)
for f in beranda laporan transaksi transaksi_detail; do diff <(git show "HEAD:backend/reports/templates/reports/$f.html" | tr -d '\r') <(sed 's/ class="angka"//g; s/ class="bahaya"//g' "backend/reports/templates/reports/$f.html" | tr -d '\r') && echo "$f sama"; done
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `63 passed`, lalu empat baris berakhiran `sama`, lalu hanya `test_dashboard_tampilan.py` (dua baris `import` berubah, sisanya tambahan), lalu hanya lima file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test lama gagal. Test lama tidak boleh diubah.
- Perintah pembanding mengeluarkan baris apa pun selain empat baris berakhiran `sama`.
