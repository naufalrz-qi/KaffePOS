# T69: Form catatan selalu menjawab dengan pesan yang benar

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: T68

## Tujuan

Empat kejadian di form pembelian, racik, kirim, dan retur sekarang dijawab dengan pesan yang jelas: Simpan tertekan dua kali saat meretur sisa terakhir, ID milik usaha lain, angka yang terlalu besar, dan racik yang biayanya Rp0 (temuan A2, A3, B1, dan B2 Gerbang T67).

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/tugas/PAPAN.md`: bagian Catatan, temuan A2, A3, B1, dan B2
- `docs/DESAIN-TEKNIS.md`: §7.6
- `DocCreate` di `backend/stock/views.py`, `DocForm` di `backend/stock/forms.py`, dan `cook` di `backend/stock/warehouse.py`

## Boleh diubah

- `backend/stock/views.py` (ubah)
- `backend/stock/forms.py` (ubah)
- `backend/stock/warehouse.py` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Urutan di `DocCreate.post`: ambil kunci, cari ID di catatan usaha sendiri, baru periksa isian. Kalau ID-nya sudah tersimpan, langsung menuju catatannya dengan pesan `Catatan ini sudah tersimpan sebelumnya. ...`, apa pun isiannya.
- ID milik usaha lain ditolak form dengan pesan. Isi catatan itu tidak pernah terbuka.
- Penyimpanan berjalan di dalam `transaction.atomic()`. Kalau ditolak di tengah jalan, catatan dan entri yang sudah tertulis ikut dibatalkan.
- `DataError` dan `OverflowError` hanya muncul saat hasil kali angkanya melebihi kolom database. Keduanya dijawab `Angkanya terlalu besar untuk dihitung. Periksa lagi jumlah dan harganya.` Galat lain tetap menjadi galat, supaya bug tidak tersembunyi.
- `cook` melempar `ValidationError` kalau jumlah biaya bahannya 0. Racik yang hanya sebagian bahannya dibulatkan menjadi 0 tetap diterima.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T69-form-catatan-tanpa-galat.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/views.py`**: `DocCreate`: ID diperiksa sebelum isian, dan penyimpanan dibungkus savepoint.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 584674d..88b54aa 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -1,6 +1,8 @@
 """Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
 from django import forms
 from django.contrib import messages
+from django.core.exceptions import ValidationError
+from django.db import DataError, transaction
 from django.db.models import F, Prefetch, Q, Sum
 from django.shortcuts import get_object_or_404, redirect
 from django.urls import reverse_lazy
@@ -177,15 +179,27 @@ class DocList(StockPage, ListView):
 class DocCreate(StockPage, FormView):
     def post(self, request, *args, **kwargs):
         StockBook.lock()  # sebelum isian diperiksa, supaya yang diperiksa masih benar saat ditulis
-        return super().post(request, *args, **kwargs)
+        try:
+            saved = StockDoc.objects.filter(pk=request.POST.get("id")).first()
+        except ValidationError:  # bukan UUID, ditolak form
+            saved = None
+        if saved is None:
+            return super().post(request, *args, **kwargs)
+        # Sebelum isian diperiksa: retur yang menghabiskan stok membuat isian yang sama tidak sah lagi
+        messages.info(request, "Catatan ini sudah tersimpan sebelumnya. Kalau isinya salah, batalkan lalu catat ulang.")
+        return redirect("catatan", pk=saved.pk)
 
     def form_valid(self, form):
-        pk = form.cleaned_data["id"]
-        if StockDoc.objects.filter(pk=pk).exists():
-            messages.info(self.request, "Catatan ini sudah tersimpan sebelumnya. Kalau isinya salah, batalkan lalu catat ulang.")
+        try:
+            with transaction.atomic():
+                form.save(self.request.user)
+        except ValidationError as error:
+            form.add_error(None, error)
+        except (DataError, OverflowError):  # tiap angkanya sah, tetapi hasil kalinya melebihi kolom database
+            form.add_error(None, "Angkanya terlalu besar untuk dihitung. Periksa lagi jumlah dan harganya.")
         else:
-            form.save(self.request.user)
-        return redirect("catatan", pk=pk)
+            return redirect("catatan", pk=form.cleaned_data["id"])
+        return self.form_invalid(form)
 
 
 class DocDetail(StockPage, TemplateView):
```

**`backend/stock/forms.py`**: `DocForm.clean_id`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 3f33ed0..8760cc2 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -100,6 +100,12 @@ class DocForm(RowsForm):
     business_date = forms.DateField(label="Tanggal", initial=timezone.localdate, widget=date_input())
     note = forms.CharField(label="Catatan", max_length=200, required=False)
 
+    def clean_id(self):
+        # Catatan milik usaha sendiri sudah ditangani DocCreate.post. Yang sampai di sini milik usaha lain
+        if StockDoc.all_tenants.filter(pk=self.cleaned_data["id"]).exists():
+            raise forms.ValidationError("ID catatan ini tidak bisa dipakai. Buka ulang halamannya, lalu isi lagi.")
+        return self.cleaned_data["id"]
+
     def clean_business_date(self):
         date, today = self.cleaned_data["business_date"], timezone.localdate()
         if not today - timedelta(MAX_BACKDATE) <= date <= today:
```

**`backend/stock/warehouse.py`**: `cook` menolak biaya Rp0.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index 62d603e..77eed07 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -1,4 +1,5 @@
 """Catatan gudang (desain §7.6). Satu catatan menulis beberapa entri buku stok sekaligus, dan dibatalkan sekaligus."""
+from django.core.exceptions import ValidationError
 from django.utils import timezone
 
 from sales.totals import half_up
@@ -21,13 +22,17 @@ def purchase(doc, lines):
 
 
 def cook(doc, recipe, made):
-    """Bahan berkurang menurut takaran untuk `doc.planned` botol. Biayanya dibagi ke `made` botol yang benar-benar jadi."""
+    """Bahan berkurang menurut takaran untuk `doc.planned` botol. Biayanya dibagi ke `made` botol yang benar-benar jadi.
+
+    ValidationError kalau biayanya Rp0, jadi panggil di dalam transaction.atomic()."""
     doc.save(force_insert=True)
     cost = 0
     for line in recipe.lines.all():
         qty = half_up(line.qty * doc.planned, recipe.yield_qty)
         if qty:
             cost -= ledger.issue(line.item_id, Kind.USE, qty, **_origin(doc)).value
+    if not cost:
+        raise ValidationError("Biaya bahannya menjadi Rp0, jadi HPP botolnya tidak bisa dihitung. Naikkan takarannya, atau periksa harga bahannya.")
     ledger.receive(Item.bottle(doc.product).pk, Kind.COOK, made, cost, **_origin(doc))
 
 
```

**`backend/tests/test_stock_pages.py`**: tiga test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index b36e35f..acbc48d 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -10,7 +10,7 @@ from django.utils import timezone
 from catalog.models import Category, Product
 from core.models import AuditLog, Outlet
 from stock import ledger
-from stock.models import Item, Recipe, StockDoc, StockEntry
+from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
 
@@ -410,3 +410,33 @@ def test_baris_yang_sudah_tidak_ada_ditolak(owner_client, kopi, es, outlet):
     assert not StockDoc.objects.exists() and not Recipe.objects.get().lines.exists()
     assert owner_client.post(beli_baru, isi_beli | {f"packs_{susu.pk.hex}": " "}).status_code == 302  # baris kosong tidak masalah
     assert owner_client.post(resep, isi_resep).status_code == 302
+
+
+@pytest.mark.parametrize("aktif", [True, False])
+def test_retur_habis_yang_tertekan_dua_kali(owner_client, es, outlet, aktif):
+    ledger.receive(Item.bottle(es, outlet).pk, Kind.OPENING, 5, 40_000)
+    Outlet.objects.update(is_active=aktif)
+    url, data = reverse("retur_create", args=[outlet.pk]), pindah((es, 5))
+    assert owner_client.post(url, data).status_code == 302
+    r = owner_client.post(url, data, follow=True)
+    assert "sudah tersimpan sebelumnya" in r.content.decode() and "Retur ke gudang" in r.content.decode() and StockDoc.objects.count() == 1
+
+
+@pytest.mark.parametrize("jumlah, harga, takaran, hasil, planned", [
+    (1000, 180_000, 100_000, 1, 100_000), (1, 10**11, 100, 1, 1), (1, 10**11, 10**7, 1, 100_000)])
+def test_racik_dengan_angka_terlalu_besar_ditolak(owner_client, kopi, es, jumlah, harga, takaran, hasil, planned):
+    ledger.receive(kopi.pk, Kind.OPENING, jumlah, harga)
+    RecipeLine.objects.create(recipe=Recipe.objects.create(product=es, yield_qty=1), item=kopi, qty=takaran)
+    r = owner_client.post(reverse("racik_create", args=[es.pk]), racik(planned, hasil))
+    assert r.status_code == 200 and "Angkanya terlalu besar untuk dihitung." in r.content.decode()
+    kopi.refresh_from_db()
+    assert (kopi.qty, kopi.value) == (jumlah, harga) and not StockDoc.objects.exists() and StockEntry.objects.count() == 1
+
+
+def test_racik_tanpa_biaya_ditolak(owner_client, kopi, es):
+    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
+    RecipeLine.objects.create(recipe=Recipe.objects.create(product=es, yield_qty=100), item=kopi, qty=40)
+    url = reverse("racik_create", args=[es.pk])
+    r = owner_client.post(url, racik(1, 1))  # 0,4 g dibulatkan menjadi 0
+    assert r.status_code == 200 and "Biaya bahannya menjadi Rp0" in r.content.decode() and not StockDoc.objects.exists()
+    assert owner_client.post(url, racik(2, 2)).status_code == 302 and Item.bottle(es).value == 180
```

**`backend/tests/test_isolation.py`**: ID catatan usaha lain.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 12cad3b..4650932 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -129,3 +129,11 @@ def test_isian_barang_usaha_lain_ditolak_tanpa_menyebut_namanya(client, two_tena
     for barang in milik_b:
         r = client.post(reverse("pembelian_create"), {f"packs_{barang.pk.hex}": 1})
         assert "Sebagian barang tidak bisa dipilih lagi" in r.content.decode() and "RAHASIA" not in r.content.decode()
+
+
+def test_id_catatan_usaha_lain_ditolak(client, two_tenants):
+    with tenant_context(two_tenants["b"]["device"].tenant_id):
+        doc = StockDoc.objects.create(kind="PURCHASE", business_date=timezone.localdate())
+    client.force_login(two_tenants["owner_a"])
+    r = client.post(reverse("pembelian_create"), {"id": doc.pk, "business_date": timezone.localdate()})
+    assert r.status_code == 200 and "ID catatan ini tidak bisa dipakai." in r.content.decode()
```

**`docs/DESAIN-TEKNIS.md`**: §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 876f19a..c38684d 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -480,7 +480,8 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
 - **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
 - Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
-- ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
+- ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
+- Catatan ditolak dengan pesan, tanpa menyimpan apa pun, kalau hasil hitungannya melebihi kolom database atau biaya raciknya menjadi Rp0.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Outlet punya 5 botol, retur 5, Simpan tertekan dua kali | Satu catatan, dan balasan kedua menuju catatannya dengan pesan sudah tersimpan |
| Sama, tetapi outletnya nonaktif | Sama |
| Resep 40 g untuk 100 botol, racik 2 botol (0,8 g dibulatkan menjadi 1 g) | Tersimpan, nilai botolnya Rp180 |
| Resep yang sama, racik 1 botol (0,4 g dibulatkan menjadi 0) (salah) | Ditolak: `Biaya bahannya menjadi Rp0, ...` |
| Resep 100.000 g untuk 1 botol, takaran 100.000 botol (salah) | Ditolak: `Angkanya terlalu besar untuk dihitung. ...`, stok tidak berubah |
| ID catatan milik usaha lain di isian `id` (salah) | Ditolak: `ID catatan ini tidak bisa dipakai. ...` |

## Kriteria selesai

- [ ] Tidak ada contoh di atas yang menghasilkan status 500.
- [ ] Yang ditolak tidak menyimpan catatan maupun entri, dan stok tidak berubah.
- [ ] Tidak ada migration.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `61 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
