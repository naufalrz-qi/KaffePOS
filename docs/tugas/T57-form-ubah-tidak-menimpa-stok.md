# T57: Form Ubah bahan tidak menimpa stok yang masuk bersamaan

- Kotak: C
- Fitur: Buku stok (Paket 7)
- Bergantung pada: T55

## Tujuan

Temuan Gerbang A1. Menyimpan form Ubah bahan sekarang menulis ulang stok, nilai, dan HPP dengan angka saat form dibaca, sehingga stok yang masuk pada saat yang sama hilang dari saldo. Setelah kartu ini, form hanya menulis kolom miliknya.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: Catatan, temuan A1
- `backend/dashboard/crud.py`: `form_valid`
- `backend/stock/ledger.py`: `lock`

## Boleh diubah

- `backend/stock/models.py` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `qty`, `value`, dan `unit_cost` hanya ditulis `ledger.py`, yang selalu menyebut `update_fields`. `save()` tanpa `update_fields` pada barang yang sudah ada hanya menulis `name`, `unit`, `min_qty`, dan `is_active`.
- Barisnya dikunci lebih dulu dengan perintah yang sama seperti `ledger.lock`. Tanpa itu, form dan gerakan stok bisa saling menunggu dan salah satunya gagal (deadlock). Ini sudah terjadi saat percobaan.
- Penjagaannya ada di model, bukan di `crud()`, supaya berlaku juga untuk halaman yang dibuat nanti.
- Tidak ada migration.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T57-form-ubah-tidak-menimpa-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/models.py`**: `Item.save` hanya menulis kolom milik form, setelah mengunci barisnya.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index 4a17db5..997d573 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -41,6 +41,13 @@ class Item(TenantScoped):
         if self.entries.exists() and Item.objects.get(pk=self.pk).unit != self.unit:
             raise ValidationError({"unit": "Satuan tidak bisa diubah karena barang ini sudah punya riwayat stok."})
 
+    def save(self, *args, **kwargs):
+        if not self._state.adding and kwargs.get("update_fields") is None:
+            # Stok, nilai, dan HPP hanya ditulis ledger.py. Tanpa ini, form Ubah menimpanya dengan angka saat form dibaca.
+            kwargs["update_fields"] = [f.name for f in self._meta.fields if f.editable]
+            Item.objects.filter(pk=self.pk).update(qty=models.F("qty"))  # kunci dulu seperti ledger.lock, supaya tidak deadlock
+        super().save(*args, **kwargs)
+
     @property
     def is_low(self):
         return 0 <= self.qty < self.min_qty
```

**`backend/tests/test_stock_pages.py`**: satu test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 3ab42d7..e5ecdd3 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -41,6 +41,18 @@ def test_satuan_terkunci_setelah_ada_riwayat(owner_client, kopi):
     assert owner_client.post(reverse("bahan_update", args=[kopi.pk]), data | {"unit": "g"}).status_code == 302
 
 
+def test_form_ubah_tidak_menimpa_gerakan_stok(owner_client, kopi, monkeypatch):
+    periksa = Item.clean
+
+    def clean(self):  # stok masuk tersimpan sesudah form dibaca dan sebelum form disimpan
+        periksa(self)
+        ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
+    monkeypatch.setattr(Item, "clean", clean)
+    r = owner_client.post(reverse("bahan_update", args=[kopi.pk]), {"name": "Kopi Gayo", "unit": "g", "min_qty": 0, "is_active": "on"})
+    kopi.refresh_from_db()
+    assert r.status_code == 302 and (kopi.name, kopi.qty, kopi.value, kopi.unit_cost) == ("Kopi Gayo", 1000, 180_000, 180)
+
+
 def test_daftar_menandai_menipis_minus_dan_nonaktif(owner_client, kopi):
     ledger.receive(kopi.pk, Kind.OPENING, 1200, 216_000)
     assert baris(owner_client, "Kopi") == "Kopi 1.200 g 180.000 / kg 216.000 Ubah"
```

**`docs/DESAIN-TEKNIS.md`**: aturannya ditulis di §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index cab5da4..70edbbb 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -462,7 +462,7 @@ Format `{KODE_OUTLET}-{NO_DEVICE}-{YYMMDD}-{URUT 4 digit}`. YYMMDD = tanggal lok
 ### 7.6 Buku stok & HPP rata-rata
 Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan `cancel()`; ketiganya mengunci baris barang seperti §7.3.
 
-- Barang menyimpan `qty`, `value`, dan `unit_cost`. Selalu berlaku: `qty = Σ entri.qty` dan `value = Σ entri.value`. Stok 0 selalu bernilai 0.
+- Barang menyimpan `qty`, `value`, dan `unit_cost`. Selalu berlaku: `qty = Σ entri.qty` dan `value = Σ entri.value`. Stok 0 selalu bernilai 0. Ketiga kolom itu hanya ditulis `ledger.py`: menyimpan form barang mengunci barisnya, lalu menulis kolom milik form saja.
 - **Masuk**: `qty` dan `value` bertambah, lalu `unit_cost = value / qty`.
 - **Keluar**: nilai yang keluar = `value × jumlah keluar / qty`, setengah dibulatkan ke atas. Bagian yang melebihi stok dinilai dengan `unit_cost`, jadi stok boleh minus. Kalau `unit_cost` belum diketahui, nilainya 0.
 - **Masuk saat stok minus**: seluruh stok dinilai ulang dengan harga yang baru datang. Bedanya ditulis sebagai entri COST_FIX (`qty` 0) dengan tanggal dan pencatat yang sama.
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Stok awal 1.000 g masuk saat form Ubah sedang disimpan | Nama berubah, dan stok tetap 1.000 g bernilai 180.000 |
| Menambah bahan baru | Tetap seperti sebelumnya |
| Nama yang sudah dipakai (salah) | Ditolak: `Nama ini sudah dipakai.` |

## Kriteria selesai

- [ ] `test_form_ubah_tidak_menimpa_gerakan_stok` lulus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_crud.py)
git status --porcelain
```

Hasil yang diharapkan: `45 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
