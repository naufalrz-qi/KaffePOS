# T61: Buku stok mengenal botol jadi dan catatan gudang

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: -

## Tujuan

Menyiapkan dasar Paket 8: stok botol per menu dan lokasi, satu catatan yang berisi beberapa gerakan stok, dan satu kunci per usaha. Belum ada halaman yang berubah.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/DESAIN-TEKNIS.md`: §4 bagian stok dan §7.6
- `backend/stock/ledger.py`: seluruhnya

## Boleh diubah

- `backend/stock/models.py` (ubah)
- `backend/stock/migrations/0002_gudang.py` (baru)
- `backend/stock/ledger.py` (ubah)
- `backend/stock/warehouse.py` (baru)
- `backend/tests/test_stock.py` (ubah)
- `backend/tests/test_database.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `Item.bottle(product, outlet=None)` mengembalikan stok botol satu menu di satu lokasi, dan membuatnya kalau belum ada. Tanpa `outlet` berarti gudang. ID-nya UUIDv5 dari menu dan outlet, jadi tidak bisa kembar walaupun dua permintaan datang bersamaan.
- `Item.objects` berisi bahan dan botol, `Item.ingredients` hanya bahan. `objects` harus ditulis lebih dulu di class, karena Django memakai manager pertama sebagai manager bawaan.
- `StockBook.lock()` menahan satu baris per usaha sampai commit. Dipakai `ledger.lock` dan `Item.save`. Setiap pemakaian menaikkan `version`.
- `StockDoc`: satu pembelian, racik, kirim, atau retur. Barang dan nilainya ada di `StockEntry.doc`.
- `warehouse.cancel(doc, actor)` membatalkan semua entri satu catatan. `False` kalau sudah pernah dibatalkan.
- `ledger.can_open(item)`: benar kalau bukunya kosong, atau stok awal yang lama sudah dibatalkan walaupun sebagian barangnya terpakai.
- `receive`, `issue`, dan `cancel` di `ledger.py` tidak berubah rumusnya.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T61-catatan-gudang.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/models.py`**: `StockBook`, `StockDoc`, `Item.product`, `Item.outlet`, `Item.bottle`, dan jenis entri baru.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index 60e994c..2d1fc03 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -7,10 +7,31 @@ from django.db import models
 from django.utils import timezone
 
 from core.audit import rupiah
-from core.tenancy import TenantScoped
+from core.tenancy import TenantManager, TenantScoped, current_tenant_id
+
+
+class StockBook(models.Model):
+    """Satu baris per usaha, dikunci paling awal oleh setiap perubahan stok. Racik dan kirim mengubah beberapa barang
+    sekaligus; dengan satu kunci, dua perubahan selalu bergantian dan tidak pernah saling menunggu (deadlock)."""
+    tenant = models.OneToOneField("core.Tenant", on_delete=models.PROTECT, primary_key=True, related_name="+")
+    version = models.BigIntegerField(default=0)
+
+    @classmethod
+    def lock(cls):
+        """Tahan kuncinya sampai commit. Yang dibaca sesudah ini sudah pasti yang terbaru."""
+        book = cls.objects.filter(pk=current_tenant_id())
+        while not book.update(version=models.F("version") + 1):
+            cls.objects.get_or_create(pk=current_tenant_id())
+
+
+class IngredientManager(TenantManager):
+    def get_queryset(self):
+        return super().get_queryset().filter(product=None)
 
 
 class Item(TenantScoped):
+    """Bahan di gudang, atau botol jadi (`product` terisi) di satu lokasi. Botol tanpa `outlet` berarti ada di gudang."""
+
     class Unit(models.TextChoices):
         GRAM = "g", "g"
         ML = "ml", "ml"
@@ -25,18 +46,29 @@ class Item(TenantScoped):
     min_qty = models.PositiveIntegerField("Stok minimum", default=0,
                                           help_text="Ditandai menipis kalau stoknya di bawah angka ini. 0 = tidak ditandai.")
     is_active = models.BooleanField("Aktif", default=True)
+    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, null=True, editable=False, related_name="+")
+    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, editable=False, related_name="+")
     qty = models.BigIntegerField("Stok", default=0, editable=False)
     value = models.BigIntegerField("Nilai stok", default=0, editable=False)  # Rupiah
     unit_cost = models.DecimalField(max_digits=18, decimal_places=6, null=True, editable=False)  # HPP; null = belum diketahui
 
+    objects = TenantManager()  # ditulis ulang supaya tetap menjadi manager bawaan
+    ingredients = IngredientManager()
+
     class Meta:
         ordering = ["name"]
 
     def __str__(self):
-        return self.name
+        return f"{self.product} ({self.outlet.name if self.outlet else 'Gudang'})" if self.product else self.name
+
+    @classmethod
+    def bottle(cls, product, outlet=None):
+        """Stok botol satu menu di satu lokasi, dibuat saat pertama dipakai. ID-nya selalu sama, jadi tidak bisa kembar."""
+        pk = uuid.uuid5(product.pk, str(outlet.pk) if outlet else "gudang")
+        return cls.objects.get_or_create(pk=pk, defaults={"unit": cls.Unit.PCS, "product": product, "outlet": outlet})[0]
 
     def clean(self):
-        if Item.objects.filter(name=self.name).exclude(pk=self.pk).exists():
+        if Item.ingredients.filter(name=self.name).exclude(pk=self.pk).exists():
             raise ValidationError({"name": "Nama ini sudah dipakai."})
         if self.entries.exists() and Item.objects.get(pk=self.pk).unit != self.unit:
             raise ValidationError({"unit": "Satuan tidak bisa diubah karena barang ini sudah punya riwayat stok."})
@@ -45,20 +77,50 @@ class Item(TenantScoped):
         if not self._state.adding and kwargs.get("update_fields") is None:
             # Stok, nilai, dan HPP hanya ditulis ledger.py. Tanpa ini, form Ubah menimpanya dengan angka saat form dibaca.
             kwargs["update_fields"] = [f.name for f in self._meta.fields if f.editable]
-            Item.objects.filter(pk=self.pk).update(qty=models.F("qty"))  # kunci dulu seperti ledger.lock, supaya tidak deadlock
+            StockBook.lock()
         super().save(*args, **kwargs)
 
     @property
     def is_low(self):
         return self.qty < self.min_qty
 
-    @property
-    def cost_label(self):
-        """HPP per satuan yang biasa dipakai saat belanja, mis. '180.000 / kg'."""
-        if self.unit_cost is None:
+    def price_label(self, price):
+        """Harga per satuan yang biasa dipakai saat belanja, mis. '180.000 / kg'."""
+        if price is None:
             return "-"
         size, name = self.BIG_UNIT[self.unit]
-        return f"{rupiah(round(self.unit_cost * size))} / {name}"
+        return f"{rupiah(round(price * size))} / {name}"
+
+    @property
+    def cost_label(self):
+        return self.price_label(self.unit_cost)
+
+
+class StockDoc(TenantScoped):
+    """Satu catatan gudang: pembelian, racik, kirim, atau retur. Barang dan nilainya ada di buku stok (`entries`).
+    Salah catat dibatalkan lewat warehouse.cancel(), tidak diubah dan tidak dihapus."""
+
+    class Kind(models.TextChoices):  # sama dengan StockEntry.Kind untuk barang yang masuk
+        PURCHASE = "PURCHASE", "Pembelian"
+        COOK = "COOK", "Racik"
+        SEND = "SEND", "Kirim ke outlet"
+        RETURN = "RETURN", "Retur ke gudang"
+
+    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
+    kind = models.CharField(max_length=10, choices=Kind.choices)
+    business_date = models.DateField()
+    at = models.DateTimeField(default=timezone.now)
+    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
+    note = models.CharField(max_length=200, blank=True)
+    supplier = models.CharField(max_length=60, blank=True)
+    paid_on = models.DateField(null=True)  # pembelian: null = belum dibayar
+    product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, null=True, related_name="+")  # racik
+    planned = models.PositiveIntegerField(null=True)  # racik: takaran resepnya untuk berapa botol
+    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")  # kirim dan retur
+    cancelled_at = models.DateTimeField(null=True)
+
+    class Meta:
+        indexes = [models.Index(fields=["tenant", "kind", "business_date"])]
 
 
 class StockEntry(TenantScoped):
@@ -68,6 +130,9 @@ class StockEntry(TenantScoped):
         OPENING = "OPENING", "Stok awal"
         PURCHASE = "PURCHASE", "Pembelian"
         USE = "USE", "Dipakai racik"
+        COOK = "COOK", "Hasil racik"
+        SEND = "SEND", "Kirim ke outlet"
+        RETURN = "RETURN", "Retur ke gudang"
         CANCEL = "CANCEL", "Dibatalkan"
         COST_FIX = "COST_FIX", "Koreksi HPP"
 
@@ -80,6 +145,7 @@ class StockEntry(TenantScoped):
     value = models.BigIntegerField()
     ref = models.CharField(max_length=60)  # membuat setiap kejadian hanya bisa masuk sekali
     actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
+    doc = models.ForeignKey(StockDoc, on_delete=models.PROTECT, null=True, related_name="entries")
 
     class Meta:
         constraints = [models.UniqueConstraint(fields=["tenant", "ref"], name="uniq_stock_ref_per_tenant")]
```

**`backend/stock/migrations/0002_gudang.py`**: dibuat oleh `makemigrations`. Hanya menambah, tidak mengubah data yang sudah ada.

```diff
diff --git a/backend/stock/migrations/0002_gudang.py b/backend/stock/migrations/0002_gudang.py
new file mode 100644
index 0000000..6624deb
--- /dev/null
+++ b/backend/stock/migrations/0002_gudang.py
@@ -0,0 +1,69 @@
+# Generated by Django 5.2.19 on 2026-12-27 09:59
+
+import django.db.models.deletion
+import django.utils.timezone
+import uuid
+from django.conf import settings
+from django.db import migrations, models
+
+
+class Migration(migrations.Migration):
+
+    dependencies = [
+        ('catalog', '0002_foto_produk'),
+        ('core', '0007_aksi_audit_member'),
+        ('stock', '0001_awal'),
+        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
+    ]
+
+    operations = [
+        migrations.CreateModel(
+            name='StockBook',
+            fields=[
+                ('tenant', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, primary_key=True, related_name='+', serialize=False, to='core.tenant')),
+                ('version', models.BigIntegerField(default=0)),
+            ],
+        ),
+        migrations.AddField(
+            model_name='item',
+            name='outlet',
+            field=models.ForeignKey(editable=False, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.outlet'),
+        ),
+        migrations.AddField(
+            model_name='item',
+            name='product',
+            field=models.ForeignKey(editable=False, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='catalog.product'),
+        ),
+        migrations.AlterField(
+            model_name='stockentry',
+            name='kind',
+            field=models.CharField(choices=[('OPENING', 'Stok awal'), ('PURCHASE', 'Pembelian'), ('USE', 'Dipakai racik'), ('COOK', 'Hasil racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('CANCEL', 'Dibatalkan'), ('COST_FIX', 'Koreksi HPP')], max_length=10),
+        ),
+        migrations.CreateModel(
+            name='StockDoc',
+            fields=[
+                ('id', models.UUIDField(default=uuid.uuid7, editable=False, primary_key=True, serialize=False)),
+                ('kind', models.CharField(choices=[('PURCHASE', 'Pembelian'), ('COOK', 'Racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang')], max_length=10)),
+                ('business_date', models.DateField()),
+                ('at', models.DateTimeField(default=django.utils.timezone.now)),
+                ('note', models.CharField(blank=True, max_length=200)),
+                ('supplier', models.CharField(blank=True, max_length=60)),
+                ('paid_on', models.DateField(null=True)),
+                ('planned', models.PositiveIntegerField(null=True)),
+                ('cancelled_at', models.DateTimeField(null=True)),
+                ('actor', models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL)),
+                ('outlet', models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.outlet')),
+                ('product', models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='catalog.product')),
+                ('tenant', models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.tenant')),
+            ],
+        ),
+        migrations.AddField(
+            model_name='stockentry',
+            name='doc',
+            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='entries', to='stock.stockdoc'),
+        ),
+        migrations.AddIndex(
+            model_name='stockdoc',
+            index=models.Index(fields=['tenant', 'kind', 'business_date'], name='stock_stock_tenant__13bb4d_idx'),
+        ),
+    ]
```

**`backend/stock/ledger.py`**: `lock` memakai kunci per usaha, dan `can_open` menentukan kapan stok awal boleh diisi.

```diff
diff --git a/backend/stock/ledger.py b/backend/stock/ledger.py
index 887a460..81ac42b 100644
--- a/backend/stock/ledger.py
+++ b/backend/stock/ledger.py
@@ -5,20 +5,19 @@ stok sekarang. Selisih karena stok minus atau pembatalan ditulis sebagai entri C
 import uuid
 from decimal import ROUND_HALF_UP, Decimal
 
-from django.db.models import F
 from django.utils import timezone
 
 from sales.totals import half_up
 
-from .models import Item, StockEntry
+from .models import Item, StockBook, StockEntry
 
 Kind = StockEntry.Kind
 DERIVED = (Kind.CANCEL, Kind.COST_FIX)  # ditulis oleh hitungan sendiri, jadi tidak dihitung ulang dan tidak bisa dibatalkan
 
 
 def lock(item_id):
-    """Kunci baris barang sampai commit (portabel, tanpa select_for_update), lalu baca isinya yang terbaru."""
-    Item.objects.filter(pk=item_id).update(qty=F("qty"))
+    """Kunci buku stok usaha ini sampai commit, lalu baca isi barangnya yang terbaru."""
+    StockBook.lock()
     return Item.objects.get(pk=item_id)
 
 
@@ -108,6 +107,11 @@ def live_opening(item):
     return entry if entry and not _cancelled(entry) else None
 
 
+def can_open(item):
+    """Stok awal boleh diisi: bukunya kosong, atau stok awal yang lama sudah dibatalkan."""
+    return live_opening(item) is None and (is_blank(item) or item.entries.filter(kind=Kind.OPENING).exists())
+
+
 def is_blank(item):
     """Belum ada apa pun di buku, atau semua isinya sudah dibatalkan."""
     entries = item.entries.exclude(kind=Kind.COST_FIX)
```

**`backend/stock/warehouse.py`**: `cancel` untuk satu catatan.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
new file mode 100644
index 0000000..952e1c5
--- /dev/null
+++ b/backend/stock/warehouse.py
@@ -0,0 +1,15 @@
+"""Catatan gudang (desain §7.6). Satu catatan menulis beberapa entri buku stok sekaligus, dan dibatalkan sekaligus."""
+from django.utils import timezone
+
+from . import ledger
+from .models import StockBook, StockDoc
+
+
+def cancel(doc, actor):
+    """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan."""
+    StockBook.lock()
+    if not StockDoc.objects.filter(pk=doc.pk, cancelled_at=None).update(cancelled_at=timezone.now()):
+        return False
+    for entry in doc.entries.exclude(kind__in=ledger.DERIVED).order_by("-pk"):
+        ledger.cancel(entry, doc=doc, actor=actor)
+    return True
```

**`backend/tests/test_stock.py`**: empat test baru.

```diff
diff --git a/backend/tests/test_stock.py b/backend/tests/test_stock.py
index dab1bba..8de0e30 100644
--- a/backend/tests/test_stock.py
+++ b/backend/tests/test_stock.py
@@ -6,10 +6,11 @@ from decimal import Decimal
 import pytest
 from django.db.models import Sum
 
+from catalog.models import Category, Product
 from core.models import Tenant
 from core.tenancy import tenant_context
-from stock import ledger
-from stock.models import Item, StockEntry
+from stock import ledger, warehouse
+from stock.models import Item, StockBook, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
 
@@ -19,6 +20,11 @@ def kopi(tctx):
     return Item.objects.create(name="Kopi")
 
 
+@pytest.fixture
+def es(tctx):
+    return Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es Kopi Susu", price=18_000)
+
+
 def beli(item, qty, value, kind=Kind.PURCHASE):
     return ledger.receive(item.pk, kind, qty, value)
 
@@ -165,3 +171,45 @@ def test_gerakan_stok_tidak_membuat_hp_mengunduh_ulang_menu(kopi, tctx):
     sebelum = Tenant.objects.get(pk=tctx.pk).master_version
     beli(kopi, 10, 1000)
     assert Tenant.objects.get(pk=tctx.pk).master_version == sebelum
+
+
+def test_botol_satu_baris_per_menu_dan_lokasi(kopi, es, outlet):
+    gudang, gerobak = Item.bottle(es), Item.bottle(es, outlet)
+    assert Item.bottle(es) == gudang != gerobak == Item.bottle(es, outlet)
+    assert (str(gudang), str(gerobak), gudang.unit) == ("Es Kopi Susu (Gudang)", "Es Kopi Susu (Gerobak Sudirman)", "pcs")
+    assert list(Item.ingredients.all()) == [kopi] and Item._default_manager.count() == 3
+
+
+def test_stok_awal_bisa_diisi_ulang_setelah_dibatalkan(kopi, es):
+    assert ledger.can_open(kopi)
+    awal = beli(kopi, 1000, 1_800_000, Kind.OPENING)  # salah ketik, harusnya 180.000
+    assert not ledger.can_open(kopi)
+    pakai(kopi, 400)
+    ledger.cancel(awal)
+    assert ledger.can_open(kopi)
+    beli(kopi, 1000, 180_000, Kind.OPENING)
+    assert not ledger.can_open(kopi) and isi(kopi) == (600, 108_000, 180)
+    botol = Item.bottle(es)
+    beli(botol, 10, 50_000)
+    assert not ledger.can_open(botol)  # sudah punya riwayat tanpa stok awal
+
+
+def test_catatan_dibatalkan_sekaligus_dan_hanya_sekali(kopi, es, owner):
+    botol = Item.bottle(es)
+    beli(kopi, 1000, 180_000)
+    doc = StockDoc.objects.create(kind=StockDoc.Kind.COOK, business_date=date(2026, 12, 1), product=es, planned=20)
+    biaya = -ledger.issue(kopi.pk, Kind.USE, 400, doc=doc).value
+    ledger.receive(botol.pk, Kind.COOK, 20, biaya, doc=doc)
+    assert isi(botol) == (20, 72_000, 3600)
+    assert warehouse.cancel(doc, owner) is True and warehouse.cancel(doc, owner) is False
+    assert isi(kopi) == (1000, 180_000, 180) and isi(botol) == (0, 0, None)
+    doc.refresh_from_db()
+    assert doc.cancelled_at and set(doc.entries.filter(kind=Kind.CANCEL).values_list("actor", flat=True)) == {owner.pk}
+
+
+def test_setiap_perubahan_stok_memegang_kunci_usaha(kopi, tctx):
+    assert not StockBook.objects.exists()
+    beli(kopi, 10, 1000)
+    pakai(kopi, 1)
+    kopi.save()
+    assert list(StockBook.objects.values_list("pk", "version")) == [(tctx.pk, 3)]
```

**`backend/tests/test_database.py`**: kunci usaha dipakai sekali sebelum diukur.

```diff
diff --git a/backend/tests/test_database.py b/backend/tests/test_database.py
index 4236310..68e8a62 100644
--- a/backend/tests/test_database.py
+++ b/backend/tests/test_database.py
@@ -39,6 +39,7 @@ def table_access(run):
 def test_lookup_by_pk_seeks_instead_of_scanning(tctx, run):
     """Scan membuat pencarian lewat ID melambat seiring isi tabel, dan mengunci satu barang ikut menunggu barang lain."""
     item = Item.objects.create(name="Susu")
+    ledger.lock(item.pk)  # kunci usaha dibuat saat pertama dipakai; yang diukur pemakaian berikutnya
     assert set(table_access(lambda: run(item.pk))) == {"Clustered Index Seek"}
 
 
```

**`docs/DESAIN-TEKNIS.md`**: §4 dan §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index c80ae4d..d57399d 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -161,10 +161,13 @@ KaffePOS/
 
 | Tabel | Kolom utama | Kunci / index |
 |---|---|---|
-| `stock_item` | name, unit (g/ml/pcs), min_qty, is_active, qty, value (Rupiah), unit_cost (HPP per satuan, `decimal(18,6)`, NULL = belum diketahui) | — |
-| `stock_stockentry` | item_id, at, business_date, kind, qty (+/−), value (+/−), ref, actor_id | unik (tenant, ref); index item_id |
+| `stock_item` | name, unit (g/ml/pcs), min_qty, is_active, product_id & outlet_id (hanya botol jadi; outlet NULL = gudang), qty, value (Rupiah), unit_cost (HPP per satuan, `decimal(18,6)`, NULL = belum diketahui) | index product_id, outlet_id |
+| `stock_stockentry` | item_id, doc_id (NULL untuk stok awal), at, business_date, kind, qty (+/−), value (+/−), ref, actor_id | unik (tenant, ref); index item_id, doc_id |
+| `stock_stockdoc` | kind (PURCHASE/COOK/SEND/RETURN), business_date, at, actor_id, note, supplier, paid_on (NULL = belum dibayar), product_id, planned, outlet_id, cancelled_at | index (tenant, kind, business_date) |
+| `stock_stockbook` | tenant_id (PK), version (naik setiap kali stok berubah) | — |
 
-- `kind`: OPENING, PURCHASE, USE, CANCEL, COST_FIX.
+- `kind`: OPENING, PURCHASE, USE, COOK, SEND, RETURN, CANCEL, COST_FIX.
+- ID botol = UUIDv5 dari `product_id` dan `outlet_id`, jadi satu menu di satu lokasi hanya bisa punya satu baris tanpa unique pada kolom NULL.
 - `ref`: `"CANCEL:{id entri}"` membuat satu entri hanya bisa dibatalkan sekali; UUID acak untuk yang lain.
 
 Ditambah tabel bawaan Django: session, cache (`DatabaseCache`), auth/permission, dan migrasi.
@@ -463,13 +466,16 @@ Format `{KODE_OUTLET}-{NO_DEVICE}-{YYMMDD}-{URUT 4 digit}`. YYMMDD = tanggal lok
 - Shift di HP yang hilang atau di-install ulang tidak akan pernah ditutup. Cabut device-nya: peringatannya berhenti dan transaksinya bisa di-void owner. Tutup paksa dari dashboard belum dibuat.
 
 ### 7.6 Buku stok & HPP rata-rata
-Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan `cancel()`; ketiganya mengunci baris barang seperti §7.3.
+Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan `cancel()`; ketiganya memegang satu kunci per usaha (`StockBook.lock()`) sampai commit. Racik dan kirim mengubah beberapa barang sekaligus, jadi mengunci per barang bisa membuat dua perubahan saling menunggu. Di catatan gudang, kunci itu diambil sebelum isian diperiksa.
 
-- Barang menyimpan `qty`, `value`, dan `unit_cost`. Selalu berlaku: `qty = Σ entri.qty` dan `value = Σ entri.value`. Stok 0 selalu bernilai 0. Ketiga kolom itu hanya ditulis `ledger.py`: menyimpan form barang mengunci barisnya, lalu menulis kolom milik form saja.
+- Barang menyimpan `qty`, `value`, dan `unit_cost`. Selalu berlaku: `qty = Σ entri.qty` dan `value = Σ entri.value`. Stok 0 selalu bernilai 0. Ketiga kolom itu hanya ditulis `ledger.py`: menyimpan form barang memegang kunci yang sama, lalu menulis kolom milik form saja.
 - **Masuk**: `qty` dan `value` bertambah, lalu `unit_cost = value / qty`.
 - **Keluar**: nilai yang keluar = `value × jumlah keluar / qty`, setengah dibulatkan ke atas. Bagian yang melebihi stok dinilai dengan `unit_cost`, jadi stok boleh minus. Kalau `unit_cost` belum diketahui, nilainya 0.
 - **Masuk saat stok minus**: seluruh stok dinilai ulang dengan harga yang baru datang. Bedanya ditulis sebagai entri COST_FIX (`qty` 0) dengan tanggal dan pencatat yang sama.
 - **Batal**: entri kebalikan dengan nilai yang sama. Lalu `qty`, `value`, dan `unit_cost` dihitung ulang dari semua entri yang masih berlaku, menurut urutannya, seolah-olah entri yang dibatalkan tidak pernah ada. Entri lama tidak diubah, jadi bedanya menjadi COST_FIX. Entri CANCEL dan COST_FIX sendiri tidak bisa dibatalkan. Karena itu nilai stok tidak pernah melebihi total harga barang masuk yang masih berlaku.
+- **Botol jadi** memakai tabel dan rumus yang sama dengan bahan, satu baris per menu dan lokasi. Karena itu HPP botol bisa berbeda di tiap lokasi.
+- **Catatan gudang** (`StockDoc`, kode: `stock/warehouse.py`) mengumpulkan beberapa entri dari satu kejadian. Racik, kirim, dan retur hanya memindahkan nilai: jumlah `value` entrinya selalu 0. Membatalkan catatan membatalkan semua entrinya.
+- **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
 ## 8. Web
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| `Item.bottle(es)` dipanggil dua kali | Baris yang sama, bernama `Es Kopi Susu (Gudang)`, satuan pcs |
| `Item.bottle(es, gerobak)` | Baris lain, bernama `Es Kopi Susu (Gerobak Sudirman)` |
| Racik: kopi keluar 400 g dari 1.000 g @180, 20 botol masuk, lalu catatannya dibatalkan | Kopi kembali 1.000 g bernilai 180.000, botol 0 bernilai 0 |
| Catatan yang sama dibatalkan lagi (salah) | `False`, dan tidak ada entri baru |
| Stok awal 1.000 g seharga 1.800.000, terpakai 400 g, dibatalkan, lalu diisi 1.000 g seharga 180.000 | Stok 600 g bernilai 108.000 |
| Barang yang punya pembelian tanpa stok awal | `can_open` = `False` |

## Kriteria selesai

- [ ] Empat test baru di `tests/test_stock.py` lulus, dan test lamanya tidak dilonggarkan.
- [ ] Migration hanya berisi `CreateModel`, `AddField`, `AddIndex`, dan satu `AlterField` untuk pilihan `kind`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock.py tests/test_stock_pages.py tests/test_database.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `35 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- `backend/tests/test_database.py` tidak ada. Perbaikan pencarian lewat ID belum masuk; lihat Catatan di papan.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
- `makemigrations --check` melaporkan perubahan.
