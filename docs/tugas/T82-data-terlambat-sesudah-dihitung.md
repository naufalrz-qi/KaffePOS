# T82: Hasil hitung stok tetap benar kalau ada data yang terlambat

- Kotak: C
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: T81

## Tujuan

HP bisa mengirim penjualan yang terjadi sebelum stoknya dihitung. Tanpa kartu ini, botol yang sama dikurangi dua kali. Catatan lain yang datang sesudah hitung stok diberi peringatan.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/DESAIN-TEKNIS.md`: §7.6
- `backend/stock/selling.py`, `backend/stock/warehouse.py`: `count` dan `cancel`
- `backend/sales/shifts.py`: `void_sale`

## Boleh diubah

- `backend/stock/selling.py` (ubah)
- `backend/sales/shifts.py` (ubah)
- `backend/stock/warehouse.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/tests/test_stock_sale.py` (ubah)
- `backend/tests/test_stock_count.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `_absorb(sale, at, entries)`: untuk setiap barang, cari hitungan pertama di outlet itu yang disimpan sesudah `at` dan belum dibatalkan. Tulis entri kebalikannya di catatan hitungan itu. Stoknya kembali sama dengan hasil hitung, dan selisih hitungannya yang berubah.
- `at` = `created_at` untuk penjualan dan waktu void untuk void. Pembandingnya `StockDoc.at`, jam server saat hitungan disimpan.
- Entri pembetulannya berjenis sama dengan entri hitungannya (`COUNT` atau `OPENING`), supaya ikut batal kalau hitungannya dibatalkan.
- Barang yang HPP-nya belum diketahui dilewati, dan stoknya menjadi minus sampai kirimannya dicatat.
- Hitungan yang barangnya sudah dihitung lagi sesudahnya tidak bisa dibatalkan.
- Catatan lain (beli, racik, kirim, retur, rusak) yang tanggalnya sebelum hitungan, atau dibatalkan sesudah hitungan, tetap tersimpan dengan peringatan. Server tidak tahu apakah barangnya sudah ikut terhitung.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T82-data-terlambat-sesudah-dihitung.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/selling.py`**: `_absorb`, dipanggil `sell` dan `unsell`.

```diff
diff --git a/backend/stock/selling.py b/backend/stock/selling.py
index 2f1ca86..50437bd 100644
--- a/backend/stock/selling.py
+++ b/backend/stock/selling.py
@@ -8,7 +8,7 @@ from catalog.models import ModifierOption, Product
 from sales.models import SaleItem
 
 from . import ledger
-from .models import Item, StockEntry
+from .models import Item, StockDoc, StockEntry
 
 logger = logging.getLogger(__name__)
 Kind = StockEntry.Kind
@@ -27,27 +27,45 @@ def _sale_first(sale):
         sale.add_flags("stock_failed")
 
 
+def _absorb(sale, at, entries):
+    """`entries` terjadi pada `at`, tetapi baru sampai sekarang. Kalau botolnya sudah dihitung sesudah itu, hasil hitungnya sudah
+    memuat kejadian ini. Jadi yang dibetulkan selisih hitungannya, dan stoknya tetap sama dengan hasil hitung."""
+    counts = list(StockDoc.objects.filter(kind=StockDoc.Kind.COUNT, outlet=sale.outlet_id, cancelled_at=None, at__gt=at))
+    for entry in entries if counts else []:
+        first = StockEntry.objects.filter(doc__in=counts, item=entry.item, counted__isnull=False).order_by("pk").first()
+        if first is None or entry.item.unit_cost is None:  # HPP belum diketahui: biarkan minus sampai kirimannya dicatat
+            continue
+        extra = {"doc": first.doc, "actor": entry.actor, "business_date": first.business_date}
+        if entry.qty < 0:
+            ledger.receive(entry.item_id, first.kind, -entry.qty, -entry.value, **extra)
+        else:
+            ledger.issue(entry.item_id, first.kind, entry.qty, **extra)
+
+
 def sell(sale):
     """Kurangi stok botol di outletnya, lalu simpan HPP tiap item."""
     with _sale_first(sale):
         items = list(sale.items.prefetch_related("modifiers"))
         menus = Product.objects.defer("photo").in_bulk([i.product_id for i in items])
         extras = dict(ModifierOption.objects.filter(pk__in=[m.option_id for i in items for m in i.modifiers.all()]).values_list("pk", "cost"))
+        entries = []
         for item in items:
             menu, cost = menus.get(item.product_id), None
             if menu and menu.track_stock:
                 bottle = Item.bottle(menu, sale.outlet)
                 entry = ledger.issue(bottle.pk, Kind.SALE, item.qty, ref=f"SALE:{item.pk}", sale=sale, actor=sale.staff, business_date=sale.business_date)
+                entries.append(entry)
                 cost = None if entry.item.unit_cost is None else -entry.value
             elif menu and menu.cost is not None:
                 cost = menu.cost * item.qty
             if cost is not None:  # tanpa HPP menunya, HPP modifier saja akan membuat labanya terlihat terlalu besar
                 cost += item.qty * sum(extras.get(m.option_id) or 0 for m in item.modifiers.all())
                 SaleItem.objects.filter(pk=item.pk).update(cost=cost)
+        _absorb(sale, sale.created_at, entries)
 
 
-def unsell(sale, actor):
-    """Kembalikan botolnya dengan nilai semula. Bertanggal hari penjualannya, karena laporan hari itu juga tidak menghitungnya lagi."""
+def unsell(sale, actor, at):
+    """Kembalikan botolnya dengan nilai semula. `at`: waktu void-nya. Bertanggal hari penjualannya, karena laporan hari itu juga tidak menghitungnya lagi."""
     with _sale_first(sale):
-        for entry in StockEntry.objects.filter(sale=sale).exclude(kind__in=ledger.DERIVED).order_by("-pk"):
-            ledger.cancel(entry, sale=sale, actor=actor, business_date=sale.business_date)
+        sold = StockEntry.objects.filter(sale=sale).exclude(kind__in=ledger.DERIVED).order_by("-pk")
+        _absorb(sale, at, [ledger.cancel(entry, sale=sale, actor=actor, business_date=sale.business_date) for entry in sold])
```

**`backend/sales/shifts.py`**: meneruskan waktu void.

```diff
diff --git a/backend/sales/shifts.py b/backend/sales/shifts.py
index a5ad30e..cd5b833 100644
--- a/backend/sales/shifts.py
+++ b/backend/sales/shifts.py
@@ -37,7 +37,7 @@ def void_sale(sale, *, by, at, reason, approver=None, device=None) -> bool:
         return False
     recount(sale.shift)
     stamps.void(sale)
-    selling.unsell(sale, by)
+    selling.unsell(sale, by, at)
     approved = f", disetujui {approver.display_name}" if approver else ""
     record(AuditLog.Action.VOID, sale, actor=by, device=device,
            detail=f"{sale.receipt_no}: {rupiah(sale.total)} ({reason}){approved}")
```

**`backend/stock/warehouse.py`**: `recounted`.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index 9afd6a4..55ec115 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -1,6 +1,7 @@
 """Catatan gudang (desain §7.6). Satu catatan menulis beberapa entri buku stok sekaligus, dan dibatalkan sekaligus."""
 from django.core.exceptions import ValidationError
 from django.db import transaction
+from django.db.models import Q
 from django.utils import timezone
 
 from sales.totals import half_up
@@ -85,6 +86,14 @@ def item_lines(doc):
     return sorted(rows.values(), key=lambda row: str(row["name"]).lower())
 
 
+def recounted(doc):
+    """Nama barang di catatan ini yang sudah dihitung fisik sesudahnya. Hasil hitung itu sudah memuat catatan ini, atau justru
+    kekurangannya, jadi mengubahnya sekarang membuat stoknya meleset."""
+    later = StockEntry.objects.filter(counted__isnull=False, doc__cancelled_at=None, item__in=doc.entries.values("item")).exclude(doc=doc).filter(
+        Q(business_date__gt=doc.business_date) | Q(doc__at__gt=doc.at))
+    return sorted({product or name for product, name in later.values_list("item__product__name", "item__name")})
+
+
 @transaction.atomic
 def cancel(doc, actor):
     """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan. Kalau satu entri ditolak, semuanya tidak jadi."""
```

**`backend/stock/views.py`**: peringatan, dan larangan membatalkan hitungan lama.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index d045c63..f6c9f16 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -52,6 +52,11 @@ class ItemList(StockPage, ListView):
         return Item.ingredients.order_by("-is_active", "name")
 
 
+def few(names):
+    """'A, B, C, dan 4 barang lain'."""
+    return ", ".join(names[:3]) + (f", dan {len(names) - 3} barang lain" if len(names) > 3 else "")
+
+
 def bottle_outlets(user):
     """Outlet aktif yang boleh dilihat `user`. Yang nonaktif tetap tampil selama botolnya masih ada, supaya bisa diretur."""
     return allowed_outlets(user).filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("outlet"))).defer("qris_image")
@@ -261,6 +266,11 @@ class DocList(StockPage, ListView):
         return docs(self.request.user).filter(kind__in=self.kinds).order_by("-business_date", "-at")[:100]
 
 
+def warn_recounted(request, names):
+    if names:
+        messages.warning(request, f"{few(names)} sudah dihitung sesudah tanggal catatan ini, jadi stoknya sekarang bisa salah. Hitung ulang supaya benar.")
+
+
 class DocCreate(StockPage, FormView):
     def post(self, request, *args, **kwargs):
         StockBook.lock()  # sebelum isian diperiksa, supaya yang diperiksa masih benar saat ditulis
@@ -281,6 +291,7 @@ class DocCreate(StockPage, FormView):
         except ValidationError as error:
             form.add_error(None, error)
         else:
+            warn_recounted(self.request, warehouse.recounted(StockDoc.objects.get(pk=form.cleaned_data["id"])))
             return redirect("catatan", pk=form.cleaned_data["id"])
         return self.form_invalid(form)
 
@@ -301,10 +312,17 @@ class DocDetail(ReportAccess, StockPage, TemplateView):
         StockBook.lock()  # sebelum catatannya dibaca, supaya yang baru saja dibatalkan orang lain tidak ikut terbayar
         doc = get_object_or_404(docs(request.user), pk=pk)
         if "cancel" in request.POST:
+            names = [] if doc.cancelled_at else warehouse.recounted(doc)
+            if names and doc.kind == StockDoc.Kind.COUNT:  # hitungan yang lebih baru sudah menggantikannya
+                messages.error(request, f"{few(names)} sudah dihitung lagi sesudahnya, jadi hitungan ini tidak bisa dibatalkan. "
+                                        "Kalau stoknya sekarang salah, hitung ulang.")
+                return redirect("catatan", pk=pk)
             try:
                 warehouse.cancel(doc, request.user)
             except ValidationError:
                 messages.error(request, CANCEL_REFUSED)
+            else:
+                warn_recounted(request, names)
         elif "pay" in request.POST and doc.kind == StockDoc.Kind.PURCHASE and not doc.cancelled_at:
             form = PaidForm(request.POST, doc=doc)
             if not form.is_valid():
```

**`backend/tests/test_stock_sale.py`**: enam test baru.

```diff
diff --git a/backend/tests/test_stock_sale.py b/backend/tests/test_stock_sale.py
index af62271..3feef50 100644
--- a/backend/tests/test_stock_sale.py
+++ b/backend/tests/test_stock_sale.py
@@ -13,8 +13,8 @@ from core.models import Tenant
 from core.tenancy import tenant_context
 from sales.models import Sale, SaleItem
 from sales.shifts import void_sale
-from stock import ledger
-from stock.models import Item, StockEntry
+from stock import ledger, warehouse
+from stock.models import Item, StockDoc, StockEntry
 from tests.test_api_push import kasir, push, sale_event, sale_voided, shift_closed, shift_opened  # noqa: F401
 
 Kind = StockEntry.Kind
@@ -208,3 +208,70 @@ def test_void_tetap_diterima_walaupun_stoknya_gagal(client, auth, kasir, shift,
     assert push(client, auth, sale_voided(pk, kasir))[0] == ["ok"]
     sale = Sale.objects.get(pk=pk)
     assert (sale.status, sale.flags) == (Sale.Status.VOIDED, "stock_failed") and isi(botol) == (18, 144_000)
+
+
+def hitung(item, jumlah, guess=None):
+    """Hitung stok sekarang. Waktu transaksi di test ini 19 November, jadi yang dikirim sesudahnya selalu terlambat."""
+    doc = StockDoc(kind="COUNT", business_date=timezone.localdate(), outlet=item.outlet)
+    warehouse.count(doc, [(item, jumlah, guess)])
+    return doc
+
+
+def selisih(doc):
+    """(jumlah, nilai) selisih satu hitungan, tanpa koreksi HPP."""
+    return tuple(doc.entries.exclude(kind__in=ledger.DERIVED).aggregate(q=Sum("qty"), v=Sum("value")).values())
+
+
+def test_penjualan_yang_terlambat_sampai_tidak_mengubah_hasil_hitung(client, auth, kasir, shift, es, botol):  # noqa: F811
+    lama = hitung(botol, 17)  # 3 botol terjual, tetapi HP-nya belum mengirim
+    baru = hitung(botol, 17)
+    assert (selisih(lama), selisih(baru)) == ((-3, -24_000), (0, 0))
+    pk, event = jual(shift, kasir, (es, 2))
+    assert push(client, auth, event)[0] == ["ok"]
+    assert isi(botol) == (17, 136_000) and hpp(pk) == [(2, 16_000)]
+    assert (selisih(lama), selisih(baru)) == ((-1, -8_000), (0, 0))  # yang hilang ternyata hanya 1
+    push(client, auth, jual(shift, kasir, (es, 4), created_at=timezone.now().isoformat())[1])  # terjual sesudah dihitung
+    assert isi(botol) == (13, 104_000) and selisih(lama) == (-1, -8_000)
+
+
+def test_hitungan_yang_batal_tidak_ikut_dibetulkan(client, auth, kasir, shift, es, botol):  # noqa: F811
+    doc = hitung(botol, 17)
+    warehouse.cancel(doc, kasir)
+    push(client, auth, jual(shift, kasir, (es, 2))[1])
+    assert isi(botol) == (18, 144_000) and doc.entries.count() == 2
+
+
+def test_void_yang_terlambat_sampai_tidak_mengubah_hasil_hitung(client, auth, kasir, shift, es, botol):  # noqa: F811
+    pk, event = jual(shift, kasir, (es, 2))
+    push(client, auth, event)
+    doc = hitung(botol, 20)  # sudah di-void di HP dan botolnya kembali, tetapi belum terkirim
+    assert selisih(doc) == (2, 16_000)
+    assert push(client, auth, sale_voided(pk, kasir))[0] == ["ok"]
+    assert isi(botol) == (20, 160_000) and selisih(doc) == (0, 0)
+    pk, event = jual(shift, kasir, (es, 5))  # penjualan dan void-nya sama-sama terlambat
+    assert push(client, auth, event, sale_voided(pk, kasir))[0] == ["ok", "ok"]
+    assert isi(botol) == (20, 160_000) and selisih(doc) == (0, 0)
+
+
+def test_void_sesudah_dihitung_menambah_stok(owner_client, owner, auth, kasir, shift, es, botol):  # noqa: F811
+    pk, event = jual(shift, kasir, (es, 2))
+    push(owner_client, auth, event, shift_closed(shift, kasir, counted=0))
+    doc = hitung(botol, 18)
+    owner_client.post(reverse("transaksi_detail", args=[pk]), {"alasan": "salah input"})
+    assert isi(botol) == (20, 160_000) and selisih(doc) == (0, 0)
+
+
+def test_penjualan_terlambat_sesudah_stok_awal(client, auth, kasir, shift, es, outlet):  # noqa: F811
+    botol = Item.bottle(es, outlet)
+    doc = hitung(botol, 30, guess=8_000)
+    pk, event = jual(shift, kasir, (es, 2))
+    push(client, auth, event)
+    assert isi(botol) == (30, 240_000) and hpp(pk) == [(2, 16_000)]
+    assert set(doc.entries.values_list("kind", flat=True)) == {"OPENING"}  # bukan selisih yang menguntungkan
+
+
+def test_penjualan_terlambat_tanpa_hpp_tetap_minus(client, auth, kasir, shift, es, outlet):  # noqa: F811
+    botol = Item.bottle(es, outlet)
+    hitung(botol, 0)
+    push(client, auth, jual(shift, kasir, (es, 2))[1])
+    assert isi(botol) == (-2, 0) and botol.unit_cost is None  # kirimannya belum dicatat
```

**`backend/tests/test_stock_count.py`**: dua test baru.

```diff
diff --git a/backend/tests/test_stock_count.py b/backend/tests/test_stock_count.py
index c8039fc..528a523 100644
--- a/backend/tests/test_stock_count.py
+++ b/backend/tests/test_stock_count.py
@@ -189,3 +189,38 @@ def test_manager_tidak_mencatat_rusak_di_tempat_lain(manager_client):
     lain = Outlet.objects.create(code="TKO01", name="Toko Kemang")
     assert manager_client.get(reverse("rusak_create", args=[lain.pk])).status_code == 404
     assert manager_client.get(reverse("rusak_create")).status_code == 403
+
+
+def pesan(client, url, data=None):
+    """Isi pesan di halaman yang tampil setelah menyimpan."""
+    html = client.post(url, data or {"cancel": 1}, follow=True).content.decode().split("<main")[1].split("<nav")[0]
+    return " ".join(re.sub("<[^>]+>", " ", html).split())
+
+
+def test_hitungan_lama_tidak_bisa_dibatalkan(manager_client, es, latte, botol, outlet):
+    alamat = reverse("hitung_create", args=[outlet.pk])
+    ledger.receive(Item.bottle(latte, outlet).pk, Kind.SEND, 5, 50_000)
+    lama = manager_client.post(alamat, isian((es, "15"), (latte, "5"))).url
+    baru = manager_client.post(alamat, isian((es, "14"))).url
+    assert "Es Kopi Susu sudah dihitung lagi sesudahnya, jadi hitungan ini tidak bisa dibatalkan." in pesan(manager_client, lama)
+    assert isi(botol) == (14, 112_000)
+    for catatan in (baru, lama):  # yang baru dulu, sesudah itu yang lama bisa
+        assert "dibatalkan." not in pesan(manager_client, catatan)
+    assert isi(botol) == (20, 160_000)
+    assert "sudah dihitung" not in pesan(manager_client, lama)  # sudah batal, tombolnya tertekan lagi
+
+
+def test_catatan_lama_sesudah_dihitung_diberi_peringatan(owner_client, es, latte, outlet):
+    for menu in (es, latte):
+        ledger.receive(Item.bottle(menu).pk, Kind.OPENING, 100, 800_000)
+    hari, kirim = timezone.localdate(), reverse("kirim_create", args=[outlet.pk])
+    r = owner_client.post(kirim, isian((es, "50"), business_date=hari))
+    assert "sudah dihitung" not in owner_client.get(r.url).content.decode()
+    owner_client.post(reverse("hitung_create", args=[outlet.pk]), isian((es, "40")))
+    peringatan = "Es Kopi Susu sudah dihitung sesudah tanggal catatan ini, jadi stoknya sekarang bisa salah. Hitung ulang supaya benar."
+    assert peringatan in pesan(owner_client, r.url)  # kiriman sebelum dihitung dibatalkan
+    assert "sudah dihitung" not in pesan(owner_client, r.url)  # tombolnya tertekan lagi
+    assert "sudah dihitung" not in pesan(owner_client, kirim, isian((latte, "1"), business_date=hari - timedelta(1)))  # Latte belum pernah dihitung
+    assert "sudah dihitung" not in pesan(owner_client, kirim, isian((es, "10"), business_date=hari))
+    assert peringatan in pesan(owner_client, kirim, isian((es, "10"), business_date=hari - timedelta(1)))
+    assert StockDoc.objects.filter(kind="SEND").count() == 4  # hanya peringatan, tetap tersimpan
```

**`docs/DESAIN-TEKNIS.md`**: §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index f43dfda..3ff6bdd 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -481,6 +481,8 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
 - **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
 - **Hitung stok** (COUNT) menyamakan stok dengan hasil hitung fisik di satu lokasi. Bedanya ditulis dengan HPP saat itu, dan yang cocok ditulis dengan `qty` 0 sebagai tanda sudah dihitung. Barang yang `unit_cost`-nya belum diketahui dicatat sebagai stok awal (OPENING), bukan selisih, dengan HPP gudang atau perkiraan dari resepnya. Dengan begitu yang terlanjur terjual tetap menjadi biaya lewat COST_FIX.
+- **Data yang terlambat sampai.** Penjualan atau void yang terjadi sebelum hitung stok, tetapi baru diterima sesudahnya, sudah ikut terhitung di hasil hitungnya. Server menulis entri biasa untuk kejadian itu, lalu entri kebalikannya di catatan hitung stok pertama sesudah kejadian. Stoknya tetap sama dengan hasil hitung, dan yang berubah hanya selisihnya. Waktunya memakai jam HP (`created_at`, `voided_at`) dan jam server saat hitungannya disimpan.
+- Hitung stok yang barangnya sudah dihitung lagi sesudahnya tidak bisa dibatalkan. Catatan lain yang tanggalnya sebelum hitung stok tetap bisa disimpan atau dibatalkan, dengan peringatan untuk menghitung ulang.
 - **Barang rusak** (WASTE) mengurangi stok di satu lokasi dan wajib berisi alasan. Melebihi stok boleh, seperti penjualan.
 - Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
 - Form resep membawa isi resep saat dibuka (`seen`). Kalau resepnya sudah berubah sejak itu, simpanannya ditolak dan isi terbarunya ditampilkan, supaya dua tab tidak saling membuang bahan. Isian yang sama persis dengan yang tersimpan tetap dianggap berhasil.
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Tercatat 20, dihitung 17, lalu masuk penjualan 2 botol dari sebelum dihitung | Stok tetap 17, selisihnya menjadi -1 |
| Penjualan 4 botol sesudah dihitung | Stok 13 |
| Terjual 2, dihitung 18, lalu di-void dari dashboard | Stok 20, selisih tetap 0 |
| Void dari sebelum dihitung, sampainya sesudah dihitung | Stok tetap sama dengan hasil hitung |
| Dihitung 15, lalu dihitung lagi 14, hitungan pertama dibatalkan (salah) | Ditolak: `... sudah dihitung lagi sesudahnya, jadi hitungan ini tidak bisa dibatalkan.` |
| Kirim bertanggal kemarin dicatat sesudah outletnya dihitung | Tersimpan, dengan peringatan untuk menghitung ulang |

## Kriteria selesai

- [ ] Delapan test baru lulus, dan test dari T76, T77, T80, dan T81 tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_sale.py tests/test_stock_count.py tests/test_stock_pages.py tests/test_transaksi.py)
git status --porcelain
```

Hasil yang diharapkan: `107 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
