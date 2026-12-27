# T65: Owner mencatat racik dan mendapat HPP per botol

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: T64

## Tujuan

Owner memilih menu, mengisi takaran dan jumlah botol yang benar-benar jadi. Bahan berkurang menurut resep, botol di gudang bertambah, dan HPP per botolnya langsung terlihat.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/DESAIN-TEKNIS.md`: §7.6
- `backend/stock/warehouse.py`, `DocForm` di `backend/stock/forms.py`, dan `DocCreate` di `backend/stock/views.py`

## Boleh diubah

- `backend/stock/warehouse.py` (ubah)
- `backend/stock/forms.py` (ubah)
- `backend/stock/models.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/racik_list.html` (baru)
- `backend/stock/templates/stock/racik_form.html` (baru)
- `backend/stock/templates/stock/catatan.html` (ubah)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Bahan keluar = `half_up(takaran resep × planned, yield_qty)`, untuk setiap bahan.
- Seluruh nilai bahan yang keluar masuk ke `made` botol. Jumlah nilai semua entri satu racik selalu 0, di luar COST_FIX yang muncul kalau stok botolnya sedang minus.
- `planned` = takaran untuk berapa botol, awalnya sama dengan resep. `made` = botol yang benar-benar jadi, minimal 1, paling banyak dua kali `planned`.
- Ditolak kalau ada bahan yang HPP-nya belum diketahui. HPP botolnya akan terlalu kecil tanpa ada yang sadar.
- Stok bahan boleh minus, dan bertanda merah di form dan di catatannya.
- Mengubah resep tidak mengubah racik yang sudah dicatat.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T65-racik.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/warehouse.py`**: `cook`.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index 8827ef3..ad84983 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -1,8 +1,10 @@
 """Catatan gudang (desain §7.6). Satu catatan menulis beberapa entri buku stok sekaligus, dan dibatalkan sekaligus."""
 from django.utils import timezone
 
+from sales.totals import half_up
+
 from . import ledger
-from .models import StockBook, StockDoc, StockEntry
+from .models import Item, StockBook, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
 
@@ -18,6 +20,17 @@ def purchase(doc, lines):
         ledger.receive(item.pk, Kind.PURCHASE, qty, value, **_origin(doc))
 
 
+def cook(doc, recipe, made):
+    """Bahan berkurang menurut takaran untuk `doc.planned` botol. Biayanya dibagi ke `made` botol yang benar-benar jadi."""
+    doc.save(force_insert=True)
+    cost = 0
+    for line in recipe.lines.all():
+        qty = half_up(line.qty * doc.planned, recipe.yield_qty)
+        if qty:
+            cost -= ledger.issue(line.item_id, Kind.USE, qty, **_origin(doc)).value
+    ledger.receive(Item.bottle(doc.product).pk, Kind.COOK, made, cost, **_origin(doc))
+
+
 def cancel(doc, actor):
     """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan."""
     StockBook.lock()
```

**`backend/stock/forms.py`**: `CookForm`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 6a02a04..98b3422 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -23,7 +23,7 @@ def date_input():
 class RowsForm(forms.Form):
     """Daftar semua barang dengan isian di tiap barisnya. Baris yang dikosongkan berarti tidak dipakai, jadi tidak perlu
     tombol tambah baris dan satu barang tidak bisa terisi dua kali."""
-    empty = "Isi minimal satu baris."
+    empty = "Isi minimal satu baris."  # kosong = form ini tidak punya baris
 
     def __init__(self, *args, **kwargs):
         super().__init__(*args, **kwargs)
@@ -56,7 +56,7 @@ class RowsForm(forms.Form):
                 if values[name] is None and key not in self.errors:
                     self.add_error(key, "Isi juga yang ini, atau kosongkan semuanya.")
             self.filled.append((thing, values))
-        if not self.filled and not self.errors:
+        if self.empty and not self.filled and not self.errors:
             raise forms.ValidationError(self.empty)
 
 
@@ -122,6 +122,35 @@ class PurchaseForm(DocForm):
                                  for thing, row in self.filled])
 
 
+class CookForm(DocForm):
+    empty = ""
+    planned = NumberField(label="Takaran untuk berapa botol", min_value=1, max_value=MAX_BOTTLES,
+                          help_text="Bahan yang dipakai dihitung dari resep untuk jumlah ini.")
+    made = NumberField(label="Yang benar-benar jadi (botol)", min_value=1, max_value=MAX_BOTTLES,
+                       help_text="Hitung botolnya. Yang tumpah atau gagal tidak ikut, supaya HPP-nya benar.")
+    field_order = ["id", "business_date", "planned", "made", "note"]
+
+    def __init__(self, *args, recipe, **kwargs):
+        super().__init__(*args, **kwargs)
+        self.recipe = recipe
+        self.initial["planned"] = recipe.yield_qty
+
+    def clean(self):
+        super().clean()
+        planned, made = self.cleaned_data.get("planned"), self.cleaned_data.get("made")
+        if planned and made and made > 2 * planned:
+            self.add_error("made", "Lebih dari dua kali takarannya. Periksa lagi kedua angkanya.")
+        unknown = [line.item.name for line in self.recipe.lines.all() if line.item.unit_cost is None]
+        if unknown:
+            raise forms.ValidationError(f"Harga {', '.join(unknown)} belum diketahui, jadi HPP botolnya tidak bisa dihitung. "
+                                        "Isi stok awalnya atau catat pembeliannya dulu.")
+
+    def save(self, actor):
+        doc = self.doc(actor)
+        doc.kind, doc.product, doc.planned = StockDoc.Kind.COOK, self.recipe.product, self.cleaned_data["planned"]
+        warehouse.cook(doc, self.recipe, self.cleaned_data["made"])
+
+
 class PaidForm(forms.Form):
     paid_on = forms.DateField(label="Dibayar tanggal", required=False, widget=date_input(), help_text="Kosongkan kalau belum dibayar.")
 
```

**`backend/stock/models.py`**: `StockDoc.bottle_cost`.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index b5e2c6d..dfa8339 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -123,6 +123,11 @@ class StockDoc(TenantScoped):
     class Meta:
         indexes = [models.Index(fields=["tenant", "kind", "business_date"])]
 
+    @property
+    def bottle_cost(self):
+        """HPP per botol. Hanya untuk catatan dari views.docs(), yang membawa `masuk` dan `nilai`."""
+        return round(self.nilai / self.masuk)
+
 
 class StockEntry(TenantScoped):
     """Buku stok. Hanya ditambah, tidak pernah diubah. Stok = jumlah `qty`, nilai stok = jumlah `value`."""
```

**`backend/stock/views.py`**: `CookList` dan `CookCreate`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 1ccfb11..db3d80f 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -14,7 +14,7 @@ from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
 
 from . import ledger, warehouse
-from .forms import PaidForm, RecipeForm
+from .forms import CookForm, PaidForm, RecipeForm
 from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
@@ -23,7 +23,8 @@ Kind = StockEntry.Kind
 class StockPage(OwnerRequired):
     """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
     tab = "bahan_list"
-    tabs = [("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"), ("botol_list", "Botol")]
+    tabs = [("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"), ("racik_list", "Racik"),
+            ("botol_list", "Botol")]
 
 
 class ItemList(StockPage, ListView):
@@ -189,7 +190,7 @@ class DocCreate(StockPage, FormView):
 
 class DocDetail(StockPage, TemplateView):
     template_name = "stock/catatan.html"
-    TABS = {StockDoc.Kind.PURCHASE: "pembelian_list"}
+    TABS = {StockDoc.Kind.PURCHASE: "pembelian_list", StockDoc.Kind.COOK: "racik_list"}
 
     def get_context_data(self, pk, **kwargs):
         doc = get_object_or_404(docs(), pk=pk)
@@ -212,3 +213,35 @@ class DocDetail(StockPage, TemplateView):
                 record(AuditLog.Action.UPDATE, doc, f"Pembelian {doc.business_date:%d/%m/%Y} {doc.supplier}".strip() + f" — {form_changes(form)}",
                        actor=request.user)
         return redirect("catatan", pk=pk)
+
+
+def recipes():
+    """Resep menu yang aktif, bahannya urut nama."""
+    lines = Prefetch("lines", RecipeLine.objects.select_related("item").order_by("item__name"))
+    return Recipe.objects.filter(product__is_active=True).select_related("product").defer("product__photo").order_by(
+        "product__name").prefetch_related(lines)
+
+
+class CookList(DocList):
+    template_name = "stock/racik_list.html"
+    kinds = [StockDoc.Kind.COOK]
+    tab = "racik_list"
+
+    def get_context_data(self, **kwargs):
+        return super().get_context_data(recipes=recipes(), **kwargs)
+
+
+class CookCreate(DocCreate):
+    template_name = "stock/racik_form.html"
+    form_class = CookForm
+    tab = "racik_list"
+
+    @cached_property
+    def recipe(self):
+        return get_object_or_404(recipes(), product=self.kwargs["pk"])
+
+    def get_form_kwargs(self):
+        return super().get_form_kwargs() | {"recipe": self.recipe}
+
+    def get_context_data(self, **kwargs):
+        return super().get_context_data(recipe=self.recipe, **kwargs)
```

**`backend/stock/urls.py`**: alamat baru.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index c0626cc..d64b735 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -18,6 +18,8 @@ urlpatterns = [
     path("catatan/<uuid:pk>/", views.DocDetail.as_view(), name="catatan"),
     path("resep/", views.RecipeList.as_view(), name="resep_list"),
     path("resep/<uuid:pk>/", views.RecipeEdit.as_view(), name="resep"),
+    path("racik/", views.CookList.as_view(), name="racik_list"),
+    path("racik/baru/<uuid:pk>/", views.CookCreate.as_view(), name="racik_create"),
     path("botol/", views.BottleList.as_view(), name="botol_list"),
     path("botol/<uuid:pk>/", views.BottleOpen.as_view(), name="botol"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
```

**`backend/stock/templates/stock/racik_list.html`**: pilihan menu dan catatan racik.

```diff
diff --git a/backend/stock/templates/stock/racik_list.html b/backend/stock/templates/stock/racik_list.html
new file mode 100644
index 0000000..4db2c66
--- /dev/null
+++ b/backend/stock/templates/stock/racik_list.html
@@ -0,0 +1,12 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Racik</h2>
+{% if recipes %}<p>Racik apa hari ini?</p>
+<p class="pilihan">{% for r in recipes %}<a href="{% url 'racik_create' r.product_id %}" role="button">{{ r.product.name }}</a>{% endfor %}</p>
+{% else %}<p>Belum ada resep. Susun dulu di halaman <a href="{% url 'resep_list' %}">Resep</a>.</p>{% endif %}
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th>Menu</th><th class="angka">Takaran</th><th class="angka">Jadi</th><th class="angka">HPP per botol</th></tr></thead><tbody>
+{% for d in object_list %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td>{{ d.product.name }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
+<td class="angka">{{ d.planned|rupiah }}</td><td class="angka">{{ d.masuk|rupiah }}</td><td class="angka">{{ d.bottle_cost|rupiah }}</td></tr>
+{% empty %}<tr><td colspan="5">Belum ada racik yang dicatat.</td></tr>{% endfor %}
+</tbody></table></div>
+{% endblock %}
```

**`backend/stock/templates/stock/racik_form.html`**: form racik.

```diff
diff --git a/backend/stock/templates/stock/racik_form.html b/backend/stock/templates/stock/racik_form.html
new file mode 100644
index 0000000..a16a617
--- /dev/null
+++ b/backend/stock/templates/stock/racik_form.html
@@ -0,0 +1,9 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Racik {{ recipe.product.name }}</h2>
+<div class="overflow-auto"><table><thead><tr><th>Bahan</th><th class="angka">Untuk {{ recipe.yield_qty|rupiah }} botol</th><th class="angka">Stok sekarang</th></tr></thead><tbody>
+{% for b in recipe.lines.all %}<tr><td>{{ b.item.name }}</td><td class="angka">{{ b.qty|rupiah }} {{ b.item.unit }}</td><td class="angka">{% if b.item.qty < b.qty %}<mark class="bahaya">{{ b.item.qty|rupiah }} {{ b.item.unit }}</mark>{% else %}{{ b.item.qty|rupiah }} {{ b.item.unit }}{% endif %}</td></tr>{% endfor %}
+</tbody></table></div>
+<form method="post">{% csrf_token %}{% include "stock/_isian.html" %}
+<button type="submit">Simpan racik</button></form>
+{% endblock %}
```

**`backend/stock/templates/stock/catatan.html`**: hasil dan HPP per botol.

```diff
diff --git a/backend/stock/templates/stock/catatan.html b/backend/stock/templates/stock/catatan.html
index c7cd818..0626466 100644
--- a/backend/stock/templates/stock/catatan.html
+++ b/backend/stock/templates/stock/catatan.html
@@ -4,6 +4,8 @@
 {% if doc.cancelled_at %}<p><mark class="info">Dibatalkan {{ doc.cancelled_at|date:"d/m/Y H:i" }}</mark></p>{% endif %}
 <p>
 {% if doc.kind == "PURCHASE" %}Total: <strong>{{ doc.nilai|rupiah }}</strong><br>{% endif %}
+{% if doc.product %}Menu: <strong>{{ doc.product.name }}</strong>, takaran untuk <strong>{{ doc.planned|rupiah }} botol</strong><br>
+Jadi: <strong>{{ doc.masuk|rupiah }} botol</strong><br>HPP per botol: <strong>{{ doc.bottle_cost|rupiah }}</strong><br>{% endif %}
 {% if doc.supplier %}Beli di: <strong>{{ doc.supplier }}</strong><br>{% endif %}
 {% if doc.note %}Catatan: <strong>{{ doc.note }}</strong><br>{% endif %}
 Dicatat oleh {{ doc.actor.display_name }}, {{ doc.at|date:"d/m/Y H:i" }}
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: jarak tombol pilihan menu.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index 3830418..d3e6dc9 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -43,6 +43,7 @@
 
   .struk { max-width: 480px } .struk td { overflow-wrap: anywhere } .struk .total td { padding-top: 16px; font-size: 1.25rem; font-weight: 600 }
   .isian { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 0 12px } .isian > label { flex: 1 1 140px; min-width: 0; margin: 0 } .isian > label:has(> [type=search]) { flex-basis: 175px } .isian > label:has(> [type=checkbox]) { flex-wrap: nowrap; margin-bottom: 16px }
+  .pilihan { display: flex; flex-wrap: wrap; gap: 8px }
   .aksi { margin-bottom: 16px; white-space: nowrap } .aksi > * { margin: 0 }
 
   .overflow-auto { padding: 4px 8px }
```

**`backend/tests/test_stock_pages.py`**: test racik.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 9ca9ab2..b6ed02c 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -267,3 +267,70 @@ def test_pembelian_salah_ditolak(owner_client, kopi, isian, lain, pesan):
     r = owner_client.post(reverse("pembelian_create"), beli(*([(kopi, *isian)] if isian else []), **lain))
     assert r.status_code == 200 and pesan in r.content.decode() and 'class="errorlist' in r.content.decode()
     assert not StockDoc.objects.exists() and not kopi.entries.exists()
+
+
+def racik(planned, made, **lain):
+    return {"id": uuid.uuid4(), "business_date": timezone.localdate(), "planned": planned, "made": made} | lain
+
+
+@pytest.fixture
+def resep(owner_client, dapur, es):
+    """Resep es kopi susu dari rencana. Menghasilkan alamat form raciknya."""
+    owner_client.post(reverse("resep", args=[es.pk]), dapur | {"yield_qty": 20})
+    return reverse("racik_create", args=[es.pk])
+
+
+def test_racik_memindahkan_biaya_bahan_ke_botol(owner_client, resep, es):
+    html = owner_client.get(resep).content.decode()
+    assert 'name="planned" value="20"' in html and '<td class="angka">3.000 ml</td><td class="angka">12.000 ml</td>' in html
+    data = racik(20, 19, note="Pagi")
+    r = owner_client.post(resep, data)
+    owner_client.post(resep, data)  # tombol tertekan dua kali
+    doc, botol = StockDoc.objects.get(), Item.bottle(es)
+    assert r.url == reverse("catatan", args=[doc.pk]) and (botol.qty, botol.value) == (19, 159_100)
+    assert sum(doc.entries.values_list("value", flat=True)) == 0
+    assert dict(Item.ingredients.values_list("name", "qty")) == {"Kopi": 600, "Susu": 9000, "Gula": 4700, "Botol dan tutup": 180, "Label": 480}
+    isi = teks(owner_client, r.url)
+    assert "Menu: Es Kopi Susu , takaran untuk 20 botol Jadi: 19 botol HPP per botol: 8.374" in isi and "Es Kopi Susu (Gudang) +19 pcs +159.100 8.374 / pcs" in isi
+    assert baris(owner_client, "Es Kopi Susu", "racik_list").endswith("Es Kopi Susu 20 19 8.374")
+    owner_client.post(r.url, {"cancel": 1})
+    botol.refresh_from_db()
+    assert (botol.qty, botol.value, botol.unit_cost) == (0, 0, None)
+    assert dict(Item.ingredients.values_list("name", "value")) == {"Kopi": 180_000, "Susu": 216_000, "Gula": 85_000, "Botol dan tutup": 240_000, "Label": 100_000}
+    assert "Dibatalkan" in baris(owner_client, "Es Kopi Susu", "racik_list")
+
+
+def test_racik_separuh_takaran_dan_bahan_boleh_minus(owner_client, resep, es):
+    url = owner_client.post(resep, racik(10, 10)).url
+    assert "Kopi -200 g -36.000 180.000 / kg" in teks(owner_client, url)
+    url = owner_client.post(resep, racik(50, 50)).url  # butuh 1.000 g, tinggal 800 g
+    assert "Kopi Stok minus -1.000 g -180.000" in teks(owner_client, url)
+    botol = Item.bottle(es)
+    assert (botol.qty, botol.value) == (60, 60 * 7955)
+    assert Item.objects.get(name="Kopi").qty == -200 and '<mark class="bahaya">-200 g</mark>' in owner_client.get(resep).content.decode()
+
+
+def test_mengubah_resep_tidak_mengubah_racik_lama(owner_client, resep, dapur, es):
+    url = owner_client.post(resep, racik(20, 20)).url
+    sebelum = teks(owner_client, url)
+    owner_client.post(reverse("resep", args=[es.pk]), dapur | {"yield_qty": 40})
+    assert teks(owner_client, url) == sebelum
+
+
+@pytest.mark.parametrize("isian, pesan", [
+    (racik(20, 0), "lebih besar"), (racik(0, 1), "lebih besar"), (racik("", 1), "tidak boleh kosong"), (racik(20, "1,5"), "Isi dengan bilangan bulat"),
+    (racik(20, 41), "Lebih dari dua kali takarannya."), (racik(20, 20, business_date=timezone.localdate() + timedelta(1)), "paling lama 90 hari")])
+def test_racik_salah_ditolak(owner_client, resep, isian, pesan):
+    r = owner_client.post(resep, isian)
+    assert r.status_code == 200 and pesan in r.content.decode() and not StockDoc.objects.exists()
+
+
+def test_racik_ditolak_kalau_harga_bahan_belum_diketahui(owner_client, resep):
+    ledger.cancel(ledger.live_opening(Item.objects.get(name="Gula")))
+    r = owner_client.post(resep, racik(20, 20))
+    assert "Harga Gula belum diketahui" in r.content.decode() and not StockDoc.objects.exists()
+
+
+def test_menu_nonaktif_tidak_bisa_diracik(owner_client, resep):
+    Product.objects.update(is_active=False)
+    assert owner_client.get(resep).status_code == 404 and resep not in owner_client.get(reverse("racik_list")).content.decode()
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 651aafc..00896c8 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,8 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/", "/botol/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/catatan/{id}/"]
+                                  "/pembelian/", "/pembelian/baru/", "/catatan/{id}/",
+                                  "/racik/", "/racik/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
     manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index c879ed7..d79e8bf 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -30,7 +30,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"),
+    ("botol_list", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -68,7 +68,8 @@ def kolom_angka(html):
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
     ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}),
-    ("pembelian_list", {"Total"}), ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
+    ("pembelian_list", {"Total"}), ("racik_list", {"Takaran", "Jadi", "HPP per botol"}),
+    ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
     ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
 def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halaman, angka):
     kopi = Category.objects.create(name="Kopi", sort=1000)
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 528d69b..bea06f6 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -10,12 +10,12 @@ from core.models import AuditLog, Device, Outlet, Tenant, User, token_hash
 from core.pins import check_pin
 from core.tenancy import tenant_context
 from loyalty.models import Member, StampRule
-from stock.models import Item, StockDoc
+from stock.models import Item, Recipe, StockDoc
 from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "resep_list",
-              "pembelian_list", "pembelian_create"]
+              "pembelian_list", "pembelian_create", "racik_list"]
 
 
 @pytest.fixture
@@ -33,6 +33,7 @@ def two_tenants(db):
             staff = User.objects.create_user(username=f"{key}-kasir", tenant=tenant, display_name=f"{label} Kasir")
             staff.outlets.add(outlet)
             item = Item.objects.create(name=f"{label} Bahan")
+            Recipe.objects.create(product=product, yield_qty=1).lines.create(tenant=tenant, item=item, qty=1)
             device = Device.objects.create(outlet=outlet, name=f"{label} HP")
             member = Member.objects.create(code=f"{key.upper() * 8}", phone=f"+62811111111{len(made)}", username=f"{label} member",
                                            consent_at=timezone.now(), consent_version="x", stamp_balance=-1)
@@ -57,7 +58,7 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert client.get(detail).status_code == client.post(detail, {"card": 1}).status_code == 404
     stok = reverse("bahan_stok", args=[two_tenants["b"]["objects"]["bahan"].pk])
     assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
-    for name in ("botol", "resep"):
+    for name in ("botol", "resep", "racik_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404, name
     assert "RAHASIA" not in client.get(reverse("resep", args=[two_tenants["a"]["objects"]["produk"].pk])).content.decode()
 
```

**`docs/DESAIN-TEKNIS.md`**: §7.6 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index a0c63ff..edf96d6 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -476,7 +476,8 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Masuk saat stok minus**: seluruh stok dinilai ulang dengan harga yang baru datang. Bedanya ditulis sebagai entri COST_FIX (`qty` 0) dengan tanggal dan pencatat yang sama.
 - **Batal**: entri kebalikan dengan nilai yang sama. Lalu `qty`, `value`, dan `unit_cost` dihitung ulang dari semua entri yang masih berlaku, menurut urutannya, seolah-olah entri yang dibatalkan tidak pernah ada. Entri lama tidak diubah, jadi bedanya menjadi COST_FIX. Entri CANCEL dan COST_FIX sendiri tidak bisa dibatalkan. Karena itu nilai stok tidak pernah melebihi total harga barang masuk yang masih berlaku.
 - **Botol jadi** memakai tabel dan rumus yang sama dengan bahan, satu baris per menu dan lokasi. Karena itu HPP botol bisa berbeda di tiap lokasi.
-- **Catatan gudang** (`StockDoc`, kode: `stock/warehouse.py`) mengumpulkan beberapa entri dari satu kejadian. Racik, kirim, dan retur hanya memindahkan nilai: jumlah `value` entrinya selalu 0. Membatalkan catatan membatalkan semua entrinya.
+- **Catatan gudang** (`StockDoc`, kode: `stock/warehouse.py`) mengumpulkan beberapa entri dari satu kejadian. Racik, kirim, dan retur hanya memindahkan nilai: jumlah `value` entrinya selalu 0, di luar COST_FIX yang muncul kalau stok tujuannya sedang minus. Membatalkan catatan membatalkan semua entrinya.
+- **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
@@ -495,6 +496,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/pembelian/`, `/pembelian/baru/` | Pembelian bahan dan menu yang dibeli jadi, termasuk yang belum dibayar; hanya owner |
 | `/catatan/<id>/` | Isi satu catatan gudang, pembayaran pembelian, dan tombol batal; hanya owner |
 | `/resep/`, `/resep/<id produk>/` | Takaran sekali racik dan perkiraan HPP per menu; perubahannya masuk audit log; hanya owner |
+| `/racik/`, `/racik/baru/<id produk>/` | Racik satu menu menurut resep, hasil yang jadi, dan HPP per botol; hanya owner |
 | `/botol/`, `/botol/<id produk>/` | Stok botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Contoh rencana, takaran 20 botol, jadi 19 | 19 botol bernilai 159.100, HPP 8.374, kopi berkurang 400 g |
| Takaran 10 botol dari resep 20 botol | Kopi berkurang 200 g |
| Takaran 50 botol, kopi tinggal 800 g | Tersimpan, kopi `-200 g` bertanda merah |
| Racik dibatalkan | Semua bahan dan botol kembali seperti semula |
| Jadi 41 dari takaran 20 (salah) | Ditolak: `Lebih dari dua kali takarannya. Periksa lagi kedua angkanya.` |
| Harga gula belum diketahui (salah) | Ditolak: `Harga Gula belum diketahui, ...` |

## Kriteria selesai

- [ ] Jumlah nilai entri satu racik = 0.
- [ ] Tombol yang tertekan dua kali menghasilkan satu racik.
- [ ] Tidak ada migration.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `156 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
