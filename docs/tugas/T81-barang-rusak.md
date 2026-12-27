# T81: Barang rusak di gudang dan outlet

- Kotak: C
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: T80

## Tujuan

Botol yang tumpah, basi, atau pecah, dan bahan yang rusak, dicatat dengan alasannya. Kerugiannya terpisah dari selisih hitung stok.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `backend/stock/forms.py`: `PlaceForm`, `CountForm`
- `backend/stock/views.py`: `docs`, `CountList`, `CountCreate`

## Boleh diubah

- `backend/stock/warehouse.py` (ubah)
- `backend/stock/models.py` (ubah)
- `backend/stock/migrations/0006_barang_rusak.py` (baru)
- `backend/stock/forms.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/hitung_list.html` (ubah)
- `backend/stock/templates/stock/catatan.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_stock_count.py` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `warehouse.waste(doc, lines)`, `lines` berisi (barang, jumlah). Barang keluar dengan HPP sekarang, dan stok boleh menjadi minus.
- Alasan wajib diisi, paling panjang 200 huruf. Tanggalnya paling lama 90 hari yang lalu.
- Aksesnya sama dengan hitung stok: manager hanya di outletnya, gudang hanya owner.
- Tabnya bernama `Hitung dan rusak`, satu daftar untuk keduanya.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T81-barang-rusak.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/warehouse.py`**: `waste`.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index 27c3359..9afd6a4 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -62,6 +62,13 @@ def count(doc, lines):
             ledger.receive(item.pk, kind, -missing, ledger.worth_of(price, -missing), **extra)
 
 
+def waste(doc, lines):
+    """Barang yang rusak, tumpah, atau basi. `lines`: (barang, jumlah). Nilainya 0 kalau HPP-nya belum diketahui; biayanya menyusul lewat COST_FIX."""
+    doc.save(force_insert=True)
+    for item, qty in lines:
+        ledger.issue(item.pk, Kind.WASTE, qty, **_origin(doc))
+
+
 def item_lines(doc):
     """Isi catatan per barang, urut nama. `doc.moves` diisi views.docs()."""
     rows = {}
```

**`backend/stock/models.py`**: jenis `WASTE`.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index 1817b7e..8389b34 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -104,7 +104,7 @@ class Item(TenantScoped):
 
 
 class StockDoc(TenantScoped):
-    """Satu catatan gudang: pembelian, racik, kirim, retur, atau hitung stok. Barang dan nilainya ada di buku stok (`entries`).
+    """Satu catatan gudang: pembelian, racik, kirim, retur, hitung stok, atau barang rusak. Barang dan nilainya ada di buku stok (`entries`).
     Salah catat dibatalkan lewat warehouse.cancel(), tidak diubah dan tidak dihapus."""
 
     class Kind(models.TextChoices):  # sama dengan StockEntry.Kind untuk barang yang masuk
@@ -113,6 +113,7 @@ class StockDoc(TenantScoped):
         SEND = "SEND", "Kirim ke outlet"
         RETURN = "RETURN", "Retur ke gudang"
         COUNT = "COUNT", "Hitung stok"
+        WASTE = "WASTE", "Barang rusak"
 
     id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
     kind = models.CharField(max_length=10, choices=Kind.choices)
@@ -124,7 +125,7 @@ class StockDoc(TenantScoped):
     paid_on = models.DateField(null=True)  # pembelian: null = belum dibayar
     product = models.ForeignKey("catalog.Product", on_delete=models.PROTECT, null=True, related_name="+")  # racik
     planned = models.PositiveIntegerField(null=True)  # racik: takaran resepnya untuk berapa botol
-    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")  # kirim, retur, dan hitung stok (kosong = gudang)
+    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")  # kirim, retur, hitung stok, dan barang rusak (dua terakhir: kosong = gudang)
     cancelled_at = models.DateTimeField(null=True)
 
     class Meta:
@@ -148,6 +149,7 @@ class StockEntry(TenantScoped):
         RETURN = "RETURN", "Retur ke gudang"
         SALE = "SALE", "Penjualan"
         COUNT = "COUNT", "Hitung stok"
+        WASTE = "WASTE", "Barang rusak"
         CANCEL = "CANCEL", "Dibatalkan"
         COST_FIX = "COST_FIX", "Koreksi HPP"
 
```

**`backend/stock/migrations/0006_barang_rusak.py`**: dibuat oleh `makemigrations`. Hanya pilihan `kind`.

```diff
diff --git a/backend/stock/migrations/0006_barang_rusak.py b/backend/stock/migrations/0006_barang_rusak.py
new file mode 100644
index 0000000..6faf98f
--- /dev/null
+++ b/backend/stock/migrations/0006_barang_rusak.py
@@ -0,0 +1,21 @@
+from django.db import migrations, models
+
+
+class Migration(migrations.Migration):
+
+    dependencies = [
+        ('stock', '0005_hitung_stok'),
+    ]
+
+    operations = [
+        migrations.AlterField(
+            model_name='stockdoc',
+            name='kind',
+            field=models.CharField(choices=[('PURCHASE', 'Pembelian'), ('COOK', 'Racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('COUNT', 'Hitung stok'), ('WASTE', 'Barang rusak')], max_length=10),
+        ),
+        migrations.AlterField(
+            model_name='stockentry',
+            name='kind',
+            field=models.CharField(choices=[('OPENING', 'Stok awal'), ('PURCHASE', 'Pembelian'), ('USE', 'Dipakai racik'), ('COOK', 'Hasil racik'), ('SEND', 'Kirim ke outlet'), ('RETURN', 'Retur ke gudang'), ('SALE', 'Penjualan'), ('COUNT', 'Hitung stok'), ('WASTE', 'Barang rusak'), ('CANCEL', 'Dibatalkan'), ('COST_FIX', 'Koreksi HPP')], max_length=10),
+        ),
+    ]
```

**`backend/stock/forms.py`**: `WasteForm`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 558d1b5..08a98f5 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -283,6 +283,16 @@ class CountForm(PlaceForm):
         warehouse.count(doc, [(self.stored(thing), counted, guess) for thing, counted, guess in self.lines])
 
 
+class WasteForm(PlaceForm):
+    empty = "Isi jumlah minimal satu barang."
+    note = forms.CharField(label="Alasan", max_length=200, help_text="Misalnya tumpah, basi, atau botolnya pecah.")
+
+    def save(self, actor):
+        doc = self.doc(actor)
+        doc.kind, doc.outlet = StockDoc.Kind.WASTE, self.outlet
+        warehouse.waste(doc, [(self.stored(thing), row["qty"]) for thing, row in self.filled])
+
+
 class PaidForm(forms.Form):
     paid_on = forms.DateField(label="Dibayar tanggal", required=False, widget=date_input(), help_text="Kosongkan kalau belum dibayar.")
 
```

**`backend/stock/views.py`**: `PLACE_KINDS` dan `WasteCreate`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index c308b6c..d045c63 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -19,18 +19,21 @@ from reports.filters import allowed_outlets
 from reports.views import ReportAccess
 
 from . import ledger, warehouse
-from .forms import CookForm, CountForm, MinimumForm, MoveForm, PaidForm, RecipeForm
+from .forms import CookForm, CountForm, MinimumForm, MoveForm, PaidForm, RecipeForm, WasteForm
 from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry, stocked_menus
 
 Kind = StockEntry.Kind
 CANCEL_REFUSED = "Belum bisa dibatalkan, karena sisa stoknya menjadi terlalu besar untuk dihitung. Batalkan dulu catatan lain yang jumlah atau harganya salah."
 
 
+PLACE_KINDS = [StockDoc.Kind.COUNT, StockDoc.Kind.WASTE]  # catatan di satu lokasi, yang juga dibuat manager
+
+
 class StockPage(OwnerRequired):
     """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
     tab = "bahan_list"
     tabs = [("botol_list", "Stok sekarang"), ("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"),
-            ("racik_list", "Racik"), ("kirim_list", "Kirim"), ("hitung_list", "Hitung stok")]
+            ("racik_list", "Racik"), ("kirim_list", "Kirim"), ("hitung_list", "Hitung dan rusak")]
     manager_tabs = ["botol_list", "hitung_list"]
 
     @property
@@ -237,7 +240,7 @@ class RecipeEdit(StockPage, FormView):
 
 
 def docs(user):
-    """Catatan gudang yang boleh dilihat `user`. Manager hanya melihat hitung stok di outletnya, karena catatan lain berisi harga modal.
+    """Catatan gudang yang boleh dilihat `user`. Manager hanya melihat hitung stok dan barang rusak di outletnya, karena catatan lain berisi harga modal.
     `masuk` dan `nilai` = jumlah dan nilai barang yang masuk di catatan itu, `moves` = entrinya tanpa yang ditulis hitungan sendiri."""
     incoming = Q(entries__kind=F("kind"), entries__qty__gt=0)
     moves = StockEntry.objects.exclude(kind__in=ledger.DERIVED).select_related("item__product", "item__outlet").defer(
@@ -246,7 +249,7 @@ def docs(user):
         masuk=Sum("entries__qty", filter=incoming), nilai=Sum("entries__value", filter=incoming)).prefetch_related(
         Prefetch("entries", moves, to_attr="moves"))
     if user.role != User.Role.OWNER:
-        found = found.filter(kind=StockDoc.Kind.COUNT, outlet__in=allowed_outlets(user))
+        found = found.filter(kind__in=PLACE_KINDS, outlet__in=allowed_outlets(user))
     return found
 
 
@@ -285,12 +288,13 @@ class DocCreate(StockPage, FormView):
 class DocDetail(ReportAccess, StockPage, TemplateView):
     template_name = "stock/catatan.html"
     TABS = {StockDoc.Kind.PURCHASE: "pembelian_list", StockDoc.Kind.COOK: "racik_list",
-            StockDoc.Kind.SEND: "kirim_list", StockDoc.Kind.RETURN: "kirim_list", StockDoc.Kind.COUNT: "hitung_list"}
+            StockDoc.Kind.SEND: "kirim_list", StockDoc.Kind.RETURN: "kirim_list", StockDoc.Kind.COUNT: "hitung_list",
+            StockDoc.Kind.WASTE: "hitung_list"}
 
     def get_context_data(self, pk, **kwargs):
         doc = get_object_or_404(docs(self.request.user), pk=pk)
         self.tab = self.TABS[doc.kind]
-        lines = warehouse.item_lines(doc) if doc.kind == StockDoc.Kind.COUNT else None
+        lines = warehouse.item_lines(doc) if doc.kind in PLACE_KINDS else None
         return super().get_context_data(**{"doc": doc, "entries": doc.moves, "lines": lines, "form": PaidForm(doc=doc)} | kwargs)
 
     def post(self, request, pk):
@@ -374,7 +378,7 @@ class MoveCreate(DocCreate):
 
 class CountList(ReportAccess, DocList):
     template_name = "stock/hitung_list.html"
-    kinds = [StockDoc.Kind.COUNT]
+    kinds = PLACE_KINDS
     tab = "hitung_list"
 
     def get_context_data(self, **kwargs):
@@ -392,3 +396,12 @@ class CountCreate(ReportAccess, AtPlace, DocCreate):
         return super().get_context_data(
             title=f"Hitung stok {self.place}", judul="Hasil hitung", kosong="Belum ada barang yang bisa dihitung.",
             hint="Hitung saat tidak ada yang jualan. Isi 0 kalau habis, dan kosongkan yang tidak dihitung.", **kwargs)
+
+
+class WasteCreate(ReportAccess, AtPlace, DocCreate):
+    template_name = "stock/kirim_form.html"
+    form_class = WasteForm
+    tab = "hitung_list"
+
+    def get_context_data(self, **kwargs):
+        return super().get_context_data(title=f"Barang rusak {self.place}", kosong="Belum ada barang di sini.", **kwargs)
```

**`backend/stock/urls.py`**: alamat barang rusak.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index ce9037f..3888cbe 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -30,5 +30,7 @@ urlpatterns = [
     path("hitung/", views.CountList.as_view(), name="hitung_list"),
     path("hitung/baru/", views.CountCreate.as_view(), name="hitung_create"),
     path("hitung/baru/<uuid:pk>/", views.CountCreate.as_view(), name="hitung_create"),
+    path("rusak/baru/", views.WasteCreate.as_view(), name="rusak_create"),
+    path("rusak/baru/<uuid:pk>/", views.WasteCreate.as_view(), name="rusak_create"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/stock/templates/stock/hitung_list.html`**: tombol Rusak, dan jenis catatannya.

```diff
diff --git a/backend/stock/templates/stock/hitung_list.html b/backend/stock/templates/stock/hitung_list.html
index eed69bc..78a69b0 100644
--- a/backend/stock/templates/stock/hitung_list.html
+++ b/backend/stock/templates/stock/hitung_list.html
@@ -1,15 +1,15 @@
 {% extends "stock/base.html" %}{% load rupiah %}
 {% block isi %}
-<h2>Hitung stok</h2>
+<h2>Hitung stok dan barang rusak</h2>
 <div class="overflow-auto"><table><thead><tr><th class="barang">Lokasi</th><th class="aksi"></th></tr></thead><tbody>
-{% if view.is_owner %}<tr><td class="barang">Gudang</td><td class="aksi"><a href="{% url 'hitung_create' %}" role="button">Hitung</a></td></tr>{% endif %}
-{% for o in outlets %}<tr><td class="barang">{{ o.name }}</td><td class="aksi"><a href="{% url 'hitung_create' o.pk %}" role="button">Hitung</a></td></tr>
+{% if view.is_owner %}<tr><td class="barang">Gudang</td><td class="aksi"><a href="{% url 'hitung_create' %}" role="button">Hitung</a> <a href="{% url 'rusak_create' %}" role="button" class="secondary">Rusak</a></td></tr>{% endif %}
+{% for o in outlets %}<tr><td class="barang">{{ o.name }}</td><td class="aksi"><a href="{% url 'hitung_create' o.pk %}" role="button">Hitung</a> <a href="{% url 'rusak_create' o.pk %}" role="button" class="secondary">Rusak</a></td></tr>
 {% empty %}{% if not view.is_owner %}<tr><td colspan="2">Belum ada outlet yang ditugaskan. Minta owner menambahkan outlet di halaman Staf.</td></tr>{% endif %}{% endfor %}
 </tbody></table></div>
 <h4>Catatan terakhir</h4>
-<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="barang">Lokasi</th><th class="barang">Hasil</th></tr></thead><tbody>
-{% for d, lines in rows %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td class="barang">{{ d.outlet.name|default:"Gudang" }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
-<td class="barang">{% for l in lines %}{% if l.opening %}{{ l.name }}: stok awal {{ l.counted|rupiah }}<br>{% elif l.qty %}{{ l.name }}: {% if l.qty > 0 %}+{% endif %}{{ l.qty|rupiah }}<br>{% endif %}{% endfor %}{{ lines|length }} barang dihitung</td></tr>
-{% empty %}<tr><td colspan="3">Belum pernah dihitung.</td></tr>{% endfor %}
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th class="barang">Lokasi</th><th class="barang">Isi</th></tr></thead><tbody>
+{% for d, lines in rows %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a><br>{% if d.kind == "COUNT" %}Hitung{% else %}Rusak{% endif %}</td><td class="barang">{{ d.outlet.name|default:"Gudang" }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
+<td class="barang">{% for l in lines %}{% if l.opening %}{{ l.name }}: stok awal {{ l.counted|rupiah }}<br>{% elif l.qty %}{{ l.name }}: {% if l.qty > 0 %}+{% endif %}{{ l.qty|rupiah }}<br>{% endif %}{% endfor %}{% if d.kind == "COUNT" %}{{ lines|length }} barang dihitung{% else %}{{ d.note }}{% endif %}</td></tr>
+{% empty %}<tr><td colspan="3">Belum ada catatan.</td></tr>{% endfor %}
 </tbody></table></div>
 {% endblock %}
```

**`backend/stock/templates/stock/catatan.html`**: alasan dan jumlah untuk barang rusak.

```diff
diff --git a/backend/stock/templates/stock/catatan.html b/backend/stock/templates/stock/catatan.html
index 9d674ce..87c9525 100644
--- a/backend/stock/templates/stock/catatan.html
+++ b/backend/stock/templates/stock/catatan.html
@@ -8,12 +8,12 @@
 Jadi: <strong>{{ doc.masuk|rupiah }} botol</strong><br>HPP per botol: <strong>{{ doc.bottle_cost|rupiah }}</strong><br>{% endif %}
 {% if lines is not None %}Lokasi: <strong>{{ doc.outlet.name|default:"Gudang" }}</strong><br>{% elif doc.outlet %}Outlet: <strong>{{ doc.outlet.name }}</strong><br>{% endif %}
 {% if doc.supplier %}Beli di: <strong>{{ doc.supplier }}</strong><br>{% endif %}
-{% if doc.note %}Catatan: <strong>{{ doc.note }}</strong><br>{% endif %}
+{% if doc.note %}{% if doc.kind == "WASTE" %}Alasan{% else %}Catatan{% endif %}: <strong>{{ doc.note }}</strong><br>{% endif %}
 Dicatat oleh {{ doc.actor.display_name }}, {{ doc.at|date:"d/m/Y H:i" }}
 </p>
-{% if lines is not None %}<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th><th class="angka">Tercatat</th><th class="angka">Dihitung</th><th class="angka">Selisih</th>{% if view.is_owner %}<th class="angka">Nilai</th>{% endif %}</tr></thead><tbody>
+{% if lines is not None %}<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th>{% if doc.kind == "COUNT" %}<th class="angka">Tercatat</th><th class="angka">Dihitung</th>{% endif %}<th class="angka">{% if doc.kind == "COUNT" %}Selisih{% else %}Jumlah{% endif %}</th>{% if view.is_owner %}<th class="angka">Nilai</th>{% endif %}</tr></thead><tbody>
 {% for l in lines %}<tr><td class="barang">{% if view.is_owner %}<a href="{% url 'bahan_stok' l.item.pk %}">{{ l.name }}</a>{% else %}{{ l.name }}{% endif %}{% if l.opening %} <mark class="info">Stok awal</mark>{% endif %}</td>
-<td class="angka">{{ l.recorded|rupiah }}</td><td class="angka">{{ l.counted|rupiah }}</td><td class="angka">{% if l.qty > 0 %}+{% endif %}{{ l.qty|rupiah }}</td>{% if view.is_owner %}<td class="angka">{% if l.value > 0 %}+{% endif %}{{ l.value|rupiah }}</td>{% endif %}</tr>{% endfor %}
+{% if doc.kind == "COUNT" %}<td class="angka">{{ l.recorded|rupiah }}</td><td class="angka">{{ l.counted|rupiah }}</td>{% endif %}<td class="angka">{% if l.qty > 0 %}+{% endif %}{{ l.qty|rupiah }}</td>{% if view.is_owner %}<td class="angka">{% if l.value > 0 %}+{% endif %}{{ l.value|rupiah }}</td>{% endif %}</tr>{% endfor %}
 </tbody></table></div>
 {% else %}<div class="overflow-auto"><table><thead><tr><th class="barang">Barang</th><th class="angka">Jumlah</th><th class="angka">Nilai</th><th class="angka">Per satuan</th></tr></thead><tbody>
 {% for e in entries %}<tr><td class="barang"><a href="{% url 'bahan_stok' e.item_id %}">{{ e.item }}</a>{% if e.item.qty < 0 %} <mark class="bahaya">Stok minus</mark>{% endif %}</td>
@@ -21,7 +21,7 @@ Dicatat oleh {{ doc.actor.display_name }}, {{ doc.at|date:"d/m/Y H:i" }}
 </tbody></table></div>{% endif %}
 {% if not doc.cancelled_at %}
 {% if doc.kind == "PURCHASE" %}<form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit" name="pay" value="1">Simpan pembayaran</button></form>{% endif %}
-<p><small>{% if lines is not None %}Salah hitung? Batalkan, lalu hitung ulang.{% else %}Salah catat? Batalkan, lalu catat ulang. Kalau barangnya sudah dipakai di catatan lain, catatan itu perlu dibatalkan dan dicatat ulang juga supaya HPP-nya ikut benar.{% endif %}</small></p>
+<p><small>{% if doc.kind == "COUNT" %}Salah hitung? Batalkan, lalu hitung ulang.{% else %}Salah catat? Batalkan, lalu catat ulang.{% endif %}{% if lines is None %} Kalau barangnya sudah dipakai di catatan lain, catatan itu perlu dibatalkan dan dicatat ulang juga supaya HPP-nya ikut benar.{% endif %}</small></p>
 <form method="post" onsubmit="return confirm('Batalkan catatan ini? Stoknya kembali seperti sebelum dicatat.')">{% csrf_token %}<button name="cancel" value="1" class="secondary">Batalkan catatan</button></form>
 {% endif %}
 {% endblock %}
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Stok menyala di halaman barang rusak.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index 6d87a7e..646d206 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -3,7 +3,7 @@
 <a href="{% url 'home' %}"{% if bagian == "home" %} aria-current="page"{% endif %}>Beranda</a>
 <a href="{% url 'transaksi' %}"{% if bagian == "transaksi" %} aria-current="page"{% endif %}>Transaksi</a>
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
-<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung catatan" %} aria-current="page"{% endif %}>Stok</a>
+<a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
```

**`backend/tests/test_stock_count.py`**: empat test baru.

```diff
diff --git a/backend/tests/test_stock_count.py b/backend/tests/test_stock_count.py
index 1bcc9bd..c8039fc 100644
--- a/backend/tests/test_stock_count.py
+++ b/backend/tests/test_stock_count.py
@@ -1,9 +1,11 @@
-"""Hitung stok di dashboard (docs/DESAIN-TEKNIS.md §7.6)."""
+"""Hitung stok dan barang rusak di dashboard (docs/DESAIN-TEKNIS.md §7.6)."""
 import re
 import uuid
+from datetime import timedelta
 
 import pytest
 from django.urls import reverse
+from django.utils import timezone
 
 from catalog.models import Category, Product
 from core.models import Outlet
@@ -61,7 +63,7 @@ def test_manager_menghitung_stok_outletnya(manager_client, es, latte, botol, out
     assert tabel(manager_client, r.url) == ["Es Kopi Susu 20 18 -2", "Latte 5 6 +1", "Teh 7 7 0"]
     halaman = manager_client.get(r.url).content.decode() + manager_client.get(reverse("hitung_list")).content.decode()
     assert "16.000" not in halaman and "10.000" not in halaman and "Nilai" not in halaman and "Tutup toko" in halaman
-    assert tabel(manager_client, reverse("hitung_list"))[0].endswith("Gerobak Sudirman Es Kopi Susu: -2 Latte: +1 3 barang dihitung")
+    assert tabel(manager_client, reverse("hitung_list"))[0].endswith("Hitung Gerobak Sudirman Es Kopi Susu: -2 Latte: +1 3 barang dihitung")
     manager_client.post(r.url, {"cancel": 1})
     assert isi(botol) == (20, 160_000) and "Dibatalkan" in tabel(manager_client, reverse("hitung_list"))[0]
 
@@ -146,4 +148,44 @@ def test_manager_hanya_untuk_outletnya(manager_client, es, outlet):
         alamat = reverse("catatan", args=[doc.pk])
         assert manager_client.get(alamat).status_code == manager_client.post(alamat, {"cancel": 1}).status_code == 404
         assert StockDoc.objects.get(pk=doc.pk).cancelled_at is None
-    assert tabel(manager_client, reverse("hitung_list")) == ["Belum pernah dihitung."]
+    assert tabel(manager_client, reverse("hitung_list")) == ["Belum ada catatan."]
+
+
+def test_manager_mencatat_barang_rusak(manager_client, es, botol, outlet):
+    alamat = reverse("rusak_create", args=[outlet.pk])
+    data = isian((es, "3"), business_date=timezone.localdate() - timedelta(1), note="Tumpah")
+    r = manager_client.post(alamat, data)
+    doc = StockDoc.objects.get()
+    assert r.url == manager_client.post(alamat, data).url == reverse("catatan", args=[doc.pk])
+    assert (doc.kind, doc.outlet, doc.business_date) == ("WASTE", outlet, data["business_date"]) and isi(botol) == (17, 136_000)
+    assert doc.entries.get().kind == Kind.WASTE  # bukan selisih hitung stok, supaya kerugiannya terpisah di laporan
+    assert tabel(manager_client, r.url) == ["Es Kopi Susu -3"]
+    halaman = manager_client.get(r.url).content.decode()
+    assert "Alasan: <strong>Tumpah</strong>" in halaman and "24.000" not in halaman and "Nilai" not in halaman
+    assert tabel(manager_client, reverse("hitung_list"))[0].endswith("Rusak Gerobak Sudirman Es Kopi Susu: -3 Tumpah")
+    manager_client.post(r.url, {"cancel": 1})
+    assert isi(botol) == (20, 160_000)
+
+
+def test_owner_mencatat_barang_rusak_di_gudang(owner_client, es):
+    susu, gudang = Item.objects.create(name="Susu", unit="ml"), Item.bottle(es)
+    ledger.receive(susu.pk, Kind.PURCHASE, 1000, 18_000)
+    r = owner_client.post(reverse("rusak_create"), isian((susu, "250"), (es, "2"), business_date=timezone.localdate(), note="Basi"))
+    assert isi(susu) == (750, 13_500) and isi(gudang) == (-2, 0)  # botolnya belum pernah tercatat masuk
+    assert tabel(owner_client, r.url) == ["Es Kopi Susu -2 0", "Susu -250 -4.500"]
+    ledger.receive(gudang.pk, Kind.COOK, 10, 80_000)
+    assert isi(gudang) == (8, 64_000) and gudang.entries.get(kind=Kind.COST_FIX).value == -16_000
+
+
+@pytest.mark.parametrize("jumlah, lain, pesan", [("0", {}, "lebih besar dari atau sama dengan 1"), ("", {}, "Isi jumlah minimal satu barang."),
+                                                 ("1", {"note": " "}, "Bidang ini tidak boleh kosong"), ("1", {"business_date": "2020-01-01"}, "paling lama 90 hari")])
+def test_barang_rusak_salah_ditolak(manager_client, es, botol, outlet, jumlah, lain, pesan):
+    r = manager_client.post(reverse("rusak_create", args=[outlet.pk]), isian((es, jumlah), **{"business_date": timezone.localdate(), "note": "x"} | lain))
+    assert r.status_code == 200 and pesan in r.content.decode()
+    assert isi(botol) == (20, 160_000) and not StockDoc.objects.exists()
+
+
+def test_manager_tidak_mencatat_rusak_di_tempat_lain(manager_client):
+    lain = Outlet.objects.create(code="TKO01", name="Toko Kemang")
+    assert manager_client.get(reverse("rusak_create", args=[lain.pk])).status_code == 404
+    assert manager_client.get(reverse("rusak_create")).status_code == 403
```

**`backend/tests/test_stock_pages.py`**: nama tab.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 8573c49..6e78085 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -583,7 +583,7 @@ def test_manager_melihat_stok_outletnya_tanpa_harga_modal(manager_client, kopi,
     html = manager_client.get(reverse("botol_list")).content.decode()
     assert baris(manager_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Menipis 4"
     isi = html.split("<main")[1]
-    assert "Gerobak Sudirman" in isi and re.findall("<a [^>]*>([^<]+)</a>", isi) == ["Stok sekarang", "Hitung stok"]
+    assert "Gerobak Sudirman" in isi and re.findall("<a [^>]*>([^<]+)</a>", isi) == ["Stok sekarang", "Hitung dan rusak"]
     for rahasia in ("Toko Kemang", "Gudang", "77", "66", "7.955", "18.000", "HPP", "Kopi Menipis", "Menu lama"):
         assert rahasia not in isi, rahasia
     assert html.split("<main")[0].count(">Stok</a>") == 2
```

**`backend/tests/test_dashboard_crud.py`**: halaman khusus owner ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index e40655e..8212a89 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index e468f07..9f27db9 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -30,7 +30,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"),
+    ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 6759931..d8dfb74 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -15,7 +15,7 @@ from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
-              "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create"]
+              "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create"]
 
 
 @pytest.fixture
@@ -60,7 +60,7 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
     for name in ("botol", "resep", "racik_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404, name
-    for name in ("kirim_create", "retur_create", "minimum", "hitung_create"):
+    for name in ("kirim_create", "retur_create", "minimum", "hitung_create", "rusak_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["outlet"].pk])).status_code == 404, name
         assert "RAHASIA" not in client.get(reverse(name, args=[two_tenants["a"]["objects"]["outlet"].pk])).content.decode()
     assert "RAHASIA" not in client.get(reverse("resep", args=[two_tenants["a"]["objects"]["produk"].pk])).content.decode()
```

**`docs/DESAIN-TEKNIS.md`**: §4, §7.6, dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 4ffdc35..f43dfda 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -163,7 +163,7 @@ KaffePOS/
 |---|---|---|
 | `stock_item` | name, unit (g/ml/pcs), min_qty, is_active, product_id & outlet_id (hanya botol jadi; outlet NULL = gudang), qty, value (Rupiah), unit_cost (HPP per satuan, `decimal(18,6)`, NULL = belum diketahui) | index product_id, outlet_id |
 | `stock_stockentry` | item_id, doc_id (NULL untuk stok awal dan penjualan), sale_id (penjualan), at, business_date, kind, qty (+/−), value (+/−), counted (hanya hitung stok), ref, actor_id | unik (tenant, ref); index item_id, doc_id, sale_id |
-| `stock_stockdoc` | kind (PURCHASE/COOK/SEND/RETURN/COUNT), business_date, at, actor_id, note, supplier, paid_on (NULL = belum dibayar), product_id, planned, outlet_id, cancelled_at | index (tenant, kind, business_date) |
+| `stock_stockdoc` | kind (PURCHASE/COOK/SEND/RETURN/COUNT/WASTE), business_date, at, actor_id, note, supplier, paid_on (NULL = belum dibayar), product_id, planned, outlet_id, cancelled_at | index (tenant, kind, business_date) |
 | `stock_recipe` | product_id, yield_qty | unik product_id |
 | `stock_recipeline` | recipe_id, item_id, qty | unik (recipe_id, item_id) |
 | `stock_stockbook` | tenant_id (PK), version (naik setiap kali stok berubah) | — |
@@ -481,6 +481,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
 - **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
 - **Hitung stok** (COUNT) menyamakan stok dengan hasil hitung fisik di satu lokasi. Bedanya ditulis dengan HPP saat itu, dan yang cocok ditulis dengan `qty` 0 sebagai tanda sudah dihitung. Barang yang `unit_cost`-nya belum diketahui dicatat sebagai stok awal (OPENING), bukan selisih, dengan HPP gudang atau perkiraan dari resepnya. Dengan begitu yang terlanjur terjual tetap menjadi biaya lewat COST_FIX.
+- **Barang rusak** (WASTE) mengurangi stok di satu lokasi dan wajib berisi alasan. Melebihi stok boleh, seperti penjualan.
 - Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
 - Form resep membawa isi resep saat dibuka (`seen`). Kalau resepnya sudah berubah sejak itu, simpanannya ditolak dan isi terbarunya ditampilkan, supaya dua tab tidak saling membuang bahan. Isian yang sama persis dengan yang tersimpan tetap dianggap berhasil.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
@@ -504,13 +505,14 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/transaksi/`, `/transaksi/<id>/` | Cari no struk, filter, hanya yang perlu ditinjau; detail transaksi; void oleh owner (§7.5) |
 | `/bahan/`, `/bahan/<id>/stok/` | Stok bahan, stok awal, dan riwayatnya (§7.6). Penjualan di riwayat botol diringkas per hari; hanya owner |
 | `/pembelian/`, `/pembelian/baru/` | Pembelian bahan dan menu yang dibeli jadi, termasuk yang belum dibayar; hanya owner |
-| `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner. Manager hanya hitung stok di outletnya, tanpa nilai rupiah |
+| `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner. Manager hanya hitung stok dan barang rusak di outletnya, tanpa nilai rupiah |
 | `/resep/`, `/resep/<id produk>/` | Takaran sekali racik dan perkiraan HPP per menu; perubahannya masuk audit log; hanya owner |
 | `/racik/`, `/racik/baru/<id produk>/` | Racik satu menu menurut resep, hasil yang jadi, dan HPP per botol; hanya owner |
 | `/botol/`, `/botol/<id produk>/` | Stok sekarang: bahan yang menipis atau minus, lalu botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner. Manager hanya melihat jumlah botol di outletnya, tanpa nilai rupiah |
 | `/botol/minimum/`, `/botol/minimum/<id outlet>/` | Stok minimum botol di gudang atau satu outlet; perubahannya masuk audit log; hanya owner |
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
+| `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
 - Laporan dihitung langsung dari tabel penjualan (GROUP BY `business_date`, outlet, staf, produk). Tabel ringkasan baru ditambah kalau laporan mulai lambat.
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| 20 botol @8.000, rusak 3, alasan `Tumpah` | Stok 17 bernilai 136.000 |
| Catatan itu dibatalkan | Stok kembali 20 bernilai 160.000 |
| Susu 250 ml basi di gudang | Stok susu berkurang 250 ml sesuai HPP-nya |
| Botol gudang yang belum pernah tercatat masuk, rusak 2 | Stok -2 bernilai 0, dan biayanya menyusul saat raciknya dicatat |
| Tanpa alasan, jumlah 0, atau tanpa jumlah (salah) | Ditolak dengan pesan |
| Manager mencatat di gudang (salah) | 403. Outlet lain: 404 |

## Kriteria selesai

- [ ] Empat test baru lulus.
- [ ] Migration hanya mengubah pilihan `kind`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_count.py tests/test_stock_pages.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `206 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
- `makemigrations --check` melaporkan perubahan.
