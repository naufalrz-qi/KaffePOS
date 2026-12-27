# T76: Penjualan dari HP mengurangi stok botol dan menyimpan HPP

- Kotak: C
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: T75

## Tujuan

Setiap penjualan yang diterima server mengurangi stok botol di outletnya dan menyimpan HPP tiap item. Penjualan tidak pernah ditolak karena stok. App di HP tidak berubah.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/DESAIN-TEKNIS.md`: §5 bagian push dan §7.6
- `backend/api/push.py`: `sale_completed` dan `process_event`
- `backend/stock/ledger.py`: `issue` dan `LIMIT`

## Boleh diubah

- `backend/stock/selling.py` (baru)
- `backend/stock/models.py` (ubah)
- `backend/stock/migrations/0004_penjualan.py` (baru)
- `backend/sales/models.py` (ubah)
- `backend/sales/migrations/0005_hpp_item.py` (baru)
- `backend/api/push.py` (ubah)
- `backend/api/api.py` (ubah)
- `backend/tests/test_stock_sale.py` (baru)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `selling.sell(sale)` dipanggil sekali di akhir `sale_completed`. Event yang dikirim ulang tidak sampai ke sana, jadi stok tidak berkurang dua kali.
- Stok yang diambil selalu stok outlet device itu, walaupun menjadi minus.
- `SaleItem.cost` = HPP seluruh `qty`, ditambah tambahan HPP modifier dikali `qty`. NULL berarti HPP menunya belum diketahui, bukan nol. HPP modifier saja tidak pernah disimpan sendirian.
- Kalau hitungan stok gagal, penjualannya tetap `ok`, bertanda `Stok tidak ikut berubah`, dan stoknya tidak berubah sedikit pun. Satu pengecualian: kalau database sudah membatalkan seluruh transaksi (misalnya deadlock), galatnya diteruskan supaya HP mengirim ulang.
- `StockBook.lock()` diambil sebelum event pertama, hanya kalau kirimannya berisi event di `MOVES_STOCK`. Semua jalan yang mengubah stok memakai urutan kunci yang sama.
- Produk yang tidak dikenal server tidak mengubah stok, dan HPP-nya NULL.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T76-penjualan-mengurangi-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/selling.py`**: `sell` dan `_sale_first`.

```diff
diff --git a/backend/stock/selling.py b/backend/stock/selling.py
new file mode 100644
index 0000000..537198d
--- /dev/null
+++ b/backend/stock/selling.py
@@ -0,0 +1,46 @@
+"""Penjualan dari HP menggerakkan stok botol outletnya (desain §7.6)."""
+import logging
+from contextlib import contextmanager
+
+from django.db import transaction
+
+from catalog.models import ModifierOption, Product
+from sales.models import SaleItem
+
+from . import ledger
+from .models import Item, StockEntry
+
+logger = logging.getLogger(__name__)
+Kind = StockEntry.Kind
+
+
+@contextmanager
+def _sale_first(sale):
+    """Penjualan tidak pernah hilang karena stok. Kalau stoknya gagal dihitung, penjualannya tetap diterima dan ditandai."""
+    try:
+        with transaction.atomic():
+            yield
+    except Exception:
+        if transaction.get_rollback():  # database membatalkan seluruh push, jadi penjualannya sendiri ikut hilang
+            raise
+        logger.exception("Stok untuk penjualan %s gagal dihitung", sale.pk)
+        sale.add_flags("stock_failed")
+
+
+def sell(sale):
+    """Kurangi stok botol di outletnya, lalu simpan HPP tiap item."""
+    with _sale_first(sale):
+        items = list(sale.items.prefetch_related("modifiers"))
+        menus = Product.objects.defer("photo").in_bulk([i.product_id for i in items])
+        extras = dict(ModifierOption.objects.filter(pk__in=[m.option_id for i in items for m in i.modifiers.all()]).values_list("pk", "cost"))
+        for item in items:
+            menu, cost = menus.get(item.product_id), None
+            if menu and menu.track_stock:
+                bottle = Item.bottle(menu, sale.outlet)
+                entry = ledger.issue(bottle.pk, Kind.SALE, item.qty, ref=f"SALE:{item.pk}", sale=sale, actor=sale.staff, business_date=sale.business_date)
+                cost = None if entry.item.unit_cost is None else -entry.value
+            elif menu and menu.cost is not None:
+                cost = menu.cost * item.qty
+            if cost is not None:  # tanpa HPP menunya, HPP modifier saja akan membuat labanya terlihat terlalu besar
+                cost += item.qty * sum(extras.get(m.option_id) or 0 for m in item.modifiers.all())
+                SaleItem.objects.filter(pk=item.pk).update(cost=cost)
```

**`backend/stock/models.py`**: jenis entri `SALE` dan `StockEntry.sale`.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index fbb2344..5401e57 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -145,6 +145,7 @@ class StockEntry(TenantScoped):
         COOK = "COOK", "Hasil racik"
         SEND = "SEND", "Kirim ke outlet"
         RETURN = "RETURN", "Retur ke gudang"
+        SALE = "SALE", "Penjualan"
         CANCEL = "CANCEL", "Dibatalkan"
         COST_FIX = "COST_FIX", "Koreksi HPP"
 
@@ -158,6 +159,7 @@ class StockEntry(TenantScoped):
     ref = models.CharField(max_length=60)  # membuat setiap kejadian hanya bisa masuk sekali
     actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
     doc = models.ForeignKey(StockDoc, on_delete=models.PROTECT, null=True, related_name="entries")
+    sale = models.ForeignKey("sales.Sale", on_delete=models.PROTECT, null=True, related_name="+")  # penjualan, dan void-nya
 
     class Meta:
         constraints = [models.UniqueConstraint(fields=["tenant", "ref"], name="uniq_stock_ref_per_tenant")]
```

**`backend/stock/migrations/0004_penjualan.py`**: dibuat oleh `makemigrations`.

```diff
diff --git a/backend/stock/migrations/0004_penjualan.py b/backend/stock/migrations/0004_penjualan.py
new file mode 100644
index 0000000..819ab44
--- /dev/null
+++ b/backend/stock/migrations/0004_penjualan.py
@@ -0,0 +1,23 @@
+import django.db.models.deletion
+from django.db import migrations, models
+
+
+class Migration(migrations.Migration):
+
+    dependencies = [
+        ('sales', '0005_hpp_item'),
+        ('stock', '0003_resep'),
+    ]
+
+    operations = [
+        migrations.AddField(
+            model_name='stockentry',
+            name='sale',
+            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='sales.sale'),
+        ),
+        migrations.AlterField(
+            model_name='stockentry',
+            name='kind',
+            field=models.CharField(choices=[('OPENING', 'Stok awal'), ('PURCHASE', 'Pembelian'), ('USE', 'Dipakai racik'), ('COOK', 'Hasil racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('SALE', 'Penjualan'), ('CANCEL', 'Dibatalkan'), ('COST_FIX', 'Koreksi HPP')], max_length=10),
+        ),
+    ]
```

**`backend/sales/models.py`**: `SaleItem.cost`, tanda `stock_failed`, dan `add_flags` yang tidak menulis tanda dobel.

```diff
diff --git a/backend/sales/models.py b/backend/sales/models.py
index 208dfe3..58f9c52 100644
--- a/backend/sales/models.py
+++ b/backend/sales/models.py
@@ -85,7 +85,8 @@ class Sale(TenantScoped):
 
     FLAGS = {"total_mismatch": "Total tidak cocok", "duplicate_receipt_no": "No struk ganda",
              "clock_ahead": "Jam HP di depan server", "unknown_approver": "Penyetuju tidak dikenal",
-             "member_unknown": "Member tidak ditemukan", "reward_unverified": "Reward tanpa potong stamp"}
+             "member_unknown": "Member tidak ditemukan", "reward_unverified": "Reward tanpa potong stamp",
+             "stock_failed": "Stok tidak ikut berubah"}
 
     class Meta:
         indexes = [models.Index(fields=["tenant", "business_date", "outlet"])]
@@ -95,7 +96,7 @@ class Sale(TenantScoped):
         return [self.FLAGS.get(f, f) for f in dict.fromkeys(self.flags.split(",")) if f]
 
     def add_flags(self, *flags):
-        self.flags = ",".join(filter(None, [self.flags, *flags]))
+        self.flags = ",".join(dict.fromkeys(filter(None, [*self.flags.split(","), *flags])))
         self.save(update_fields=["flags"])
 
     @property
@@ -115,6 +116,8 @@ class SaleItem(TenantScoped):
     modifiers_total = models.BigIntegerField(default=0)
     discount = models.BigIntegerField(default=0)
     line_total = models.BigIntegerField()
+    # HPP seluruh `qty`, disalin saat transaksi diterima dan tidak berubah lagi. NULL = belum diketahui. Hanya untuk owner
+    cost = models.BigIntegerField(null=True)
     is_reward = models.BooleanField(default=False)
     earns_stamp = models.BooleanField(default=False)
     note = models.CharField(max_length=120, blank=True)
```

**`backend/sales/migrations/0005_hpp_item.py`**: dibuat oleh `makemigrations`.

```diff
diff --git a/backend/sales/migrations/0005_hpp_item.py b/backend/sales/migrations/0005_hpp_item.py
new file mode 100644
index 0000000..9b2731c
--- /dev/null
+++ b/backend/sales/migrations/0005_hpp_item.py
@@ -0,0 +1,16 @@
+from django.db import migrations, models
+
+
+class Migration(migrations.Migration):
+
+    dependencies = [
+        ('sales', '0004_member_dan_stamp'),
+    ]
+
+    operations = [
+        migrations.AddField(
+            model_name='saleitem',
+            name='cost',
+            field=models.BigIntegerField(null=True),
+        ),
+    ]
```

**`backend/api/push.py`**: memanggil `selling.sell` setelah transaksinya lengkap.

```diff
diff --git a/backend/api/push.py b/backend/api/push.py
index 1f70c6c..96d3909 100644
--- a/backend/api/push.py
+++ b/backend/api/push.py
@@ -22,6 +22,7 @@ from loyalty.models import CardActivation
 from sales.models import CashMovement, Payment, Sale, SaleItem, SaleItemModifier, Shift
 from sales.shifts import expected_cash, recount, void_sale
 from sales.totals import compute_totals
+from stock import selling
 
 logger = logging.getLogger(__name__)
 
@@ -217,7 +218,7 @@ def sale_completed(device, data):
     if d.member and member is None:
         flags.append("member_unknown")
     sale = Sale.objects.create(
-        id=d.sale_id, outlet_id=device.outlet_id, device=device, shift=shift,
+        id=d.sale_id, outlet=device.outlet, device=device, shift=shift,
         staff=staff, discount_approved_by=approver, receipt_no=d.receipt_no, created_at=d.created_at,
         business_date=shift.business_date,
         local_hour=local_time(d.created_at, device.outlet.timezone).hour,
@@ -244,6 +245,7 @@ def sale_completed(device, data):
     extra = stamps.settle(sale, d.items)
     if extra:
         sale.add_flags(*extra)
+    selling.sell(sale)
     if sale.discount_total > 0:
         approved = f", disetujui {approver.display_name}" if approver else ""
         record(AuditLog.Action.DISCOUNT, sale, actor=staff, device=device,
@@ -326,6 +328,7 @@ def redeem_cancelled(device, data):
     return "ok"
 
 
+MOVES_STOCK = {"sale.completed"}
 HANDLERS = {
     "shift.opened": shift_opened,
     "cash.moved": cash_moved,
```

**`backend/api/api.py`**: mengunci buku stok sebelum event pertama.

```diff
diff --git a/backend/api/api.py b/backend/api/api.py
index 784f045..17911ac 100644
--- a/backend/api/api.py
+++ b/backend/api/api.py
@@ -16,8 +16,9 @@ from core.ratelimit import client_ip, hit
 from core.tenancy import activate_tenant
 from loyalty import members, stamps
 from loyalty.models import StampRule
+from stock.models import StockBook
 
-from .push import process_event
+from .push import MOVES_STOCK, process_event
 from .snapshot import build_snapshot
 
 api = NinjaAPI(title="KaffePOS API", version="1", urls_namespace="api_v1")
@@ -160,6 +161,8 @@ class PushIn(Schema):
 @api.post("/sync/push", auth=device_auth)
 def sync_push(request, payload: PushIn):
     device = request.auth
+    if any(e.type in MOVES_STOCK for e in payload.events):
+        StockBook.lock()  # paling awal: dua HP yang mengirim bersamaan bergantian, bukan saling menunggu di tengah jalan
     results = [process_event(device, e.id, e.type, e.data) for e in payload.events]
     retries = sum(r["status"] == "retry" for r in results)  # masih antre di HP
     Device.all_tenants.filter(pk=device.pk).update(
```

**`backend/tests/test_stock_sale.py`**: delapan test.

```diff
diff --git a/backend/tests/test_stock_sale.py b/backend/tests/test_stock_sale.py
new file mode 100644
index 0000000..c3ad7e0
--- /dev/null
+++ b/backend/tests/test_stock_sale.py
@@ -0,0 +1,160 @@
+"""Penjualan dari HP menggerakkan stok botol outlet (docs/DESAIN-TEKNIS.md §7.6)."""
+import uuid
+
+import pytest
+from django.db import DatabaseError, connection
+from django.db.models import Sum
+from django.test.utils import CaptureQueriesContext
+
+from catalog.models import Category, ModifierGroup, ModifierOption, Product
+from core.models import Tenant
+from core.tenancy import tenant_context
+from sales.models import Sale, SaleItem
+from stock import ledger
+from stock.models import Item, StockEntry
+from tests.test_api_push import kasir, push, sale_event, shift_opened  # noqa: F401
+
+Kind = StockEntry.Kind
+
+
+@pytest.fixture
+def es(tctx):
+    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es Kopi Susu", price=18_000)
+
+
+@pytest.fixture
+def botol(es, outlet):
+    """20 botol di outlet, HPP Rp8.000."""
+    item = Item.bottle(es, outlet)
+    ledger.receive(item.pk, Kind.SEND, 20, 160_000)
+    return item
+
+
+@pytest.fixture
+def shift(client, auth, kasir):  # noqa: F811
+    pk = uuid.uuid4()
+    push(client, auth, shift_opened(pk, kasir))
+    return pk
+
+
+def jual(shift, kasir, *isi, **lain):  # noqa: F811
+    """Event penjualan. `isi`: (menu, qty) atau (menu, qty, [opsi modifier])."""
+    pk = uuid.uuid4()
+    jenis, data = sale_event(pk, shift, kasir, receipt=f"R-{pk.hex[:8]}")
+    contoh = data["items"][0]
+    data["items"] = [contoh | {"id": str(uuid.uuid4()), "product_id": str(getattr(menu, "pk", menu)), "qty": qty, "modifiers": [
+        {"option_id": str(opsi.pk), "group_name": "x", "name": opsi.name, "price_delta": 0} for opsi in (sisa[0] if sisa else [])]}
+        for menu, qty, *sisa in isi]
+    total = data["payments"][0]["amount"] = 18_000 * sum(i[1] for i in isi)
+    data |= {"member": None, "subtotal": total, "total": total}
+    return pk, (jenis, data | lain)
+
+
+def isi(item):
+    """(stok, nilai) sekarang. Sekaligus memastikan buku stoknya cocok."""
+    item.refresh_from_db()
+    buku = item.entries.aggregate(qty=Sum("qty"), value=Sum("value"))
+    assert (buku["qty"], buku["value"]) == (item.qty, item.value)
+    return item.qty, item.value
+
+
+def hpp(sale):
+    return sorted(SaleItem.objects.filter(sale=sale).values_list("qty", "cost"))
+
+
+def test_penjualan_mengurangi_stok_outlet_dan_menyimpan_hpp(client, auth, kasir, shift, es, botol):  # noqa: F811
+    besar = ModifierOption.objects.create(group=ModifierGroup.objects.create(name="Ukuran"), name="Large", cost=1_500)
+    polos = ModifierOption.objects.create(group=besar.group, name="Regular")
+    gudang = Item.bottle(es)
+    ledger.receive(gudang.pk, Kind.OPENING, 5, 50_000)
+    pk, event = jual(shift, kasir, (es, 2, [besar, polos]), (es, 3))
+    assert push(client, auth, event)[0] == ["ok"] and push(client, auth, event)[0] == ["duplicate"]
+    assert isi(botol) == (15, 120_000) and isi(gudang) == (5, 50_000)
+    assert hpp(pk) == [(2, 19_000), (3, 24_000)]  # 2 x (8.000 + 1.500), dan 3 x 8.000
+    entri = StockEntry.objects.filter(kind=Kind.SALE)
+    assert {(e.sale_id, e.actor, e.business_date.isoformat()) for e in entri} == {(pk, kasir, "2026-11-19")}
+    ledger.receive(botol.pk, Kind.SEND, 15, 240_000)  # harga naik tidak mengubah HPP transaksi lama
+    assert hpp(pk) == [(2, 19_000), (3, 24_000)]
+
+
+def test_menu_gratis_tetap_mengurangi_stok(client, auth, kasir, shift, es, botol):  # noqa: F811
+    pk, (jenis, data) = jual(shift, kasir, (es, 1))
+    data["items"][0] |= {"unit_price": 0, "is_reward": True}
+    assert push(client, auth, (jenis, data))[0] == ["ok"]
+    assert isi(botol) == (19, 152_000) and hpp(pk) == [(1, 8_000)]
+
+
+def test_terjual_sebelum_kirimannya_dicatat(client, auth, kasir, shift, es, outlet):  # noqa: F811
+    pk, event = jual(shift, kasir, (es, 12))
+    assert push(client, auth, event)[0] == ["ok"]
+    botol = Item.bottle(es, outlet)
+    assert isi(botol) == (-12, 0) and hpp(pk) == [(12, None)]
+    ledger.receive(botol.pk, Kind.SEND, 50, 400_000)
+    assert isi(botol) == (38, 304_000)  # 12 botol yang sudah terjual masuk koreksi HPP
+    assert botol.entries.get(kind=Kind.COST_FIX).value == -96_000
+
+
+def test_menu_tanpa_stok_memakai_hpp_manual(client, auth, kasir, shift, es):  # noqa: F811
+    besar = ModifierOption.objects.create(group=ModifierGroup.objects.create(name="Ukuran"), name="Large", cost=1_500)
+    air = Product.objects.create(category=es.category, name="Air", price=5_000, track_stock=False, cost=2_500)
+    teh = Product.objects.create(category=es.category, name="Teh", price=5_000, track_stock=False)
+    with tenant_context(Tenant.objects.create(name="Lain").pk):
+        lain = Product.objects.create(category=Category.objects.create(name="Lain"), name="Lain", price=1, track_stock=False, cost=9)
+    pk, event = jual(shift, kasir, (air, 1), (air, 2, [besar]), (teh, 3, [besar]), (lain, 4), (uuid.uuid4(), 5))
+    assert push(client, auth, event)[0] == ["ok"]
+    assert hpp(pk) == [(1, 2_500), (2, 8_000), (3, None), (4, None), (5, None)]
+    assert not StockEntry.objects.exists() and Sale.objects.get(pk=pk).flags == ""
+
+
+def test_penjualan_tetap_diterima_walaupun_stoknya_gagal(client, auth, kasir, shift, es, botol, outlet):  # noqa: F811
+    mahal = Product.objects.create(category=es.category, name="Mahal", price=1)
+    ledger.receive(Item.bottle(mahal, outlet).pk, Kind.SEND, 1, 10**11)
+    gagal, event = jual(shift, kasir, (es, 1), (mahal, 100))  # nilainya 10^13, melewati LIMIT
+    sehat, lanjut = jual(shift, kasir, (es, 2))
+    assert push(client, auth, event, lanjut)[0] == ["ok", "ok"]
+    sale = Sale.objects.get(pk=gagal)
+    assert (sale.flag_labels, sale.total) == (["Stok tidak ikut berubah"], 101 * 18_000)
+    assert hpp(gagal) == [(1, None), (100, None)] and hpp(sehat) == [(2, 16_000)]
+    assert isi(botol) == (18, 144_000)  # satu transaksi berubah seluruhnya atau tidak sama sekali
+    sale.add_flags("unknown_approver", "stock_failed")
+    assert sale.flags == "stock_failed,unknown_approver"
+
+
+def test_stok_yang_gagal_di_tengah_tidak_berubah_separuh(client, auth, kasir, shift, es, botol, outlet, monkeypatch):  # noqa: F811
+    asli, dipanggil = ledger.issue, []
+
+    def issue(*args, **kwargs):
+        dipanggil.append(args)
+        if len(dipanggil) == 2:
+            raise RuntimeError("uji")
+        return asli(*args, **kwargs)
+    monkeypatch.setattr(ledger, "issue", issue)
+    pk, event = jual(shift, kasir, (es, 1), (es, 3))
+    assert push(client, auth, event)[0] == ["ok"] and Sale.objects.get(pk=pk).flags == "stock_failed"
+    assert isi(botol) == (20, 160_000) and {cost for _, cost in hpp(pk)} == {None}
+
+
+@pytest.mark.django_db(transaction=True)
+def test_deadlock_di_stok_menggagalkan_seluruh_push(client, auth, kasir, shift, es, botol, monkeypatch):  # noqa: F811
+    """Penjualannya sendiri sudah ikut dibatalkan database, jadi HP harus mengirim ulang."""
+    def deadlock(*args, **kwargs):
+        connection.cursor().execute("ROLLBACK")  # yang dilakukan SQL Server ke korban deadlock
+        raise DatabaseError("deadlock")
+    monkeypatch.setattr(ledger, "issue", deadlock)
+    pk, event = jual(shift, kasir, (es, 1))
+    with pytest.raises(DatabaseError, match="deadlock"):
+        push(client, auth, event)
+    assert not Sale.objects.filter(pk=pk).exists()
+
+
+def dikunci_dulu(queries, jangan):
+    """Buku stok dikunci sebelum query yang memuat semua kata di `jangan`."""
+    sql = [q["sql"] for q in queries]
+    kunci = next(i for i, s in enumerate(sql) if "stock_stockbook" in s)
+    return not any(all(kata in s for kata in jangan) for s in sql[:kunci]) and any(all(kata in s for kata in jangan) for s in sql)
+
+
+def test_push_mengunci_buku_stok_paling_awal(client, auth, kasir, shift, es, botol):  # noqa: F811
+    with CaptureQueriesContext(connection) as q:
+        push(client, auth, jual(shift, kasir, (es, 1))[1])
+    assert dikunci_dulu(q.captured_queries, ["sales_"])
```

**`docs/DESAIN-TEKNIS.md`**: §4, §5, dan §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index a443753..67a551e 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -138,7 +138,7 @@ KaffePOS/
 | `sales_shift` | outlet_id, device_id, staff_id, opened_at, opening_cash, business_date, closed_at, closed_by_id, counted_cash, expected_cash, reported_count & reported_total (jumlah & total penjualan versi HP), received_at | index (tenant, business_date) |
 | `sales_cashmovement` | shift_id, staff_id, at, direction (IN/OUT), amount, note | index shift_id |
 | `sales_sale` | outlet_id, device_id, shift_id, staff_id, receipt_no, created_at, received_at, business_date, local_hour, customer_label, member_id, member_ref, subtotal, discount_total, discount_reason, tax_total, rounding, total, tax_enabled, tax_rate_bp, tax_inclusive, rounding_unit, status (COMPLETED/VOIDED), voided_at, voided_by_id, void_approved_by_id, void_reason, voided_on_dashboard, discount_approved_by_id, stamps_earned, flags, duration_s, online | index (tenant, business_date, outlet_id), shift_id, receipt_no, member_id |
-| `sales_saleitem` | sale_id, product_id (tanpa FK), name, category_name, qty, unit_price, modifiers_total, discount, line_total, is_reward, earns_stamp, note | index sale_id |
+| `sales_saleitem` | sale_id, product_id (tanpa FK), name, category_name, qty, unit_price, modifiers_total, discount, line_total, cost (HPP seluruh qty saat diterima, NULL = belum diketahui), is_reward, earns_stamp, note | index sale_id |
 | `sales_saleitemmodifier` | sale_item_id, option_id (tanpa FK), group_name, name, price_delta | index sale_item_id |
 | `sales_payment` | sale_id, method (CASH/QRIS/TRANSFER/EWALLET), amount, tendered, change_amount, reference | index sale_id |
 
@@ -162,7 +162,7 @@ KaffePOS/
 | Tabel | Kolom utama | Kunci / index |
 |---|---|---|
 | `stock_item` | name, unit (g/ml/pcs), min_qty, is_active, product_id & outlet_id (hanya botol jadi; outlet NULL = gudang), qty, value (Rupiah), unit_cost (HPP per satuan, `decimal(18,6)`, NULL = belum diketahui) | index product_id, outlet_id |
-| `stock_stockentry` | item_id, doc_id (NULL untuk stok awal), at, business_date, kind, qty (+/−), value (+/−), ref, actor_id | unik (tenant, ref); index item_id, doc_id |
+| `stock_stockentry` | item_id, doc_id (NULL untuk stok awal dan penjualan), sale_id (penjualan), at, business_date, kind, qty (+/−), value (+/−), ref, actor_id | unik (tenant, ref); index item_id, doc_id, sale_id |
 | `stock_stockdoc` | kind (PURCHASE/COOK/SEND/RETURN), business_date, at, actor_id, note, supplier, paid_on (NULL = belum dibayar), product_id, planned, outlet_id, cancelled_at | index (tenant, kind, business_date) |
 | `stock_recipe` | product_id, yield_qty | unik product_id |
 | `stock_recipeline` | recipe_id, item_id, qty | unik (recipe_id, item_id) |
@@ -312,6 +312,7 @@ Contoh `sale.completed`:
 | `duplicate_receipt_no` | Nomor struk sudah dipakai penjualan lain |
 | `clock_ahead` | `created_at` lebih dari 5 menit di depan jam server |
 | `unknown_approver` | Penyetuju diskon atau void tidak ditemukan di data staf |
+| `stock_failed` | Stoknya gagal dihitung (rinciannya di log server), jadi stok botolnya tidak ikut berubah |
 
 ### POST /members/lookup
 Isi: `{"code": "K7F3X9QA"}` atau `{"phone": "+62…"}`. Sengaja POST, supaya no HP tidak tercatat di log akses server & Cloudflare. Maks 60/jam per device.
@@ -483,6 +484,9 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - Form resep membawa isi resep saat dibuka (`seen`). Kalau resepnya sudah berubah sejak itu, simpanannya ditolak dan isi terbarunya ditampilkan, supaya dua tab tidak saling membuang bahan. Isian yang sama persis dengan yang tersimpan tetap dianggap berhasil.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
 - Jumlah dan nilai satu barang selalu di bawah 10^12 (`LIMIT`). Perubahan yang melewatinya, termasuk pembatalan, ditolak dengan pesan tanpa menyimpan apa pun. Begitu juga racik yang biayanya menjadi Rp0.
+- **Penjualan** (kode: `stock/selling.py`): setiap item transaksi yang diterima server mengurangi stok botol di outletnya, walaupun menjadi minus, lalu HPP-nya disalin ke `sales_saleitem.cost`. Tambahan HPP dari modifier ikut dihitung di sana, tetapi tidak di buku stok. Menu tanpa stok memakai HPP manual. HPP yang belum diketahui disimpan NULL, dan biayanya masuk COST_FIX saat kiriman pertamanya dicatat.
+- Transaksi tidak pernah ditolak karena stok. Kalau hitungan stoknya gagal, transaksinya tetap diterima, diberi tanda `stock_failed`, dan stoknya tidak berubah sama sekali.
+- Push yang berisi penjualan mengambil kunci usaha sebelum event pertama diproses, jadi HP yang mengirim bersamaan bergantian.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| 20 botol @8.000, terjual 2 + modifier bertambahan HPP 1.000 | Stok 18 bernilai 144.000, HPP item 18.000 |
| Event yang sama dikirim lagi | `duplicate`, stok tetap 18 |
| Menu gratis dari stamp | Stok tetap berkurang, HPP tetap tersimpan |
| Terjual 3 sebelum ada kiriman sama sekali, lalu dikirim 10 @8.000 | HPP item NULL, stok 7 bernilai 56.000, dan 24.000 masuk Koreksi HPP |
| Air Mineral tanpa stok, HPP manual 2.500, terjual 2 | Tidak ada entri stok, HPP item 5.000 |
| Nilainya melewati 10^12 (salah) | Penjualan diterima dengan tanda, dan item lain di transaksi itu juga tidak mengurangi stok |

## Kriteria selesai

- [ ] Delapan test baru lulus, dan test push yang lama tidak berubah.
- [ ] Kedua migration hanya menambah kolom, index, dan pilihan `kind`. HPP transaksi lama tetap NULL.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_sale.py tests/test_api_push.py tests/test_loyalty.py tests/test_stock.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `95 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
- `makemigrations --check` melaporkan perubahan.
