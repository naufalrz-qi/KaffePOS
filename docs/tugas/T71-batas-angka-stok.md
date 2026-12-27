# T71: Angka yang terlalu besar ditolak di buku stok

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: T70

## Tujuan

Stok awal, pembatalan, dan semua catatan gudang menolak angka yang terlalu besar dengan pesan, bukan halaman galat. Batasnya diperiksa sekali di buku stok, jadi berlaku untuk semua tombol yang ada dan yang akan datang (temuan P1 Gerbang T67).

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/tugas/PAPAN.md`: bagian Catatan, temuan P1
- `docs/DESAIN-TEKNIS.md`: §7.6
- `backend/stock/ledger.py`, `cancel` di `backend/stock/warehouse.py`, serta `ItemStock`, `DocCreate`, dan `DocDetail` di `backend/stock/views.py`

## Boleh diubah

- `backend/stock/ledger.py` (ubah)
- `backend/stock/warehouse.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/tests/test_stock.py` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `LIMIT` = 10^12. Jumlah stok, nilai stok, dan nilai setiap perubahan harus di bawahnya. Entri COST_FIX tidak diperiksa sendiri: nilainya selisih dari angka yang sudah diperiksa, jadi paling besar tiga kali batas. Kolom database jauh lebih besar dari itu, jadi jumlah di daftar catatan juga selalu muat.
- `_post` melempar `ValidationError` sebelum menyimpan apa pun. Pesannya: `Angkanya terlalu besar untuk dihitung. Periksa lagi jumlah dan harganya.`
- Pembatalan yang ditolak menampilkan: `Belum bisa dibatalkan, karena sisa stoknya menjadi terlalu besar untuk dihitung. Batalkan dulu catatan lain yang jumlah atau harganya salah.`
- `warehouse.cancel` berjalan di dalam savepoint. Kalau satu entri ditolak, entri lain di catatan itu dan tanda batalnya ikut tidak jadi.
- `DocCreate` tidak lagi menangkap `DataError` dan `OverflowError`. Keduanya tidak bisa muncul lagi, dan kalau muncul berarti ada bug yang harus terlihat.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T71-batas-angka-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/ledger.py`**: `LIMIT`, diperiksa di `_post` sebelum ada yang tersimpan.

```diff
diff --git a/backend/stock/ledger.py b/backend/stock/ledger.py
index 81ac42b..89216bc 100644
--- a/backend/stock/ledger.py
+++ b/backend/stock/ledger.py
@@ -5,6 +5,7 @@ stok sekarang. Selisih karena stok minus atau pembatalan ditulis sebagai entri C
 import uuid
 from decimal import ROUND_HALF_UP, Decimal
 
+from django.core.exceptions import ValidationError
 from django.utils import timezone
 
 from sales.totals import half_up
@@ -12,6 +13,7 @@ from sales.totals import half_up
 from .models import Item, StockBook, StockEntry
 
 Kind = StockEntry.Kind
+LIMIT = 10**12  # jumlah dan nilai satu barang harus di bawah ini, supaya hitungannya dan jumlah di daftar tidak melebihi kolom database
 DERIVED = (Kind.CANCEL, Kind.COST_FIX)  # ditulis oleh hitungan sendiri, jadi tidak dihitung ulang dan tidak bisa dibatalkan
 
 
@@ -54,7 +56,9 @@ def _take(item, qty):
 
 
 def _post(item, kind, qty, value, fix=0, ref=None, business_date=None, **extra):
-    """Simpan barang, tulis entrinya, lalu koreksi HPP-nya kalau ada."""
+    """Simpan barang, tulis entrinya, lalu koreksi HPP-nya kalau ada. ValidationError kalau angkanya melewati LIMIT, sebelum ada yang tersimpan."""
+    if max(abs(item.qty), abs(item.value), abs(value)) >= LIMIT:
+        raise ValidationError("Angkanya terlalu besar untuk dihitung. Periksa lagi jumlah dan harganya.")
     item.save(update_fields=["qty", "value", "unit_cost"])
     extra |= {"item": item, "business_date": business_date or timezone.localdate()}
     entry = StockEntry.objects.create(kind=kind, qty=qty, value=value, ref=ref or f"{kind}:{uuid.uuid4()}", **extra)
```

**`backend/stock/warehouse.py`**: `cancel` dibungkus savepoint.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index 77eed07..58049a6 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -1,5 +1,6 @@
 """Catatan gudang (desain §7.6). Satu catatan menulis beberapa entri buku stok sekaligus, dan dibatalkan sekaligus."""
 from django.core.exceptions import ValidationError
+from django.db import transaction
 from django.utils import timezone
 
 from sales.totals import half_up
@@ -47,8 +48,9 @@ def move(doc, lines):
         ledger.receive(target.pk, doc.kind, qty, worth, **_origin(doc))
 
 
+@transaction.atomic
 def cancel(doc, actor):
-    """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan."""
+    """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan. Kalau satu entri ditolak, semuanya tidak jadi."""
     StockBook.lock()
     if not StockDoc.objects.filter(pk=doc.pk, cancelled_at=None).update(cancelled_at=timezone.now()):
         return False
```

**`backend/stock/views.py`**: pesan penolakan di stok awal dan di kedua tombol batal. Penangkapan galat database di `DocCreate` dihapus.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 88b54aa..ba3a716 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -2,7 +2,7 @@
 from django import forms
 from django.contrib import messages
 from django.core.exceptions import ValidationError
-from django.db import DataError, transaction
+from django.db import transaction
 from django.db.models import F, Prefetch, Q, Sum
 from django.shortcuts import get_object_or_404, redirect
 from django.urls import reverse_lazy
@@ -20,6 +20,7 @@ from .forms import CookForm, MoveForm, PaidForm, RecipeForm
 from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
+CANCEL_REFUSED = "Belum bisa dibatalkan, karena sisa stoknya menjadi terlalu besar untuk dihitung. Batalkan dulu catatan lain yang jumlah atau harganya salah."
 
 
 class StockPage(OwnerRequired):
@@ -90,11 +91,18 @@ class ItemStock(StockPage, TemplateView):
             elif not form.is_valid():
                 return self.render_to_response(self.get_context_data(pk=pk, form=form))
             else:
-                ledger.receive(item.pk, Kind.OPENING, form.cleaned_data["qty"], form.cleaned_data["value"], actor=request.user)
+                try:
+                    ledger.receive(item.pk, Kind.OPENING, form.cleaned_data["qty"], form.cleaned_data["value"], actor=request.user)
+                except ValidationError as error:
+                    form.add_error(None, error)
+                    return self.render_to_response(self.get_context_data(pk=pk, form=form))
         elif "cancel" in request.POST:
             opening = ledger.live_opening(item)
             if opening:
-                ledger.cancel(opening, actor=request.user)
+                try:
+                    ledger.cancel(opening, actor=request.user)
+                except ValidationError:
+                    messages.error(request, CANCEL_REFUSED)
         return redirect("bahan_stok", pk=pk)
 
 
@@ -195,8 +203,6 @@ class DocCreate(StockPage, FormView):
                 form.save(self.request.user)
         except ValidationError as error:
             form.add_error(None, error)
-        except (DataError, OverflowError):  # tiap angkanya sah, tetapi hasil kalinya melebihi kolom database
-            form.add_error(None, "Angkanya terlalu besar untuk dihitung. Periksa lagi jumlah dan harganya.")
         else:
             return redirect("catatan", pk=form.cleaned_data["id"])
         return self.form_invalid(form)
@@ -218,7 +224,10 @@ class DocDetail(StockPage, TemplateView):
         StockBook.lock()  # sebelum catatannya dibaca, supaya yang baru saja dibatalkan orang lain tidak ikut terbayar
         doc = get_object_or_404(StockDoc, pk=pk)
         if "cancel" in request.POST:
-            warehouse.cancel(doc, request.user)
+            try:
+                warehouse.cancel(doc, request.user)
+            except ValidationError:
+                messages.error(request, CANCEL_REFUSED)
         elif "pay" in request.POST and doc.kind == StockDoc.Kind.PURCHASE and not doc.cancelled_at:
             form = PaidForm(request.POST, doc=doc)
             if not form.is_valid():
```

**`backend/tests/test_stock.py`**: dua test baru.

```diff
diff --git a/backend/tests/test_stock.py b/backend/tests/test_stock.py
index 8de0e30..1f88268 100644
--- a/backend/tests/test_stock.py
+++ b/backend/tests/test_stock.py
@@ -4,6 +4,7 @@ from datetime import date
 from decimal import Decimal
 
 import pytest
+from django.core.exceptions import ValidationError
 from django.db.models import Sum
 
 from catalog.models import Category, Product
@@ -213,3 +214,21 @@ def test_setiap_perubahan_stok_memegang_kunci_usaha(kopi, tctx):
     pakai(kopi, 1)
     kopi.save()
     assert list(StockBook.objects.values_list("pk", "version")) == [(tctx.pk, 3)]
+
+
+@pytest.mark.parametrize("keluar, masuk, nilai", [
+    (0, ledger.LIMIT, 1), (0, 1, ledger.LIMIT), (100, 1, ledger.LIMIT // 50), (1, 1, ledger.LIMIT)])
+def test_angka_di_luar_batas_ditolak_tanpa_menyimpan(kopi, keluar, masuk, nilai):
+    """Jumlah, nilai, nilai stok yang minus, dan harga saat stoknya tepat menjadi 0."""
+    if keluar:
+        ledger.issue(kopi.pk, Kind.USE, keluar)
+    with pytest.raises(ValidationError, match="terlalu besar"):
+        ledger.receive(kopi.pk, Kind.PURCHASE, masuk, nilai)
+    kopi.refresh_from_db()
+    assert (kopi.qty, kopi.value, kopi.unit_cost, kopi.entries.count()) == (-keluar, 0, None, bool(keluar))
+
+
+def test_angka_tepat_di_bawah_batas_tersimpan(kopi):
+    ledger.receive(kopi.pk, Kind.PURCHASE, 1, ledger.LIMIT - 1)
+    kopi.refresh_from_db()
+    assert kopi.unit_cost == kopi.value == ledger.LIMIT - 1
```

**`backend/tests/test_stock_pages.py`**: satu test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 82be169..d84d5a7 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -448,3 +448,22 @@ def test_nama_panjang_dipecah_supaya_angkanya_terlihat_di_hp(owner_client, resep
     for url in (*map(reverse, ("bahan_list", "botol_list", "resep_list", "racik_list")), resep, catatan):
         html = owner_client.get(url).content.decode()
         assert html.count('<th class="barang">') == 1 and html.count('<td class="barang">') == html.count("<tr>") - 1 > 0, url
+
+
+def test_stok_awal_dan_pembatalan_dengan_angka_terlalu_besar_ditolak(owner_client, kopi, es):
+    """Tiap angkanya sah. Yang terlalu besar baru hasilnya, saat stok minus dinilai dengan harga yang salah ketik."""
+    ledger.receive(kopi.pk, Kind.OPENING, 10**9, 10**9)
+    ledger.issue(kopi.pk, Kind.USE, 10**9)
+    ledger.receive(kopi.pk, Kind.PURCHASE, 1, 10**11)
+    r = owner_client.post(reverse("bahan_stok", args=[kopi.pk]), {"cancel": 1}, follow=True)
+    assert "Belum bisa dibatalkan" in r.content.decode() and ledger.live_opening(kopi)
+    beli_awal = owner_client.post(reverse("pembelian_create"), beli((kopi, 1000, 10**6, 10**9), (es, 1, 24, 96_000))).url
+    ledger.issue(kopi.pk, Kind.USE, 10**9)
+    r = owner_client.post(beli_awal, {"cancel": 1}, follow=True)
+    assert "Belum bisa dibatalkan" in r.content.decode() and "Batalkan catatan</button>" in r.content.decode()
+    assert not StockDoc.objects.get().cancelled_at and not StockEntry.objects.filter(kind=Kind.CANCEL).exists() and Item.bottle(es).qty == 24
+    susu = Item.objects.create(name="Susu")
+    ledger.cancel(ledger.receive(susu.pk, Kind.OPENING, 1, 1))
+    ledger.issue(susu.pk, Kind.USE, 10**9)
+    r = owner_client.post(reverse("bahan_stok", args=[susu.pk]), {"opening": 1, "qty": 1, "value": 10**11})
+    assert r.status_code == 200 and "Angkanya terlalu besar untuk dihitung." in r.content.decode() and not ledger.live_opening(susu)
```

**`docs/DESAIN-TEKNIS.md`**: §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index c38684d..f3070ca 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -481,7 +481,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
 - Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
-- Catatan ditolak dengan pesan, tanpa menyimpan apa pun, kalau hasil hitungannya melebihi kolom database atau biaya raciknya menjadi Rp0.
+- Jumlah dan nilai satu barang selalu di bawah 10^12 (`LIMIT`). Perubahan yang melewatinya, termasuk pembatalan, ditolak dengan pesan tanpa menyimpan apa pun. Begitu juga racik yang biayanya menjadi Rp0.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Masuk 1 g seharga Rp999.999.999.999 | Tersimpan |
| Masuk 1 g seharga Rp1.000.000.000.000, atau jumlah 10^12 (salah) | Ditolak: `Angkanya terlalu besar untuk dihitung. ...` |
| Stok `-1`, masuk 1 seharga 10^12, sehingga stoknya tepat 0 (salah) | Ditolak, karena harganya melebihi kolom HPP |
| Stok `-10^9` g, stok awal diisi 1 g seharga Rp100 miliar (salah) | Ditolak dengan pesan di form, tidak ada yang tersimpan |
| Pembelian 10^9 g dibatalkan, padahal sudah terpakai dan barangnya kini berharga Rp100 miliar per g (salah) | `Belum bisa dibatalkan, ...`, catatannya tetap berlaku utuh |

## Kriteria selesai

- [ ] Tidak ada contoh di atas yang menghasilkan status 500.
- [ ] Yang ditolak tidak mengubah stok, entri, maupun tanda batal.
- [ ] Tidak ada migration.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock.py tests/test_stock_pages.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `80 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
