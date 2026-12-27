# T80: Hitung stok di gudang dan outlet

- Kotak: C
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: T79

## Tujuan

Owner menghitung stok gudang dan outlet mana pun, manager menghitung stok outletnya. Bedanya dengan catatan langsung dibetulkan dan tercatat siapa yang menghitung.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/DESAIN-TEKNIS.md`: §7.6
- `backend/stock/warehouse.py`, `backend/stock/ledger.py`
- `backend/stock/forms.py`: `DocForm`
- `backend/stock/views.py`: `AtPlace`, `DocCreate`, `DocDetail`, dan `docs`

## Boleh diubah

- `backend/stock/warehouse.py` (ubah)
- `backend/stock/ledger.py` (ubah)
- `backend/stock/models.py` (ubah)
- `backend/stock/migrations/0005_hitung_stok.py` (baru)
- `backend/stock/forms.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/hitung_list.html` (baru)
- `backend/stock/templates/stock/catatan.html` (ubah)
- `backend/stock/templates/stock/bahan_stok.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_stock_count.py` (baru)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `warehouse.count(doc, lines)`, `lines` berisi (barang, hasil hitung, perkiraan HPP). Kurang dari catatan = keluar dengan HPP sekarang, lebih = masuk dengan HPP sekarang, sama = entri dengan `qty` 0.
- Barang yang HPP-nya belum pernah diketahui dicatat sebagai stok awal, dengan HPP gudang, atau perkiraan dari resepnya. Kalau keduanya tidak ada, ditolak dengan pesan yang menyebut sebabnya.
- Isian kosong berarti tidak dihitung. Isian 0 berarti habis.
- Tanggalnya selalu hari ini, karena dibandingkan dengan stok sekarang.
- Gudang berisi bahan dan botol, hanya untuk owner. Outlet hanya berisi botol.
- `docs(user)`: manager hanya mendapat catatan hitung stok di outletnya. Catatan lain 404, juga saat dibatalkan.
- Nilai rupiah selisih hanya terlihat oleh owner.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T80-hitung-stok.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/warehouse.py`**: `count` dan `item_lines`.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index 58049a6..27c3359 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -48,6 +48,36 @@ def move(doc, lines):
         ledger.receive(target.pk, doc.kind, qty, worth, **_origin(doc))
 
 
+def count(doc, lines):
+    """Samakan stok dengan hasil hitung fisik. `lines`: (barang, hasil hitung, perkiraan HPP kalau HPP-nya belum diketahui)."""
+    doc.save(force_insert=True)
+    for item, counted, guess in lines:
+        item, extra = ledger.lock(item.pk), _origin(doc) | {"counted": counted}
+        missing = item.qty - counted
+        if missing >= 0:  # yang cocok ikut dicatat, sebagai tanda sudah dihitung
+            ledger.issue(item.pk, Kind.COUNT, missing, **extra)
+        else:
+            # Barang yang belum pernah tercatat masuk adalah stok awal, bukan selisih yang menguntungkan
+            kind, price = (Kind.OPENING, guess) if item.unit_cost is None else (Kind.COUNT, item.unit_cost)
+            ledger.receive(item.pk, kind, -missing, ledger.worth_of(price, -missing), **extra)
+
+
+def item_lines(doc):
+    """Isi catatan per barang, urut nama. `doc.moves` diisi views.docs()."""
+    rows = {}
+    for entry in doc.moves:
+        row = rows.setdefault(entry.item_id, {"item": entry.item, "name": entry.item.product or entry.item.name, "qty": 0, "value": 0,
+                                              "counted": None, "opening": False})
+        row["qty"] += entry.qty
+        row["value"] += entry.value
+        if entry.counted is not None:
+            row |= {"counted": entry.counted, "opening": entry.kind == Kind.OPENING}
+    for row in rows.values():
+        if row["counted"] is not None:
+            row["recorded"] = row["counted"] - row["qty"]
+    return sorted(rows.values(), key=lambda row: str(row["name"]).lower())
+
+
 @transaction.atomic
 def cancel(doc, actor):
     """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan. Kalau satu entri ditolak, semuanya tidak jadi."""
```

**`backend/stock/ledger.py`**: `worth_of` dipakai dari luar, dan `_post` menyimpan `counted`. Rumusnya tidak berubah.

```diff
diff --git a/backend/stock/ledger.py b/backend/stock/ledger.py
index 89216bc..b7dc103 100644
--- a/backend/stock/ledger.py
+++ b/backend/stock/ledger.py
@@ -23,7 +23,7 @@ def lock(item_id):
     return Item.objects.get(pk=item_id)
 
 
-def _worth(price, qty):
+def worth_of(price, qty):
     """Nilai `qty` barang dalam Rupiah bulat. `price` None = harganya belum diketahui, jadi 0."""
     return int((Decimal(price or 0) * qty).quantize(Decimal(1), ROUND_HALF_UP))
 
@@ -41,7 +41,7 @@ def _add(item, qty, value):
         _set_cost(item, item.value, item.qty)
         return 0
     # Yang terlanjur keluar baru diketahui harganya sekarang, jadi seluruh stok dinilai dengan harga yang baru datang
-    before, item.value = item.value, _worth(Decimal(value) / qty, item.qty)
+    before, item.value = item.value, worth_of(Decimal(value) / qty, item.qty)
     _set_cost(item, value, qty)
     return item.value - before
 
@@ -49,19 +49,19 @@ def _add(item, qty, value):
 def _take(item, qty):
     """Aturan barang keluar. Mengembalikan nilai yang keluar."""
     owned = max(0, min(qty, item.qty))
-    worth = (half_up(item.value * owned, item.qty) if owned else 0) + _worth(item.unit_cost, qty - owned)
+    worth = (half_up(item.value * owned, item.qty) if owned else 0) + worth_of(item.unit_cost, qty - owned)
     item.qty -= qty
     item.value -= worth
     return worth
 
 
-def _post(item, kind, qty, value, fix=0, ref=None, business_date=None, **extra):
+def _post(item, kind, qty, value, fix=0, ref=None, business_date=None, counted=None, **extra):
     """Simpan barang, tulis entrinya, lalu koreksi HPP-nya kalau ada. ValidationError kalau angkanya melewati LIMIT, sebelum ada yang tersimpan."""
     if max(abs(item.qty), abs(item.value), abs(value)) >= LIMIT:
         raise ValidationError("Angkanya terlalu besar untuk dihitung. Periksa lagi jumlah dan harganya.")
     item.save(update_fields=["qty", "value", "unit_cost"])
     extra |= {"item": item, "business_date": business_date or timezone.localdate()}
-    entry = StockEntry.objects.create(kind=kind, qty=qty, value=value, ref=ref or f"{kind}:{uuid.uuid4()}", **extra)
+    entry = StockEntry.objects.create(kind=kind, qty=qty, value=value, counted=counted, ref=ref or f"{kind}:{uuid.uuid4()}", **extra)
     if fix:
         StockEntry.objects.create(kind=Kind.COST_FIX, qty=0, value=fix, ref=f"{Kind.COST_FIX}:{uuid.uuid4()}", **extra)
     return entry
```

**`backend/stock/models.py`**: jenis `COUNT` dan `StockEntry.counted`.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index 5401e57..1817b7e 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -104,7 +104,7 @@ class Item(TenantScoped):
 
 
 class StockDoc(TenantScoped):
-    """Satu catatan gudang: pembelian, racik, kirim, atau retur. Barang dan nilainya ada di buku stok (`entries`).
+    """Satu catatan gudang: pembelian, racik, kirim, retur, atau hitung stok. Barang dan nilainya ada di buku stok (`entries`).
     Salah catat dibatalkan lewat warehouse.cancel(), tidak diubah dan tidak dihapus."""
 
     class Kind(models.TextChoices):  # sama dengan StockEntry.Kind untuk barang yang masuk
@@ -112,6 +112,7 @@ class StockDoc(TenantScoped):
         COOK = "COOK", "Racik"
         SEND = "SEND", "Kirim ke outlet"
         RETURN = "RETURN", "Retur ke gudang"
+        COUNT = "COUNT", "Hitung stok"
 
     id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
     kind = models.CharField(max_length=10, choices=Kind.choices)
@@ -123,7 +124,7 @@ class StockDoc(TenantScoped):
     paid_on = models.DateField(null=True)  # pembelian: null = belum dibayar
     product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, null=True, related_name="+")  # racik
     planned = models.PositiveIntegerField(null=True)  # racik: takaran resepnya untuk berapa botol
-    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")  # kirim dan retur
+    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")  # kirim, retur, dan hitung stok (kosong = gudang)
     cancelled_at = models.DateTimeField(null=True)
 
     class Meta:
@@ -146,6 +147,7 @@ class StockEntry(TenantScoped):
         SEND = "SEND", "Kirim ke outlet"
         RETURN = "RETURN", "Retur ke gudang"
         SALE = "SALE", "Penjualan"
+        COUNT = "COUNT", "Hitung stok"
         CANCEL = "CANCEL", "Dibatalkan"
         COST_FIX = "COST_FIX", "Koreksi HPP"
 
@@ -156,6 +158,7 @@ class StockEntry(TenantScoped):
     kind = models.CharField(max_length=10, choices=Kind.choices)
     qty = models.BigIntegerField()
     value = models.BigIntegerField()
+    counted = models.BigIntegerField(null=True)  # hitung stok: hasil hitung fisiknya. `qty` adalah bedanya dengan catatan
     ref = models.CharField(max_length=60)  # membuat setiap kejadian hanya bisa masuk sekali
     actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
     doc = models.ForeignKey(StockDoc, on_delete=models.PROTECT, null=True, related_name="entries")
```

**`backend/stock/migrations/0005_hitung_stok.py`**: dibuat oleh `makemigrations`.

```diff
diff --git a/backend/stock/migrations/0005_hitung_stok.py b/backend/stock/migrations/0005_hitung_stok.py
new file mode 100644
index 0000000..49027cb
--- /dev/null
+++ b/backend/stock/migrations/0005_hitung_stok.py
@@ -0,0 +1,26 @@
+from django.db import migrations, models
+
+
+class Migration(migrations.Migration):
+
+    dependencies = [
+        ('stock', '0004_penjualan'),
+    ]
+
+    operations = [
+        migrations.AddField(
+            model_name='stockentry',
+            name='counted',
+            field=models.BigIntegerField(null=True),
+        ),
+        migrations.AlterField(
+            model_name='stockdoc',
+            name='kind',
+            field=models.CharField(choices=[('PURCHASE', 'Pembelian'), ('COOK', 'Racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('COUNT', 'Hitung stok')], max_length=10),
+        ),
+        migrations.AlterField(
+            model_name='stockentry',
+            name='kind',
+            field=models.CharField(choices=[('OPENING', 'Stok awal'), ('PURCHASE', 'Pembelian'), ('USE', 'Dipakai racik'), ('COOK', 'Hasil racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('SALE', 'Penjualan'), ('COUNT', 'Hitung stok'), ('CANCEL', 'Dibatalkan'), ('COST_FIX', 'Koreksi HPP')], max_length=10),
+        ),
+    ]
```

**`backend/stock/forms.py`**: `PlaceForm` dan `CountForm`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 0eb388f..558d1b5 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -4,6 +4,7 @@ import uuid
 from datetime import timedelta
 
 from django import forms
+from django.db.models import Q
 from django.utils import timezone
 
 from catalog.models import Product
@@ -11,7 +12,7 @@ from core.audit import rupiah
 from dashboard.forms import NumberField
 
 from . import warehouse
-from .models import Item, StockDoc, stocked_menus
+from .models import Item, Recipe, StockDoc, stocked_menus
 
 MAX_BOTTLES = 10**5
 MAX_BACKDATE = 90  # hari
@@ -151,7 +152,7 @@ class DocForm(RowsForm):
 
     def doc(self, actor):
         data = self.cleaned_data
-        return StockDoc(id=data["id"], business_date=data["business_date"], note=data["note"], actor=actor)
+        return StockDoc(id=data["id"], business_date=data.get("business_date") or timezone.localdate(), note=data["note"], actor=actor)
 
 
 class PurchaseForm(DocForm):
@@ -233,6 +234,55 @@ class MoveForm(DocForm):
         warehouse.move(doc, [(menu, row["qty"]) for menu, row in self.filled])
 
 
+class PlaceForm(DocForm):
+    """Dasar form untuk barang di satu lokasi. `outlet` None = gudang, yang juga menyimpan bahan."""
+    label, least = "Jumlah", 1
+
+    def __init__(self, *args, outlet, **kwargs):
+        super().__init__(*args, **kwargs)
+        self.outlet = outlet
+        self.bottles = {item.product_id: item for item in Item.objects.exclude(product=None).filter(outlet=outlet)}
+        ingredients = [] if outlet else Item.ingredients.filter(Q(is_active=True) | ~Q(qty=0)).order_by("name")
+        for thing in [*ingredients, *stocked_menus(also=[pk for pk, item in self.bottles.items() if item.qty])]:
+            is_menu = isinstance(thing, Product)
+            self.add_row(thing, f"{thing} ({'botol' if is_menu else thing.unit})",
+                         qty=NumberField(label=self.label, min_value=self.least, max_value=MAX_BOTTLES if is_menu else 10**9))
+
+    def stored(self, thing):
+        """Barang di buku stok. Botol yang belum pernah ada di lokasi ini dibuatkan barisnya."""
+        return thing if isinstance(thing, Item) else Item.bottle(thing, self.outlet)
+
+
+class CountForm(PlaceForm):
+    empty = "Isi hasil hitung minimal satu barang."
+    label, least = "Hasil hitung", 0
+    business_date = None  # selalu hari ini, karena dibandingkan dengan stok sekarang
+
+    def _guess(self, thing):
+        """Perkiraan HPP botol yang belum pernah tercatat masuk di sini: HPP di gudang, atau hitungan resepnya."""
+        if isinstance(thing, Item):
+            return None
+        stored = Item.objects.filter(product=thing, outlet=None).first()
+        recipe = Recipe.objects.filter(product=thing).first()
+        return stored.unit_cost if stored and stored.unit_cost is not None else recipe and recipe.unit_cost
+
+    def clean(self):
+        super().clean()
+        self.lines = []
+        for thing, row in self.filled:
+            item, guess = thing if isinstance(thing, Item) else self.bottles.get(thing.pk), None
+            if row["qty"] is not None and (item is None or item.unit_cost is None) and row["qty"] > (item.qty if item else 0):
+                guess = self._guess(thing)
+                if guess is None:
+                    self.add_error(f"qty_{thing.pk.hex}", "Belum bisa dihitung, karena pembelian, racik, atau stok awalnya di gudang belum dicatat.")
+            self.lines.append((thing, row["qty"], guess))
+
+    def save(self, actor):
+        doc = self.doc(actor)
+        doc.kind, doc.outlet = StockDoc.Kind.COUNT, self.outlet
+        warehouse.count(doc, [(self.stored(thing), counted, guess) for thing, counted, guess in self.lines])
+
+
 class PaidForm(forms.Form):
     paid_on = forms.DateField(label="Dibayar tanggal", required=False, widget=date_input(), help_text="Kosongkan kalau belum dibayar.")
 
```

**`backend/stock/views.py`**: `CountList`, `CountCreate`, dan `docs(user)`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index d451685..c308b6c 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -2,7 +2,7 @@
 sebelum StockPage: isinya terbatas di outlet manager itu, dan tanpa nilai rupiah."""
 from django import forms
 from django.contrib import messages
-from django.core.exceptions import ValidationError
+from django.core.exceptions import PermissionDenied, ValidationError
 from django.db import transaction
 from django.db.models import F, Max, Prefetch, Q, Sum
 from django.shortcuts import get_object_or_404, redirect
@@ -19,7 +19,7 @@ from reports.filters import allowed_outlets
 from reports.views import ReportAccess
 
 from . import ledger, warehouse
-from .forms import CookForm, MinimumForm, MoveForm, PaidForm, RecipeForm
+from .forms import CookForm, CountForm, MinimumForm, MoveForm, PaidForm, RecipeForm
 from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry, stocked_menus
 
 Kind = StockEntry.Kind
@@ -30,8 +30,8 @@ class StockPage(OwnerRequired):
     """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
     tab = "bahan_list"
     tabs = [("botol_list", "Stok sekarang"), ("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"),
-            ("racik_list", "Racik"), ("kirim_list", "Kirim")]
-    manager_tabs = ["botol_list"]
+            ("racik_list", "Racik"), ("kirim_list", "Kirim"), ("hitung_list", "Hitung stok")]
+    manager_tabs = ["botol_list", "hitung_list"]
 
     @property
     def is_owner(self):
@@ -74,11 +74,15 @@ class BottleList(ReportAccess, StockPage, TemplateView):
 
 
 class AtPlace:
-    """Form untuk satu lokasi. Tanpa ID outlet di alamatnya berarti gudang."""
+    """Form untuk satu lokasi. Tanpa ID outlet di alamatnya berarti gudang, yang hanya untuk owner."""
 
     @cached_property
     def outlet(self):
-        return get_object_or_404(bottle_outlets(self.request.user), pk=self.kwargs["pk"]) if "pk" in self.kwargs else None
+        if "pk" in self.kwargs:
+            return get_object_or_404(bottle_outlets(self.request.user), pk=self.kwargs["pk"])
+        if not self.is_owner:
+            raise PermissionDenied
+        return None
 
     @property
     def place(self):
@@ -158,7 +162,7 @@ class ItemStock(StockPage, TemplateView):
                     return self.render_to_response(self.get_context_data(pk=pk, form=form))
         elif "cancel" in request.POST:
             opening = ledger.live_opening(item)
-            if opening:
+            if opening and not opening.doc_id:  # yang dari hitung stok dibatalkan di catatannya
                 try:
                     ledger.cancel(opening, actor=request.user)
                 except ValidationError:
@@ -232,11 +236,18 @@ class RecipeEdit(StockPage, FormView):
         return super().form_valid(form)
 
 
-def docs():
-    """Catatan gudang. `masuk` dan `nilai` = jumlah dan nilai barang yang masuk di catatan itu."""
+def docs(user):
+    """Catatan gudang yang boleh dilihat `user`. Manager hanya melihat hitung stok di outletnya, karena catatan lain berisi harga modal.
+    `masuk` dan `nilai` = jumlah dan nilai barang yang masuk di catatan itu, `moves` = entrinya tanpa yang ditulis hitungan sendiri."""
     incoming = Q(entries__kind=F("kind"), entries__qty__gt=0)
-    return StockDoc.objects.select_related("actor", "product", "outlet").defer("product__photo", "outlet__qris_image").annotate(
-        masuk=Sum("entries__qty", filter=incoming), nilai=Sum("entries__value", filter=incoming))
+    moves = StockEntry.objects.exclude(kind__in=ledger.DERIVED).select_related("item__product", "item__outlet").defer(
+        "item__product__photo", "item__outlet__qris_image").order_by("pk")
+    found = StockDoc.objects.select_related("actor", "product", "outlet").defer("product__photo", "outlet__qris_image").annotate(
+        masuk=Sum("entries__qty", filter=incoming), nilai=Sum("entries__value", filter=incoming)).prefetch_related(
+        Prefetch("entries", moves, to_attr="moves"))
+    if user.role != User.Role.OWNER:
+        found = found.filter(kind=StockDoc.Kind.COUNT, outlet__in=allowed_outlets(user))
+    return found
 
 
 class DocList(StockPage, ListView):
@@ -244,7 +255,7 @@ class DocList(StockPage, ListView):
 
     def get_queryset(self):
         # ponytail: 100 catatan terakhir saja, tambah halaman kalau ada yang butuh lebih
-        return docs().filter(kind__in=self.kinds).order_by("-business_date", "-at")[:100]
+        return docs(self.request.user).filter(kind__in=self.kinds).order_by("-business_date", "-at")[:100]
 
 
 class DocCreate(StockPage, FormView):
@@ -271,21 +282,20 @@ class DocCreate(StockPage, FormView):
         return self.form_invalid(form)
 
 
-class DocDetail(StockPage, TemplateView):
+class DocDetail(ReportAccess, StockPage, TemplateView):
     template_name = "stock/catatan.html"
     TABS = {StockDoc.Kind.PURCHASE: "pembelian_list", StockDoc.Kind.COOK: "racik_list",
-            StockDoc.Kind.SEND: "kirim_list", StockDoc.Kind.RETURN: "kirim_list"}
+            StockDoc.Kind.SEND: "kirim_list", StockDoc.Kind.RETURN: "kirim_list", StockDoc.Kind.COUNT: "hitung_list"}
 
     def get_context_data(self, pk, **kwargs):
-        doc = get_object_or_404(docs(), pk=pk)
+        doc = get_object_or_404(docs(self.request.user), pk=pk)
         self.tab = self.TABS[doc.kind]
-        entries = doc.entries.exclude(kind__in=ledger.DERIVED).select_related("item__product", "item__outlet").defer(
-            "item__product__photo", "item__outlet__qris_image").order_by("pk")
-        return super().get_context_data(**{"doc": doc, "entries": entries, "form": PaidForm(doc=doc)} | kwargs)
+        lines = warehouse.item_lines(doc) if doc.kind == StockDoc.Kind.COUNT else None
+        return super().get_context_data(**{"doc": doc, "entries": doc.moves, "lines": lines, "form": PaidForm(doc=doc)} | kwargs)
 
     def post(self, request, pk):
         StockBook.lock()  # sebelum catatannya dibaca, supaya yang baru saja dibatalkan orang lain tidak ikut terbayar
-        doc = get_object_or_404(StockDoc, pk=pk)
+        doc = get_object_or_404(docs(request.user), pk=pk)
         if "cancel" in request.POST:
             try:
                 warehouse.cancel(doc, request.user)
@@ -360,3 +370,25 @@ class MoveCreate(DocCreate):
     def get_context_data(self, **kwargs):
         title = f"Kirim ke {self.outlet.name}" if self.kind == StockDoc.Kind.SEND else f"Retur dari {self.outlet.name}"
         return super().get_context_data(title=title, **kwargs)
+
+
+class CountList(ReportAccess, DocList):
+    template_name = "stock/hitung_list.html"
+    kinds = [StockDoc.Kind.COUNT]
+    tab = "hitung_list"
+
+    def get_context_data(self, **kwargs):
+        context = super().get_context_data(outlets=bottle_outlets(self.request.user), **kwargs)
+        context["rows"] = [(doc, warehouse.item_lines(doc)) for doc in context["object_list"]]
+        return context
+
+
+class CountCreate(ReportAccess, AtPlace, DocCreate):
+    template_name = "stock/kirim_form.html"
+    form_class = CountForm
+    tab = "hitung_list"
+
+    def get_context_data(self, **kwargs):
+        return super().get_context_data(
+            title=f"Hitung stok {self.place}", judul="Hasil hitung", kosong="Belum ada barang yang bisa dihitung.",
+            hint="Hitung saat tidak ada yang jualan. Isi 0 kalau habis, dan kosongkan yang tidak dihitung.", **kwargs)
```

**`backend/stock/urls.py`**: alamat hitung stok.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index 1975b64..ce9037f 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -27,5 +27,8 @@ urlpatterns = [
     path("kirim/", views.MoveList.as_view(), name="kirim_list"),
     path("kirim/baru/<uuid:pk>/", views.MoveCreate.as_view(), name="kirim_create"),
     path("retur/baru/<uuid:pk>/", views.MoveCreate.as_view(kind=Kind.RETURN), name="retur_create"),
+    path("hitung/", views.CountList.as_view(), name="hitung_list"),
+    path("hitung/baru/", views.CountCreate.as_view(), name="hitung_create"),
+    path("hitung/baru/<uuid:pk>/", views.CountCreate.as_view(), name="hitung_create"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/stock/templates/stock/hitung_list.html`**: daftar lokasi dan catatan terakhir.

```diff
diff --git a/backend/stock/templates/stock/hitung_list.html b/backend/stock/templates/stock/hitung_list.html
new file mode 100644
index 0000000..eed69bc
--- /dev/null
+++ b/backend/stock/templates/stock/hitung_list.html
@@ -0,0 +1,15 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Hitung stok</h2>
+<div class="overflow-auto"><table><thead><tr><th class="barang">Lokasi</th><th class="aksi"></th></tr></thead><tbody>
+{% if view.is_owner %}<tr><td class="barang">Gudang</td><td class="aksi"><a href="{% url 'hitung_create' %}" role="button">Hitung</a></td></tr>{% endif %}
+{% for o in outlets %}<tr><td class="barang">{{ o.name }}</td><td class="aksi"><a href="{% url 'hitung_create' o.pk %}" role="button">Hitung</a></td></tr>
+{% empty %}{% if not view.is_owner %}<tr><td colspan="2">Belum ada outlet yang ditugaskan. Minta owner menambahkan outlet di halaman Staf.</td></tr>{% endif %}{% endfor %}
+</tbody></table></div>
+<h4>Catatan terakhir</h4>
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="barang">Lokasi</th><th class="barang">Hasil</th></tr></thead><tbody>
+{% for d, lines in rows %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td class="barang">{{ d.outlet.name|default:"Gudang" }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
+<td class="barang">{% for l in lines %}{% if l.opening %}{{ l.name }}: stok awal {{ l.counted|rupiah }}<br>{% elif l.qty %}{{ l.name }}: {% if l.qty > 0 %}+{% endif %}{{ l.qty|rupiah }}<br>{% endif %}{% endfor %}{{ lines|length }} barang dihitung</td></tr>
+{% empty %}<tr><td colspan="3">Belum pernah dihitung.</td></tr>{% endfor %}
+</tbody></table></div>
+{% endblock %}
```

**`backend/stock/templates/stock/catatan.html`**: tabel Tercatat, Dihitung, Selisih.

```diff
diff --git a/backend/stock/templates/stock/catatan.html b/backend/stock/templates/stock/catatan.html
index 3330673..9d674ce 100644
--- a/backend/stock/templates/stock/catatan.html
+++ b/backend/stock/templates/stock/catatan.html
@@ -6,18 +6,22 @@
 {% if doc.kind == "PURCHASE" %}Total: <strong>{{ doc.nilai|rupiah }}</strong><br>{% endif %}
 {% if doc.product %}Menu: <strong>{{ doc.product.name }}</strong>, takaran untuk <strong>{{ doc.planned|rupiah }} botol</strong><br>
 Jadi: <strong>{{ doc.masuk|rupiah }} botol</strong><br>HPP per botol: <strong>{{ doc.bottle_cost|rupiah }}</strong><br>{% endif %}
-{% if doc.outlet %}Outlet: <strong>{{ doc.outlet.name }}</strong><br>{% endif %}
+{% if lines is not None %}Lokasi: <strong>{{ doc.outlet.name|default:"Gudang" }}</strong><br>{% elif doc.outlet %}Outlet: <strong>{{ doc.outlet.name }}</strong><br>{% endif %}
 {% if doc.supplier %}Beli di: <strong>{{ doc.supplier }}</strong><br>{% endif %}
 {% if doc.note %}Catatan: <strong>{{ doc.note }}</strong><br>{% endif %}
 Dicatat oleh {{ doc.actor.display_name }}, {{ doc.at|date:"d/m/Y H:i" }}
 </p>
-<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th><th class="angka">Jumlah</th><th class="angka">Nilai</th><th class="angka">Per satuan</th></tr></thead><tbody>
+{% if lines is not None %}<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th><th class="angka">Tercatat</th><th class="angka">Dihitung</th><th class="angka">Selisih</th>{% if view.is_owner %}<th class="angka">Nilai</th>{% endif %}</tr></thead><tbody>
+{% for l in lines %}<tr><td class="barang">{% if view.is_owner %}<a href="{% url 'bahan_stok' l.item.pk %}">{{ l.name }}</a>{% else %}{{ l.name }}{% endif %}{% if l.opening %} <mark class="info">Stok awal</mark>{% endif %}</td>
+<td class="angka">{{ l.recorded|rupiah }}</td><td class="angka">{{ l.counted|rupiah }}</td><td class="angka">{% if l.qty > 0 %}+{% endif %}{{ l.qty|rupiah }}</td>{% if view.is_owner %}<td class="angka">{% if l.value > 0 %}+{% endif %}{{ l.value|rupiah }}</td>{% endif %}</tr>{% endfor %}
+</tbody></table></div>
+{% else %}<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th><th class="angka">Jumlah</th><th class="angka">Nilai</th><th class="angka">Per satuan</th></tr></thead><tbody>
 {% for e in entries %}<tr><td class="barang"><a href="{% url 'bahan_stok' e.item_id %}">{{ e.item }}</a>{% if e.item.qty < 0 %} <mark class="bahaya">Stok minus</mark>{% endif %}</td>
 <td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty|rupiah }} {{ e.item.unit }}</td><td class="angka">{% if e.value > 0 %}+{% endif %}{{ e.value|rupiah }}</td><td class="angka">{{ e.price_label }}</td></tr>{% endfor %}
-</tbody></table></div>
+</tbody></table></div>{% endif %}
 {% if not doc.cancelled_at %}
 {% if doc.kind == "PURCHASE" %}<form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit" name="pay" value="1">Simpan pembayaran</button></form>{% endif %}
-<p><small>Salah catat? Batalkan, lalu catat ulang. Kalau barangnya sudah dipakai di catatan lain, catatan itu perlu dibatalkan dan dicatat ulang juga supaya HPP-nya ikut benar.</small></p>
+<p><small>{% if lines is not None %}Salah hitung? Batalkan, lalu hitung ulang.{% else %}Salah catat? Batalkan, lalu catat ulang. Kalau barangnya sudah dipakai di catatan lain, catatan itu perlu dibatalkan dan dicatat ulang juga supaya HPP-nya ikut benar.{% endif %}</small></p>
 <form method="post" onsubmit="return confirm('Batalkan catatan ini? Stoknya kembali seperti sebelum dicatat.')">{% csrf_token %}<button name="cancel" value="1" class="secondary">Batalkan catatan</button></form>
 {% endif %}
 {% endblock %}
```

**`backend/stock/templates/stock/bahan_stok.html`**: stok awal dari hitungan dibatalkan di catatannya.

```diff
diff --git a/backend/stock/templates/stock/bahan_stok.html b/backend/stock/templates/stock/bahan_stok.html
index 7c679d6..f4a4d1d 100644
--- a/backend/stock/templates/stock/bahan_stok.html
+++ b/backend/stock/templates/stock/bahan_stok.html
@@ -11,5 +11,5 @@
 <td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty|rupiah }}</td><td class="angka">{% if e.value > 0 %}+{% endif %}{{ e.value|rupiah }}</td><td>{{ e.actor.display_name|default:"-" }}</td></tr>
 {% empty %}<tr><td colspan="5">Belum ada gerakan stok.</td></tr>{% endfor %}
 </tbody></table></div>
-{% if opening %}<form method="post" onsubmit="return confirm('Batalkan stok awal {{ opening.qty|rupiah }} {{ item.unit }}? Setelah itu bisa diisi ulang.')">{% csrf_token %}<button name="cancel" value="1" class="secondary">Batalkan stok awal</button></form>{% endif %}
+{% if opening and not opening.doc_id %}<form method="post" onsubmit="return confirm('Batalkan stok awal {{ opening.qty|rupiah }} {{ item.unit }}? Setelah itu bisa diisi ulang.')">{% csrf_token %}<button name="cancel" value="1" class="secondary">Batalkan stok awal</button></form>{% endif %}
 {% endblock %}
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok menyala di halaman hitung.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index ac0a834..6d87a7e 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -3,7 +3,7 @@
 <a href="{% url 'home' %}"{% if bagian == "home" %} aria-current="page"{% endif %}>Beranda</a>
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
-<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur catatan" %} aria-current="page"{% endif %}>Stok</a>
+<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung catatan" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
```

**`backend/tests/test_stock_count.py`**: tujuh test.

```diff
diff --git a/backend/tests/test_stock_count.py b/backend/tests/test_stock_count.py
new file mode 100644
index 0000000..1bcc9bd
--- /dev/null
+++ b/backend/tests/test_stock_count.py
@@ -0,0 +1,149 @@
+"""Hitung stok di dashboard (docs/DESAIN-TEKNIS.md §7.6)."""
+import re
+import uuid
+
+import pytest
+from django.urls import reverse
+
+from catalog.models import Category, Product
+from core.models import Outlet
+from stock import ledger, warehouse
+from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry
+
+Kind = StockEntry.Kind
+
+
+@pytest.fixture
+def es(tctx):
+    return Product.objects.create(category=Category.objects.create(name="Minuman"), name="Es Kopi Susu", price=18_000)
+
+
+@pytest.fixture
+def latte(es):
+    return Product.objects.create(category=es.category, name="Latte", price=20_000)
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
+def isian(*isi, **lain):
+    """Isian form. `isi`: (menu atau bahan, jumlah)."""
+    return {"id": uuid.uuid4(), "note": ""} | {f"qty_{barang.pk.hex}": jumlah for barang, jumlah in isi} | lain
+
+
+def tabel(client, url):
+    """Isi tiap baris tabel terakhir di halaman."""
+    html = client.get(url).content.decode().split("<table>")[-1]
+    return [" ".join(re.sub("<[^>]+>", " ", tr).split()) for tr in re.findall(r"<tr>\s*<td.*?</tr>", html, re.S)]
+
+
+def isi(item):
+    item.refresh_from_db()
+    assert sum(item.entries.values_list("value", flat=True)) == item.value
+    return item.qty, item.value
+
+
+def test_manager_menghitung_stok_outletnya(manager_client, es, latte, botol, outlet):
+    ledger.receive(Item.bottle(latte, outlet).pk, Kind.SEND, 5, 50_000)
+    teh = Item.bottle(Product.objects.create(category=es.category, name="Teh", price=8_000), outlet)
+    ledger.receive(teh.pk, Kind.SEND, 7, 7_000)
+    Item.objects.create(name="Kopi bubuk")
+    assert "Kopi bubuk" not in manager_client.get(reverse("hitung_create", args=[outlet.pk])).content.decode()  # bahan hanya ada di gudang
+    r = manager_client.post(reverse("hitung_create", args=[outlet.pk]), isian((es, "18"), (latte, "6"), (teh.product, "7"), note="Tutup toko"))
+    doc = StockDoc.objects.get()
+    assert r.url == reverse("catatan", args=[doc.pk]) and (doc.kind, doc.outlet, doc.actor.display_name) == ("COUNT", outlet, "Sari")
+    assert isi(botol) == (18, 144_000) and isi(Item.bottle(latte, outlet)) == (6, 60_000) and isi(teh) == (7, 7_000)
+    assert tabel(manager_client, r.url) == ["Es Kopi Susu 20 18 -2", "Latte 5 6 +1", "Teh 7 7 0"]
+    halaman = manager_client.get(r.url).content.decode() + manager_client.get(reverse("hitung_list")).content.decode()
+    assert "16.000" not in halaman and "10.000" not in halaman and "Nilai" not in halaman and "Tutup toko" in halaman
+    assert tabel(manager_client, reverse("hitung_list"))[0].endswith("Gerobak Sudirman Es Kopi Susu: -2 Latte: +1 3 barang dihitung")
+    manager_client.post(r.url, {"cancel": 1})
+    assert isi(botol) == (20, 160_000) and "Dibatalkan" in tabel(manager_client, reverse("hitung_list"))[0]
+
+
+def test_owner_menghitung_gudang_termasuk_bahan(owner_client, es):
+    kopi, gudang = Item.objects.create(name="Kopi"), Item.bottle(es)
+    ledger.receive(kopi.pk, Kind.PURCHASE, 1000, 180_000)
+    ledger.receive(gudang.pk, Kind.COOK, 10, 80_000)
+    for nama, sisa in (("Gula sisa", 5), ("Vanila habis", 0)):  # yang nonaktif tetap bisa dihitung selama masih ada
+        Item.objects.create(name=nama, is_active=False, qty=sisa)
+    form = owner_client.get(reverse("hitung_create")).content.decode()
+    assert "Gula sisa" in form and "Vanila habis" not in form
+    r = owner_client.post(reverse("hitung_create"), isian((kopi, "950"), (es, "0")))
+    assert isi(kopi) == (950, 171_000) and isi(gudang) == (0, 0)
+    assert tabel(owner_client, r.url) == ["Es Kopi Susu 10 0 -10 -80.000", "Kopi 1.000 950 -50 -9.000"]
+    assert "Lokasi: <strong>Gudang</strong>" in owner_client.get(r.url).content.decode()
+
+
+@pytest.mark.parametrize("asal", ["gudang", "resep"])
+def test_hitungan_pertama_menjadi_stok_awal(owner_client, es, outlet, asal):
+    """12 botol terjual sebelum ada kiriman yang tercatat, lalu yang ada di outlet dihitung 30."""
+    if asal == "gudang":
+        ledger.receive(Item.bottle(es).pk, Kind.OPENING, 10, 80_000)
+    else:
+        susu = Item.objects.create(name="Susu", unit="ml")
+        ledger.receive(susu.pk, Kind.PURCHASE, 1000, 40_000)
+        RecipeLine.objects.create(recipe=Recipe.objects.create(product=es, yield_qty=2), item=susu, qty=400)
+    botol = Item.bottle(es, outlet)
+    ledger.issue(botol.pk, Kind.SALE, 12)
+    r = owner_client.post(reverse("hitung_create", args=[outlet.pk]), isian((es, "30")))
+    assert isi(botol) == (30, 240_000)
+    assert [(e.kind, e.qty, e.value, e.counted) for e in botol.entries.order_by("pk")] == [
+        ("SALE", -12, 0, None), ("OPENING", 42, 336_000, 30), ("COST_FIX", 0, -96_000, None)]
+    assert tabel(owner_client, r.url) == ["Es Kopi Susu Stok awal -12 30 +42 +336.000"]
+    assert "stok awal 30" in tabel(owner_client, reverse("hitung_list"))[0]
+    stok = reverse("bahan_stok", args=[botol.pk])  # stok awalnya milik catatan itu, jadi tidak dibatalkan sendirian
+    html = owner_client.get(stok).content.decode()
+    assert "Batalkan stok awal" not in html and "Simpan stok awal" not in html
+    owner_client.post(stok, {"cancel": 1})
+    assert isi(botol) == (30, 240_000)
+    owner_client.post(r.url, {"cancel": 1})
+    assert isi(botol) == (-12, 0) and botol.unit_cost is None
+
+
+def test_barang_yang_harganya_belum_diketahui_ditolak(owner_client, es, latte, botol, outlet):
+    kopi = Item.objects.create(name="Kopi")
+    for url, barang in ((reverse("hitung_create", args=[outlet.pk]), latte), (reverse("hitung_create"), kopi), (reverse("hitung_create"), latte)):
+        r = owner_client.post(url, isian((barang, "3")))
+        assert r.status_code == 200 and "Belum bisa dihitung, karena pembelian, racik, atau stok awalnya" in r.content.decode()
+    assert not StockDoc.objects.exists()
+    owner_client.post(reverse("hitung_create", args=[outlet.pk]), isian((latte, "0"), (es, "20")))  # memang tidak ada: tidak perlu harga
+    assert StockDoc.objects.get().entries.count() == 2 and Item.bottle(latte, outlet).unit_cost is None
+
+
+@pytest.mark.parametrize("jumlah, pesan", [("", "Isi hasil hitung minimal satu barang."), ("-1", "lebih besar dari atau sama dengan 0"),
+                                           ("1,5", "Isi dengan bilangan bulat"), ("100001", "lebih kecil dari atau sama dengan 100000")])
+def test_hitungan_salah_ditolak(manager_client, es, botol, outlet, jumlah, pesan):
+    r = manager_client.post(reverse("hitung_create", args=[outlet.pk]), isian((es, jumlah)))
+    assert r.status_code == 200 and pesan in r.content.decode()
+    assert isi(botol) == (20, 160_000) and not StockDoc.objects.exists()
+
+
+def test_simpan_tertekan_dua_kali(manager_client, es, botol, outlet):
+    alamat, data = reverse("hitung_create", args=[outlet.pk]), isian((es, "18"))
+    pertama = manager_client.post(alamat, data).url
+    ledger.issue(botol.pk, Kind.SALE, 1)  # terjual di antara dua tekanan
+    assert manager_client.post(alamat, data).url == pertama and isi(botol) == (17, 136_000)
+
+
+def test_manager_hanya_untuk_outletnya(manager_client, es, outlet):
+    lain, orang = Outlet.objects.create(code="TKO01", name="Toko Kemang"), manager_client.get(reverse("home")).wsgi_request.user
+    ledger.receive(Item.bottle(es, lain).pk, Kind.SEND, 5, 40_000)
+    assert manager_client.get(reverse("hitung_create")).status_code == 403
+    for r in (manager_client.get(reverse("hitung_create", args=[lain.pk])), manager_client.post(reverse("hitung_create", args=[lain.pk]), isian((es, "1")))):
+        assert r.status_code == 404
+    beli, hitung = StockDoc(kind="PURCHASE", business_date="2026-12-01", outlet=outlet), StockDoc(kind="COUNT", business_date="2026-12-01", outlet=lain, actor=orang)
+    gudang = StockDoc(kind="COUNT", business_date="2026-12-01")
+    beli.save()
+    for doc in (hitung, gudang):
+        warehouse.count(doc, [(Item.bottle(es, doc.outlet), 0, None)])
+    for doc in (beli, hitung, gudang):
+        alamat = reverse("catatan", args=[doc.pk])
+        assert manager_client.get(alamat).status_code == manager_client.post(alamat, {"cancel": 1}).status_code == 404
+        assert StockDoc.objects.get(pk=doc.pk).cancelled_at is None
+    assert tabel(manager_client, reverse("hitung_list")) == ["Belum pernah dihitung."]
```

**`backend/tests/test_stock_pages.py`**: nama tab.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 74381b3..8573c49 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -583,7 +583,7 @@ def test_manager_melihat_stok_outletnya_tanpa_harga_modal(manager_client, kopi,
     html = manager_client.get(reverse("botol_list")).content.decode()
     assert baris(manager_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Menipis 4"
     isi = html.split("<main")[1]
-    assert "Gerobak Sudirman" in isi and re.findall("<a [^>]*>([^<]+)</a>", isi) == ["Stok sekarang"]
+    assert "Gerobak Sudirman" in isi and re.findall("<a [^>]*>([^<]+)</a>", isi) == ["Stok sekarang", "Hitung stok"]
     for rahasia in ("Toko Kemang", "Gudang", "77", "66", "7.955", "18.000", "HPP", "Kopi Menipis", "Menu lama"):
         assert rahasia not in isi, rahasia
     assert html.split("<main")[0].count(">Stok</a>") == 2
```

**`backend/tests/test_dashboard_crud.py`**: halaman khusus owner ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index b0908cf..e40655e 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/catatan/{id}/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 1d474e1..e468f07 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -30,7 +30,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"),
+    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 967cee5..6759931 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -15,7 +15,7 @@ from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
-              "pembelian_list", "pembelian_create", "racik_list", "kirim_list"]
+              "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create"]
 
 
 @pytest.fixture
@@ -60,7 +60,7 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
     for name in ("botol", "resep", "racik_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404, name
-    for name in ("kirim_create", "retur_create", "minimum"):
+    for name in ("kirim_create", "retur_create", "minimum", "hitung_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["outlet"].pk])).status_code == 404, name
         assert "RAHASIA" not in client.get(reverse(name, args=[two_tenants["a"]["objects"]["outlet"].pk])).content.decode()
     assert "RAHASIA" not in client.get(reverse("resep", args=[two_tenants["a"]["objects"]["produk"].pk])).content.decode()
```

**`docs/DESAIN-TEKNIS.md`**: §4, §7.6, dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index b9993cd..4ffdc35 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -162,8 +162,8 @@ KaffePOS/
 | Tabel | Kolom utama | Kunci / index |
 |---|---|---|
 | `stock_item` | name, unit (g/ml/pcs), min_qty, is_active, product_id & outlet_id (hanya botol jadi; outlet NULL = gudang), qty, value (Rupiah), unit_cost (HPP per satuan, `decimal(18,6)`, NULL = belum diketahui) | index product_id, outlet_id |
-| `stock_stockentry` | item_id, doc_id (NULL untuk stok awal dan penjualan), sale_id (penjualan), at, business_date, kind, qty (+/−), value (+/−), ref, actor_id | unik (tenant, ref); index item_id, doc_id, sale_id |
-| `stock_stockdoc` | kind (PURCHASE/COOK/SEND/RETURN), business_date, at, actor_id, note, supplier, paid_on (NULL = belum dibayar), product_id, planned, outlet_id, cancelled_at | index (tenant, kind, business_date) |
+| `stock_stockentry` | item_id, doc_id (NULL untuk stok awal dan penjualan), sale_id (penjualan), at, business_date, kind, qty (+/−), value (+/−), counted (hanya hitung stok), ref, actor_id | unik (tenant, ref); index item_id, doc_id, sale_id |
+| `stock_stockdoc` | kind (PURCHASE/COOK/SEND/RETURN/COUNT), business_date, at, actor_id, note, supplier, paid_on (NULL = belum dibayar), product_id, planned, outlet_id, cancelled_at | index (tenant, kind, business_date) |
 | `stock_recipe` | product_id, yield_qty | unik product_id |
 | `stock_recipeline` | recipe_id, item_id, qty | unik (recipe_id, item_id) |
 | `stock_stockbook` | tenant_id (PK), version (naik setiap kali stok berubah) | — |
@@ -480,6 +480,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Catatan gudang** (`StockDoc`, kode: `stock/warehouse.py`) mengumpulkan beberapa entri dari satu kejadian. Racik, kirim, dan retur hanya memindahkan nilai: jumlah `value` entrinya selalu 0, di luar COST_FIX yang muncul kalau stok tujuannya sedang minus. Membatalkan catatan membatalkan semua entrinya.
 - **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
 - **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
+- **Hitung stok** (COUNT) menyamakan stok dengan hasil hitung fisik di satu lokasi. Bedanya ditulis dengan HPP saat itu, dan yang cocok ditulis dengan `qty` 0 sebagai tanda sudah dihitung. Barang yang `unit_cost`-nya belum diketahui dicatat sebagai stok awal (OPENING), bukan selisih, dengan HPP gudang atau perkiraan dari resepnya. Dengan begitu yang terlanjur terjual tetap menjadi biaya lewat COST_FIX.
 - Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
 - Form resep membawa isi resep saat dibuka (`seen`). Kalau resepnya sudah berubah sejak itu, simpanannya ditolak dan isi terbarunya ditampilkan, supaya dua tab tidak saling membuang bahan. Isian yang sama persis dengan yang tersimpan tetap dianggap berhasil.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
@@ -503,12 +504,13 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/transaksi/`, `/transaksi/<id>/` | Cari no struk, filter, hanya yang perlu ditinjau; detail transaksi; void oleh owner (§7.5) |
 | `/bahan/`, `/bahan/<id>/stok/` | Stok bahan, stok awal, dan riwayatnya (§7.6). Penjualan di riwayat botol diringkas per hari; hanya owner |
 | `/pembelian/`, `/pembelian/baru/` | Pembelian bahan dan menu yang dibeli jadi, termasuk yang belum dibayar; hanya owner |
-| `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner |
+| `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner. Manager hanya hitung stok di outletnya, tanpa nilai rupiah |
 | `/resep/`, `/resep/<id produk>/` | Takaran sekali racik dan perkiraan HPP per menu; perubahannya masuk audit log; hanya owner |
 | `/racik/`, `/racik/baru/<id produk>/` | Racik satu menu menurut resep, hasil yang jadi, dan HPP per botol; hanya owner |
 | `/botol/`, `/botol/<id produk>/` | Stok sekarang: bahan yang menipis atau minus, lalu botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner. Manager hanya melihat jumlah botol di outletnya, tanpa nilai rupiah |
 | `/botol/minimum/`, `/botol/minimum/<id outlet>/` | Stok minimum botol di gudang atau satu outlet; perubahannya masuk audit log; hanya owner |
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
+| `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
 - Laporan dihitung langsung dari tabel penjualan (GROUP BY `business_date`, outlet, staf, produk). Tabel ringkasan baru ditambah kalau laporan mulai lambat.
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Tercatat 20 @8.000, dihitung 18 | Stok 18 bernilai 144.000, selisih -2 |
| Tercatat 20, dihitung 20 | Stok tetap, dan tercatat sudah dihitung |
| Tercatat -2 tanpa HPP, dihitung 30, HPP gudang 8.000 | Stok awal 32, stok 30 bernilai 240.000, dan 16.000 masuk Koreksi HPP |
| Barang tanpa HPP di mana pun, dihitung 5 (salah) | Ditolak: `Belum bisa dihitung, karena pembelian, racik, atau stok awalnya di gudang belum dicatat.` |
| Hasil hitung -1, `1,5`, atau semuanya kosong (salah) | Ditolak dengan pesan |
| Manager membuka hitung stok gudang (salah) | 403. Outlet lain: 404 |
| Simpan tertekan dua kali | Satu catatan |

## Kriteria selesai

- [ ] Tujuh test baru lulus.
- [ ] Migration hanya menambah `counted` dan pilihan `kind`.
- [ ] Halaman yang dibuka manager tidak berisi angka rupiah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_count.py tests/test_stock_pages.py tests/test_stock.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `221 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
- `makemigrations --check` melaporkan perubahan.
