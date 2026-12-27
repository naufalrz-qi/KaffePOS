# T60: Stok minus terlihat di samping nama bahan

- Kotak: A
- Fitur: Buku stok (Paket 7)
- Bergantung pada: T59

## Tujuan

Saran Gerbang B3. Di HP, kolom Stok bisa berada di luar layar, jadi stok minus tidak langsung terlihat. Setelah kartu ini, tanda `Minus` tampil di samping nama, sama seperti `Menipis`.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: Catatan, saran B3
- `backend/stock/templates/stock/bahan_list.html`

## Boleh diubah

- `backend/stock/templates/stock/bahan_list.html` (ubah)
- `backend/stock/models.py` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Urutan tanda: `Nonaktif` kalau dimatikan, lalu `Minus` kalau stoknya di bawah 0, atau `Menipis` kalau bahannya aktif dan stoknya di bawah stok minimum. `Minus` dan `Menipis` tidak pernah tampil bersamaan.
- Angka stok yang minus tetap berlatar merah.
- Tidak ada CSS, JavaScript, atau migration baru.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T60-tanda-minus-di-nama.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/templates/stock/bahan_list.html`**: tanda `Minus` di samping nama.

```diff
diff --git a/backend/stock/templates/stock/bahan_list.html b/backend/stock/templates/stock/bahan_list.html
index 246ebef..ce7c431 100644
--- a/backend/stock/templates/stock/bahan_list.html
+++ b/backend/stock/templates/stock/bahan_list.html
@@ -3,7 +3,7 @@
 <h2>Stok bahan</h2>
 <p><a href="{% url 'bahan_create' %}" role="button">Tambah bahan</a></p>
 <div class="overflow-auto"><table><thead><tr><th>Nama</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th><th class="angka">Nilai stok</th><th></th></tr></thead><tbody>
-{% for b in object_list %}<tr><td><a href="{% url 'bahan_stok' b.pk %}">{{ b.name }}</a>{% if not b.is_active %} <mark class="info">Nonaktif</mark>{% elif b.is_low %} <mark>Menipis</mark>{% endif %}</td>
+{% for b in object_list %}<tr><td><a href="{% url 'bahan_stok' b.pk %}">{{ b.name }}</a>{% if not b.is_active %} <mark class="info">Nonaktif</mark>{% endif %}{% if b.qty < 0 %} <mark class="bahaya">Minus</mark>{% elif b.is_low and b.is_active %} <mark>Menipis</mark>{% endif %}</td>
 <td class="angka">{% if b.qty < 0 %}<mark class="bahaya">{{ b.qty|rupiah }} {{ b.unit }}</mark>{% else %}{{ b.qty|rupiah }} {{ b.unit }}{% endif %}</td>
 <td class="angka">{{ b.cost_label }}</td><td class="angka">{{ b.value|rupiah }}</td><td><a href="{% url 'bahan_update' b.pk %}">Ubah</a></td></tr>
 {% empty %}<tr><td colspan="5">Belum ada bahan. Tambahkan yang dipakai di resep, termasuk botol kosong, tutup, dan label.</td></tr>{% endfor %}
```

**`backend/stock/models.py`**: `is_low` disederhanakan, karena kedua halaman sudah memeriksa minus lebih dulu.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index 997d573..60e994c 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -50,7 +50,7 @@ class Item(TenantScoped):
 
     @property
     def is_low(self):
-        return 0 <= self.qty < self.min_qty
+        return self.qty < self.min_qty
 
     @property
     def cost_label(self):
```

**`backend/tests/test_stock_pages.py`**: tanda `Minus` diperiksa.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index bc1a68e..61b7d17 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -59,7 +59,7 @@ def test_daftar_menandai_menipis_minus_dan_nonaktif(owner_client, kopi):
     ledger.issue(kopi.pk, Kind.USE, 701)
     assert baris(owner_client, "Kopi").startswith("Kopi Menipis 499 g")
     ledger.issue(kopi.pk, Kind.USE, 500)
-    assert baris(owner_client, "Kopi").startswith("Kopi -1 g")
+    assert baris(owner_client, "Kopi").startswith("Kopi Minus -1 g")
     assert '<mark class="bahaya">-1 g</mark>' in owner_client.get(reverse("bahan_list")).content.decode()
     Item.objects.create(name="Sirup lama", is_active=False)
     assert baris(owner_client, "Sirup lama") == "Sirup lama Nonaktif 0 g - 0 Ubah"
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Stok -1 g | `Minus` di samping nama, dan `-1 g` berlatar merah |
| Stok 499 g dengan minimum 500 | `Menipis` |
| Bahan nonaktif dengan stok 0 dan minimum 500 | Hanya `Nonaktif` |

## Kriteria selesai

- [ ] `test_daftar_menandai_menipis_minus_dan_nonaktif` lulus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_tampilan.py)
git status --porcelain
```

Hasil yang diharapkan: `53 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
