# T66: Owner mencatat kirim ke outlet dan retur ke gudang

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: T65

## Tujuan

Owner memindahkan botol dari gudang ke outlet, dan sebaliknya. HPP-nya ikut pindah bersama botolnya.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/DESAIN-TEKNIS.md`: §7.6
- `cook` di `backend/stock/warehouse.py`, dan `CookCreate` di `backend/stock/views.py`: pola yang sama

## Boleh diubah

- `backend/stock/warehouse.py` (ubah)
- `backend/stock/forms.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/kirim_list.html` (baru)
- `backend/stock/templates/stock/kirim_form.html` (baru)
- `backend/stock/templates/stock/catatan.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `warehouse.move(doc, lines)`: untuk setiap menu, nilai yang keluar dari asal masuk utuh ke tujuan. `RETURN` membalik arahnya.
- Form kirim menampilkan menu aktif, dan menu nonaktif yang stoknya di gudang bukan 0. Form retur hanya menu yang stoknya di outlet itu bukan 0. Stok minus ikut tampil, karena kirimannya mungkin belum dicatat padahal botolnya ada.
- Kirim hanya ke outlet aktif. Outlet nonaktif masih bisa diretur selama botolnya ada.
- Kirim melebihi stok boleh, dan asalnya menjadi minus bertanda merah. Ditolak kalau HPP di asal belum diketahui: `HPP-nya belum diketahui. Catat racik, pembelian, atau stok awalnya dulu.`

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T66-kirim-dan-retur.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/warehouse.py`**: `move`.

```diff
diff --git a/backend/stock/warehouse.py b/backend/stock/warehouse.py
index ad84983..62d603e 100644
--- a/backend/stock/warehouse.py
+++ b/backend/stock/warehouse.py
@@ -31,6 +31,17 @@ def cook(doc, recipe, made):
     ledger.receive(Item.bottle(doc.product).pk, Kind.COOK, made, cost, **_origin(doc))
 
 
+def move(doc, lines):
+    """Kirim ke outlet, atau retur ke gudang. `lines`: (menu, jumlah). Nilainya ikut pindah, jadi HPP di tujuan mengikuti asalnya."""
+    doc.save(force_insert=True)
+    for product, qty in lines:
+        source, target = Item.bottle(product), Item.bottle(product, doc.outlet)
+        if doc.kind == StockDoc.Kind.RETURN:
+            source, target = target, source
+        worth = -ledger.issue(source.pk, doc.kind, qty, **_origin(doc)).value
+        ledger.receive(target.pk, doc.kind, qty, worth, **_origin(doc))
+
+
 def cancel(doc, actor):
     """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan."""
     StockBook.lock()
```

**`backend/stock/forms.py`**: `MoveForm`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 98b3422..4629399 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -3,6 +3,7 @@ import uuid
 from datetime import timedelta
 
 from django import forms
+from django.db.models import Q
 from django.utils import timezone
 
 from catalog.models import Product
@@ -151,6 +152,34 @@ class CookForm(DocForm):
         warehouse.cook(doc, self.recipe, self.cleaned_data["made"])
 
 
+class MoveForm(DocForm):
+    empty = "Isi jumlah minimal satu menu."
+
+    def __init__(self, *args, kind, outlet, **kwargs):
+        super().__init__(*args, **kwargs)
+        self.kind, self.outlet = kind, outlet
+        source = None if kind == StockDoc.Kind.SEND else outlet  # None = gudang
+        self.stock = {item.product_id: item for item in Item.objects.exclude(product=None).filter(outlet=source)}
+        shown = Q(pk__in=[pk for pk, item in self.stock.items() if item.qty])
+        if source is None:
+            shown |= Q(is_active=True)
+        for menu in Product.objects.filter(shown).defer("photo").order_by("name"):
+            item = self.stock.get(menu.pk)
+            self.add_row(menu, f"{menu} (stok {rupiah(item.qty if item else 0)})", qty=NumberField(label="Jumlah", min_value=1, max_value=MAX_BOTTLES))
+
+    def clean(self):
+        super().clean()
+        for menu, _ in self.filled:
+            item = self.stock.get(menu.pk)
+            if item is None or item.unit_cost is None:
+                self.add_error(f"qty_{menu.pk.hex}", "HPP-nya belum diketahui. Catat racik, pembelian, atau stok awalnya dulu.")
+
+    def save(self, actor):
+        doc = self.doc(actor)
+        doc.kind, doc.outlet = self.kind, self.outlet
+        warehouse.move(doc, [(menu, row["qty"]) for menu, row in self.filled])
+
+
 class PaidForm(forms.Form):
     paid_on = forms.DateField(label="Dibayar tanggal", required=False, widget=date_input(), help_text="Kosongkan kalau belum dibayar.")
 
```

**`backend/stock/views.py`**: `MoveList` dan `MoveCreate`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index db3d80f..584674d 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -14,7 +14,7 @@ from dashboard.forms import NumberField
 from dashboard.views import OwnerRequired
 
 from . import ledger, warehouse
-from .forms import CookForm, PaidForm, RecipeForm
+from .forms import CookForm, MoveForm, PaidForm, RecipeForm
 from .models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry
 
 Kind = StockEntry.Kind
@@ -24,7 +24,7 @@ class StockPage(OwnerRequired):
     """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
     tab = "bahan_list"
     tabs = [("bahan_list", "Bahan"), ("pembelian_list", "Pembelian"), ("resep_list", "Resep"), ("racik_list", "Racik"),
-            ("botol_list", "Botol")]
+            ("botol_list", "Botol"), ("kirim_list", "Kirim")]
 
 
 class ItemList(StockPage, ListView):
@@ -190,7 +190,8 @@ class DocCreate(StockPage, FormView):
 
 class DocDetail(StockPage, TemplateView):
     template_name = "stock/catatan.html"
-    TABS = {StockDoc.Kind.PURCHASE: "pembelian_list", StockDoc.Kind.COOK: "racik_list"}
+    TABS = {StockDoc.Kind.PURCHASE: "pembelian_list", StockDoc.Kind.COOK: "racik_list",
+            StockDoc.Kind.SEND: "kirim_list", StockDoc.Kind.RETURN: "kirim_list"}
 
     def get_context_data(self, pk, **kwargs):
         doc = get_object_or_404(docs(), pk=pk)
@@ -245,3 +246,31 @@ class CookCreate(DocCreate):
 
     def get_context_data(self, **kwargs):
         return super().get_context_data(recipe=self.recipe, **kwargs)
+
+
+class MoveList(DocList):
+    template_name = "stock/kirim_list.html"
+    kinds = [StockDoc.Kind.SEND, StockDoc.Kind.RETURN]
+    tab = "kirim_list"
+
+    def get_context_data(self, **kwargs):
+        return super().get_context_data(outlets=bottle_outlets(), **kwargs)
+
+
+class MoveCreate(DocCreate):
+    template_name = "stock/kirim_form.html"
+    form_class = MoveForm
+    tab = "kirim_list"
+    kind = StockDoc.Kind.SEND
+
+    @cached_property
+    def outlet(self):
+        outlets = bottle_outlets()
+        return get_object_or_404(outlets.filter(is_active=True) if self.kind == StockDoc.Kind.SEND else outlets, pk=self.kwargs["pk"])
+
+    def get_form_kwargs(self):
+        return super().get_form_kwargs() | {"kind": self.kind, "outlet": self.outlet}
+
+    def get_context_data(self, **kwargs):
+        title = f"Kirim ke {self.outlet.name}" if self.kind == StockDoc.Kind.SEND else f"Retur dari {self.outlet.name}"
+        return super().get_context_data(title=title, **kwargs)
```

**`backend/stock/urls.py`**: alamat baru.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index d64b735..55e96d3 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -22,5 +22,8 @@ urlpatterns = [
     path("racik/baru/<uuid:pk>/", views.CookCreate.as_view(), name="racik_create"),
     path("botol/", views.BottleList.as_view(), name="botol_list"),
     path("botol/<uuid:pk>/", views.BottleOpen.as_view(), name="botol"),
+    path("kirim/", views.MoveList.as_view(), name="kirim_list"),
+    path("kirim/baru/<uuid:pk>/", views.MoveCreate.as_view(), name="kirim_create"),
+    path("retur/baru/<uuid:pk>/", views.MoveCreate.as_view(kind=Kind.RETURN), name="retur_create"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/stock/templates/stock/kirim_list.html`**: pilihan outlet dan catatan kirim.

```diff
diff --git a/backend/stock/templates/stock/kirim_list.html b/backend/stock/templates/stock/kirim_list.html
new file mode 100644
index 0000000..387e33b
--- /dev/null
+++ b/backend/stock/templates/stock/kirim_list.html
@@ -0,0 +1,14 @@
+{% extends "stock/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Kirim dan retur</h2>
+<div class="overflow-auto"><table><thead><tr><th>Outlet</th><th class="aksi"></th></tr></thead><tbody>
+{% for o in outlets %}<tr><td>{{ o.name }}</td><td class="aksi">{% if o.is_active %}<a href="{% url 'kirim_create' o.pk %}" role="button">Kirim</a> {% endif %}<a href="{% url 'retur_create' o.pk %}" role="button" class="secondary">Retur</a></td></tr>
+{% empty %}<tr><td colspan="2">Belum ada outlet. Tambahkan dulu di Kelola, Outlet.</td></tr>{% endfor %}
+</tbody></table></div>
+<h4>Catatan terakhir</h4>
+<div class="overflow-auto"><table><thead><tr><th>Tanggal</th><th>Outlet</th><th>Jenis</th><th class="angka">Botol</th><th class="angka">Nilai</th></tr></thead><tbody>
+{% for d in object_list %}<tr><td><a href="{% url 'catatan' d.pk %}">{{ d.business_date|date:"d/m/Y" }}</a></td><td>{{ d.outlet.name }}{% if d.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
+<td>{% if d.kind == "SEND" %}Kirim{% else %}Retur{% endif %}</td><td class="angka">{{ d.masuk|rupiah }}</td><td class="angka">{{ d.nilai|rupiah }}</td></tr>
+{% empty %}<tr><td colspan="5">Belum ada kiriman.</td></tr>{% endfor %}
+</tbody></table></div>
+{% endblock %}
```

**`backend/stock/templates/stock/kirim_form.html`**: form kirim dan retur.

```diff
diff --git a/backend/stock/templates/stock/kirim_form.html b/backend/stock/templates/stock/kirim_form.html
new file mode 100644
index 0000000..8721293
--- /dev/null
+++ b/backend/stock/templates/stock/kirim_form.html
@@ -0,0 +1,8 @@
+{% extends "stock/base.html" %}
+{% block isi %}
+<h2>{{ title }}</h2>
+{% if form.rows %}<form method="post">{% csrf_token %}{% include "stock/_isian.html" %}
+{% include "stock/_baris.html" with judul="Jumlah" %}
+<button type="submit">Simpan</button></form>
+{% else %}<p>Tidak ada botol yang bisa dipindahkan.</p>{% endif %}
+{% endblock %}
```

**`backend/stock/templates/stock/catatan.html`**: nama outlet.

```diff
diff --git a/backend/stock/templates/stock/catatan.html b/backend/stock/templates/stock/catatan.html
index 0626466..84b1a78 100644
--- a/backend/stock/templates/stock/catatan.html
+++ b/backend/stock/templates/stock/catatan.html
@@ -6,6 +6,7 @@
 {% if doc.kind == "PURCHASE" %}Total: <strong>{{ doc.nilai|rupiah }}</strong><br>{% endif %}
 {% if doc.product %}Menu: <strong>{{ doc.product.name }}</strong>, takaran untuk <strong>{{ doc.planned|rupiah }} botol</strong><br>
 Jadi: <strong>{{ doc.masuk|rupiah }} botol</strong><br>HPP per botol: <strong>{{ doc.bottle_cost|rupiah }}</strong><br>{% endif %}
+{% if doc.outlet %}Outlet: <strong>{{ doc.outlet.name }}</strong><br>{% endif %}
 {% if doc.supplier %}Beli di: <strong>{{ doc.supplier }}</strong><br>{% endif %}
 {% if doc.note %}Catatan: <strong>{{ doc.note }}</strong><br>{% endif %}
 Dicatat oleh {{ doc.actor.display_name }}, {{ doc.at|date:"d/m/Y H:i" }}
```

**`backend/tests/test_stock_pages.py`**: empat test baru.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index b6ed02c..a1966a8 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -8,7 +8,7 @@ from django.urls import reverse
 from django.utils import timezone
 
 from catalog.models import Category, Product
-from core.models import AuditLog
+from core.models import AuditLog, Outlet
 from stock import ledger
 from stock.models import Item, Recipe, StockDoc, StockEntry
 
@@ -334,3 +334,60 @@ def test_racik_ditolak_kalau_harga_bahan_belum_diketahui(owner_client, resep):
 def test_menu_nonaktif_tidak_bisa_diracik(owner_client, resep):
     Product.objects.update(is_active=False)
     assert owner_client.get(resep).status_code == 404 and resep not in owner_client.get(reverse("racik_list")).content.decode()
+
+
+def pindah(*isian, **lain):
+    """Isian form kirim dan retur. `isian`: (menu, jumlah)."""
+    return {"id": uuid.uuid4(), "business_date": timezone.localdate()} | {f"qty_{menu.pk.hex}": n for menu, n in isian} | lain
+
+
+def test_kirim_dan_retur_membawa_hpp(owner_client, es, outlet):
+    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 20, 159_100)
+    kirim, retur = reverse("kirim_create", args=[outlet.pk]), reverse("retur_create", args=[outlet.pk])
+    assert "Tidak ada botol yang bisa dipindahkan." in teks(owner_client, retur)
+    assert "Es Kopi Susu (stok 20)" in teks(owner_client, kirim)
+    data = pindah((es, 12))
+    url = owner_client.post(kirim, data).url
+    owner_client.post(kirim, data)  # tombol tertekan dua kali
+    gudang, gerobak = Item.bottle(es), Item.bottle(es, outlet)
+    assert (gudang.qty, gudang.value, gerobak.qty, gerobak.value) == (8, 63_640, 12, 95_460)
+    isi = teks(owner_client, url)
+    assert "Outlet: Gerobak Sudirman" in isi
+    assert "Es Kopi Susu (Gudang) -12 pcs -95.460 7.955 / pcs Es Kopi Susu (Gerobak Sudirman) +12 pcs +95.460 7.955 / pcs" in isi
+    ledger.receive(gudang.pk, Kind.COOK, 8, 80_000)  # HPP di gudang naik, yang diretur tetap membawa HPP lamanya
+    assert "Es Kopi Susu (stok 12)" in teks(owner_client, retur)
+    url = owner_client.post(retur, pindah((es, 2))).url
+    gudang.refresh_from_db(), gerobak.refresh_from_db()
+    assert (gudang.qty, gudang.value, gerobak.qty, gerobak.value) == (18, 63_640 + 80_000 + 15_910, 10, 79_550)
+    hari = f"{timezone.localdate():%d/%m/%Y}"
+    assert f"{hari} Gerobak Sudirman Retur 2 15.910 {hari} Gerobak Sudirman Kirim 12 95.460" in teks(owner_client, reverse("kirim_list"))
+    owner_client.post(url, {"cancel": 1})
+    gudang.refresh_from_db(), gerobak.refresh_from_db()
+    assert (gudang.qty, gudang.value, gerobak.qty, gerobak.value) == (16, 63_640 + 80_000, 12, 95_460)
+    assert Item.objects.filter(entries__kind=Kind.COST_FIX).count() == 0
+
+
+def test_kirim_melebihi_stok_boleh_dan_ditandai(owner_client, es, outlet):
+    ledger.receive(Item.bottle(es).pk, Kind.OPENING, 10, 80_000)
+    url = owner_client.post(reverse("kirim_create", args=[outlet.pk]), pindah((es, 15))).url
+    assert "Es Kopi Susu (Gudang) Stok minus -15 pcs -120.000" in teks(owner_client, url)
+    assert Item.bottle(es, outlet).value == 120_000
+
+
+def test_kirim_salah_ditolak(owner_client, es, outlet):
+    kirim = reverse("kirim_create", args=[outlet.pk])
+    for isian, pesan in ((pindah(), "Isi jumlah minimal satu menu."), (pindah((es, 0)), "lebih besar"), (pindah((es, "1,5")), "Isi dengan bilangan bulat"),
+                         (pindah((es, 5)), "HPP-nya belum diketahui.")):
+        r = owner_client.post(kirim, isian)
+        assert r.status_code == 200 and pesan in r.content.decode()
+    assert not StockDoc.objects.exists() and not StockEntry.objects.exists()
+
+
+def test_outlet_nonaktif_hanya_bisa_retur(owner_client, es, outlet):
+    ledger.receive(Item.bottle(es, outlet).pk, Kind.OPENING, 5, 40_000)
+    Outlet.objects.update(is_active=False)
+    halaman = owner_client.get(reverse("kirim_list")).content.decode()
+    assert reverse("retur_create", args=[outlet.pk]) in halaman and reverse("kirim_create", args=[outlet.pk]) not in halaman
+    assert owner_client.get(reverse("kirim_create", args=[outlet.pk])).status_code == 404
+    owner_client.post(reverse("retur_create", args=[outlet.pk]), pindah((es, 5)))
+    assert Item.bottle(es).qty == 5 and "Gerobak Sudirman" not in owner_client.get(reverse("botol_list")).content.decode()
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 00896c8..ed2a559 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -68,7 +68,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/", "/botol/{id}/", "/resep/", "/resep/{id}/",
                                   "/pembelian/", "/pembelian/baru/", "/catatan/{id}/",
-                                  "/racik/", "/racik/baru/{id}/"]
+                                  "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
     manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index d79e8bf..29d2e25 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -30,7 +30,7 @@ def menu(client, url):
 
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
-    ("botol_list", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"),
+    ("botol_list", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -68,7 +68,7 @@ def kolom_angka(html):
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
     ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}),
-    ("pembelian_list", {"Total"}), ("racik_list", {"Takaran", "Jadi", "HPP per botol"}),
+    ("pembelian_list", {"Total"}), ("racik_list", {"Takaran", "Jadi", "HPP per botol"}), ("kirim_list", {"Botol", "Nilai"}),
     ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
     ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
 def test_daftar_bisa_digulir_dan_angkanya_rata_kanan(owner_client, outlet, halaman, angka):
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index bea06f6..98df41f 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -15,7 +15,7 @@ from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "resep_list",
-              "pembelian_list", "pembelian_create", "racik_list"]
+              "pembelian_list", "pembelian_create", "racik_list", "kirim_list"]
 
 
 @pytest.fixture
@@ -60,6 +60,9 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
     for name in ("botol", "resep", "racik_create"):
         assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["produk"].pk])).status_code == 404, name
+    for name in ("kirim_create", "retur_create"):
+        assert client.get(reverse(name, args=[two_tenants["b"]["objects"]["outlet"].pk])).status_code == 404, name
+        assert "RAHASIA" not in client.get(reverse(name, args=[two_tenants["a"]["objects"]["outlet"].pk])).content.decode()
     assert "RAHASIA" not in client.get(reverse("resep", args=[two_tenants["a"]["objects"]["produk"].pk])).content.decode()
 
 
```

**`docs/DESAIN-TEKNIS.md`**: §7.6 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index edf96d6..4701418 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -478,6 +478,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Botol jadi** memakai tabel dan rumus yang sama dengan bahan, satu baris per menu dan lokasi. Karena itu HPP botol bisa berbeda di tiap lokasi.
 - **Catatan gudang** (`StockDoc`, kode: `stock/warehouse.py`) mengumpulkan beberapa entri dari satu kejadian. Racik, kirim, dan retur hanya memindahkan nilai: jumlah `value` entrinya selalu 0, di luar COST_FIX yang muncul kalau stok tujuannya sedang minus. Membatalkan catatan membatalkan semua entrinya.
 - **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
+- **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
 - `stock_item` bukan data master untuk HP, jadi perubahan stok tidak menaikkan `master_version` (§3.4).
@@ -498,6 +499,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/resep/`, `/resep/<id produk>/` | Takaran sekali racik dan perkiraan HPP per menu; perubahannya masuk audit log; hanya owner |
 | `/racik/`, `/racik/baru/<id produk>/` | Racik satu menu menurut resep, hasil yang jadi, dan HPP per botol; hanya owner |
 | `/botol/`, `/botol/<id produk>/` | Stok botol di gudang dan tiap outlet, HPP, dan harga jual. Alamat kedua menuju riwayat botol itu di gudang; hanya owner |
+| `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
 - Laporan dihitung langsung dari tabel penjualan (GROUP BY `business_date`, outlet, staf, produk). Tabel ringkasan baru ditambah kalau laporan mulai lambat.
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Gudang 20 botol bernilai 159.100, kirim 12 | Gudang 8 bernilai 63.640, gerobak 12 bernilai 95.460 |
| HPP gudang naik, lalu 2 botol diretur dari gerobak | Yang diretur bernilai 15.910, memakai HPP gerobak |
| Retur dibatalkan | Gudang dan gerobak kembali seperti sebelum retur |
| Gudang 10, kirim 15 | Tersimpan, gudang `-5` bertanda merah |
| Semua jumlah kosong (salah) | Ditolak: `Isi jumlah minimal satu menu.` |
| Kirim ke outlet nonaktif atau outlet usaha lain (salah) | 404 |

## Kriteria selesai

- [ ] Jumlah nilai entri satu kiriman = 0, di luar COST_FIX.
- [ ] Tombol yang tertekan dua kali menghasilkan satu catatan.
- [ ] Tidak ada migration.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `165 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
