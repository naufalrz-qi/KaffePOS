# T77: Void mengembalikan botol ke stok outlet

- Kotak: C
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: T76

## Tujuan

Transaksi yang di-void, dari HP atau dari dashboard, mengembalikan botolnya dengan nilai yang sama seperti saat terjual.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `backend/sales/shifts.py`: `void_sale`
- `backend/stock/ledger.py`: `cancel`
- `backend/stock/selling.py`

## Boleh diubah

- `backend/stock/selling.py` (ubah)
- `backend/sales/shifts.py` (ubah)
- `backend/api/push.py` (ubah)
- `backend/tests/test_stock_sale.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `selling.unsell(sale, actor)` membatalkan setiap entri penjualan transaksi itu lewat `ledger.cancel`.
- Entri batalnya bertanggal bisnis penjualannya, bukan hari void, karena laporan hari itu juga tidak menghitung penjualannya lagi.
- `void_sale` mengambil `StockBook.lock()` sebelum mengunci baris penjualannya. Urutannya sama dengan push.
- Void yang gagal menghitung stok tetap berhasil, dengan tanda `stock_failed`.
- Transaksi dari sebelum paket ini tidak punya entri stok, jadi void-nya tidak menambah stok.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T77-void-mengembalikan-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/selling.py`**: `unsell`.

```diff
diff --git a/backend/stock/selling.py b/backend/stock/selling.py
index 537198d..2f1ca86 100644
--- a/backend/stock/selling.py
+++ b/backend/stock/selling.py
@@ -1,4 +1,4 @@
-"""Penjualan dari HP menggerakkan stok botol outletnya (desain §7.6)."""
+"""Penjualan dan void menggerakkan stok botol outletnya (desain §7.6)."""
 import logging
 from contextlib import contextmanager
 
@@ -44,3 +44,10 @@ def sell(sale):
             if cost is not None:  # tanpa HPP menunya, HPP modifier saja akan membuat labanya terlihat terlalu besar
                 cost += item.qty * sum(extras.get(m.option_id) or 0 for m in item.modifiers.all())
                 SaleItem.objects.filter(pk=item.pk).update(cost=cost)
+
+
+def unsell(sale, actor):
+    """Kembalikan botolnya dengan nilai semula. Bertanggal hari penjualannya, karena laporan hari itu juga tidak menghitungnya lagi."""
+    with _sale_first(sale):
+        for entry in StockEntry.objects.filter(sale=sale).exclude(kind__in=ledger.DERIVED).order_by("-pk"):
+            ledger.cancel(entry, sale=sale, actor=actor, business_date=sale.business_date)
```

**`backend/sales/shifts.py`**: `void_sale` mengunci buku stok lebih dulu, lalu memanggil `unsell`.

```diff
diff --git a/backend/sales/shifts.py b/backend/sales/shifts.py
index 1d1b21c..a5ad30e 100644
--- a/backend/sales/shifts.py
+++ b/backend/sales/shifts.py
@@ -4,6 +4,8 @@ from django.db.models import Sum
 from core.audit import record, rupiah
 from core.models import AuditLog
 from loyalty import stamps
+from stock import selling
+from stock.models import StockBook
 
 from .models import Payment, Sale, Shift
 
@@ -27,6 +29,7 @@ def recount(shift):
 
 def void_sale(sale, *, by, at, reason, approver=None, device=None) -> bool:
     """False jika penjualan itu sudah di-void. `device` kosong = void dari dashboard."""
+    StockBook.lock()  # sebelum baris penjualannya, urutannya sama dengan push dari HP
     changed = Sale.objects.filter(pk=sale.pk, status=Sale.Status.COMPLETED).update(
         status=Sale.Status.VOIDED, voided_at=at, voided_by=by, void_reason=reason, void_approved_by=approver,
         voided_on_dashboard=device is None)
@@ -34,6 +37,7 @@ def void_sale(sale, *, by, at, reason, approver=None, device=None) -> bool:
         return False
     recount(sale.shift)
     stamps.void(sale)
+    selling.unsell(sale, by)
     approved = f", disetujui {approver.display_name}" if approver else ""
     record(AuditLog.Action.VOID, sale, actor=by, device=device,
            detail=f"{sale.receipt_no}: {rupiah(sale.total)} ({reason}){approved}")
```

**`backend/api/push.py`**: `sale.voided` masuk `MOVES_STOCK`.

```diff
diff --git a/backend/api/push.py b/backend/api/push.py
index 96d3909..3042441 100644
--- a/backend/api/push.py
+++ b/backend/api/push.py
@@ -328,7 +328,7 @@ def redeem_cancelled(device, data):
     return "ok"
 
 
-MOVES_STOCK = {"sale.completed"}
+MOVES_STOCK = {"sale.completed", "sale.voided"}
 HANDLERS = {
     "shift.opened": shift_opened,
     "cash.moved": cash_moved,
```

**`backend/tests/test_stock_sale.py`**: empat test baru.

```diff
diff --git a/backend/tests/test_stock_sale.py b/backend/tests/test_stock_sale.py
index c3ad7e0..af62271 100644
--- a/backend/tests/test_stock_sale.py
+++ b/backend/tests/test_stock_sale.py
@@ -5,14 +5,17 @@ import pytest
 from django.db import DatabaseError, connection
 from django.db.models import Sum
 from django.test.utils import CaptureQueriesContext
+from django.urls import reverse
+from django.utils import timezone
 
 from catalog.models import Category, ModifierGroup, ModifierOption, Product
 from core.models import Tenant
 from core.tenancy import tenant_context
 from sales.models import Sale, SaleItem
+from sales.shifts import void_sale
 from stock import ledger
 from stock.models import Item, StockEntry
-from tests.test_api_push import kasir, push, sale_event, shift_opened  # noqa: F401
+from tests.test_api_push import kasir, push, sale_event, sale_voided, shift_closed, shift_opened  # noqa: F401
 
 Kind = StockEntry.Kind
 
@@ -158,3 +161,50 @@ def test_push_mengunci_buku_stok_paling_awal(client, auth, kasir, shift, es, bot
     with CaptureQueriesContext(connection) as q:
         push(client, auth, jual(shift, kasir, (es, 1))[1])
     assert dikunci_dulu(q.captured_queries, ["sales_"])
+
+
+def test_void_mengembalikan_botol_dengan_nilai_semula(client, auth, kasir, shift, es, botol):  # noqa: F811
+    pk, event = jual(shift, kasir, (es, 2), (es, 3))
+    push(client, auth, event, jual(shift, kasir, (es, 1))[1])
+    ledger.receive(botol.pk, Kind.SEND, 14, 224_000)  # harga naik sesudah terjual
+    assert push(client, auth, sale_voided(pk, kasir), sale_voided(pk, kasir))[0] == ["ok", "duplicate"]
+    # Seolah tidak pernah terjual: 20 @8.000, terjual 1, lalu masuk 14 seharga 224.000
+    assert isi(botol) == (33, 376_000)
+    batal = StockEntry.objects.filter(kind=Kind.CANCEL)
+    assert sorted((e.qty, e.value) for e in batal) == [(2, 16_000), (3, 24_000)]
+    assert {(e.sale_id, e.actor, e.business_date.isoformat()) for e in batal} == {(pk, kasir, "2026-11-19")}
+    assert Sale.objects.get(pk=pk).flags == ""
+
+
+def test_void_dari_dashboard_mengembalikan_stok(owner_client, owner, auth, kasir, shift, es, botol):  # noqa: F811
+    pk, event = jual(shift, kasir, (es, 2))
+    push(owner_client, auth, event, shift_closed(shift, kasir, counted=0))
+    lama = Sale.objects.get(pk=pk)
+    assert isi(botol) == (18, 144_000)
+    for _ in range(2):
+        assert owner_client.post(reverse("transaksi_detail", args=[pk]), {"alasan": "salah input"}).status_code == 302
+    assert isi(botol) == (20, 160_000) and StockEntry.objects.get(kind=Kind.CANCEL).actor == owner
+    # Transaksi dari sebelum fitur stok dipasang tidak punya entri, jadi tidak ada yang dikembalikan
+    lama.pk, lama.status = uuid.uuid4(), Sale.Status.COMPLETED
+    lama.save(force_insert=True)
+    assert void_sale(lama, by=owner, at=timezone.now(), reason="x") and isi(botol) == (20, 160_000)
+
+
+def test_void_mengunci_buku_stok_lebih_dulu(owner_client, auth, kasir, shift, es, botol):  # noqa: F811
+    (satu, a), (dua, b) = jual(shift, kasir, (es, 1)), jual(shift, kasir, (es, 1))
+    push(owner_client, auth, a, b, shift_closed(shift, kasir, counted=0))
+    with CaptureQueriesContext(connection) as q:
+        push(owner_client, auth, sale_voided(satu, kasir))
+    assert dikunci_dulu(q.captured_queries, ["sales_"])
+    with CaptureQueriesContext(connection) as q:
+        owner_client.post(reverse("transaksi_detail", args=[dua]), {"alasan": "salah input"})
+    assert dikunci_dulu(q.captured_queries, ["UPDATE [sales_sale]"]) and isi(botol) == (20, 160_000)
+
+
+def test_void_tetap_diterima_walaupun_stoknya_gagal(client, auth, kasir, shift, es, botol, monkeypatch):  # noqa: F811
+    pk, event = jual(shift, kasir, (es, 2))
+    push(client, auth, event)
+    monkeypatch.setattr(ledger, "LIMIT", 150_000)  # nilai sesudah dikembalikan menjadi 160.000
+    assert push(client, auth, sale_voided(pk, kasir))[0] == ["ok"]
+    sale = Sale.objects.get(pk=pk)
+    assert (sale.status, sale.flags) == (Sale.Status.VOIDED, "stock_failed") and isi(botol) == (18, 144_000)
```

**`docs/DESAIN-TEKNIS.md`**: §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 67a551e..0db92aa 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -485,8 +485,9 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
 - Jumlah dan nilai satu barang selalu di bawah 10^12 (`LIMIT`). Perubahan yang melewatinya, termasuk pembatalan, ditolak dengan pesan tanpa menyimpan apa pun. Begitu juga racik yang biayanya menjadi Rp0.
 - **Penjualan** (kode: `stock/selling.py`): setiap item transaksi yang diterima server mengurangi stok botol di outletnya, walaupun menjadi minus, lalu HPP-nya disalin ke `sales_saleitem.cost`. Tambahan HPP dari modifier ikut dihitung di sana, tetapi tidak di buku stok. Menu tanpa stok memakai HPP manual. HPP yang belum diketahui disimpan NULL, dan biayanya masuk COST_FIX saat kiriman pertamanya dicatat.
-- Transaksi tidak pernah ditolak karena stok. Kalau hitungan stoknya gagal, transaksinya tetap diterima, diberi tanda `stock_failed`, dan stoknya tidak berubah sama sekali.
-- Push yang berisi penjualan mengambil kunci usaha sebelum event pertama diproses, jadi HP yang mengirim bersamaan bergantian.
+- **Void**, dari HP maupun dashboard, membatalkan entri penjualannya, jadi botolnya kembali dengan nilai semula. Entri batalnya memakai tanggal bisnis penjualannya, karena laporan hari itu juga tidak menghitungnya lagi. Botol yang terbuka atau tumpah dicatat sebagai barang rusak.
+- Transaksi dan void tidak pernah ditolak karena stok. Kalau hitungan stoknya gagal, transaksinya tetap diterima, diberi tanda `stock_failed`, dan stoknya tidak berubah sama sekali.
+- Push yang berisi penjualan atau void mengambil kunci usaha sebelum event pertama diproses, dan void dari dashboard mengambilnya sebelum mengubah transaksinya. Jadi semuanya bergantian, bukan saling menunggu.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| 20 botol @8.000, terjual 2, HPP lalu berubah, kemudian di-void | Botolnya kembali senilai 16.000 |
| Void yang sama dikirim lagi | `duplicate`, stok tidak bertambah lagi |
| Void dari dashboard | Sama, dengan pencatat staf dashboard |
| Penjualan lama tanpa entri stok, di-void | Berhasil, stok tetap |
| Nilai sesudahnya melewati batas (salah) | Transaksi tetap batal, stok tetap, bertanda `Stok tidak ikut berubah` |

## Kriteria selesai

- [ ] Empat test baru lulus, dan test void yang lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_sale.py tests/test_api_push.py tests/test_transaksi.py)
git status --porcelain
```

Hasil yang diharapkan: `47 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
