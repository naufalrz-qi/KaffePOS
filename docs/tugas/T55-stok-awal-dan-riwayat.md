# T55: Owner mengisi stok awal dan melihat riwayat stok

- Kotak: C
- Fitur: Buku stok (Paket 7)
- Bergantung pada: T54

## Tujuan

Owner bisa memasukkan stok yang sudah ada di gudang beserta harganya, melihat setiap gerakan, dan membatalkan stok awal yang salah isi.

## Wajib dibaca

- `backend/stock/ledger.py`: `receive`, `cancel`, `live_opening`, `is_blank`
- `backend/loyalty/views.py`: `MemberDetail`, pola halaman yang ditiru
- `backend/loyalty/templates/loyalty/member_detail.html`: gaya riwayat dan tombol yang meminta konfirmasi

## Boleh diubah

- `backend/stock/views.py` (ubah)
- `backend/stock/urls.py` (ubah)
- `backend/stock/templates/stock/bahan_stok.html` (buat)
- `backend/stock/templates/stock/bahan_list.html` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `backend/tests/test_dashboard_crud.py` (ubah)
- `backend/tests/test_isolation.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alamat: `/bahan/<id>/stok/` (`bahan_stok`). Hanya owner; bahan usaha lain 404.
- Form stok awal hanya tampil kalau buku bahan itu kosong atau semua isinya sudah dibatalkan.
- Jumlah 1 sampai 1.000.000.000. Total harga 1 sampai 100.000.000.000, untuk seluruh jumlah, bukan per satuan.
- Pemeriksaan "sudah diisi" dilakukan setelah barangnya dikunci, supaya tombol yang tertekan dua kali tidak menggandakan stok. Pesannya: `Stok awal sudah diisi. Batalkan dulu kalau angkanya salah.`
- Tombol `Batalkan stok awal` hanya tampil selama stok awalnya masih berlaku, dan meminta konfirmasi. Yang dibatalkan tetap ada di riwayat.
- Riwayat: 100 gerakan terakhir, yang terbaru di atas, dengan nama pencatatnya.
- Tidak dicatat di audit log, karena buku stok sendiri sudah menyimpan pencatat dan waktunya, dan tidak bisa diubah.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T55-stok-awal-dan-riwayat.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/views.py`**: `OpeningForm` dan `ItemStock`.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index 3d37bf8..2f24bdb 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -1,9 +1,15 @@
 """Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
-from django.views.generic import ListView
+from django import forms
+from django.contrib import messages
+from django.shortcuts import get_object_or_404, redirect
+from django.views.generic import ListView, TemplateView
 
 from dashboard.views import OwnerRequired
 
-from .models import Item
+from . import ledger
+from .models import Item, StockEntry
+
+Kind = StockEntry.Kind
 
 
 class ItemList(OwnerRequired, ListView):
@@ -11,3 +17,40 @@ class ItemList(OwnerRequired, ListView):
 
     def get_queryset(self):
         return Item.objects.order_by("-is_active", "name")
+
+
+class OpeningForm(forms.Form):
+    qty = forms.IntegerField(min_value=1, max_value=10**9)
+    value = forms.IntegerField(label="Total harga (Rp)", min_value=1, max_value=10**11,
+                               help_text="Harga untuk seluruh jumlah di atas, bukan per satuan.")
+
+    def __init__(self, *args, item, **kwargs):
+        super().__init__(*args, **kwargs)
+        self.fields["qty"].label = f"Jumlah ({item.unit})"
+
+
+class ItemStock(OwnerRequired, TemplateView):
+    template_name = "stock/bahan_stok.html"
+
+    def get_context_data(self, pk, **kwargs):
+        item = get_object_or_404(Item, pk=pk)
+        # ponytail: 100 entri terakhir saja, tambah halaman kalau ada yang butuh lebih
+        entries = item.entries.select_related("actor").order_by("-pk")[:100]
+        return super().get_context_data(**{"item": item, "entries": entries, "blank": ledger.is_blank(item),
+                                           "opening": ledger.live_opening(item), "form": OpeningForm(item=item)} | kwargs)
+
+    def post(self, request, pk):
+        item = ledger.lock(get_object_or_404(Item, pk=pk).pk)
+        if "opening" in request.POST:
+            form = OpeningForm(request.POST, item=item)
+            if not ledger.is_blank(item):
+                messages.error(request, "Stok awal sudah diisi. Batalkan dulu kalau angkanya salah.")
+            elif not form.is_valid():
+                return self.render_to_response(self.get_context_data(pk=pk, form=form))
+            else:
+                ledger.receive(item.pk, Kind.OPENING, form.cleaned_data["qty"], form.cleaned_data["value"], actor=request.user)
+        elif "cancel" in request.POST:
+            opening = ledger.live_opening(item)
+            if opening:
+                ledger.cancel(opening, actor=request.user)
+        return redirect("bahan_stok", pk=pk)
```

**`backend/stock/urls.py`**: alamat halaman stok satu bahan.

```diff
diff --git a/backend/stock/urls.py b/backend/stock/urls.py
index 51719d0..e2626c2 100644
--- a/backend/stock/urls.py
+++ b/backend/stock/urls.py
@@ -7,5 +7,6 @@ from .models import Item
 
 urlpatterns = [
     path("bahan/", views.ItemList.as_view(), name="bahan_list"),
+    path("bahan/<uuid:pk>/stok/", views.ItemStock.as_view(), name="bahan_stok"),
     *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan")[1:],  # daftarnya punya halaman sendiri
 ]
```

**`backend/stock/templates/stock/bahan_stok.html`**: angka stok, form stok awal, dan riwayat.

```diff
diff --git a/backend/stock/templates/stock/bahan_stok.html b/backend/stock/templates/stock/bahan_stok.html
new file mode 100644
index 0000000..fcee066
--- /dev/null
+++ b/backend/stock/templates/stock/bahan_stok.html
@@ -0,0 +1,16 @@
+{% extends "dashboard/base.html" %}{% load rupiah %}
+{% block content %}
+<h2>{{ item.name }}</h2>
+{% if item.qty < 0 %}<p><mark class="bahaya">Stok minus: ada barang masuk yang belum dicatat.</mark></p>{% elif item.is_low %}<p><mark>Menipis: di bawah {{ item.min_qty|rupiah }} {{ item.unit }}.</mark></p>{% endif %}
+<p>Stok: <strong>{{ item.qty|rupiah }} {{ item.unit }}</strong><br>Harga rata-rata: <strong>{{ item.cost_label }}</strong><br>Nilai stok: <strong>{{ item.value|rupiah }}</strong></p>
+<p><a href="{% url 'bahan_list' %}">Semua bahan</a></p>
+{% if blank %}<h4>Stok awal</h4>
+<form method="post">{% csrf_token %}{{ form.as_div }}<button type="submit" name="opening" value="1">Simpan stok awal</button></form>{% endif %}
+<h4>Riwayat stok</h4>
+<div class="overflow-auto"><table><thead><tr><th>Waktu (WIB)</th><th>Kejadian</th><th class="angka">Jumlah ({{ item.unit }})</th><th class="angka">Nilai</th><th>Oleh</th></tr></thead><tbody>
+{% for e in entries %}<tr><td>{{ e.at|date:"d/m/y H:i" }}</td><td>{{ e.get_kind_display }}</td>
+<td class="angka">{% if e.qty > 0 %}+{% endif %}{{ e.qty|rupiah }}</td><td class="angka">{% if e.value > 0 %}+{% endif %}{{ e.value|rupiah }}</td><td>{{ e.actor.display_name|default:"-" }}</td></tr>
+{% empty %}<tr><td colspan="5">Belum ada gerakan stok.</td></tr>{% endfor %}
+</tbody></table></div>
+{% if opening %}<form method="post" onsubmit="return confirm('Batalkan stok awal {{ opening.qty|rupiah }} {{ item.unit }}? Setelah itu bisa diisi ulang.')">{% csrf_token %}<button name="cancel" value="1" class="secondary">Batalkan stok awal</button></form>{% endif %}
+{% endblock %}
```

**`backend/stock/templates/stock/bahan_list.html`**: nama bahan menjadi tautan.

```diff
diff --git a/backend/stock/templates/stock/bahan_list.html b/backend/stock/templates/stock/bahan_list.html
index 4debb9e..246ebef 100644
--- a/backend/stock/templates/stock/bahan_list.html
+++ b/backend/stock/templates/stock/bahan_list.html
@@ -3,7 +3,7 @@
 <h2>Stok bahan</h2>
 <p><a href="{% url 'bahan_create' %}" role="button">Tambah bahan</a></p>
 <div class="overflow-auto"><table><thead><tr><th>Nama</th><th class="angka">Stok</th><th class="angka">Harga rata-rata</th><th class="angka">Nilai stok</th><th></th></tr></thead><tbody>
-{% for b in object_list %}<tr><td>{{ b.name }}{% if not b.is_active %} <mark class="info">Nonaktif</mark>{% elif b.is_low %} <mark>Menipis</mark>{% endif %}</td>
+{% for b in object_list %}<tr><td><a href="{% url 'bahan_stok' b.pk %}">{{ b.name }}</a>{% if not b.is_active %} <mark class="info">Nonaktif</mark>{% elif b.is_low %} <mark>Menipis</mark>{% endif %}</td>
 <td class="angka">{% if b.qty < 0 %}<mark class="bahaya">{{ b.qty|rupiah }} {{ b.unit }}</mark>{% else %}{{ b.qty|rupiah }} {{ b.unit }}{% endif %}</td>
 <td class="angka">{{ b.cost_label }}</td><td class="angka">{{ b.value|rupiah }}</td><td><a href="{% url 'bahan_update' b.pk %}">Ubah</a></td></tr>
 {% empty %}<tr><td colspan="5">Belum ada bahan. Tambahkan yang dipakai di resep, termasuk botol kosong, tutup, dan label.</td></tr>{% endfor %}
```

**`backend/tests/test_stock_pages.py`**: test stok awal, batal, dan isian salah.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index 2a67ba8..3ab42d7 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -51,3 +51,29 @@ def test_daftar_menandai_menipis_minus_dan_nonaktif(owner_client, kopi):
     assert '<mark class="bahaya">-1 g</mark>' in owner_client.get(reverse("bahan_list")).content.decode()
     Item.objects.create(name="Sirup lama", is_active=False)
     assert baris(owner_client, "Sirup lama") == "Sirup lama Nonaktif 0 g - 0 Ubah"
+
+
+def test_stok_awal_diisi_sekali_dan_bisa_dibatalkan(owner_client, owner, kopi):
+    url = reverse("bahan_stok", args=[kopi.pk])
+    assert "Simpan stok awal" in owner_client.get(url).content.decode()
+    assert owner_client.post(url, {"opening": 1, "qty": 1000, "value": 180_000}).url == url
+    html = owner_client.get(url).content.decode()
+    assert "Simpan stok awal" not in html and "180.000 / kg" in html and "Pak Owner" in html
+    assert html.count('aria-current="page">Stok</a>') == 2
+    r = owner_client.post(url, {"opening": 1, "qty": 1000, "value": 180_000}, follow=True)  # tombol tertekan dua kali
+    assert "Stok awal sudah diisi." in r.content.decode()
+    kopi.refresh_from_db()
+    assert (kopi.qty, kopi.value) == (1000, 180_000)
+    owner_client.post(url, {"cancel": 1})
+    owner_client.post(url, {"cancel": 1})
+    kopi.refresh_from_db()
+    assert (kopi.qty, kopi.value, kopi.unit_cost) == (0, 0, None)
+    html = owner_client.get(url).content.decode()
+    assert "Simpan stok awal" in html and "Batalkan stok awal" not in html and "Dibatalkan" in html
+
+
+@pytest.mark.parametrize("salah", [{"qty": 0}, {"qty": -5}, {"qty": ""}, {"qty": "1,5"}, {"value": 0}, {"value": 10**12}])
+def test_stok_awal_salah_ditolak(owner_client, kopi, salah):
+    r = owner_client.post(reverse("bahan_stok", args=[kopi.pk]), {"opening": 1, "qty": 1000, "value": 180_000} | salah)
+    assert r.status_code == 200 and 'class="errorlist"' in r.content.decode()
+    assert not kopi.entries.exists()
```

**`backend/tests/test_dashboard_crud.py`**: manager ditolak.

```diff
diff --git a/backend/tests/test_dashboard_crud.py b/backend/tests/test_dashboard_crud.py
index f540423..f677207 100644
--- a/backend/tests/test_dashboard_crud.py
+++ b/backend/tests/test_dashboard_crud.py
@@ -36,7 +36,7 @@ def test_owner_creates_product_with_modifier_group(owner_client, tctx):
     assert "Es Kopi Susu" in owner_client.get("/produk/").content.decode()
 
 
-@pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/"]
+@pytest.mark.parametrize("path", ["/usaha/", "/stamp/", "/audit/", "/member/", "/member/{id}/", "/device/", "/device/baru/", "/device/{id}/", "/bahan/{id}/stok/"]
                          + [f"/{m}/{p}" for m in ("outlet", "kategori", "modifier", "opsi", "produk", "staf", "bahan") for p in ("", "baru/", "{id}/")])
 def test_manager_cannot_open_master_data_pages(client, tctx, path):
     manager = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx,
```

**`backend/tests/test_isolation.py`**: bahan usaha lain 404.

```diff
diff --git a/backend/tests/test_isolation.py b/backend/tests/test_isolation.py
index 8fef307..6aebd08 100644
--- a/backend/tests/test_isolation.py
+++ b/backend/tests/test_isolation.py
@@ -54,6 +54,8 @@ def test_dashboard_never_shows_other_tenant(client, two_tenants):
     assert "RAHASIA" not in client.post(reverse("member_list"), {"cari": "RAHASIA member"}).content.decode().replace('"RAHASIA member"', "")
     detail = reverse("member_detail", args=[two_tenants["b"]["member"].pk])
     assert client.get(detail).status_code == client.post(detail, {"card": 1}).status_code == 404
+    stok = reverse("bahan_stok", args=[two_tenants["b"]["objects"]["bahan"].pk])
+    assert client.get(stok).status_code == client.post(stok, {"opening": 1, "qty": 1, "value": 1}).status_code == 404
 
 
 def test_api_snapshot_never_contains_other_tenant(client, two_tenants):
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Stok awal kopi 1.000 g, total 180.000 | Stok `1.000 g`, harga rata-rata `180.000 / kg` |
| Tombol simpan tertekan dua kali | Tetap 1.000 g, dengan pesan `Stok awal sudah diisi.` |
| Batalkan stok awal | Stok 0, harga `-`, form stok awal tampil lagi, dan riwayatnya dua baris |
| Jumlah `0`, `-5`, atau `1,5` (salah) | Ditolak, tidak ada yang tersimpan |
| Total harga 1.000.000.000.000 (salah) | Ditolak, tidak ada yang tersimpan |
| Membuka bahan milik usaha lain (salah) | 404 |

## Kriteria selesai

- [ ] Sepuluh test di `tests/test_stock_pages.py` lulus.
- [ ] Manager mendapat 403 dan bahan usaha lain 404, untuk membuka maupun mengirim form.
- [ ] Test lama hanya bertambah isinya, tidak ada yang dilonggarkan.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_dashboard_tampilan.py tests/test_dashboard_crud.py tests/test_isolation.py)
git status --porcelain
```

Hasil yang diharapkan: `89 passed`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting `ledger.py` atau test di luar diff kartu ini.
