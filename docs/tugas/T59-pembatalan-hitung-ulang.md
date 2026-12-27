# T59: Pembatalan menghitung ulang stok seolah entrinya tidak pernah ada

- Kotak: C
- Fitur: Buku stok (Paket 7)
- Bergantung pada: T58

## Tujuan

Saran Gerbang B1 dan B2. Pembatalan sekarang menebak harga sisa stok dari pembelian terakhir, sehingga nilai stok bisa melebihi uang yang dibayar, dan HPP salah ketik bisa tertinggal. Setelah kartu ini, sisa stok dihitung ulang dari buku tanpa entri yang dibatalkan.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: Catatan, saran B1 dan B2
- `docs/DESAIN-TEKNIS.md`: §7.6
- `backend/stock/ledger.py`

## Boleh diubah

- `backend/stock/ledger.py` (ubah)
- `backend/tests/test_stock.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Nama dan isian `lock`, `receive`, `issue`, `cancel`, `live_opening`, dan `is_blank` tidak berubah.
- Setelah `cancel()`, stok, nilai, dan HPP sama dengan hasil menjalankan semua entri yang masih berlaku, menurut urutannya. Entri COST_FIX dan CANCEL tidak ikut dijalankan.
- Entri CANCEL dan COST_FIX tidak bisa dibatalkan: `cancel()` melempar `ValueError`. Kalau boleh, stok tidak lagi sama dengan jumlah bukunya.
- Entri lama tidak diubah. Bedanya ditulis sebagai COST_FIX dengan tanggal dan pencatat pembatalan.
- Nilai stok tidak pernah melebihi total harga barang masuk yang masih berlaku.
- HPP yang belum bisa diketahui menjadi kosong (`None`), termasuk saat stoknya minus.
- Tidak ada migration.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T59-pembatalan-hitung-ulang.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/ledger.py`**: aturan masuk dan keluar dipisah (`_add`, `_take`), supaya dipakai juga saat menghitung ulang di `cancel()`.

```diff
diff --git a/backend/stock/ledger.py b/backend/stock/ledger.py
index b683584..887a460 100644
--- a/backend/stock/ledger.py
+++ b/backend/stock/ledger.py
@@ -13,7 +13,7 @@ from sales.totals import half_up
 from .models import Item, StockEntry
 
 Kind = StockEntry.Kind
-RECEIPTS = (Kind.OPENING, Kind.PURCHASE)  # entri yang membawa harga beli
+DERIVED = (Kind.CANCEL, Kind.COST_FIX)  # ditulis oleh hitungan sendiri, jadi tidak dihitung ulang dan tidak bisa dibatalkan
 
 
 def lock(item_id):
@@ -27,42 +27,55 @@ def _worth(price, qty):
     return int((Decimal(price or 0) * qty).quantize(Decimal(1), ROUND_HALF_UP))
 
 
-def _write(item, kind, qty, value, ref=None, business_date=None, **extra):
+def _set_cost(item, value, qty):
+    item.unit_cost = (Decimal(value) / qty).quantize(Decimal("0.000001"), ROUND_HALF_UP)  # sama dengan yang disimpan database
+
+
+def _add(item, qty, value):
+    """Aturan barang masuk. Mengembalikan koreksi HPP."""
+    was_minus = item.qty < 0
     item.qty += qty
     item.value += value
-    return StockEntry.objects.create(item=item, kind=kind, qty=qty, value=value, ref=ref or f"{kind}:{uuid.uuid4()}",
-                                     business_date=business_date or timezone.localdate(), **extra)
-
-
-def _settle(item, price, revalue, **extra):
-    """Hitung HPP lalu simpan. `revalue`, atau stok yang habis atau minus: seluruh stok dinilai dengan `price`."""
-    if revalue or item.qty <= 0:
-        gap = _worth(price, item.qty) - item.value
-        if gap:
-            _write(item, Kind.COST_FIX, 0, gap, **extra)
-        item.unit_cost = price
-    else:
-        item.unit_cost = Decimal(item.value) / item.qty
+    if not was_minus:
+        _set_cost(item, item.value, item.qty)
+        return 0
+    # Yang terlanjur keluar baru diketahui harganya sekarang, jadi seluruh stok dinilai dengan harga yang baru datang
+    before, item.value = item.value, _worth(Decimal(value) / qty, item.qty)
+    _set_cost(item, value, qty)
+    return item.value - before
+
+
+def _take(item, qty):
+    """Aturan barang keluar. Mengembalikan nilai yang keluar."""
+    owned = max(0, min(qty, item.qty))
+    worth = (half_up(item.value * owned, item.qty) if owned else 0) + _worth(item.unit_cost, qty - owned)
+    item.qty -= qty
+    item.value -= worth
+    return worth
+
+
+def _post(item, kind, qty, value, fix=0, ref=None, business_date=None, **extra):
+    """Simpan barang, tulis entrinya, lalu koreksi HPP-nya kalau ada."""
     item.save(update_fields=["qty", "value", "unit_cost"])
+    extra |= {"item": item, "business_date": business_date or timezone.localdate()}
+    entry = StockEntry.objects.create(kind=kind, qty=qty, value=value, ref=ref or f"{kind}:{uuid.uuid4()}", **extra)
+    if fix:
+        StockEntry.objects.create(kind=Kind.COST_FIX, qty=0, value=fix, ref=f"{Kind.COST_FIX}:{uuid.uuid4()}", **extra)
+    return entry
 
 
 def receive(item_id, kind, qty, value, **extra):
     """Barang masuk seharga `value` untuk seluruh `qty`. HPP menjadi rata-rata stok lama dan yang baru datang."""
     item = lock(item_id)
-    minus = item.qty < 0  # yang terlanjur keluar baru diketahui harganya sekarang
-    entry = _write(item, kind, qty, value, **extra)
-    _settle(item, Decimal(value) / qty, minus, **extra)
-    return entry
+    fix = _add(item, qty, value)
+    return _post(item, kind, qty, value, fix, **extra)
 
 
 def issue(item_id, kind, qty, **extra):
     """Barang keluar dengan HPP sekarang. Stok boleh minus. Nilainya 0 kalau HPP belum pernah diketahui."""
     item = lock(item_id)
-    owned = max(0, min(qty, item.qty))
-    value = half_up(item.value * owned, item.qty) if owned else 0
-    entry = _write(item, kind, -qty, -value - _worth(item.unit_cost, qty - owned), **extra)
-    item.save(update_fields=["qty", "value"])
-    return entry
+    worth = _take(item, qty)
+    return _post(item, kind, -qty, -worth, **extra)
 
 
 def _cancelled(entry):
@@ -70,25 +83,23 @@ def _cancelled(entry):
 
 
 def cancel(entry, **extra):
-    """Tulis kebalikan `entry` dengan nilai yang sama. None kalau entri itu sudah pernah dibatalkan."""
+    """Tulis kebalikan `entry` dengan nilai yang sama. None kalau entri itu sudah pernah dibatalkan.
+
+    Sesudahnya stok, nilai, dan HPP sama seperti kalau entri itu tidak pernah ada. Entri lain tidak diubah,
+    jadi selisih dari barang yang terlanjur keluar dengan harga salah ditulis sebagai koreksi HPP."""
+    if entry.kind in DERIVED:
+        raise ValueError(f"Entri {entry.kind} tidak bisa dibatalkan")
     item = lock(entry.item_id)
     if _cancelled(entry):
         return None
-    since = item.entries.filter(pk__gt=entry.pk)
-    revalue = item.qty < 0 or since.filter(kind=Kind.COST_FIX).exists()
-    price = item.unit_cost
-    result = _write(item, Kind.CANCEL, -entry.qty, -entry.value, ref=f"CANCEL:{entry.pk}", **extra)
-    if entry.kind in RECEIPTS:
-        # Yang keluar sesudahnya membawa harga dari entri ini, jadi sisa stok dinilai dengan harga beli sah terakhir.
-        revalue = revalue or since.filter(qty__lt=0).exclude(kind=Kind.CANCEL).exists()
-        receipts = item.entries.filter(kind__in=RECEIPTS).order_by("-pk")
-        valid = next((e for e in receipts if not _cancelled(e)), None)
-        if valid:
-            price = Decimal(valid.value) / valid.qty
-        elif item.qty == 0:
-            price = None  # tidak ada lagi harga yang sah
-    _settle(item, price, revalue, **extra)
-    return result
+    void = {int(ref.removeprefix("CANCEL:")) for ref in item.entries.filter(kind=Kind.CANCEL).values_list("ref", flat=True)}
+    before, item.qty, item.value, item.unit_cost = item.value, 0, 0, None
+    # ponytail: seluruh buku barang ini dihitung ulang; simpan saldo per entri kalau bukunya sudah ratusan ribu baris
+    for pk, qty, value in item.entries.exclude(kind__in=DERIVED).order_by("pk").values_list("pk", "qty", "value"):
+        if pk != entry.pk and pk not in void:
+            _add(item, qty, value) if qty > 0 else _take(item, -qty)
+    fix = item.value - (before - entry.value)
+    return _post(item, Kind.CANCEL, -entry.qty, -entry.value, fix, ref=f"CANCEL:{entry.pk}", **extra)
 
 
 def live_opening(item):
```

**`backend/tests/test_stock.py`**: empat test baru, dan batas nilai stok di urutan acak.

```diff
diff --git a/backend/tests/test_stock.py b/backend/tests/test_stock.py
index aa40aa0..dab1bba 100644
--- a/backend/tests/test_stock.py
+++ b/backend/tests/test_stock.py
@@ -94,6 +94,39 @@ def test_batal_setelah_barangnya_terpakai(kopi):
     assert isi(kopi) == (50, 500, 10) and koreksi(kopi) == [2250]  # biaya bersih 50 unit kembali 500
 
 
+def test_batal_pemakaian_yang_sempat_membuat_stok_minus(kopi):
+    beli(kopi, 10, 1000)
+    keluar = pakai(kopi, 15)
+    beli(kopi, 5, 1000)
+    ledger.cancel(keluar)
+    assert isi(kopi)[:2] == (15, 2000)  # sama dengan total uang yang dibayar
+
+
+def test_batal_pembelian_salah_di_antara_harga_yang_berbeda(kopi):
+    beli(kopi, 100, 1000)
+    beli(kopi, 100, 10_000)
+    salah = beli(kopi, 100, 100_000)
+    pakai(kopi, 50)
+    ledger.cancel(salah)
+    assert isi(kopi) == (150, 8250, 55)  # 200 unit seharga 11.000, terpakai 50
+
+
+def test_hpp_salah_ketik_tidak_tertinggal(kopi):
+    salah, keluar = beli(kopi, 100, 10_000_000), pakai(kopi, 10)
+    ledger.cancel(salah)
+    ledger.cancel(keluar)
+    assert isi(kopi) == (0, 0, None) and ledger.is_blank(kopi)
+
+
+def test_pembatalan_dan_koreksi_tidak_bisa_dibatalkan(kopi):
+    pakai(kopi, 4)
+    batal = ledger.cancel(beli(kopi, 10, 5000))
+    for entri in (batal, kopi.entries.filter(kind=Kind.COST_FIX).first()):
+        with pytest.raises(ValueError):
+            ledger.cancel(entri)
+    assert isi(kopi) == (-4, 0, None)
+
+
 def test_batal_satu_satunya_pembelian(kopi):
     ledger.cancel(beli(kopi, 100, 1000, Kind.OPENING))
     assert isi(kopi) == (0, 0, None) and ledger.is_blank(kopi) and ledger.live_opening(kopi) is None
@@ -117,7 +150,8 @@ def test_urutan_acak_selalu_cocok(kopi):
         if qty == 0:
             assert value == 0
         elif qty > 0:
-            assert min(harga) - 1 <= hpp <= max(harga) + 1 and value >= 0
+            assert min(harga) - 1 <= hpp <= max(harga) + 1
+            assert 0 <= value <= sum(e.value for e in hidup if e.qty > 0)  # tidak pernah melebihi uang yang dibayar
 
 
 def test_stok_usaha_lain_tidak_bisa_disentuh(kopi):
```

**`docs/DESAIN-TEKNIS.md`**: aturan Batal di §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 70edbbb..207b192 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -466,7 +466,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Masuk**: `qty` dan `value` bertambah, lalu `unit_cost = value / qty`.
 - **Keluar**: nilai yang keluar = `value × jumlah keluar / qty`, setengah dibulatkan ke atas. Bagian yang melebihi stok dinilai dengan `unit_cost`, jadi stok boleh minus. Kalau `unit_cost` belum diketahui, nilainya 0.
 - **Masuk saat stok minus**: seluruh stok dinilai ulang dengan harga yang baru datang. Bedanya ditulis sebagai entri COST_FIX (`qty` 0) dengan tanggal dan pencatat yang sama.
-- **Batal**: entri kebalikan dengan nilai yang sama. Sisa stok dinilai ulang kalau stoknya minus, kalau sejak itu ada COST_FIX, atau kalau yang dibatalkan adalah barang masuk dan sejak itu sudah ada barang keluar. Harganya: harga beli sah terakhir untuk pembatalan barang masuk, dan `unit_cost` sekarang untuk pembatalan barang keluar. Bedanya menjadi COST_FIX.
+- **Batal**: entri kebalikan dengan nilai yang sama. Lalu `qty`, `value`, dan `unit_cost` dihitung ulang dari semua entri yang masih berlaku, menurut urutannya, seolah-olah entri yang dibatalkan tidak pernah ada. Entri lama tidak diubah, jadi bedanya menjadi COST_FIX. Entri CANCEL dan COST_FIX sendiri tidak bisa dibatalkan. Karena itu nilai stok tidak pernah melebihi total harga barang masuk yang masih berlaku.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
 ## 8. Web
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Beli 10 seharga 1.000, pakai 15, beli 5 seharga 1.000, batalkan pakai | Stok 15 bernilai 2.000 (sebelumnya 3.000) |
| Beli 100 seharga 1.000, beli 100 seharga 10.000, salah beli 100 seharga 100.000, pakai 50, batalkan yang salah | Stok 150 bernilai 8.250, HPP 55 |
| Salah beli 100 seharga 10.000.000, pakai 10, batalkan keduanya | Stok 0, nilai 0, HPP kosong |
| Entri yang sama dibatalkan dua kali (salah) | Yang kedua mengembalikan `None` dan tidak menulis apa pun |
| Membatalkan sebuah pembatalan atau koreksi HPP (salah) | `ValueError`, dan tidak ada yang tertulis |

## Kriteria selesai

- [ ] Lima belas test di `tests/test_stock.py` lulus. Test lama tidak diubah, kecuali urutan acak yang bertambah ketat.
- [ ] §7.6 cocok dengan `cancel()`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock.py tests/test_stock_pages.py)
git status --porcelain
```

Hasil yang diharapkan: `27 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
