# T53: Buku stok menghitung stok dan HPP rata-rata

- Kotak: C
- Fitur: Buku stok (Paket 7)
- Bergantung pada: T52

## Tujuan

Menyediakan data bahan, buku stok, dan hitungan HPP yang dipakai semua paket berikutnya. Belum ada halaman; hasilnya dibuktikan lewat test.

## Wajib dibaca

- `docs/DESAIN-TEKNIS.md`: §7.6
- `backend/loyalty/stamps.py`: `lock` dan `post`, pola yang ditiru
- `backend/core/tenancy.py`: `TenantScoped`
- `backend/sales/totals.py`: `half_up`

## Boleh diubah

- `docs/DESAIN-TEKNIS.md` (ubah)
- `backend/kaffepos/settings.py` (ubah)
- `backend/stock/__init__.py` (buat)
- `backend/stock/models.py` (buat)
- `backend/stock/ledger.py` (buat)
- `backend/stock/migrations/__init__.py` (buat)
- `backend/stock/migrations/0001_awal.py` (buat)
- `backend/tests/test_stock.py` (buat)

File lain tidak boleh diubah.

## Kontrak

- `receive(item_id, kind, qty, value, **extra)`: barang masuk, `value` = harga seluruh `qty`. Mengembalikan entri.
- `issue(item_id, kind, qty, **extra)`: barang keluar dengan HPP sekarang. Mengembalikan entri; HPP-nya `-entry.value`.
- `cancel(entry, **extra)`: menulis kebalikannya. `None` kalau sudah pernah dibatalkan.
- `lock(item_id)`, `live_opening(item)`, `is_blank(item)`: dipakai halaman di T55.
- `qty` dan `value` di fungsi selalu bilangan bulat lebih dari 0. Yang memeriksa masukan pengguna adalah form, bukan `ledger.py`.
- `extra` hanya boleh berisi `actor` dan `business_date`. Kosong berarti tanpa pencatat dan tanggal hari ini (WIB). Entri COST_FIX yang ikut ditulis memakai `extra` yang sama, supaya jatuh di periode laporan yang sama.

Aturan yang harus selalu berlaku:

- Stok = jumlah `qty` di buku, dan nilai stok = jumlah `value` di buku. Stok 0 selalu bernilai 0.
- Entri buku tidak pernah diubah atau dihapus.
- Stok boleh minus. Tidak ada gerakan yang ditolak karena stoknya kurang.
- Uang berupa Rupiah bulat, tanpa `float`. Hanya HPP yang punya pecahan (`Decimal`, 6 angka).
- Setiap perubahan mengunci baris barangnya lebih dulu.

Aturan proyek yang berlaku:

- Migration hanya menambah tabel. Tabel lama tidak disentuh, karena server beta sudah berisi data asli.
- `Item` tidak masuk `MASTER_MODELS` di `core/master.py`. Kalau masuk, setiap gerakan stok membuat semua HP mengunduh ulang menu.
- Tidak memakai unique di kolom yang boleh kosong (`docs/DESAIN-TEKNIS.md` §4). Karena itu pembatalan dijaga lewat `ref`.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T53-buku-stok-dan-hpp.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`docs/DESAIN-TEKNIS.md`**: §7.6 diperjelas: kapan sisa stok dinilai ulang.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 3209faf..cab5da4 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -465,8 +465,8 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - Barang menyimpan `qty`, `value`, dan `unit_cost`. Selalu berlaku: `qty = Σ entri.qty` dan `value = Σ entri.value`. Stok 0 selalu bernilai 0.
 - **Masuk**: `qty` dan `value` bertambah, lalu `unit_cost = value / qty`.
 - **Keluar**: nilai yang keluar = `value × jumlah keluar / qty`, setengah dibulatkan ke atas. Bagian yang melebihi stok dinilai dengan `unit_cost`, jadi stok boleh minus. Kalau `unit_cost` belum diketahui, nilainya 0.
-- **Masuk saat stok minus**: seluruh stok dinilai ulang dengan harga yang baru datang. Bedanya ditulis sebagai entri COST_FIX (`qty` 0).
-- **Batal**: entri kebalikan dengan nilai yang sama. Kalau sejak itu sudah ada barang keluar atau COST_FIX, atau stoknya minus, sisa stok dinilai ulang: untuk barang masuk dengan harga beli sah terakhir, untuk barang keluar dengan `unit_cost` sekarang. Bedanya menjadi COST_FIX.
+- **Masuk saat stok minus**: seluruh stok dinilai ulang dengan harga yang baru datang. Bedanya ditulis sebagai entri COST_FIX (`qty` 0) dengan tanggal dan pencatat yang sama.
+- **Batal**: entri kebalikan dengan nilai yang sama. Sisa stok dinilai ulang kalau stoknya minus, kalau sejak itu ada COST_FIX, atau kalau yang dibatalkan adalah barang masuk dan sejak itu sudah ada barang keluar. Harganya: harga beli sah terakhir untuk pembatalan barang masuk, dan `unit_cost` sekarang untuk pembatalan barang keluar. Bedanya menjadi COST_FIX.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
 
 ## 8. Web
```

**`backend/kaffepos/settings.py`**: app `stock` didaftarkan.

```diff
diff --git a/backend/kaffepos/settings.py b/backend/kaffepos/settings.py
index 6500461..bb196dd 100644
--- a/backend/kaffepos/settings.py
+++ b/backend/kaffepos/settings.py
@@ -47,6 +47,7 @@ INSTALLED_APPS = [
     "dashboard",
     "reports",
     "loyalty",
+    "stock",
     "card",
 ]
 
```

**`backend/stock/__init__.py`**: file kosong.

```diff
diff --git a/backend/stock/__init__.py b/backend/stock/__init__.py
new file mode 100644
index 0000000..e69de29
```

**`backend/stock/models.py`**: `Item` dan `StockEntry`.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
new file mode 100644
index 0000000..4a17db5
--- /dev/null
+++ b/backend/stock/models.py
@@ -0,0 +1,78 @@
+"""Barang dan buku stok (docs/DESAIN-TEKNIS.md §4 dan §7.6). Jumlah dan nilai hanya diubah lewat stock/ledger.py."""
+import uuid
+
+from django.conf import settings
+from django.core.exceptions import ValidationError
+from django.db import models
+from django.utils import timezone
+
+from core.audit import rupiah
+from core.tenancy import TenantScoped
+
+
+class Item(TenantScoped):
+    class Unit(models.TextChoices):
+        GRAM = "g", "g"
+        ML = "ml", "ml"
+        PCS = "pcs", "pcs"
+
+    BIG_UNIT = {Unit.GRAM: (1000, "kg"), Unit.ML: (1000, "liter"), Unit.PCS: (1, "pcs")}  # satuan saat menampilkan harga
+
+    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
+    name = models.CharField("Nama", max_length=60)
+    unit = models.CharField("Satuan", max_length=3, choices=Unit.choices, default=Unit.GRAM,
+                            help_text="Dipakai untuk stok dan resep. 1 kg = 1.000 g, 1 liter = 1.000 ml.")
+    min_qty = models.PositiveIntegerField("Stok minimum", default=0,
+                                          help_text="Ditandai menipis kalau stoknya di bawah angka ini. 0 = tidak ditandai.")
+    is_active = models.BooleanField("Aktif", default=True)
+    qty = models.BigIntegerField("Stok", default=0, editable=False)
+    value = models.BigIntegerField("Nilai stok", default=0, editable=False)  # Rupiah
+    unit_cost = models.DecimalField(max_digits=18, decimal_places=6, null=True, editable=False)  # HPP; null = belum diketahui
+
+    class Meta:
+        ordering = ["name"]
+
+    def __str__(self):
+        return self.name
+
+    def clean(self):
+        if Item.objects.filter(name=self.name).exclude(pk=self.pk).exists():
+            raise ValidationError({"name": "Nama ini sudah dipakai."})
+        if self.entries.exists() and Item.objects.get(pk=self.pk).unit != self.unit:
+            raise ValidationError({"unit": "Satuan tidak bisa diubah karena barang ini sudah punya riwayat stok."})
+
+    @property
+    def is_low(self):
+        return 0 <= self.qty < self.min_qty
+
+    @property
+    def cost_label(self):
+        """HPP per satuan yang biasa dipakai saat belanja, mis. '180.000 / kg'."""
+        if self.unit_cost is None:
+            return "-"
+        size, name = self.BIG_UNIT[self.unit]
+        return f"{rupiah(round(self.unit_cost * size))} / {name}"
+
+
+class StockEntry(TenantScoped):
+    """Buku stok. Hanya ditambah, tidak pernah diubah. Stok = jumlah `qty`, nilai stok = jumlah `value`."""
+
+    class Kind(models.TextChoices):
+        OPENING = "OPENING", "Stok awal"
+        PURCHASE = "PURCHASE", "Pembelian"
+        USE = "USE", "Dipakai racik"
+        CANCEL = "CANCEL", "Dibatalkan"
+        COST_FIX = "COST_FIX", "Koreksi HPP"
+
+    id = models.BigAutoField(primary_key=True)  # bukan UUID: urutannya harus sama persis dengan urutan kejadian
+    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="entries")
+    at = models.DateTimeField(default=timezone.now)
+    business_date = models.DateField()
+    kind = models.CharField(max_length=10, choices=Kind.choices)
+    qty = models.BigIntegerField()
+    value = models.BigIntegerField()
+    ref = models.CharField(max_length=60)  # membuat setiap kejadian hanya bisa masuk sekali
+    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
+
+    class Meta:
+        constraints = [models.UniqueConstraint(fields=["tenant", "ref"], name="uniq_stock_ref_per_tenant")]
```

**`backend/stock/ledger.py`**: semua hitungan stok dan HPP.

```diff
diff --git a/backend/stock/ledger.py b/backend/stock/ledger.py
new file mode 100644
index 0000000..b683584
--- /dev/null
+++ b/backend/stock/ledger.py
@@ -0,0 +1,103 @@
+"""Buku stok dan HPP rata-rata (desain §7.6). Semua perubahan stok lewat receive(), issue(), dan cancel().
+
+Nilai stok disimpan sebagai Rupiah bulat di samping jumlahnya, jadi jumlah nilai semua entri selalu sama dengan nilai
+stok sekarang. Selisih karena stok minus atau pembatalan ditulis sebagai entri COST_FIX, tidak pernah hilang."""
+import uuid
+from decimal import ROUND_HALF_UP, Decimal
+
+from django.db.models import F
+from django.utils import timezone
+
+from sales.totals import half_up
+
+from .models import Item, StockEntry
+
+Kind = StockEntry.Kind
+RECEIPTS = (Kind.OPENING, Kind.PURCHASE)  # entri yang membawa harga beli
+
+
+def lock(item_id):
+    """Kunci baris barang sampai commit (portabel, tanpa select_for_update), lalu baca isinya yang terbaru."""
+    Item.objects.filter(pk=item_id).update(qty=F("qty"))
+    return Item.objects.get(pk=item_id)
+
+
+def _worth(price, qty):
+    """Nilai `qty` barang dalam Rupiah bulat. `price` None = harganya belum diketahui, jadi 0."""
+    return int((Decimal(price or 0) * qty).quantize(Decimal(1), ROUND_HALF_UP))
+
+
+def _write(item, kind, qty, value, ref=None, business_date=None, **extra):
+    item.qty += qty
+    item.value += value
+    return StockEntry.objects.create(item=item, kind=kind, qty=qty, value=value, ref=ref or f"{kind}:{uuid.uuid4()}",
+                                     business_date=business_date or timezone.localdate(), **extra)
+
+
+def _settle(item, price, revalue, **extra):
+    """Hitung HPP lalu simpan. `revalue`, atau stok yang habis atau minus: seluruh stok dinilai dengan `price`."""
+    if revalue or item.qty <= 0:
+        gap = _worth(price, item.qty) - item.value
+        if gap:
+            _write(item, Kind.COST_FIX, 0, gap, **extra)
+        item.unit_cost = price
+    else:
+        item.unit_cost = Decimal(item.value) / item.qty
+    item.save(update_fields=["qty", "value", "unit_cost"])
+
+
+def receive(item_id, kind, qty, value, **extra):
+    """Barang masuk seharga `value` untuk seluruh `qty`. HPP menjadi rata-rata stok lama dan yang baru datang."""
+    item = lock(item_id)
+    minus = item.qty < 0  # yang terlanjur keluar baru diketahui harganya sekarang
+    entry = _write(item, kind, qty, value, **extra)
+    _settle(item, Decimal(value) / qty, minus, **extra)
+    return entry
+
+
+def issue(item_id, kind, qty, **extra):
+    """Barang keluar dengan HPP sekarang. Stok boleh minus. Nilainya 0 kalau HPP belum pernah diketahui."""
+    item = lock(item_id)
+    owned = max(0, min(qty, item.qty))
+    value = half_up(item.value * owned, item.qty) if owned else 0
+    entry = _write(item, kind, -qty, -value - _worth(item.unit_cost, qty - owned), **extra)
+    item.save(update_fields=["qty", "value"])
+    return entry
+
+
+def _cancelled(entry):
+    return StockEntry.objects.filter(ref=f"CANCEL:{entry.pk}").exists()
+
+
+def cancel(entry, **extra):
+    """Tulis kebalikan `entry` dengan nilai yang sama. None kalau entri itu sudah pernah dibatalkan."""
+    item = lock(entry.item_id)
+    if _cancelled(entry):
+        return None
+    since = item.entries.filter(pk__gt=entry.pk)
+    revalue = item.qty < 0 or since.filter(kind=Kind.COST_FIX).exists()
+    price = item.unit_cost
+    result = _write(item, Kind.CANCEL, -entry.qty, -entry.value, ref=f"CANCEL:{entry.pk}", **extra)
+    if entry.kind in RECEIPTS:
+        # Yang keluar sesudahnya membawa harga dari entri ini, jadi sisa stok dinilai dengan harga beli sah terakhir.
+        revalue = revalue or since.filter(qty__lt=0).exclude(kind=Kind.CANCEL).exists()
+        receipts = item.entries.filter(kind__in=RECEIPTS).order_by("-pk")
+        valid = next((e for e in receipts if not _cancelled(e)), None)
+        if valid:
+            price = Decimal(valid.value) / valid.qty
+        elif item.qty == 0:
+            price = None  # tidak ada lagi harga yang sah
+    _settle(item, price, revalue, **extra)
+    return result
+
+
+def live_opening(item):
+    """Stok awal yang masih berlaku, atau None."""
+    entry = item.entries.filter(kind=Kind.OPENING).order_by("-pk").first()
+    return entry if entry and not _cancelled(entry) else None
+
+
+def is_blank(item):
+    """Belum ada apa pun di buku, atau semua isinya sudah dibatalkan."""
+    entries = item.entries.exclude(kind=Kind.COST_FIX)
+    return entries.count() == 2 * entries.filter(kind=Kind.CANCEL).count()
```

**`backend/stock/migrations/__init__.py`**: file kosong.

```diff
diff --git a/backend/stock/migrations/__init__.py b/backend/stock/migrations/__init__.py
new file mode 100644
index 0000000..e69de29
```

**`backend/stock/migrations/0001_awal.py`**: dua tabel baru.

```diff
diff --git a/backend/stock/migrations/0001_awal.py b/backend/stock/migrations/0001_awal.py
new file mode 100644
index 0000000..336bb09
--- /dev/null
+++ b/backend/stock/migrations/0001_awal.py
@@ -0,0 +1,55 @@
+# Generated by Django 5.2.19 on 2026-12-27 06:13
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
+    initial = True
+
+    dependencies = [
+        ('core', '0007_aksi_audit_member'),
+        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
+    ]
+
+    operations = [
+        migrations.CreateModel(
+            name='Item',
+            fields=[
+                ('id', models.UUIDField(default=uuid.uuid7, editable=False, primary_key=True, serialize=False)),
+                ('name', models.CharField(max_length=60, verbose_name='Nama')),
+                ('unit', models.CharField(choices=[('g', 'g'), ('ml', 'ml'), ('pcs', 'pcs')], default='g', help_text='Dipakai untuk stok dan resep. 1 kg = 1.000 g, 1 liter = 1.000 ml.', max_length=3, verbose_name='Satuan')),
+                ('min_qty', models.PositiveIntegerField(default=0, help_text='Ditandai menipis kalau stoknya di bawah angka ini. 0 = tidak ditandai.', verbose_name='Stok minimum')),
+                ('is_active', models.BooleanField(default=True, verbose_name='Aktif')),
+                ('qty', models.BigIntegerField(default=0, editable=False, verbose_name='Stok')),
+                ('value', models.BigIntegerField(default=0, editable=False, verbose_name='Nilai stok')),
+                ('unit_cost', models.DecimalField(decimal_places=6, editable=False, max_digits=18, null=True)),
+                ('tenant', models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.tenant')),
+            ],
+            options={
+                'ordering': ['name'],
+            },
+        ),
+        migrations.CreateModel(
+            name='StockEntry',
+            fields=[
+                ('id', models.BigAutoField(primary_key=True, serialize=False)),
+                ('at', models.DateTimeField(default=django.utils.timezone.now)),
+                ('business_date', models.DateField()),
+                ('kind', models.CharField(choices=[('OPENING', 'Stok awal'), ('PURCHASE', 'Pembelian'), ('USE', 'Dipakai racik'), ('CANCEL', 'Dibatalkan'), ('COST_FIX', 'Koreksi HPP')], max_length=10)),
+                ('qty', models.BigIntegerField()),
+                ('value', models.BigIntegerField()),
+                ('ref', models.CharField(max_length=60)),
+                ('actor', models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL)),
+                ('item', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='entries', to='stock.item')),
+                ('tenant', models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.tenant')),
+            ],
+            options={
+                'constraints': [models.UniqueConstraint(fields=('tenant', 'ref'), name='uniq_stock_ref_per_tenant')],
+            },
+        ),
+    ]
```

**`backend/tests/test_stock.py`**: sebelas test.

```diff
diff --git a/backend/tests/test_stock.py b/backend/tests/test_stock.py
new file mode 100644
index 0000000..aa40aa0
--- /dev/null
+++ b/backend/tests/test_stock.py
@@ -0,0 +1,133 @@
+"""Buku stok dan HPP rata-rata (docs/DESAIN-TEKNIS.md §7.6)."""
+import random
+from datetime import date
+from decimal import Decimal
+
+import pytest
+from django.db.models import Sum
+
+from core.models import Tenant
+from core.tenancy import tenant_context
+from stock import ledger
+from stock.models import Item, StockEntry
+
+Kind = StockEntry.Kind
+
+
+@pytest.fixture
+def kopi(tctx):
+    return Item.objects.create(name="Kopi")
+
+
+def beli(item, qty, value, kind=Kind.PURCHASE):
+    return ledger.receive(item.pk, kind, qty, value)
+
+
+def pakai(item, qty):
+    return ledger.issue(item.pk, Kind.USE, qty)
+
+
+def isi(item):
+    """(stok, nilai, HPP) sekarang. Sekaligus memastikan buku stok selalu cocok dengan barangnya."""
+    item.refresh_from_db()
+    buku = item.entries.aggregate(qty=Sum("qty"), value=Sum("value"))
+    assert (buku["qty"] or 0, buku["value"] or 0) == (item.qty, item.value)
+    return item.qty, item.value, item.unit_cost
+
+
+def koreksi(item):
+    return list(item.entries.filter(kind=Kind.COST_FIX).order_by("pk").values_list("value", flat=True))
+
+
+def test_barang_keluar_membawa_hpp_rata_rata(kopi):
+    beli(kopi, 1000, 180_000, Kind.OPENING)
+    assert pakai(kopi, 400).value == -72_000
+    assert isi(kopi) == (600, 108_000, 180)
+    beli(kopi, 600, 144_000)  # harga naik jadi 240/g
+    assert isi(kopi) == (1200, 252_000, 210) and kopi.cost_label == "210.000 / kg"
+    assert koreksi(kopi) == []
+
+
+def test_pecahan_rupiah_tidak_hilang(kopi):
+    beli(kopi, 3, 100)
+    assert [pakai(kopi, 1).value for _ in range(3)] == [-33, -34, -33]
+    assert isi(kopi)[:2] == (0, 0)
+
+
+def test_stok_minus_dinilai_ulang_saat_barang_masuk(kopi):
+    beli(kopi, 10, 80_000)
+    assert pakai(kopi, 12).value == -96_000
+    assert isi(kopi) == (-2, -16_000, 8000)
+    beli(kopi, 20, 180_000)
+    assert isi(kopi) == (18, 162_000, 9000) and koreksi(kopi) == [-2000]
+
+
+def test_barang_keluar_sebelum_harganya_diketahui(kopi):
+    assert pakai(kopi, 4).value == 0 and isi(kopi) == (-4, 0, None) and kopi.cost_label == "-"
+    beli(kopi, 10, 5000)
+    assert isi(kopi) == (6, 3000, 500) and koreksi(kopi) == [-2000]
+
+
+def test_koreksi_hpp_ikut_tanggal_dan_pencatat_barang_masuk(kopi, owner):
+    pakai(kopi, 4)
+    ledger.receive(kopi.pk, Kind.PURCHASE, 10, 5000, actor=owner, business_date=date(2026, 1, 5))
+    catatan = kopi.entries.order_by("pk").values_list("kind", "actor", "business_date")[1:]
+    assert list(catatan) == [(k, owner.pk, date(2026, 1, 5)) for k in (Kind.PURCHASE, Kind.COST_FIX)]
+
+
+def test_batal_mengembalikan_keadaan_semula(kopi):
+    beli(kopi, 100, 1000)
+    salah = beli(kopi, 100, 100_000)  # salah ketik, harusnya 1.000
+    assert ledger.cancel(salah).value == -100_000
+    assert isi(kopi) == (100, 1000, 10) and koreksi(kopi) == []
+    assert ledger.cancel(salah) is None and isi(kopi) == (100, 1000, 10)
+    keluar = pakai(kopi, 30)
+    ledger.cancel(keluar)
+    assert isi(kopi) == (100, 1000, 10)
+
+
+def test_batal_setelah_barangnya_terpakai(kopi):
+    beli(kopi, 100, 1000)
+    salah = beli(kopi, 100, 10_000)
+    assert pakai(kopi, 50).value == -2750  # terlanjur memakai HPP 55
+    ledger.cancel(salah)
+    assert isi(kopi) == (50, 500, 10) and koreksi(kopi) == [2250]  # biaya bersih 50 unit kembali 500
+
+
+def test_batal_satu_satunya_pembelian(kopi):
+    ledger.cancel(beli(kopi, 100, 1000, Kind.OPENING))
+    assert isi(kopi) == (0, 0, None) and ledger.is_blank(kopi) and ledger.live_opening(kopi) is None
+    awal = beli(kopi, 50, 1000, Kind.OPENING)
+    assert not ledger.is_blank(kopi) and ledger.live_opening(kopi) == awal
+
+
+def test_urutan_acak_selalu_cocok(kopi):
+    acak, hidup = random.Random(7), []
+    for _ in range(80):
+        undi = acak.random()
+        if undi < 0.4:
+            qty = acak.randint(1, 300)
+            hidup.append(beli(kopi, qty, qty * acak.choice([10, 12, 100])))
+        elif undi < 0.75 or not hidup:
+            hidup.append(pakai(kopi, acak.randint(1, 200)))
+        else:
+            ledger.cancel(hidup.pop(acak.randrange(len(hidup))))
+        qty, value, hpp = isi(kopi)
+        harga = [Decimal(e.value) / e.qty for e in hidup if e.qty > 0]
+        if qty == 0:
+            assert value == 0
+        elif qty > 0:
+            assert min(harga) - 1 <= hpp <= max(harga) + 1 and value >= 0
+
+
+def test_stok_usaha_lain_tidak_bisa_disentuh(kopi):
+    with tenant_context(Tenant.objects.create(name="Usaha Lain").pk):
+        with pytest.raises(Item.DoesNotExist):
+            beli(kopi, 1, 1)
+    assert isi(kopi) == (0, 0, None)
+
+
+def test_gerakan_stok_tidak_membuat_hp_mengunduh_ulang_menu(kopi, tctx):
+    sebelum = Tenant.objects.get(pk=tctx.pk).master_version
+    beli(kopi, 10, 1000)
+    assert Tenant.objects.get(pk=tctx.pk).master_version == sebelum
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Masuk 1.000 g seharga 180.000, keluar 400 g | Yang keluar bernilai 72.000; sisa 600 g bernilai 108.000 |
| Lalu masuk 600 g seharga 144.000 | HPP 210 per g, ditampilkan `210.000 / kg` |
| Masuk 3 pcs seharga 100, keluar satu per satu | 33, 34, 33; stok 0 bernilai 0 |
| Stok 10 (HPP 8.000), keluar 12, lalu masuk 20 seharga 180.000 | Stok 18 bernilai 162.000, dengan koreksi HPP -2.000 |
| Pembelian salah ketik dibatalkan setelah 50 terpakai | Sisa stok kembali ke harga lama, dan selisihnya masuk koreksi HPP |
| Stok minus, lalu barang masuk dicatat bertanggal 5 Januari 2026 | Koreksi HPP-nya juga bertanggal 5 Januari 2026, dengan pencatat yang sama |
| Entri yang sama dibatalkan dua kali (salah) | Yang kedua mengembalikan `None` dan tidak menulis apa pun |

## Kriteria selesai

- [ ] Sebelas test di `tests/test_stock.py` lulus.
- [ ] `makemigrations --check` tidak menemukan perubahan.
- [ ] Migration hanya berisi `CreateModel` untuk `Item` dan `StockEntry`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock.py tests/test_master_version.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
grep -c "migrations.CreateModel" backend/stock/migrations/0001_awal.py; grep -cE "AddField|AlterField|RemoveField|DeleteModel|RunSQL|RunPython" backend/stock/migrations/0001_awal.py
git status --porcelain
```

Hasil yang diharapkan: `14 passed`, lalu `No changes detected`, lalu `2` dan `0`, lalu `docs/DESAIN-TEKNIS.md`, `backend/kaffepos/settings.py`, folder `backend/stock/`, `backend/tests/test_stock.py`, dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting rumus atau test; laporkan test mana dan angkanya.
