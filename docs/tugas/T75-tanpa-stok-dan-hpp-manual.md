# T75: Owner mematikan stok satu menu dan mengisi HPP manual

- Kotak: B
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: -

## Tujuan

Tidak semua menu dihitung botolnya. Owner bisa mematikan `Pakai stok` di satu produk, mengisi HPP manualnya, dan mengisi tambahan HPP di opsi modifier. Kartu berikutnya memakai ketiganya saat penjualan diterima.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `backend/catalog/models.py` dan `backend/dashboard/urls.py`: pola `crud()`
- `backend/stock/views.py`: `BottleList`, `RecipeList`

## Boleh diubah

- `backend/catalog/models.py` (ubah)
- `backend/catalog/migrations/0003_tanpa_stok_dan_hpp_manual.py` (baru)
- `backend/dashboard/urls.py` (ubah)
- `backend/stock/models.py` (ubah)
- `backend/stock/forms.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/templates/stock/botol_list.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `Product.track_stock`: bawaannya menyala, jadi menu lama tidak berubah.
- `Product.cost` hanya dipakai untuk menu tanpa stok. `ModifierOption.cost` berlaku untuk semua menu. Kosong berarti belum diisi.
- `stocked_menus(also=())`: menu aktif yang pakai stok, urut nama. `also` berisi ID menu yang tetap ikut, dipakai untuk botol yang masih tersisa.
- Botol yang sudah ada saat `Pakai stok` dimatikan tetap terlihat, bisa dikirim, dan bisa diretur sampai habis.
- HPP tidak pernah ikut di snapshot yang dikirim ke HP kasir. Mengubahnya boleh menaikkan `master_version`, seperti perubahan produk lain.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T75-tanpa-stok-dan-hpp-manual.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/catalog/models.py`**: `Product.track_stock`, `Product.cost`, dan `ModifierOption.cost`.

```diff
diff --git a/backend/catalog/models.py b/backend/catalog/models.py
index eb333d5..6bbb70a 100644
--- a/backend/catalog/models.py
+++ b/backend/catalog/models.py
@@ -38,6 +38,8 @@ class ModifierOption(TenantScoped):
     group = models.ForeignKey(ModifierGroup, on_delete=models.CASCADE, related_name="options", verbose_name="Grup")
     name = models.CharField("Nama", max_length=40)
     price_delta = models.PositiveIntegerField("Tambahan harga", default=0)
+    cost = models.PositiveIntegerField("Tambahan HPP", null=True, blank=True,
+                                       help_text="Modal tambahan tiap pilihan ini, misalnya 1 shot kopi. Boleh dikosongkan.")
     sort = models.PositiveSmallIntegerField("Urutan", default=0)
     is_active = models.BooleanField("Aktif", default=True)
 
@@ -56,6 +58,9 @@ class Product(TenantScoped):
     photo = models.BinaryField("Foto", null=True, blank=True, editable=True)
     photo_hash = models.CharField(max_length=16, blank=True, editable=False)  # penanda bagi HP: foto berubah atau tidak
     earns_stamp = models.BooleanField("Dapat stamp", default=True)
+    track_stock = models.BooleanField("Pakai stok", default=True, help_text="Matikan untuk menu yang tidak dihitung botolnya.")
+    cost = models.PositiveIntegerField("HPP manual", null=True, blank=True,
+                                       help_text="Hanya untuk menu yang tidak pakai stok. HPP menu lain dihitung dari racik atau pembelian.")
     modifier_groups = models.ManyToManyField(ModifierGroup, blank=True, related_name="+", verbose_name="Grup modifier")
     available_outlets = models.ManyToManyField(
         "core.Outlet", blank=True, related_name="+", verbose_name="Tersedia di outlet",
```

**`backend/catalog/migrations/0003_tanpa_stok_dan_hpp_manual.py`**: dibuat oleh `makemigrations`. Tiga `AddField`.

```diff
diff --git a/backend/catalog/migrations/0003_tanpa_stok_dan_hpp_manual.py b/backend/catalog/migrations/0003_tanpa_stok_dan_hpp_manual.py
new file mode 100644
index 0000000..e8ffe04
--- /dev/null
+++ b/backend/catalog/migrations/0003_tanpa_stok_dan_hpp_manual.py
@@ -0,0 +1,26 @@
+from django.db import migrations, models
+
+
+class Migration(migrations.Migration):
+
+    dependencies = [
+        ('catalog', '0002_foto_produk'),
+    ]
+
+    operations = [
+        migrations.AddField(
+            model_name='modifieroption',
+            name='cost',
+            field=models.PositiveIntegerField(blank=True, help_text='Modal tambahan tiap pilihan ini, misalnya 1 shot kopi. Boleh dikosongkan.', null=True, verbose_name='Tambahan HPP'),
+        ),
+        migrations.AddField(
+            model_name='product',
+            name='cost',
+            field=models.PositiveIntegerField(blank=True, help_text='Hanya untuk menu yang tidak pakai stok. HPP menu lain dihitung dari racik atau pembelian.', null=True, verbose_name='HPP manual'),
+        ),
+        migrations.AddField(
+            model_name='product',
+            name='track_stock',
+            field=models.BooleanField(default=True, help_text='Matikan untuk menu yang tidak dihitung botolnya.', verbose_name='Pakai stok'),
+        ),
+    ]
```

**`backend/dashboard/urls.py`**: isian baru di form Produk dan Opsi modifier.

```diff
diff --git a/backend/dashboard/urls.py b/backend/dashboard/urls.py
index b65b43e..0a42d7e 100644
--- a/backend/dashboard/urls.py
+++ b/backend/dashboard/urls.py
@@ -16,10 +16,10 @@ urlpatterns = [
     *crud(Category, ["name", "sort", "is_active"], ["name", "sort", "is_active"], "kategori", "Kategori"),
     *crud(ModifierGroup, ["name", "required", "multi", "sort"], ["name", "required", "multi"],
           "modifier", "Grup Modifier"),
-    *crud(ModifierOption, ["group", "name", "price_delta", "sort", "is_active"],
+    *crud(ModifierOption, ["group", "name", "price_delta", "cost", "sort", "is_active"],
           ["group", "name", "price_delta", "is_active"], "opsi", "Opsi Modifier"),
-    *crud(Product, ["category", "name", "price", "photo", "earns_stamp", "modifier_groups", "available_outlets",
-                    "sort", "is_active"], ["name", "category", "price", "is_active"], "produk", "Produk",
+    *crud(Product, ["category", "name", "price", "photo", "earns_stamp", "track_stock", "cost", "modifier_groups",
+                    "available_outlets", "sort", "is_active"], ["name", "category", "price", "is_active"], "produk", "Produk",
           form_cls=ProductForm),
     *crud(User, None, ["display_name", "username", "role", "is_active"], "staf", "Staf",
           manager="in_tenant", form_cls=StaffForm),
```

**`backend/stock/models.py`**: `stocked_menus`, satu-satunya daftar menu yang pakai stok.

```diff
diff --git a/backend/stock/models.py b/backend/stock/models.py
index dfa8339..fbb2344 100644
--- a/backend/stock/models.py
+++ b/backend/stock/models.py
@@ -7,10 +7,16 @@ from django.core.exceptions import ValidationError
 from django.db import models
 from django.utils import timezone
 
+from catalog.models import Product
 from core.audit import rupiah
 from core.tenancy import TenantManager, TenantScoped, current_tenant_id
 
 
+def stocked_menus(also=()):
+    """Menu aktif yang pakai stok, urut nama. `also`: ID menu yang tetap ikut walaupun nonaktif atau tidak pakai stok lagi."""
+    return Product.objects.filter(models.Q(is_active=True, track_stock=True) | models.Q(pk__in=also)).defer("photo").order_by("name")
+
+
 class StockBook(models.Model):
     """Satu baris per usaha, dikunci paling awal oleh setiap perubahan stok. Racik dan kirim mengubah beberapa barang
     sekaligus; dengan satu kunci, dua perubahan selalu bergantian dan tidak pernah saling menunggu (deadlock)."""
```

**`backend/stock/forms.py`**: form pembelian dan kirim memakai `stocked_menus`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 36d1594..95caf6a 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -4,7 +4,6 @@ import uuid
 from datetime import timedelta
 
 from django import forms
-from django.db.models import Q
 from django.utils import timezone
 
 from catalog.models import Product
@@ -12,7 +11,7 @@ from core.audit import rupiah
 from dashboard.forms import NumberField
 
 from . import warehouse
-from .models import Item, StockDoc
+from .models import Item, StockDoc, stocked_menus
 
 MAX_BOTTLES = 10**5
 MAX_BACKDATE = 90  # hari
@@ -139,7 +138,7 @@ class PurchaseForm(DocForm):
 
     def __init__(self, *args, **kwargs):
         super().__init__(*args, **kwargs)
-        menus = Product.objects.filter(is_active=True, recipe=None).defer("photo").order_by("name")  # dibeli jadi, tanpa racik
+        menus = stocked_menus().filter(recipe=None)  # dibeli jadi, tanpa racik
         for thing in [*Item.ingredients.filter(is_active=True), *menus]:
             unit = getattr(thing, "unit", Item.Unit.PCS)
             self.add_row(thing, f"{thing} ({unit})" if isinstance(thing, Item) else f"{thing} (menu, {unit})",
@@ -192,10 +191,8 @@ class MoveForm(DocForm):
         self.kind, self.outlet = kind, outlet
         source = None if kind == StockDoc.Kind.SEND else outlet  # None = gudang
         self.stock = {item.product_id: item for item in Item.objects.exclude(product=None).filter(outlet=source)}
-        shown = Q(pk__in=[pk for pk, item in self.stock.items() if item.qty])
-        if source is None:
-            shown |= Q(is_active=True)
-        for menu in Product.objects.filter(shown).defer("photo").order_by("name"):
+        left = [pk for pk, item in self.stock.items() if item.qty]
+        for menu in stocked_menus(also=left) if source is None else Product.objects.filter(pk__in=left).defer("photo").order_by("name"):
             item = self.stock.get(menu.pk)
             self.add_row(menu, f"{menu} (stok {rupiah(item.qty if item else 0)})", qty=NumberField(label="Jumlah", min_value=1, max_value=MAX_BOTTLES))
 
```

**`backend/stock/views.py`**: daftar botol, resep, dan racik memakai `stocked_menus`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index f4ac380..229095e 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -17,7 +17,7 @@ from dashboard.views import OwnerRequired
 
 from . import ledger, warehouse
 from .forms import CookForm, MoveForm, PaidForm, RecipeForm
-from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry
+from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry, stocked_menus
 
 Kind = StockEntry.Kind
 CANCEL_REFUSED = "Belum bisa dibatalkan, karena sisa stoknya menjadi terlalu besar untuk dihitung. Batalkan dulu catatan lain yang jumlah atau harganya salah."
@@ -48,7 +48,7 @@ class BottleList(StockPage, TemplateView):
 
     def get_context_data(self, **kwargs):
         items, outlets = {(i.product_id, i.outlet_id): i for i in Item.objects.exclude(product=None)}, bottle_outlets()
-        menus = Product.objects.filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("product"))).defer("photo").order_by("name")
+        menus = stocked_menus(also=Item.objects.exclude(qty=0).values("product"))
         rows = [(m, items.get((m.pk, None)), [items.get((m.pk, o.pk)) for o in outlets]) for m in menus]
         return super().get_context_data(outlets=outlets, rows=rows, **kwargs)
 
@@ -111,8 +111,7 @@ class RecipeList(StockPage, ListView):
     tab = "resep_list"
 
     def get_queryset(self):
-        return Product.objects.filter(is_active=True).defer("photo").order_by("name").select_related("recipe").prefetch_related(
-            Prefetch("recipe__lines", RecipeLine.objects.select_related("item")))
+        return stocked_menus().select_related("recipe").prefetch_related(Prefetch("recipe__lines", RecipeLine.objects.select_related("item")))
 
     @staticmethod
     def figures(menu):
@@ -244,9 +243,9 @@ class DocDetail(StockPage, TemplateView):
 
 
 def recipes():
-    """Resep menu yang aktif, bahannya urut nama."""
+    """Resep menu yang bisa diracik, bahannya urut nama."""
     lines = Prefetch("lines", RecipeLine.objects.select_related("item").order_by("item__name"))
-    return Recipe.objects.filter(product__is_active=True).select_related("product").defer("product__photo").order_by(
+    return Recipe.objects.filter(product__in=stocked_menus()).select_related("product").defer("product__photo").order_by(
         "product__name").prefetch_related(lines)
 
 
```

**`backend/stock/templates/stock/botol_list.html`**: tanda `Tanpa stok`.

```diff
diff --git a/backend/stock/templates/stock/botol_list.html b/backend/stock/templates/stock/botol_list.html
index d88667e..2c71c7b 100644
--- a/backend/stock/templates/stock/botol_list.html
+++ b/backend/stock/templates/stock/botol_list.html
@@ -3,7 +3,7 @@
 <h2>Stok botol</h2>
 <p><small>Buka menunya untuk mengisi stok awal di gudang, atau angka di outlet untuk melihat riwayatnya.</small></p>
 <div class="overflow-auto"><table><thead><tr><th class="barang">Menu</th><th class="angka">Gudang</th>{% for o in outlets %}<th class="angka">{{ o.name }}</th>{% endfor %}<th class="angka">HPP di gudang</th><th class="angka">Harga jual</th></tr></thead><tbody>
-{% for menu, gudang, lokasi in rows %}<tr><td class="barang"><a href="{% url 'botol' menu.pk %}">{{ menu.name }}</a>{% if not menu.is_active %} <mark class="info">Nonaktif</mark>{% endif %}{% if gudang.qty < 0 %} <mark class="bahaya">Minus</mark>{% endif %}</td>
+{% for menu, gudang, lokasi in rows %}<tr><td class="barang"><a href="{% url 'botol' menu.pk %}">{{ menu.name }}</a>{% if not menu.is_active %} <mark class="info">Nonaktif</mark>{% elif not menu.track_stock %} <mark class="info">Tanpa stok</mark>{% endif %}{% if gudang.qty < 0 %} <mark class="bahaya">Minus</mark>{% endif %}</td>
 <td class="angka">{% if gudang.qty < 0 %}<mark class="bahaya">{{ gudang.qty|rupiah }}</mark>{% else %}{{ gudang.qty|default:0|rupiah }}{% endif %}</td>
 {% for i in lokasi %}<td class="angka">{% if i %}<a href="{% url 'bahan_stok' i.pk %}">{% if i.qty < 0 %}<mark class="bahaya">{{ i.qty|rupiah }}</mark>{% else %}{{ i.qty|rupiah }}{% endif %}</a>{% else %}0{% endif %}</td>{% endfor %}
 <td class="angka">{{ gudang.cost_label|default:"-" }}</td><td class="angka">{{ menu.price|rupiah }}</td></tr>
```

**`backend/tests/test_stock_pages.py`**: dua test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 1492187..36e8cc1 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -7,7 +7,7 @@ import pytest
 from django.urls import reverse
 from django.utils import timezone
 
-from catalog.models import Category, Product
+from catalog.models import Category, ModifierGroup, ModifierOption, Product
 from core.models import AuditLog, Outlet
 from stock import ledger
 from stock.models import Item, Recipe, RecipeLine, StockDoc, StockEntry
@@ -495,3 +495,33 @@ def test_resep_yang_dibuka_di_dua_tab_tidak_saling_menimpa(owner_client, dapur,
     basi = owner_client.get(url).context["form"]["seen"].value()
     owner_client.post(url, {"delete": 1})
     assert owner_client.post(url, lama | {"seen": basi}).url == url and not Recipe.objects.exists()  # tidak menghidupkan yang dihapus
+
+
+def test_menu_tanpa_stok_tidak_ikut_dihitung(owner_client, resep, es, outlet):
+    air = Product.objects.create(category=es.category, name="Air Mineral", price=5_000)
+    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 10, 80_000)
+    data = {"category": es.category_id, "price": "18.000", "sort": 0, "is_active": "on", "cost": "2.500"}
+    for menu in (es, air):  # `track_stock` tidak dicentang
+        assert owner_client.post(reverse("produk_update", args=[menu.pk]), data | {"name": menu.name}).status_code == 302
+    es.refresh_from_db()
+    assert (es.track_stock, es.cost) == (False, 2_500)
+    log = AuditLog.objects.filter(object_id=str(es.pk)).first().detail
+    assert "Pakai stok: Ya → Tidak" in log and "HPP manual: - → 2.500" in log
+    # Yang botolnya masih ada tetap tampil dan bisa dikirim, supaya sisanya bisa dihabiskan
+    assert baris(owner_client, "Es Kopi Susu", "botol_list") == "Es Kopi Susu Tanpa stok 10 0 8.000 / pcs 18.000"
+    halaman = {nama: owner_client.get(reverse(nama, args=args)).content.decode() for nama, args in
+               [("botol_list", []), ("resep_list", []), ("racik_list", []), ("pembelian_create", []), ("kirim_create", [outlet.pk])]}
+    assert not any("Air Mineral" in html for html in halaman.values())
+    assert [nama for nama, html in halaman.items() if "Es Kopi Susu" in html] == ["botol_list", "kirim_create"]
+    assert owner_client.get(reverse("racik_create", args=[es.pk])).status_code == 404
+    assert "Tambahan HPP" in owner_client.get(reverse("opsi_create")).content.decode()
+
+
+def test_hpp_tidak_dikirim_ke_hp(client, auth, es):
+    grup = ModifierGroup.objects.create(name="Ukuran")
+    ModifierOption.objects.create(group=grup, name="Large", price_delta=5_000, cost=1_717)
+    es.cost, es.track_stock = 7_373, False
+    es.save()
+    kiriman = client.get("/api/v1/sync/master?version=0", **auth).content.decode()
+    assert "Es Kopi Susu" in kiriman and "Large" in kiriman
+    assert not any(rahasia in kiriman for rahasia in ("1717", "7373", "cost", "track_stock"))
```

**`docs/DESAIN-TEKNIS.md`**: §4.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 44cb25f..a443753 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -127,9 +127,9 @@ KaffePOS/
 | Tabel | Kolom utama | Kunci / index |
 |---|---|---|
 | `catalog_category` | name, sort, is_active | — |
-| `catalog_product` | category_id, name, price, photo (JPEG ≤ 480×480 di database), photo_hash (16 digit pertama SHA-256), earns_stamp, is_active, sort; M2M `modifier_groups`; M2M `available_outlets` (kosong = semua outlet) | index (tenant, category_id) |
+| `catalog_product` | category_id, name, price, photo (JPEG ≤ 480×480 di database), photo_hash (16 digit pertama SHA-256), earns_stamp, track_stock (mati = tanpa stok), cost (HPP manual, hanya dipakai kalau tanpa stok), is_active, sort; M2M `modifier_groups`; M2M `available_outlets` (kosong = semua outlet) | index (tenant, category_id) |
 | `catalog_modifiergroup` | name, required, multi, sort | — |
-| `catalog_modifieroption` | group_id, name, price_delta, sort, is_active | index group_id |
+| `catalog_modifieroption` | group_id, name, price_delta, cost (tambahan HPP, NULL = 0), sort, is_active | index group_id |
 
 **sales** (ID dari HP)
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Menu baru tanpa mengubah apa pun | `Pakai stok` menyala, HPP manual kosong |
| Air Mineral: `Pakai stok` dimatikan, HPP manual 2.500 | Tidak ada di pembelian, resep, racik, dan kirim |
| Es Kopi Susu dimatikan stoknya saat botolnya masih 12 | Tetap tampil di daftar botol dengan tanda `Tanpa stok`, dan masih bisa dikirim |
| HPP manual -1 (salah) | Ditolak form |
| Snapshot untuk HP kasir | Tidak memuat `cost` |

## Kriteria selesai

- [ ] Dua test baru lulus, dan test lama tidak dilonggarkan.
- [ ] Migration hanya berisi tiga `AddField`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_crud.py tests/test_api_master.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `127 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
- `makemigrations --check` melaporkan perubahan.
