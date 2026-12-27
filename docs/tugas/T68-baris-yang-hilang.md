# T68: Baris yang sudah tidak ada di form tidak hilang diam-diam

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: T66

## Tujuan

Kalau barangnya dinonaktifkan, diberi resep, atau habis sejak form dibuka, seluruh form ditolak dengan pesan yang menyebut barangnya. Sebelumnya baris itu dibuang tanpa pesan dan sisanya tersimpan, jadi owner mengira semuanya tercatat (temuan A1 Gerbang T67).

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/tugas/PAPAN.md`: bagian Catatan, temuan A1
- `RowsForm` di `backend/stock/forms.py`: dasar form resep, pembelian, racik, kirim, dan retur

## Boleh diubah

- `backend/stock/forms.py` (ubah)
- `backend/stock/templates/stock/kirim_form.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Berlaku untuk semua form berbaris: resep, pembelian, kirim, dan retur. Cukup sekali di `RowsForm.clean`.
- Yang diperiksa hanya nama isian buatan `add_row` (`<kata>_<32 angka heksadesimal>`). `csrfmiddlewaretoken` dan isian lain tidak ikut.
- Baris yang kosong atau hanya berisi spasi tidak membuat form ditolak.
- Pesannya: `<nama barang> tidak bisa dipilih lagi di sini, jadi belum ada yang disimpan. Periksa lagi isiannya, lalu simpan ulang.`
- Nama hanya diambil dari usaha sendiri. Kalau barangnya tidak dikenal, pesannya diawali `Sebagian barang`.
- Isian baris lain tetap ada di form yang tampil kembali, jadi owner cukup menekan Simpan lagi.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T68-baris-yang-hilang.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/forms.py`**: `RowsForm._refuse_gone`, dipanggil di awal `clean`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 4629399..3f33ed0 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -1,4 +1,5 @@
 """Form stok yang punya satu baris isian per barang."""
+import re
 import uuid
 from datetime import timedelta
 
@@ -15,6 +16,7 @@ from .models import Item, StockDoc
 
 MAX_BOTTLES = 10**5
 MAX_BACKDATE = 90  # hari
+ROW_KEY = re.compile("[a-z]+_([0-9a-f]{32})")  # nama isian yang dibuat add_row()
 
 
 def date_input():
@@ -46,8 +48,18 @@ class RowsForm(forms.Form):
     def rows(self):
         return [(label, [self[key] for key in keys.values()]) for label, keys in self.things.values()]
 
+    def _refuse_gone(self):
+        """Tolak isian yang barisnya sudah tidak ada, misalnya karena barangnya dinonaktifkan di tab lain sejak form dibuka.
+        Tanpa ini baris itu dibuang tanpa pesan, dan sisanya tersimpan seolah lengkap."""
+        gone = {found[1] for key, value in self.data.items() if key not in self.fields and value.strip() and (found := ROW_KEY.fullmatch(key))}
+        if gone:
+            names = [*Item.ingredients.filter(pk__in=gone), *Product.objects.filter(pk__in=gone).defer("photo")]
+            raise forms.ValidationError(f"{', '.join(map(str, names)) or 'Sebagian barang'} tidak bisa dipilih lagi di sini, jadi belum ada yang "
+                                        "disimpan. Periksa lagi isiannya, lalu simpan ulang.")
+
     def clean(self):
         super().clean()
+        self._refuse_gone()
         self.filled = []  # (barang, isian baris itu)
         for thing, (_, keys) in self.things.items():
             values = {name: self.cleaned_data.get(key) for name, key in keys.items()}
```

**`backend/stock/templates/stock/kirim_form.html`**: pesan galat juga tampil saat form tidak punya baris sama sekali.

```diff
diff --git a/backend/stock/templates/stock/kirim_form.html b/backend/stock/templates/stock/kirim_form.html
index 8721293..b27bd66 100644
--- a/backend/stock/templates/stock/kirim_form.html
+++ b/backend/stock/templates/stock/kirim_form.html
@@ -4,5 +4,5 @@
 {% if form.rows %}<form method="post">{% csrf_token %}{% include "stock/_isian.html" %}
 {% include "stock/_baris.html" with judul="Jumlah" %}
 <button type="submit">Simpan</button></form>
-{% else %}<p>Tidak ada botol yang bisa dipindahkan.</p>{% endif %}
+{% else %}{{ form.non_field_errors }}<p>Tidak ada botol yang bisa dipindahkan.</p>{% endif %}
 {% endblock %}
```

**`backend/tests/test_stock_pages.py`**: satu test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index a1966a8..b36e35f 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -391,3 +391,22 @@ def test_outlet_nonaktif_hanya_bisa_retur(owner_client, es, outlet):
     assert owner_client.get(reverse("kirim_create", args=[outlet.pk])).status_code == 404
     owner_client.post(reverse("retur_create", args=[outlet.pk]), pindah((es, 5)))
     assert Item.bottle(es).qty == 5 and "Gerobak Sudirman" not in owner_client.get(reverse("botol_list")).content.decode()
+
+
+def test_baris_yang_sudah_tidak_ada_ditolak(owner_client, kopi, es, outlet):
+    """Form dibuka saat barangnya masih ada, lalu barangnya berubah di tab lain sebelum Simpan ditekan."""
+    susu, asing = Item.objects.create(name="Susu", unit="ml", is_active=False), uuid.uuid4().hex
+    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
+    Recipe.objects.create(product=es, yield_qty=1)
+    beli_baru, resep = reverse("pembelian_create"), reverse("resep", args=[es.pk])
+    isi_beli, isi_resep = beli((kopi, 1, 1000, 180_000)), {"yield_qty": 20, f"qty_{kopi.pk.hex}": 400}
+    for url, isian, nama in (
+            (beli_baru, beli((kopi, 1, 1000, 180_000), (susu, 1, 1000, 18_000)), "Susu"),  # dinonaktifkan
+            (beli_baru, beli((kopi, 1, 1000, 180_000), (es, 2, 24, 96_000)), "Es Kopi Susu"),  # baru diberi resep
+            (beli_baru, isi_beli | {f"packs_{asing}": 1}, "Sebagian barang"), (resep, isi_resep | {f"qty_{susu.pk.hex}": 3000}, "Susu"),
+            (reverse("retur_create", args=[outlet.pk]), pindah((es, 5)), "Es Kopi Susu")):  # sudah diretur orang lain
+        r = owner_client.post(url, isian)
+        assert r.status_code == 200 and f"{nama} tidak bisa dipilih lagi di sini, jadi belum ada yang disimpan." in r.content.decode()
+    assert not StockDoc.objects.exists() and not Recipe.objects.get().lines.exists()
+    assert owner_client.post(beli_baru, isi_beli | {f"packs_{susu.pk.hex}": " "}).status_code == 302  # baris kosong tidak masalah
+    assert owner_client.post(resep, isi_resep).status_code == 302
```

**`backend/tests/test_isolation.py`**: nama barang usaha lain tidak terbuka.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 98df41f..12cad3b 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -120,3 +120,12 @@ def test_reports_never_show_other_tenant(client, two_tenants):
     client.force_login(two_tenants["owner_a"])
     b_outlet = b["objects"]["outlet"]
     assert client.get(f"/laporan/?outlet={b_outlet.pk}").status_code == 404
+
+
+def test_isian_barang_usaha_lain_ditolak_tanpa_menyebut_namanya(client, two_tenants):
+    with tenant_context(two_tenants["b"]["device"].tenant_id):
+        milik_b = [Item.objects.create(name="RAHASIA Bahan"), Product.objects.create(category=Category.objects.create(name="Lain"), name="RAHASIA Menu", price=1)]
+    client.force_login(two_tenants["owner_a"])
+    for barang in milik_b:
+        r = client.post(reverse("pembelian_create"), {f"packs_{barang.pk.hex}": 1})
+        assert "Sebagian barang tidak bisa dipilih lagi" in r.content.decode() and "RAHASIA" not in r.content.decode()
```

**`docs/DESAIN-TEKNIS.md`**: §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 4701418..876f19a 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -479,6 +479,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Catatan gudang** (`StockDoc`, kode: `stock/warehouse.py`) mengumpulkan beberapa entri dari satu kejadian. Racik, kirim, dan retur hanya memindahkan nilai: jumlah `value` entrinya selalu 0, di luar COST_FIX yang muncul kalau stok tujuannya sedang minus. Membatalkan catatan membatalkan semua entrinya.
 - **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
 - **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
+- Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Form pembelian berisi Kopi dan Susu, lalu Susu dinonaktifkan sebelum disimpan | Ditolak: `Susu tidak bisa dipilih lagi di sini, ...`, tidak ada yang tersimpan |
| Form pembelian berisi Kopi dan Es Kopi Susu, lalu menu itu diberi resep | Ditolak, menyebut `Es Kopi Susu` |
| Form resep berisi bahan yang baru dinonaktifkan | Ditolak, resep lama tidak berubah |
| Retur 5 botol yang baru saja diretur orang lain, stok outlet 0 | Ditolak, pesannya tampil di atas `Tidak ada botol yang bisa dipindahkan.` |
| Form yang sama, tetapi baris Susu kosong | Tersimpan seperti biasa |
| ID barang milik usaha lain (salah) | Ditolak dengan `Sebagian barang ...`, nama barangnya tidak terbuka |

## Kriteria selesai

- [ ] Form yang ditolak tidak menyimpan catatan, entri, maupun resep.
- [ ] Baris kosong tidak pernah membuat form ditolak.
- [ ] Tidak ada migration.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `54 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
