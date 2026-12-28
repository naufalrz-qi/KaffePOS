# T86: Owner memilih jenis tiap kas keluar

- Kotak: C
- Fitur: Keuangan (Paket 10)
- Bergantung pada: T85

## Tujuan

Kas keluar dari HP kasir hanya punya catatan bebas. Owner memilih jenisnya di dashboard: pengeluaran (dengan kategorinya), setoran ke owner, atau beli bahan. Jadi es batu masuk laba rugi, sedangkan setoran tidak.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `backend/sales/models.py`: `CashMovement`
- `backend/api/push.py`: `cash_moved`
- `backend/finance/views.py`: `FilteredPage`

## Boleh diubah

- `backend/sales/models.py` (ubah)
- `backend/sales/migrations/0006_jenis_kas_keluar.py` (baru)
- `backend/finance/forms.py` (ubah)
- `backend/finance/views.py` (ubah)
- `backend/finance/urls.py` (ubah)
- `backend/finance/templates/finance/kas_keluar.html` (baru)
- `backend/dashboard/templates/dashboard/_gaya.html` (ubah)
- `backend/reports/templates/reports/_filter.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_finance.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `purpose`: `EXPENSE`, `DEPOSIT`, `PURCHASE`, atau kosong (belum dipilih). `category` hanya terisi untuk `EXPENSE`.
- Jenisnya disimpan di `CashMovement` itu sendiri, tidak disalin menjadi `Expense`, supaya satu uang keluar tidak pernah tercatat dua kali.
- Nilai pilihan di form: ID kategori, `DEPOSIT`, `PURCHASE`, atau kosong. Nilai lain ditolak, dan tidak satu baris pun tersimpan.
- Yang disimpan hanya baris yang diubah di halaman itu (`show_hidden_initial`). Baris yang sudah diubah dari tab lain tidak tertimpa.
- Kategori nonaktif tidak bisa dipilih, kecuali di baris yang sudah memakainya.
- Setiap perubahan masuk audit log. Kas masuk tidak tampil dan tidak punya jenis.
- API untuk HP tidak berubah. Kas dari HP selalu masuk tanpa jenis, dan pengiriman ulang tidak menghapus jenis yang sudah dipilih.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T86-jenis-kas-keluar.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/sales/models.py`**: `CashMovement.purpose` dan `CashMovement.category`.

```diff
diff --git a/backend/sales/models.py b/backend/sales/models.py
index 58f9c52..8be5ff3 100644
--- a/backend/sales/models.py
+++ b/backend/sales/models.py
@@ -34,6 +34,11 @@ class CashMovement(TenantScoped):
         IN = "IN", "Kas masuk"
         OUT = "OUT", "Kas keluar"
 
+    class Purpose(models.TextChoices):
+        EXPENSE = "EXPENSE", "Pengeluaran"
+        DEPOSIT = "DEPOSIT", "Setoran ke owner"
+        PURCHASE = "PURCHASE", "Beli bahan"
+
     id = models.UUIDField(primary_key=True)
     shift = models.ForeignKey(Shift, on_delete=models.PROTECT, related_name="cash_movements")
     staff = models.ForeignKey(USER, on_delete=models.PROTECT, related_name="+")
@@ -41,6 +46,12 @@ class CashMovement(TenantScoped):
     direction = models.CharField(max_length=3, choices=Direction.choices)
     amount = models.BigIntegerField()
     note = models.CharField(max_length=120, blank=True)
+    purpose = models.CharField(max_length=8, choices=Purpose.choices, blank=True)  # jenis kas keluar, dipilih owner. Kosong = belum dipilih
+    category = models.ForeignKey("finance.ExpenseCategory", on_delete=models.PROTECT, null=True, related_name="+")  # hanya untuk EXPENSE
+
+    @property
+    def purpose_label(self):
+        return self.category.name if self.category else self.get_purpose_display() or "Belum dipilih"
 
 
 class Sale(TenantScoped):
```

**`backend/sales/migrations/0006_jenis_kas_keluar.py`**: dibuat oleh `makemigrations`. Dua `AddField`.

```diff
diff --git a/backend/sales/migrations/0006_jenis_kas_keluar.py b/backend/sales/migrations/0006_jenis_kas_keluar.py
new file mode 100644
index 0000000..c8a903f
--- /dev/null
+++ b/backend/sales/migrations/0006_jenis_kas_keluar.py
@@ -0,0 +1,23 @@
+import django.db.models.deletion
+from django.db import migrations, models
+
+
+class Migration(migrations.Migration):
+
+    dependencies = [
+        ('finance', '0002_pengeluaran'),
+        ('sales', '0005_hpp_item'),
+    ]
+
+    operations = [
+        migrations.AddField(
+            model_name='cashmovement',
+            name='category',
+            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='finance.expensecategory'),
+        ),
+        migrations.AddField(
+            model_name='cashmovement',
+            name='purpose',
+            field=models.CharField(blank=True, choices=[('EXPENSE', 'Pengeluaran'), ('DEPOSIT', 'Setoran ke owner'), ('PURCHASE', 'Beli bahan')], max_length=8),
+        ),
+    ]
```

**`backend/finance/forms.py`**: `CashOutFilter` dan `CashOutForm`.

```diff
diff --git a/backend/finance/forms.py b/backend/finance/forms.py
index fc58957..da5d752 100644
--- a/backend/finance/forms.py
+++ b/backend/finance/forms.py
@@ -5,10 +5,12 @@ from datetime import timedelta
 from django import forms
 from django.utils import timezone
 
-from core.models import Outlet
+from core.audit import record, rupiah
+from core.models import AuditLog, Outlet
 from core.tenancy import current_tenant_id
 from dashboard.forms import NumberField
 from reports.filters import MAX_DAYS, ReportFilter
+from sales.models import CashMovement
 
 from .models import Expense, ExpenseCategory
 
@@ -51,3 +53,44 @@ class ExpenseForm(forms.Form):
         """False kalau catatan ini sudah tersimpan sebelumnya."""
         data = dict(self.cleaned_data)
         return Expense.objects.get_or_create(pk=data.pop("id"), defaults=data | {"actor": actor})[1]
+
+
+class CashOutFilter(FinanceFilter):
+    belum = forms.BooleanField(label="Hanya yang belum dipilih", required=False)
+
+
+class CashOutForm(forms.Form):
+    """Satu pilihan jenis per kas keluar. Isi awalnya ikut dikirim halaman, jadi yang disimpan hanya baris yang benar-benar diubah
+    di halaman itu, dan perubahan dari tab lain tidak tertimpa."""
+
+    def __init__(self, *args, moves, **kwargs):
+        super().__init__(*args, **kwargs)
+        self.moves = {f"jenis_{move.pk.hex}": move for move in moves}
+        self.categories = {str(category.pk): category for category in ExpenseCategory.ready()}
+        for name, move in self.moves.items():
+            now = self._value(move)
+            usable = [(pk, category.name) for pk, category in self.categories.items() if category.is_active or pk == now]
+            field = forms.ChoiceField(required=False, initial=now, show_hidden_initial=True, choices=[
+                ("", "Belum dipilih"), ("Pengeluaran", usable), ("Bukan pengeluaran", CashMovement.Purpose.choices[1:])])
+            field.widget.attrs["aria-label"] = f"Jenis kas keluar {move.note} Rp{rupiah(move.amount)}"
+            self.fields[name] = field
+
+    @staticmethod
+    def _value(move):
+        return str(move.category_id) if move.category_id else move.purpose
+
+    @property
+    def rows(self):
+        return [(move, self[name]) for name, move in self.moves.items()]
+
+    def save(self, actor):
+        """Simpan yang berubah, lalu kembalikan jumlahnya."""
+        for name in self.changed_data:
+            move, value = self.moves[name], self.cleaned_data[name]
+            before = move.purpose_label
+            move.category = self.categories.get(value)
+            move.purpose = CashMovement.Purpose.EXPENSE if move.category else value
+            move.save(update_fields=["purpose", "category"])
+            record(AuditLog.Action.UPDATE, move, actor=actor, detail=f"Kas keluar {move.shift.business_date:%d/%m/%Y} {move.shift.outlet.name} "
+                   f"Rp{rupiah(move.amount)} ({move.note or '-'}): {before} → {move.purpose_label}")
+        return len(self.changed_data)
```

**`backend/finance/views.py`**: `CashOut`.

```diff
diff --git a/backend/finance/views.py b/backend/finance/views.py
index 4fd8803..af5a612 100644
--- a/backend/finance/views.py
+++ b/backend/finance/views.py
@@ -1,4 +1,5 @@
 """Halaman keuangan di dashboard. Hanya owner, karena menampilkan harga modal dan laba."""
+import re
 from datetime import timedelta
 
 from django.contrib import messages
@@ -12,8 +13,9 @@ from core.audit import record
 from core.models import AuditLog
 from dashboard.views import OwnerRequired
 from reports.filters import presets
+from sales.models import CashMovement
 
-from .forms import ExpenseForm, FinanceFilter
+from .forms import CashOutFilter, CashOutForm, ExpenseForm, FinanceFilter
 from .models import Expense, ExpenseCategory
 
 ROWS = 200  # baris terbanyak di satu halaman
@@ -22,23 +24,24 @@ ROWS = 200  # baris terbanyak di satu halaman
 class FinancePage(OwnerRequired):
     """Halaman di menu Keuangan. `tab` adalah tautan yang ditandai di finance/base.html."""
     tab = "pengeluaran_list"
-    tabs = [("pengeluaran_list", "Pengeluaran"), ("biaya_list", "Kategori")]
+    tabs = [("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]
 
 
 class FilteredPage(FinancePage, TemplateView):
     """Halaman dengan filter tanggal dan outlet. Tanpa pilihan, yang tampil bulan ini."""
+    filter_class = FinanceFilter
 
     def get_context_data(self, **kwargs):
         today, data = timezone.localdate(), self.request.GET.copy()
         data.setdefault("dari", today.replace(day=1).isoformat())
         data.setdefault("sampai", today.isoformat())
         last = today.replace(day=1) - timedelta(1)
-        form = FinanceFilter(data, self.request.user)
+        form = self.filter_class(data, self.request.user)
         context = super().get_context_data(form=form, query=data.urlencode(), **kwargs,
                                            presets=[*presets(today), ("Bulan lalu", last.replace(day=1), last)])
         return context | (self.figures(form, **form.cleaned_data) if form.is_valid() else {})
 
-    def figures(self, form, dari, sampai, outlet):
+    def figures(self, form, **choices):
         """Isi halaman untuk filter yang sah."""
         raise NotImplementedError
 
@@ -77,6 +80,34 @@ class ExpenseCancel(FinancePage, View):
         return redirect(f"{reverse('pengeluaran_list')}?{request.GET.urlencode()}")
 
 
+class CashOut(FilteredPage):
+    """Kas keluar dari HP kasir. Owner memilih jenisnya, supaya yang memang pengeluaran ikut dihitung di laba rugi."""
+    template_name = "finance/kas_keluar.html"
+    tab = "kas_keluar"
+    filter_class = CashOutFilter
+    kinds = None  # isian yang ditolak, supaya tampil lagi beserta pesannya
+
+    def moves(self):
+        return CashMovement.objects.filter(direction=CashMovement.Direction.OUT).select_related("shift__outlet", "staff", "category").defer(
+            "shift__outlet__qris_image").order_by("-shift__business_date", "-at")
+
+    def figures(self, form, dari, sampai, outlet, belum):
+        found = self.moves().filter(shift__business_date__range=(dari, sampai), shift__outlet__in=form.outlet_ids)
+        if belum:
+            found = found.filter(purpose="")
+        rows = list(found[:ROWS + 1])
+        return {"kinds": self.kinds or CashOutForm(moves=rows[:ROWS]), "more": len(rows) > ROWS}
+
+    def post(self, request):
+        ids = [found[1] for key in request.POST if (found := re.fullmatch("jenis_([0-9a-f]{32})", key))]
+        self.kinds = CashOutForm(request.POST, moves=self.moves().filter(pk__in=ids))
+        if not self.kinds.is_valid():
+            return self.render_to_response(self.get_context_data())
+        saved = self.kinds.save(request.user)
+        messages.info(request, f"{saved} kas keluar disimpan." if saved else "Tidak ada yang berubah.")
+        return redirect(f"{request.path}?{request.GET.urlencode()}")
+
+
 class CategoryList(FinancePage, ListView):
     template_name = "finance/biaya_list.html"
     tab = "biaya_list"
```

**`backend/finance/urls.py`**: `/kas-keluar/`.

```diff
diff --git a/backend/finance/urls.py b/backend/finance/urls.py
index d04ca81..6e7c8c3 100644
--- a/backend/finance/urls.py
+++ b/backend/finance/urls.py
@@ -9,6 +9,7 @@ urlpatterns = [
     path("pengeluaran/", views.ExpenseList.as_view(), name="pengeluaran_list"),
     path("pengeluaran/baru/", views.ExpenseCreate.as_view(), name="pengeluaran_create"),
     path("pengeluaran/<uuid:pk>/batal/", views.ExpenseCancel.as_view(), name="pengeluaran_batal"),
+    path("kas-keluar/", views.CashOut.as_view(), name="kas_keluar"),
     path("biaya/", views.CategoryList.as_view(), name="biaya_list"),
     *crud(ExpenseCategory, ["name", "in_profit", "is_active"], [], "biaya", "Kategori pengeluaran")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/finance/templates/finance/kas_keluar.html`**: satu pilihan jenis per baris.

```diff
diff --git a/backend/finance/templates/finance/kas_keluar.html b/backend/finance/templates/finance/kas_keluar.html
new file mode 100644
index 0000000..843e39f
--- /dev/null
+++ b/backend/finance/templates/finance/kas_keluar.html
@@ -0,0 +1,15 @@
+{% extends "finance/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Kas keluar</h2>
+<p><small>Uang yang diambil kasir dari laci. Yang jenisnya belum dipilih belum dihitung di laba rugi. Beli bahan tetap dicatat di <a href="{% url 'pembelian_create' %}">Pembelian</a>, supaya stoknya bertambah.</small></p>
+{% include "reports/_filter.html" %}
+{% if kinds.rows %}
+{% if more %}<p><small>Baru {{ kinds.rows|length }} kas keluar terbaru yang tampil. Persempit tanggalnya untuk melihat yang lain.</small></p>{% endif %}
+<form method="post">{% csrf_token %}
+<div class="overflow-auto"><table><thead><tr><th class="barang">Catatan</th><th class="angka">Jumlah</th><th>Jenis</th><th>Dari</th></tr></thead><tbody>
+{% for m, jenis in kinds.rows %}<tr><td class="barang">{{ m.note|default:"-" }}</td><td class="angka">{{ m.amount|rupiah }}</td><td>{{ jenis }}{{ jenis.errors }}</td>
+<td>{{ m.shift.outlet.name }}<br><small>{{ m.staff.display_name }}, {{ m.at|date:"d/m/Y H:i" }}</small></td></tr>{% endfor %}
+</tbody></table></div>
+<button type="submit">Simpan</button></form>
+{% elif kinds %}<p>{% if form.belum.value %}Semua kas keluar di tanggal ini sudah dipilih jenisnya.{% else %}Belum ada kas keluar di tanggal ini.{% endif %}</p>{% endif %}
+{% endblock %}
```

**`backend/dashboard/templates/dashboard/_gaya.html`**: lebar pilihan di dalam tabel.

```diff
diff --git a/backend/dashboard/templates/dashboard/_gaya.html b/backend/dashboard/templates/dashboard/_gaya.html
index fff9670..c9100d7 100644
--- a/backend/dashboard/templates/dashboard/_gaya.html
+++ b/backend/dashboard/templates/dashboard/_gaya.html
@@ -48,7 +48,7 @@
 
   .overflow-auto { padding: 4px 8px }
   table { margin: 0 }
-  td, th { padding: 12px; background: none } td > input[inputmode] { min-width: 7rem; margin: 0 } form td, .barang { overflow-wrap: anywhere }
+  td, th { padding: 12px; background: none } td > input[inputmode] { min-width: 7rem; margin: 0 } td > select { min-width: 11rem; margin: 0 } form td, .barang { overflow-wrap: anywhere }
   thead th, tfoot td { --pico-border-width: 1px; --pico-font-weight: 400 }
   thead th { --pico-color: #475569; font-size: .875rem }
   tbody tr:last-child > * { border-bottom: 0 }
```

**`backend/reports/templates/reports/_filter.html`**: centang `Hanya yang belum dipilih`.

```diff
diff --git a/backend/reports/templates/reports/_filter.html b/backend/reports/templates/reports/_filter.html
index 44f1b99..a6a7bed 100644
--- a/backend/reports/templates/reports/_filter.html
+++ b/backend/reports/templates/reports/_filter.html
@@ -8,6 +8,7 @@
     {% if form.staf %}<label>Staf {{ form.staf }}{{ form.staf.errors }}</label>{% endif %}
     {% if form.struk %}<label>No struk <small>(semua tanggal)</small> {{ form.struk }}</label>
     <label>{{ form.tinjau }} {{ form.tinjau.label }}</label>{% endif %}
+    {% if form.belum %}<label>{{ form.belum }} {{ form.belum.label }}</label>{% endif %}
     <div class="aksi"><button type="submit">Tampilkan</button>{% if form.staf and not form.struk %} <a role="button" class="secondary" href="{% url 'laporan_excel' %}?{{ query }}">Unduh Excel</a>{% endif %}</div>
   </div>
 </form>
```

**`backend/dashboard/templates/dashboard/_menu.html`**: halaman baru menyalakan menu Keuangan.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index cd1e1a8..ece4a5d 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -5,7 +5,7 @@
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 <a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
-<a href="{% url 'pengeluaran_list' %}"{% if bagian in "pengeluaran biaya" %} aria-current="page"{% endif %}>Keuangan</a>
+<a href="{% url 'pengeluaran_list' %}"{% if bagian in "pengeluaran kas_keluar biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/test_finance.py`**: test kas keluar.

```diff
diff --git a/backend/tests/test_finance.py b/backend/tests/test_finance.py
index 8d5254b..1ff4287 100644
--- a/backend/tests/test_finance.py
+++ b/backend/tests/test_finance.py
@@ -10,6 +10,9 @@ from django.utils import timezone
 from core.models import AuditLog, Outlet, Tenant
 from core.tenancy import tenant_context
 from finance.models import Expense, ExpenseCategory
+from sales.models import CashMovement
+from tests.factories import make_shift, make_staff
+from tests.test_api_push import cash_moved, kasir, push, shift_opened  # noqa: F401
 
 HARI = timezone.localdate()
 
@@ -128,3 +131,95 @@ def test_pengeluaran_usaha_lain_tidak_tersentuh(owner_client, owner):
     assert r.status_code == 200 and not Expense.objects.exists() and Expense.all_tenants.get().cancelled_at is None
     owner_client.post(reverse("biaya_create"), {"name": "RAHASIA", "in_profit": "on", "is_active": "on"})
     assert ExpenseCategory.objects.filter(name="RAHASIA").exists()  # nama di usaha lain tidak dianggap kembar
+
+
+@pytest.fixture
+def ambil(tctx, outlet):
+    """Pembuat kas keluar di Gerobak Sudirman, hari ini."""
+    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=HARI)
+    return lambda jumlah, catatan="es batu", arah="OUT", dari=shift, **lain: CashMovement.objects.create(
+        id=uuid.uuid4(), shift=dari, staff=dari.staff, at=timezone.now(), direction=arah, amount=jumlah, note=catatan, **lain)
+
+
+def pilih(client, *isi, **saring):
+    """Kirim halaman Kas keluar. `isi`: (kas keluar, jenis saat halaman dibuka, jenis yang dipilih)."""
+    data = {k: v for move, dulu, baru in isi for k, v in ((f"jenis_{move.pk.hex}", baru), (f"initial-jenis_{move.pk.hex}", dulu))}
+    r = client.post(reverse("kas_keluar") + ("?" + "&".join(f"{k}={v}" for k, v in saring.items()) if saring else ""), data, follow=True)
+    [move.refresh_from_db() for move, *_ in isi]
+    return teks(r)
+
+
+def test_owner_memilih_jenis_kas_keluar(owner_client, ambil):
+    es, setor, susu = ambil(15_000), ambil(500_000, "titip bos"), ambil(20_000, "")
+    ambil(9_000, "tukar receh", "IN")
+    lain = str(ExpenseCategory.ready().get(name="Lain-lain").pk)
+    html = owner_client.get(reverse("kas_keluar")).content.decode()
+    assert "tukar receh" not in html and html.count('<option value="" selected>Belum dipilih</option>') == 3
+    assert "3 kas keluar disimpan." in pilih(owner_client, (es, "", lain), (setor, "", "DEPOSIT"), (susu, "", "PURCHASE"))
+    assert [(m.purpose, m.category and m.category.name) for m in (es, setor, susu)] == [("EXPENSE", "Lain-lain"), ("DEPOSIT", None), ("PURCHASE", None)]
+    tempat = f"Kas keluar {HARI:%d/%m/%Y} Gerobak Sudirman"
+    assert sorted(a.detail for a in AuditLog.objects.all()) == [
+        f"{tempat} Rp15.000 (es batu): Belum dipilih → Lain-lain", f"{tempat} Rp20.000 (-): Belum dipilih → Beli bahan",
+        f"{tempat} Rp500.000 (titip bos): Belum dipilih → Setoran ke owner"]
+    pilih(owner_client, (es, lain, "DEPOSIT"), (setor, "DEPOSIT", ""))
+    assert (es.purpose, es.category, setor.purpose) == ("DEPOSIT", None, "")
+    assert "Tidak ada yang berubah." in pilih(owner_client, (es, "DEPOSIT", "DEPOSIT")) and AuditLog.objects.count() == 5
+
+
+def test_perubahan_dari_tab_lain_tidak_tertimpa(owner_client, ambil):
+    satu, dua = ambil(15_000), ambil(20_000)
+    pilih(owner_client, (satu, "", "DEPOSIT"))
+    pilih(owner_client, (satu, "", ""), (dua, "", "PURCHASE"))  # tab lama masih menampilkan `satu` belum dipilih
+    assert (satu.purpose, dua.purpose) == ("DEPOSIT", "PURCHASE")
+
+
+@pytest.mark.parametrize("jenis", ["NGAWUR", "EXPENSE", str(uuid.uuid4())])
+def test_jenis_yang_salah_ditolak(owner_client, ambil, jenis):
+    satu, dua = ambil(15_000), ambil(20_000)
+    assert "Masukkan pilihan yang valid" in pilih(owner_client, (satu, "", jenis), (dua, "", "DEPOSIT"))
+    assert (satu.purpose, dua.purpose) == ("", "") and not AuditLog.objects.exists()
+
+
+def test_kategori_nonaktif_hanya_untuk_yang_sudah_memakainya(owner_client, ambil):
+    promosi = ExpenseCategory.ready().get(name="Promosi")
+    lama, baru = ambil(15_000, purpose="EXPENSE", category=promosi), ambil(20_000)
+    ExpenseCategory.objects.filter(pk=promosi.pk).update(is_active=False)
+    html = owner_client.get(reverse("kas_keluar")).content.decode()
+    assert html.count(">Promosi</option>") == 1
+    assert "Masukkan pilihan yang valid" in pilih(owner_client, (baru, "", str(promosi.pk)))
+    pilih(owner_client, (lama, str(promosi.pk), str(promosi.pk)), (baru, "", "DEPOSIT"))
+    assert (lama.category, baru.purpose) == (promosi, "DEPOSIT")
+
+
+def test_kas_keluar_disaring(owner_client, tctx, ambil, monkeypatch):
+    kemang = Outlet.objects.create(code="KMG", name="Kemang")
+    lalu = make_shift(kemang, make_staff(tctx, kemang, "Budi"), day=HARI.replace(day=1) - timedelta(1))
+    ambil(15_000), ambil(20_000, "sudah", purpose="DEPOSIT"), ambil(30_000, "bulan lalu", dari=lalu)
+    url, isi = reverse("kas_keluar"), lambda r: r.content.decode().split("<tbody>")[-1]  # noqa: E731
+    r = owner_client.get(url)
+    assert "es batu" in isi(r) and "sudah" in isi(r) and "bulan lalu" not in isi(r)
+    assert "sudah" not in isi(owner_client.get(url, {"belum": "on"}))
+    r = owner_client.get(url, {"outlet": kemang.pk, "dari": lalu.business_date, "sampai": HARI})
+    assert "bulan lalu" in isi(r) and "es batu" not in isi(r)
+    assert "Belum ada kas keluar di tanggal ini." in teks(owner_client.get(url, {"outlet": kemang.pk}))
+    CashMovement.objects.update(purpose="DEPOSIT")
+    assert "sudah dipilih jenisnya" in teks(owner_client.get(url, {"belum": "on"}))
+    monkeypatch.setattr("finance.views.ROWS", 1)
+    assert "Baru 1 kas keluar terbaru yang tampil." in teks(owner_client.get(url))
+
+
+def test_kas_dari_hp_belum_punya_jenis(client, auth, kasir):  # noqa: F811
+    shift = uuid.uuid4()
+    es = cash_moved(shift, kasir)
+    assert push(client, auth, shift_opened(shift, kasir), es)[0] == ["ok", "ok"]
+    assert (CashMovement.objects.get().purpose, CashMovement.objects.get().category) == ("", None)
+    CashMovement.objects.update(purpose="DEPOSIT")
+    assert push(client, auth, es)[0] == ["duplicate"] and CashMovement.objects.get().purpose == "DEPOSIT"  # HP mengirim ulang
+
+
+def test_kas_keluar_usaha_lain_tidak_tersentuh(owner_client, ambil):
+    punya = ambil(15_000)
+    lain = Tenant.objects.create(name="Usaha lain")
+    CashMovement.objects.filter(pk=punya.pk).update(tenant=lain)
+    owner_client.post(reverse("kas_keluar"), {f"jenis_{punya.pk.hex}": "DEPOSIT", f"initial-jenis_{punya.pk.hex}": ""})
+    assert CashMovement.all_tenants.get(pk=punya.pk).purpose == "" and "es batu" not in teks(owner_client.get(reverse("kas_keluar")))
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index 7b5b79d..da0d428 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/", "/kas-keluar/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index 139f86b..d3f9b0c 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -31,7 +31,7 @@ def menu(client, url):
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
     ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"),
-    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"),
+    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"), ("kas_keluar", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index c969af1..a84c42a 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -17,7 +17,7 @@ from tests.factories import make_sale, make_shift, make_staff
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
               "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
-              "pengeluaran_list", "pengeluaran_create"]
+              "pengeluaran_list", "pengeluaran_create", "kas_keluar"]
 
 
 @pytest.fixture
```

**`docs/DESAIN-TEKNIS.md`**: §4 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 055a107..7b36b26 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -138,7 +138,7 @@ KaffePOS/
 | Tabel | Kolom utama | Kunci / index |
 |---|---|---|
 | `sales_shift` | outlet_id, device_id, staff_id, opened_at, opening_cash, business_date, closed_at, closed_by_id, counted_cash, expected_cash, reported_count & reported_total (jumlah & total penjualan versi HP), received_at | index (tenant, business_date) |
-| `sales_cashmovement` | shift_id, staff_id, at, direction (IN/OUT), amount, note | index shift_id |
+| `sales_cashmovement` | shift_id, staff_id, at, direction (IN/OUT), amount, note, purpose (kas keluar: EXPENSE/DEPOSIT/PURCHASE, kosong = belum dipilih owner), category_id (hanya EXPENSE) | index shift_id |
 | `sales_sale` | outlet_id, device_id, shift_id, staff_id, receipt_no, created_at, received_at, business_date, local_hour, customer_label, member_id, member_ref, subtotal, discount_total, discount_reason, tax_total, rounding, total, tax_enabled, tax_rate_bp, tax_inclusive, rounding_unit, status (COMPLETED/VOIDED), voided_at, voided_by_id, void_approved_by_id, void_reason, voided_on_dashboard, discount_approved_by_id, stamps_earned, flags, duration_s, online | index (tenant, business_date, outlet_id), shift_id, receipt_no, member_id |
 | `sales_saleitem` | sale_id, product_id (tanpa FK), name, category_name, qty, unit_price, modifiers_total, discount, line_total, cost (HPP seluruh qty saat diterima, NULL = belum diketahui), is_reward, earns_stamp, note | index sale_id |
 | `sales_saleitemmodifier` | sale_item_id, option_id (tanpa FK), group_name, name, price_delta | index sale_item_id |
@@ -527,6 +527,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
 | `/pengeluaran/`, `/pengeluaran/baru/`, `/pengeluaran/<id>/batal/` | Pengeluaran per tanggal dan outlet. Salah catat dibatalkan, dan pembatalannya masuk audit log; hanya owner |
+| `/kas-keluar/` | Memilih jenis tiap kas keluar dari HP: satu kategori pengeluaran, setoran ke owner, atau beli bahan; perubahannya masuk audit log; hanya owner |
 | `/biaya/`, `/biaya/baru/`, `/biaya/<id>/` | Kategori pengeluaran, dan mana yang masuk laba rugi; perubahannya masuk audit log; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| `es batu` Rp15.000 dipilih `Lain-lain` | `EXPENSE` dengan kategori `Lain-lain`; audit log `Kas keluar <tanggal> Gerobak Sudirman Rp15.000 (es batu): Belum dipilih → Lain-lain` |
| `titip bos` Rp500.000 dipilih `Setoran ke owner` | `DEPOSIT`, tanpa kategori |
| Dua tab: tab pertama memilih `DEPOSIT`, tab kedua yang lama menyimpan baris lain | Kedua perubahan tersimpan |
| Simpan tanpa mengubah apa pun | `Tidak ada yang berubah.`, tanpa audit log |
| Jenis `NGAWUR` atau kategori usaha lain (salah) | `Masukkan pilihan yang valid`, baris lain di form itu juga tidak tersimpan |
| Kas keluar milik usaha lain dikirim lewat form (salah) | Tidak berubah |

## Kriteria selesai

- [ ] Semua test `test_finance.py` dan `test_api_push.py` lulus.
- [ ] Migration hanya berisi dua `AddField`. Kas yang sudah ada menjadi `Belum dipilih`.
- [ ] `backend/api/` tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_reports_views.py tests/test_api_push.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `218 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
- `makemigrations --check` melaporkan perubahan.
