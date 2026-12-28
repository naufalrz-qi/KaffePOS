# T85: Owner mencatat dan membatalkan pengeluaran

- Kotak: C
- Fitur: Keuangan (Paket 10)
- Bergantung pada: T84

## Tujuan

Gaji, sewa, listrik, dan biaya lain yang tidak lewat laci kasir bisa dicatat di dashboard, per outlet atau Umum. Salah catat dibatalkan, tidak dihapus.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 6
- `backend/reports/filters.py`: `ReportFilter` dan `presets`
- `backend/stock/forms.py`: `DocForm`, contoh ID catatan yang dibuat saat form dibuka

## Boleh diubah

- `backend/finance/models.py` (ubah)
- `backend/finance/migrations/0002_pengeluaran.py` (baru)
- `backend/finance/forms.py` (baru)
- `backend/finance/views.py` (ubah)
- `backend/finance/urls.py` (ubah)
- `backend/finance/templates/finance/pengeluaran_list.html` (baru)
- `backend/finance/templates/finance/pengeluaran_form.html` (baru)
- `backend/reports/templates/reports/_filter.html` (ubah)
- `backend/dashboard/templates/dashboard/_menu.html` (ubah)
- `backend/tests/test_finance.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_dashboard_tampilan.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `Expense`: `business_date`, `category`, `outlet` (NULL = Umum), `amount`, `note`, `actor`, `at`, `cancelled_at`.
- `id` dibuat saat form dibuka. Mengirim form yang sama dua kali hanya menyimpan satu catatan. ID milik usaha lain ditolak: `ID catatan ini tidak bisa dipakai. Buka ulang halamannya, lalu isi lagi.`
- Tanggal: hari ini, atau paling lama 366 hari yang lalu. Jumlah: 1 sampai 100.000.000.000.
- Membatalkan hanya mengisi `cancelled_at`, sekali, dan masuk audit log. Catatannya tetap tampil dengan tanda `Dibatalkan`, tetapi keluar dari total.
- `FinanceFilter` memakai aturan tanggal dan outlet yang sama dengan laporan. Tanpa pilihan, yang tampil bulan ini.
- Paling banyak 200 baris yang tampil, dan halaman mengatakannya. Total tetap dihitung dari semua catatan.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T85-catat-pengeluaran.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/finance/models.py`**: `Expense`.

```diff
diff --git a/backend/finance/models.py b/backend/finance/models.py
index 1094930..a7335f1 100644
--- a/backend/finance/models.py
+++ b/backend/finance/models.py
@@ -1,9 +1,12 @@
 """Pengeluaran usaha (docs/DESAIN-TEKNIS.md §4 dan §7.7). Hanya owner yang melihatnya."""
 import uuid
 
+from django.conf import settings
 from django.core.exceptions import ValidationError
 from django.db import models
+from django.utils import timezone
 
+from core.audit import rupiah
 from core.tenancy import TenantScoped, current_tenant_id
 
 
@@ -35,3 +38,22 @@ class ExpenseCategory(TenantScoped):
             for name, in_profit in cls.DEFAULTS:
                 cls.objects.get_or_create(pk=uuid.uuid5(current_tenant_id(), name), defaults={"name": name, "in_profit": in_profit})
         return cls.objects.all()
+
+
+class Expense(TenantScoped):
+    """Pengeluaran yang dicatat owner di dashboard. Salah catat dibatalkan, tidak diubah dan tidak dihapus."""
+    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
+    business_date = models.DateField()
+    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT, related_name="+")
+    outlet = models.ForeignKey("core.Outlet", on_delete=models.PROTECT, null=True, related_name="+")  # null = Umum, bukan biaya satu outlet
+    amount = models.BigIntegerField()
+    note = models.CharField(max_length=200, blank=True)
+    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
+    at = models.DateTimeField(default=timezone.now)
+    cancelled_at = models.DateTimeField(null=True)
+
+    class Meta:
+        indexes = [models.Index(fields=["tenant", "business_date"])]
+
+    def __str__(self):
+        return f"{self.category} {self.business_date:%d/%m/%Y} Rp{rupiah(self.amount)}"
```

**`backend/finance/migrations/0002_pengeluaran.py`**: dibuat oleh `makemigrations`.

```diff
diff --git a/backend/finance/migrations/0002_pengeluaran.py b/backend/finance/migrations/0002_pengeluaran.py
new file mode 100644
index 0000000..a6baceb
--- /dev/null
+++ b/backend/finance/migrations/0002_pengeluaran.py
@@ -0,0 +1,35 @@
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
+        ('core', '0007_aksi_audit_member'),
+        ('finance', '0001_kategori_pengeluaran'),
+        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
+    ]
+
+    operations = [
+        migrations.CreateModel(
+            name='Expense',
+            fields=[
+                ('id', models.UUIDField(default=uuid.uuid7, editable=False, primary_key=True, serialize=False)),
+                ('business_date', models.DateField()),
+                ('amount', models.BigIntegerField()),
+                ('note', models.CharField(blank=True, max_length=200)),
+                ('at', models.DateTimeField(default=django.utils.timezone.now)),
+                ('cancelled_at', models.DateTimeField(null=True)),
+                ('actor', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to=settings.AUTH_USER_MODEL)),
+                ('category', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='+', to='finance.expensecategory')),
+                ('outlet', models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.outlet')),
+                ('tenant', models.ForeignKey(editable=False, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='core.tenant')),
+            ],
+            options={
+                'indexes': [models.Index(fields=['tenant', 'business_date'], name='finance_exp_tenant__587de0_idx')],
+            },
+        ),
+    ]
```

**`backend/finance/forms.py`**: `FinanceFilter` dan `ExpenseForm`.

```diff
diff --git a/backend/finance/forms.py b/backend/finance/forms.py
new file mode 100644
index 0000000..fc58957
--- /dev/null
+++ b/backend/finance/forms.py
@@ -0,0 +1,53 @@
+"""Form dan filter keuangan."""
+import uuid
+from datetime import timedelta
+
+from django import forms
+from django.utils import timezone
+
+from core.models import Outlet
+from core.tenancy import current_tenant_id
+from dashboard.forms import NumberField
+from reports.filters import MAX_DAYS, ReportFilter
+
+from .models import Expense, ExpenseCategory
+
+
+class FinanceFilter(ReportFilter):
+    """Filter laporan tanpa pilihan staf, karena pengeluaran dan laba bukan milik satu staf."""
+
+    def __init__(self, data, user):
+        super().__init__(data, user)
+        del self.fields["staf"]
+
+
+class ExpenseForm(forms.Form):
+    """ID-nya dibuat saat form dibuka, jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan."""
+    id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid7)
+    business_date = forms.DateField(label="Tanggal", initial=timezone.localdate, widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
+    category = forms.ModelChoiceField(label="Kategori", queryset=ExpenseCategory.all_tenants.none(), empty_label="Pilih kategori")
+    outlet = forms.ModelChoiceField(label="Outlet", queryset=Outlet.all_tenants.none(), required=False, empty_label="Umum",
+                                    help_text="Pilih Umum kalau bukan biaya satu outlet, misalnya gaji peracik di gudang.")
+    amount = NumberField(label="Jumlah (Rp)", min_value=1, max_value=10**11)
+    note = forms.CharField(label="Catatan", max_length=200, required=False)
+
+    def __init__(self, *args, **kwargs):
+        super().__init__(*args, **kwargs)
+        self.fields["category"].queryset = ExpenseCategory.ready().filter(is_active=True)
+        self.fields["outlet"].queryset = Outlet.objects.order_by("name")
+
+    def clean_id(self):
+        if Expense.all_tenants.filter(pk=self.cleaned_data["id"]).exclude(tenant=current_tenant_id()).exists():
+            raise forms.ValidationError("ID catatan ini tidak bisa dipakai. Buka ulang halamannya, lalu isi lagi.")
+        return self.cleaned_data["id"]
+
+    def clean_business_date(self):
+        date, today = self.cleaned_data["business_date"], timezone.localdate()
+        if not today - timedelta(MAX_DAYS) <= date <= today:
+            raise forms.ValidationError(f"Isi hari ini, atau paling lama {MAX_DAYS} hari yang lalu.")
+        return date
+
+    def save(self, actor):
+        """False kalau catatan ini sudah tersimpan sebelumnya."""
+        data = dict(self.cleaned_data)
+        return Expense.objects.get_or_create(pk=data.pop("id"), defaults=data | {"actor": actor})[1]
```

**`backend/finance/views.py`**: `FilteredPage`, `ExpenseList`, `ExpenseCreate`, dan `ExpenseCancel`.

```diff
diff --git a/backend/finance/views.py b/backend/finance/views.py
index 27f95f0..4fd8803 100644
--- a/backend/finance/views.py
+++ b/backend/finance/views.py
@@ -1,19 +1,85 @@
 """Halaman keuangan di dashboard. Hanya owner, karena menampilkan harga modal dan laba."""
-from django.views.generic import ListView
+from datetime import timedelta
 
+from django.contrib import messages
+from django.db.models import Q, Sum
+from django.shortcuts import get_object_or_404, redirect
+from django.urls import reverse, reverse_lazy
+from django.utils import timezone
+from django.views.generic import FormView, ListView, TemplateView, View
+
+from core.audit import record
+from core.models import AuditLog
 from dashboard.views import OwnerRequired
+from reports.filters import presets
+
+from .forms import ExpenseForm, FinanceFilter
+from .models import Expense, ExpenseCategory
 
-from .models import ExpenseCategory
+ROWS = 200  # baris terbanyak di satu halaman
 
 
 class FinancePage(OwnerRequired):
     """Halaman di menu Keuangan. `tab` adalah tautan yang ditandai di finance/base.html."""
-    tab = "biaya_list"
-    tabs = [("biaya_list", "Kategori")]
+    tab = "pengeluaran_list"
+    tabs = [("pengeluaran_list", "Pengeluaran"), ("biaya_list", "Kategori")]
+
+
+class FilteredPage(FinancePage, TemplateView):
+    """Halaman dengan filter tanggal dan outlet. Tanpa pilihan, yang tampil bulan ini."""
+
+    def get_context_data(self, **kwargs):
+        today, data = timezone.localdate(), self.request.GET.copy()
+        data.setdefault("dari", today.replace(day=1).isoformat())
+        data.setdefault("sampai", today.isoformat())
+        last = today.replace(day=1) - timedelta(1)
+        form = FinanceFilter(data, self.request.user)
+        context = super().get_context_data(form=form, query=data.urlencode(), **kwargs,
+                                           presets=[*presets(today), ("Bulan lalu", last.replace(day=1), last)])
+        return context | (self.figures(form, **form.cleaned_data) if form.is_valid() else {})
+
+    def figures(self, form, dari, sampai, outlet):
+        """Isi halaman untuk filter yang sah."""
+        raise NotImplementedError
+
+
+class ExpenseList(FilteredPage):
+    template_name = "finance/pengeluaran_list.html"
+
+    def figures(self, form, dari, sampai, outlet):
+        found = Expense.objects.filter(business_date__range=(dari, sampai))
+        if outlet:
+            found = found.filter(outlet=outlet)
+        rows = found.select_related("category", "outlet", "actor").defer("outlet__qris_image").order_by("-business_date", "-at")[:ROWS + 1]
+        return {"rows": rows[:ROWS], "more": len(rows) > ROWS, "total": found.aggregate(n=Sum("amount", filter=Q(cancelled_at=None)))["n"] or 0}
+
+
+class ExpenseCreate(FinancePage, FormView):
+    template_name = "finance/pengeluaran_form.html"
+    form_class = ExpenseForm
+    success_url = reverse_lazy("pengeluaran_list")
+
+    def form_valid(self, form):
+        if form.save(self.request.user):
+            messages.info(self.request, "Pengeluaran tersimpan.")
+        else:
+            messages.info(self.request, "Pengeluaran ini sudah tersimpan sebelumnya. Kalau isinya salah, batalkan lalu catat ulang.")
+        return super().form_valid(form)
+
+
+class ExpenseCancel(FinancePage, View):
+    http_method_names = ["post"]
+
+    def post(self, request, pk):
+        expense = get_object_or_404(Expense.objects.select_related("category"), pk=pk)
+        if Expense.objects.filter(pk=pk, cancelled_at=None).update(cancelled_at=timezone.now()):
+            record(AuditLog.Action.UPDATE, expense, f"Pengeluaran {expense}: dibatalkan", actor=request.user)
+        return redirect(f"{reverse('pengeluaran_list')}?{request.GET.urlencode()}")
 
 
 class CategoryList(FinancePage, ListView):
     template_name = "finance/biaya_list.html"
+    tab = "biaya_list"
 
     def get_queryset(self):
         return ExpenseCategory.ready().order_by("-is_active", "-in_profit", "name")
```

**`backend/finance/urls.py`**: tiga alamat.

```diff
diff --git a/backend/finance/urls.py b/backend/finance/urls.py
index 4d31257..d04ca81 100644
--- a/backend/finance/urls.py
+++ b/backend/finance/urls.py
@@ -6,6 +6,9 @@ from . import views
 from .models import ExpenseCategory
 
 urlpatterns = [
+    path("pengeluaran/", views.ExpenseList.as_view(), name="pengeluaran_list"),
+    path("pengeluaran/baru/", views.ExpenseCreate.as_view(), name="pengeluaran_create"),
+    path("pengeluaran/<uuid:pk>/batal/", views.ExpenseCancel.as_view(), name="pengeluaran_batal"),
     path("biaya/", views.CategoryList.as_view(), name="biaya_list"),
     *crud(ExpenseCategory, ["name", "in_profit", "is_active"], [], "biaya", "Kategori pengeluaran")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/finance/templates/finance/pengeluaran_list.html`**: daftar dan totalnya.

```diff
diff --git a/backend/finance/templates/finance/pengeluaran_list.html b/backend/finance/templates/finance/pengeluaran_list.html
new file mode 100644
index 0000000..0ea0981
--- /dev/null
+++ b/backend/finance/templates/finance/pengeluaran_list.html
@@ -0,0 +1,16 @@
+{% extends "finance/base.html" %}{% load rupiah %}
+{% block isi %}
+<h2>Pengeluaran</h2>
+<p><a href="{% url 'pengeluaran_create' %}" role="button">Catat pengeluaran</a></p>
+{% include "reports/_filter.html" %}
+{% if rows is not None %}
+<p>Total: <strong>Rp{{ total|rupiah }}</strong></p>
+{% if more %}<p><small>Baru {{ rows|length }} catatan terbaru yang tampil. Persempit tanggalnya untuk melihat yang lain.</small></p>{% endif %}
+<div class="overflow-auto"><table><thead><tr><th class="barang">Kategori</th><th class="angka">Jumlah</th><th>Tanggal</th><th class="barang">Outlet</th><th></th></tr></thead><tbody>
+{% for e in rows %}<tr><td class="barang">{{ e.category.name }}{% if e.note %}<br><small>{{ e.note }}</small>{% endif %}{% if e.cancelled_at %} <mark class="info">Dibatalkan</mark>{% endif %}</td>
+<td class="angka">{{ e.amount|rupiah }}</td><td>{{ e.business_date|date:"d/m/Y" }}<br><small>{{ e.actor.display_name }}</small></td><td class="barang">{{ e.outlet.name|default:"Umum" }}</td>
+<td>{% if not e.cancelled_at %}<form method="post" action="{% url 'pengeluaran_batal' e.pk %}?{{ query }}" onsubmit="return confirm('Batalkan pengeluaran ini?')">{% csrf_token %}<button class="secondary">Batalkan</button></form>{% endif %}</td></tr>
+{% empty %}<tr><td colspan="5">Belum ada pengeluaran di tanggal ini.</td></tr>{% endfor %}
+</tbody></table></div>
+{% endif %}
+{% endblock %}
```

**`backend/finance/templates/finance/pengeluaran_form.html`**: form.

```diff
diff --git a/backend/finance/templates/finance/pengeluaran_form.html b/backend/finance/templates/finance/pengeluaran_form.html
new file mode 100644
index 0000000..716e7b9
--- /dev/null
+++ b/backend/finance/templates/finance/pengeluaran_form.html
@@ -0,0 +1,6 @@
+{% extends "finance/base.html" %}
+{% block isi %}
+<h2>Catat pengeluaran</h2>
+<p><small>Beli bahan dicatat di <a href="{% url 'pembelian_create' %}">Pembelian</a>, bukan di sini, supaya biayanya tidak terhitung dua kali.</small></p>
+<form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit">Simpan</button></form>
+{% endblock %}
```

**`backend/reports/templates/reports/_filter.html`**: pilihan staf dan tombol Excel hanya tampil di form yang punya pilihan staf.

```diff
diff --git a/backend/reports/templates/reports/_filter.html b/backend/reports/templates/reports/_filter.html
index edc6d76..44f1b99 100644
--- a/backend/reports/templates/reports/_filter.html
+++ b/backend/reports/templates/reports/_filter.html
@@ -5,9 +5,9 @@
     <label>Dari {{ form.dari }}{{ form.dari.errors }}</label>
     <label>Sampai {{ form.sampai }}{{ form.sampai.errors }}</label>
     <label>Outlet {{ form.outlet }}{{ form.outlet.errors }}</label>
-    <label>Staf {{ form.staf }}{{ form.staf.errors }}</label>
+    {% if form.staf %}<label>Staf {{ form.staf }}{{ form.staf.errors }}</label>{% endif %}
     {% if form.struk %}<label>No struk <small>(semua tanggal)</small> {{ form.struk }}</label>
     <label>{{ form.tinjau }} {{ form.tinjau.label }}</label>{% endif %}
-    <div class="aksi"><button type="submit">Tampilkan</button>{% if not form.struk %} <a role="button" class="secondary" href="{% url 'laporan_excel' %}?{{ query }}">Unduh Excel</a>{% endif %}</div>
+    <div class="aksi"><button type="submit">Tampilkan</button>{% if form.staf and not form.struk %} <a role="button" class="secondary" href="{% url 'laporan_excel' %}?{{ query }}">Unduh Excel</a>{% endif %}</div>
   </div>
 </form>
```

**`backend/dashboard/templates/dashboard/_menu.html`**: menu Keuangan membuka Pengeluaran.

```diff
diff --git a/backend/dashboard/templates/dashboard/_menu.html b/backend/dashboard/templates/dashboard/_menu.html
index fc022fd..cd1e1a8 100644
--- a/backend/dashboard/templates/dashboard/_menu.html
+++ b/backend/dashboard/templates/dashboard/_menu.html
@@ -5,7 +5,7 @@
 <a href="{% url 'laporan' %}"{% if bagian|slice:":7" == "laporan" %} aria-current="page"{% endif %}>Laporan</a>
 <a href="{% url 'botol_list' %}"{% if bagian in "bahan bahan_stok botol minimum resep pembelian racik kirim retur hitung rusak catatan" %} aria-current="page"{% endif %}>Stok</a>
 {% if request.user.role == "OWNER" %}
-<a href="{% url 'biaya_list' %}"{% if bagian in "biaya" %} aria-current="page"{% endif %}>Keuangan</a>
+<a href="{% url 'pengeluaran_list' %}"{% if bagian in "pengeluaran biaya" %} aria-current="page"{% endif %}>Keuangan</a>
 <details{% if terbuka %} open{% endif %}><summary{% if bagian in "produk kategori modifier opsi staf member stamp usaha outlet device audit" %} aria-current="true"{% endif %}>Kelola</summary>
   <div class="kelola">
     <div><small>Katalog</small>
```

**`backend/tests/test_finance.py`**: test pengeluaran.

```diff
diff --git a/backend/tests/test_finance.py b/backend/tests/test_finance.py
index 84cc496..8d5254b 100644
--- a/backend/tests/test_finance.py
+++ b/backend/tests/test_finance.py
@@ -1,10 +1,17 @@
 """Pengeluaran dan laba rugi (docs/DESAIN-TEKNIS.md §7.7)."""
 import re
+import uuid
+from datetime import timedelta
 
+import pytest
 from django.urls import reverse
+from django.utils import timezone
 
-from core.models import AuditLog
-from finance.models import ExpenseCategory
+from core.models import AuditLog, Outlet, Tenant
+from core.tenancy import tenant_context
+from finance.models import Expense, ExpenseCategory
+
+HARI = timezone.localdate()
 
 
 def baris(html):
@@ -36,3 +43,88 @@ def test_owner_mengubah_kategori(owner_client):
 
 def test_menu_keuangan_hanya_untuk_owner(manager_client):
     assert "Keuangan" not in manager_client.get("/").content.decode()
+
+
+def isian(kategori, jumlah="150.000", **lain):
+    return {"id": uuid.uuid4(), "business_date": HARI, "category": ExpenseCategory.ready().get(name=kategori).pk, "outlet": "", "amount": jumlah, "note": ""} | lain
+
+
+def teks(r):
+    return " ".join(re.sub("<[^>]+>", " ", r.content.decode()).split())
+
+
+def test_owner_mencatat_dan_membatalkan_pengeluaran(owner_client, owner, outlet):
+    data = isian("Gaji", "1.500.000", outlet=outlet.pk, note="Andi, Desember")
+    for pesan in ("Pengeluaran tersimpan.", "sudah tersimpan sebelumnya"):  # tombol Simpan tertekan dua kali
+        assert pesan in teks(owner_client.post(reverse("pengeluaran_create"), data, follow=True))
+    owner_client.post(reverse("pengeluaran_create"), isian("Bensin dan parkir"))
+    satu = Expense.objects.get(amount=1_500_000)
+    assert (satu.pk, satu.business_date, satu.category.name, satu.outlet, satu.note, satu.actor) == (data["id"], HARI, "Gaji", outlet, "Andi, Desember", owner)
+    r = owner_client.get(reverse("pengeluaran_list"))
+    tanggal = f"{HARI:%d/%m/%Y} Pak Owner"
+    assert "Total: Rp1.650.000" in teks(r) and baris(r.content.decode()) == [
+        f"Bensin dan parkir 150.000 {tanggal} Umum Batalkan", f"Gaji Andi, Desember 1.500.000 {tanggal} Gerobak Sudirman Batalkan"]
+    batal = reverse("pengeluaran_batal", args=[satu.pk]) + f"?outlet={outlet.pk}"
+    for _ in range(2):
+        r = owner_client.post(batal, follow=True)
+    assert "Total: Rp0" in teks(r) and baris(r.content.decode()) == [f"Gaji Andi, Desember Dibatalkan 1.500.000 {tanggal} Gerobak Sudirman"]
+    assert [a.detail for a in AuditLog.objects.all()] == [f"Pengeluaran Gaji {HARI:%d/%m/%Y} Rp1.500.000: dibatalkan"]
+
+
+@pytest.mark.parametrize("ubah, pesan", [
+    ({"amount": "0"}, "Pastikan nilai ini lebih besar dari atau sama dengan 1."), ({"amount": "-5000"}, "lebih besar dari atau sama dengan 1"),
+    ({"amount": "18.00"}, "Isi dengan bilangan bulat"), ({"amount": "100.000.000.001"}, "lebih kecil dari atau sama dengan 100000000000"),
+    ({"amount": ""}, "tidak boleh kosong"), ({"category": ""}, "tidak boleh kosong"), ({"category": uuid.uuid4()}, "Pilihan"), ({"outlet": "abc"}, "bukan UUID"),
+    ({"business_date": HARI + timedelta(1)}, "Isi hari ini, atau paling lama 366 hari yang lalu."), ({"business_date": HARI - timedelta(367)}, "paling lama 366 hari"),
+    ({"note": "x" * 201}, "201"), ({"id": "abc"}, "UUID")])
+def test_isian_yang_salah_ditolak(owner_client, ubah, pesan):
+    r = owner_client.post(reverse("pengeluaran_create"), isian("Gaji") | ubah)
+    assert r.status_code == 200 and pesan in teks(r) and not Expense.objects.exists()
+
+
+def test_kategori_nonaktif_tidak_bisa_dipilih(owner_client):
+    data = isian("Gaji")
+    ExpenseCategory.objects.filter(name="Gaji").update(is_active=False)
+    assert "Gaji" not in teks(owner_client.get(reverse("pengeluaran_create")))
+    assert owner_client.post(reverse("pengeluaran_create"), data).status_code == 200 and not Expense.objects.exists()
+
+
+def test_pengeluaran_disaring_tanggal_dan_outlet(owner_client, owner, outlet):
+    lain = Outlet.objects.create(code="KMG", name="Kemang")
+    gaji = ExpenseCategory.ready().get(name="Gaji")
+    awal = HARI.replace(day=1)
+    for hari, tempat, jumlah in ((awal, outlet, 1_000), (awal, lain, 20_000), (awal, None, 300_000), (awal - timedelta(1), None, 4_000_000)):
+        Expense.objects.create(business_date=hari, category=gaji, outlet=tempat, amount=jumlah, actor=owner)
+    url = reverse("pengeluaran_list")
+    assert "Total: Rp321.000" in teks(owner_client.get(url))  # tanpa pilihan: bulan ini
+    assert "Total: Rp20.000" in teks(owner_client.get(url, {"outlet": lain.pk}))
+    lalu = awal - timedelta(1)
+    r = owner_client.get(url, {"dari": lalu.replace(day=1), "sampai": lalu})
+    assert "Total: Rp4.000.000" in teks(r) and 'aria-current="true">Bulan lalu</a>' in r.content.decode()
+    r = owner_client.get(url, {"dari": HARI, "sampai": HARI - timedelta(1)})
+    assert "harus sebelum" in teks(r) and "Total:" not in teks(r)
+    assert "Staf" not in r.content.decode().split("<main")[1] and "Unduh Excel" not in teks(r)
+
+
+def test_daftar_panjang_disebutkan_terpotong(owner_client, owner, monkeypatch):
+    monkeypatch.setattr("finance.views.ROWS", 2)
+    gaji = ExpenseCategory.ready().get(name="Gaji")
+    for n in range(3):
+        Expense.objects.create(business_date=HARI, category=gaji, amount=1_000, actor=owner)
+        r = owner_client.get(reverse("pengeluaran_list"))
+        assert ("Baru 2 catatan terbaru yang tampil." in teks(r)) == (n == 2) and len(baris(r.content.decode())) == min(n + 1, 2)
+    assert "Total: Rp3.000" in teks(r)  # jumlahnya tetap dari semua catatan
+
+
+def test_pengeluaran_usaha_lain_tidak_tersentuh(owner_client, owner):
+    lain = Tenant.objects.create(name="Usaha lain")
+    with tenant_context(lain.pk):
+        punya = Expense.objects.create(business_date=HARI, category=ExpenseCategory.objects.create(name="RAHASIA"), amount=77_000, actor=owner)
+    assert "RAHASIA" not in teks(owner_client.get(reverse("pengeluaran_list")))
+    assert owner_client.post(reverse("pengeluaran_batal", args=[punya.pk])).status_code == 404
+    r = owner_client.post(reverse("pengeluaran_create"), isian("Gaji", id=punya.pk))
+    assert "ID catatan ini tidak bisa dipakai." in teks(r)
+    r = owner_client.post(reverse("pengeluaran_create"), isian("Gaji", category=punya.category_id))
+    assert r.status_code == 200 and not Expense.objects.exists() and Expense.all_tenants.get().cancelled_at is None
+    owner_client.post(reverse("biaya_create"), {"name": "RAHASIA", "in_profit": "on", "is_active": "on"})
+    assert ExpenseCategory.objects.filter(name="RAHASIA").exists()  # nama di usaha lain tidak dianggap kembar
```

**`backend/tests/test_dashboard_crud.py`**: halaman baru ditolak untuk manager.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index af36244..7b5b79d 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -67,7 +67,7 @@ def test_angka_yang_meragukan_ditolak(ketik, hasil):
 
 @pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/",
                                   "/botol/{id}/", "/botol/minimum/", "/botol/minimum/{id}/", "/resep/", "/resep/{id}/",
-                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/",
+                                  "/pembelian/", "/pembelian/baru/", "/hitung/baru/", "/rusak/baru/", "/pengeluaran/", "/pengeluaran/baru/", "/pengeluaran/{id}/batal/",
                                   "/racik/", "/racik/baru/{id}/", "/kirim/", "/kirim/baru/{id}/", "/retur/baru/{id}/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan", "biaya") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
```

**`backend/tests/test_dashboard_tampilan.py`**: menu yang menyala, tabel yang bisa digulir, dan angka rata kanan di halaman baru.

```diff
diff --git a/backend/tests/test_dashboard_tampilan.py b/backend/tests/test_dashboard_tampilan.py
index ad91e58..139f86b 100644
--- a/backend/tests/test_dashboard_tampilan.py
+++ b/backend/tests/test_dashboard_tampilan.py
@@ -31,7 +31,7 @@ def menu(client, url):
 @pytest.mark.parametrize("halaman, label", [
     ("home", "Beranda"), ("transaksi", "Transaksi"), ("laporan", "Laporan"), ("laporan_produk", "Laporan"), ("bahan_list", "Stok"),
     ("botol_list", "Stok"), ("minimum", "Stok"), ("resep_list", "Stok"), ("pembelian_list", "Stok"), ("pembelian_create", "Stok"), ("racik_list", "Stok"), ("kirim_list", "Stok"), ("hitung_list", "Stok"), ("rusak_create", "Stok"),
-    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"),
+    ("biaya_list", "Keuangan"), ("biaya_create", "Keuangan"), ("pengeluaran_list", "Keuangan"), ("pengeluaran_create", "Keuangan"),
     ("produk_list", "Produk"), ("produk_create", "Produk"), ("kategori_list", "Kategori"), ("modifier_list", "Modifier"),
     ("opsi_list", "Opsi"), ("staf_list", "Staf"), ("member_list", "Member"), ("stamp", "Stamp"), ("usaha", "Usaha"),
     ("outlet_list", "Outlet"), ("device_create", "Device"), ("audit", "Audit log")])
@@ -68,7 +68,7 @@ def kolom_angka(html):
 
 @pytest.mark.parametrize("halaman, angka", [
     ("produk_list", {"Harga"}), ("kategori_list", {"Urutan"}), ("outlet_list", set()), ("staf_list", set()),
-    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}), ("biaya_list", set()),
+    ("device_list", {"Data menunggu (saat sync terakhir)"}), ("bahan_list", {"Stok", "Harga rata-rata", "Nilai stok"}), ("biaya_list", set()), ("pengeluaran_list", {"Jumlah"}),
     ("pembelian_list", {"Total"}), ("racik_list", {"Takaran", "Jadi", "HPP per botol"}), ("kirim_list", {"Botol", "Nilai"}),
     ("resep_list", {"Sekali racik", "Perkiraan HPP", "Harga jual", "Selisih"}),
     ("botol_list", {"Gudang", "Gerobak Sudirman", "HPP di gudang", "Harga jual"})])
```

**`backend/tests/test_isolation.py`**: data usaha lain tidak terlihat di halaman baru.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 78cc3be..c969af1 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -16,7 +16,8 @@ from tests.factories import make_sale, make_shift, make_staff
 
 LIST_PAGES = ["outlet_list", "kategori_list", "produk_list", "modifier_list", "opsi_list", "staf_list", "device_list",
               "member_list", "stamp", "bahan_list", "botol_list", "minimum", "resep_list",
-              "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list"]
+              "pembelian_list", "pembelian_create", "racik_list", "kirim_list", "hitung_list", "hitung_create", "rusak_create", "biaya_list",
+              "pengeluaran_list", "pengeluaran_create"]
 
 
 @pytest.fixture
```

**`docs/DESAIN-TEKNIS.md`**: §4 dan §8.1.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index 63f02a6..055a107 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -179,6 +179,7 @@ KaffePOS/
 | Tabel | Kolom utama | Kunci / index |
 |---|---|---|
 | `finance_expensecategory` | name, in_profit (mati = hanya masuk arus kas), is_active | — |
+| `finance_expense` | business_date, category_id, outlet_id (NULL = Umum), amount, note, actor_id, at, cancelled_at | index (tenant, business_date) |
 
 Kategori awal dibuat saat halaman Keuangan pertama kali dibuka, dengan ID = UUIDv5 dari ID usaha dan namanya.
 
@@ -525,6 +526,7 @@ Django templates + satu file CSS ringan tanpa proses build (Pico.css). Tanpa HTM
 | `/kirim/`, `/kirim/baru/<id outlet>/`, `/retur/baru/<id outlet>/` | Kirim botol ke outlet dan retur ke gudang; hanya owner |
 | `/hitung/`, `/hitung/baru/`, `/hitung/baru/<id outlet>/` | Hitung stok di gudang (hanya owner) atau satu outlet. Manager hanya outletnya, tanpa nilai rupiah |
 | `/rusak/baru/`, `/rusak/baru/<id outlet>/` | Barang rusak di gudang (hanya owner) atau satu outlet; daftarnya di `/hitung/`. Manager hanya outletnya |
+| `/pengeluaran/`, `/pengeluaran/baru/`, `/pengeluaran/<id>/batal/` | Pengeluaran per tanggal dan outlet. Salah catat dibatalkan, dan pembatalannya masuk audit log; hanya owner |
 | `/biaya/`, `/biaya/baru/`, `/biaya/<id>/` | Kategori pengeluaran, dan mana yang masuk laba rugi; perubahannya masuk audit log; hanya owner |
 | `/outlet`, `/device`, `/menu`, `/staf`, `/stamp`, `/member`, `/audit`, `/usaha` | Kelola data master, member, audit log, profil usaha |
 
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Gaji, Rp1.500.000, Gerobak Sudirman, tombol Simpan tertekan dua kali | Satu catatan, pesan kedua `Pengeluaran ini sudah tersimpan sebelumnya. ...` |
| Bensin dan parkir, Rp150.000, tanpa outlet | Tercatat di `Umum` |
| Catatan gaji dibatalkan dua kali | Tanda `Dibatalkan`, satu baris audit log `Pengeluaran Gaji <tanggal> Rp1.500.000: dibatalkan` |
| Jumlah `0`, `-5000`, atau `18.00` (salah) | Ditolak form, tidak ada yang tersimpan |
| Tanggal besok, atau 367 hari lalu (salah) | `Isi hari ini, atau paling lama 366 hari yang lalu.` |
| Membatalkan pengeluaran usaha lain (salah) | 404 |

## Kriteria selesai

- [ ] Semua test `test_finance.py` lulus, dan test laporan lama tidak berubah.
- [ ] Migration hanya membuat satu tabel dan satu index.
- [ ] Halaman laporan yang lama masih punya pilihan staf dan tombol `Unduh Excel`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_finance.py tests/test_dashboard_crud.py tests/test_dashboard_tampilan.py tests/test_isolation.py tests/test_reports_views.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `178 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
- `makemigrations --check` melaporkan perubahan.
