# T72: Resep yang sudah berubah tidak tertimpa form lama

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: T71

## Tujuan

Kalau resep sudah diubah sejak formnya dibuka, simpanan dari form lama ditolak dan isi terbarunya ditampilkan. Sebelumnya, bahan yang baru ditambahkan di tab lain hilang dari resep tanpa pesan, dan HPP berikutnya terlalu kecil (saran S1 Gerbang T67).

## Wajib dibaca

- `docs/tugas/PAPAN.md`: bagian Asumsi
- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1 dan 2
- `docs/tugas/PAPAN.md`: bagian Catatan, saran S1
- `RecipeForm` di `backend/stock/forms.py` dan `RecipeEdit` di `backend/stock/views.py`

## Boleh diubah

- `backend/stock/forms.py` (ubah)
- `backend/stock/views.py` (ubah)
- `backend/tests/test_stock_pages.py` (ubah)
- `docs/DESAIN-TEKNIS.md` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Form membawa isian tersembunyi `seen`: jumlah hasil dan ID serta takaran setiap bahan saat form dibuka. Kosong berarti belum ada resep.
- Form dianggap basi kalau isi resep sekarang berbeda dari `seen` dan juga berbeda dari yang sedang disimpan. Pengecualian kedua itu untuk tombol Simpan yang tertekan dua kali.
- Form yang basi tidak menyimpan apa pun, termasuk audit log, lalu membuka ulang halaman resep dengan pesan `Resep ini sudah berubah sejak halamannya dibuka, jadi isian tadi belum disimpan. Yang tampil sekarang isi terbarunya. Ubah lagi, lalu simpan.`
- Pemeriksaannya berjalan setelah `StockBook.lock()`, jadi dua simpanan bersamaan tidak bisa lolos bersama.
- Tidak ada kolom database baru.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T72-resep-dua-tab.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/stock/forms.py`**: `seen`, `_content`, dan `is_stale` di `RecipeForm`.

```diff
diff --git a/backend/stock/forms.py b/backend/stock/forms.py
index 8760cc2..36d1594 100644
--- a/backend/stock/forms.py
+++ b/backend/stock/forms.py
@@ -75,11 +75,14 @@ class RowsForm(forms.Form):
 
 class RecipeForm(RowsForm):
     empty = "Isi takaran minimal satu bahan."
+    seen = forms.CharField(widget=forms.HiddenInput, required=False)  # isi resep saat form dibuka
     yield_qty = NumberField(label="Sekali racik jadi berapa botol", min_value=1, max_value=MAX_BOTTLES)
 
     def __init__(self, *args, recipe, **kwargs):
         super().__init__(*args, **kwargs)
         used = {line.item_id: line.qty for line in recipe.lines.all()} if recipe else {}
+        self.saved = self._content(recipe.yield_qty, used) if recipe else ""
+        self.initial["seen"] = self.saved
         if recipe:
             self.initial["yield_qty"] = recipe.yield_qty
         for item in Item.ingredients.order_by("name"):
@@ -87,6 +90,17 @@ class RecipeForm(RowsForm):
                 self.add_row(item, f"{item} ({item.unit})",
                              qty=NumberField(label="Takaran", min_value=1, max_value=10**7, initial=used.get(item.pk)))
 
+    @staticmethod
+    def _content(yield_qty, used):
+        """Isi resep dalam satu teks. `used`: {ID bahan: takaran}."""
+        return " ".join([str(yield_qty), *sorted(f"{pk.hex}:{qty}" for pk, qty in used.items())])
+
+    @property
+    def is_stale(self):
+        """Resepnya sudah diubah orang atau tab lain sejak form ini dibuka, dan isinya bukan yang sedang disimpan ini."""
+        wanted = self._content(self.cleaned_data["yield_qty"], {item.pk: values["qty"] for item, values in self.filled})
+        return self.saved not in (self.cleaned_data["seen"], wanted)
+
     def summary(self):
         """Isi resep untuk audit log."""
         return ", ".join([f"{rupiah(self.cleaned_data['yield_qty'])} botol",
```

**`backend/stock/views.py`**: `RecipeEdit.form_valid` menolak form yang basi.

```diff
diff --git a/backend/stock/views.py b/backend/stock/views.py
index ba3a716..f4ac380 100644
--- a/backend/stock/views.py
+++ b/backend/stock/views.py
@@ -159,6 +159,10 @@ class RecipeEdit(StockPage, FormView):
         return redirect(self.success_url)
 
     def form_valid(self, form):
+        if form.is_stale:  # menyimpannya akan membuang perubahan itu tanpa pesan
+            messages.error(self.request, "Resep ini sudah berubah sejak halamannya dibuka, jadi isian tadi belum disimpan. "
+                                         "Yang tampil sekarang isi terbarunya. Ubah lagi, lalu simpan.")
+            return redirect("resep", pk=self.product.pk)
         recipe = self.recipe or Recipe(product=self.product)
         recipe.yield_qty = form.cleaned_data["yield_qty"]
         recipe.save()
```

**`backend/tests/test_stock_pages.py`**: satu test baru. Test lama yang mengubah resep sekarang membuka formnya dulu, seperti browser.

```diff
diff --git a/backend/tests/test_stock_pages.py b/backend/tests/test_stock_pages.py
index d84d5a7..255e39a 100644
--- a/backend/tests/test_stock_pages.py
+++ b/backend/tests/test_stock_pages.py
@@ -152,6 +152,11 @@ def dapur(tctx):
     return takaran
 
 
+def isi_resep(client, url, isian):
+    """Kirim form resep yang baru dibuka."""
+    return client.post(url, isian | {"seen": client.get(url).context["form"]["seen"].value()}, follow=True)
+
+
 def test_resep_menampilkan_perkiraan_hpp(owner_client, dapur, es):
     assert baris(owner_client, "Es Kopi Susu", "resep_list") == "Es Kopi Susu Belum ada resep - - 18.000 -"
     url = reverse("resep", args=[es.pk])
@@ -163,7 +168,7 @@ def test_resep_menampilkan_perkiraan_hpp(owner_client, dapur, es):
     Item.objects.filter(pk=kopi.pk).update(is_active=False)
     html = owner_client.get(url).content.decode()
     assert f'name="qty_{kopi.pk.hex}" value="400"' in html and "Gula (g)" in html  # yang dipakai tetap tampil walaupun nonaktif
-    owner_client.post(url, dapur | {"yield_qty": 20, f"qty_{gula.pk.hex}": ""})
+    isi_resep(owner_client, url, dapur | {"yield_qty": 20, f"qty_{gula.pk.hex}": ""})
     assert Recipe.objects.get().lines.count() == 4
     ledger.cancel(ledger.live_opening(kopi))
     assert baris(owner_client, "Es Kopi Susu", "resep_list") == "Es Kopi Susu 20 botol - 18.000 -"  # harga kopi tidak diketahui
@@ -313,7 +318,8 @@ def test_racik_separuh_takaran_dan_bahan_boleh_minus(owner_client, resep, es):
 def test_mengubah_resep_tidak_mengubah_racik_lama(owner_client, resep, dapur, es):
     url = owner_client.post(resep, racik(20, 20)).url
     sebelum = teks(owner_client, url)
-    owner_client.post(reverse("resep", args=[es.pk]), dapur | {"yield_qty": 40})
+    isi_resep(owner_client, reverse("resep", args=[es.pk]), dapur | {"yield_qty": 40})
+    assert Recipe.objects.get().yield_qty == 40
     assert teks(owner_client, url) == sebelum
 
 
@@ -399,17 +405,18 @@ def test_baris_yang_sudah_tidak_ada_ditolak(owner_client, kopi, es, outlet):
     ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000)
     Recipe.objects.create(product=es, yield_qty=1)
     beli_baru, resep = reverse("pembelian_create"), reverse("resep", args=[es.pk])
-    isi_beli, isi_resep = beli((kopi, 1, 1000, 180_000)), {"yield_qty": 20, f"qty_{kopi.pk.hex}": 400}
+    isi_beli, takaran = beli((kopi, 1, 1000, 180_000)), {"yield_qty": 20, f"qty_{kopi.pk.hex}": 400}
     for url, isian, nama in (
             (beli_baru, beli((kopi, 1, 1000, 180_000), (susu, 1, 1000, 18_000)), "Susu"),  # dinonaktifkan
             (beli_baru, beli((kopi, 1, 1000, 180_000), (es, 2, 24, 96_000)), "Es Kopi Susu"),  # baru diberi resep
-            (beli_baru, isi_beli | {f"packs_{asing}": 1}, "Sebagian barang"), (resep, isi_resep | {f"qty_{susu.pk.hex}": 3000}, "Susu"),
+            (beli_baru, isi_beli | {f"packs_{asing}": 1}, "Sebagian barang"), (resep, takaran | {f"qty_{susu.pk.hex}": 3000}, "Susu"),
             (reverse("retur_create", args=[outlet.pk]), pindah((es, 5)), "Es Kopi Susu")):  # sudah diretur orang lain
         r = owner_client.post(url, isian)
         assert r.status_code == 200 and f"{nama} tidak bisa dipilih lagi di sini, jadi belum ada yang disimpan." in r.content.decode()
     assert not StockDoc.objects.exists() and not Recipe.objects.get().lines.exists()
     assert owner_client.post(beli_baru, isi_beli | {f"packs_{susu.pk.hex}": " "}).status_code == 302  # baris kosong tidak masalah
-    assert owner_client.post(resep, isi_resep).status_code == 302
+    isi_resep(owner_client, resep, takaran)
+    assert Recipe.objects.get().lines.count() == 1
 
 
 @pytest.mark.parametrize("aktif", [True, False])
@@ -467,3 +474,22 @@ def test_stok_awal_dan_pembatalan_dengan_angka_terlalu_besar_ditolak(owner_clien
     ledger.issue(susu.pk, Kind.USE, 10**9)
     r = owner_client.post(reverse("bahan_stok", args=[susu.pk]), {"opening": 1, "qty": 1, "value": 10**11})
     assert r.status_code == 200 and "Angkanya terlalu besar untuk dihitung." in r.content.decode() and not ledger.live_opening(susu)
+
+
+def test_resep_yang_dibuka_di_dua_tab_tidak_saling_menimpa(owner_client, dapur, es):
+    url, (kopi, *_) = reverse("resep", args=[es.pk]), dapur
+    tab = {}
+    for nama in "ab":  # keduanya dibuka sebelum ada resep
+        tab[nama] = owner_client.get(url).context["form"]["seen"].value()
+    lama, baru = dapur | {"yield_qty": 20}, dapur | {"yield_qty": 20, kopi: 500}
+    assert [owner_client.post(url, lama | {"seen": tab["a"]}).url for _ in range(2)] == [reverse("resep_list")] * 2  # tertekan dua kali
+    r = owner_client.post(url, baru | {"seen": tab["b"]}, follow=True)
+    assert "Resep ini sudah berubah" in r.content.decode() and f'name="{kopi}" value="400"' in r.content.decode()
+    catatan = AuditLog.objects.count()
+    assert owner_client.post(url, dapur | {"yield_qty": 40}).url == url  # tanpa penanda dianggap basi
+    assert Recipe.objects.get().lines.get(item__name="Kopi").qty == 400 and AuditLog.objects.count() == catatan
+    assert owner_client.post(url, baru | {"seen": r.context["form"]["seen"].value()}).url == reverse("resep_list")
+    assert Recipe.objects.get().lines.get(item__name="Kopi").qty == 500
+    basi = owner_client.get(url).context["form"]["seen"].value()
+    owner_client.post(url, {"delete": 1})
+    assert owner_client.post(url, lama | {"seen": basi}).url == url and not Recipe.objects.exists()  # tidak menghidupkan yang dihapus
```

**`docs/DESAIN-TEKNIS.md`**: §7.6.

```diff
diff --git a/docs/DESAIN-TEKNIS.md b/docs/DESAIN-TEKNIS.md
index f3070ca..44cb25f 100644
--- a/docs/DESAIN-TEKNIS.md
+++ b/docs/DESAIN-TEKNIS.md
@@ -480,6 +480,7 @@ Kode: `stock/ledger.py`. Semua perubahan stok lewat `receive()`, `issue()`, dan
 - **Racik**: bahan keluar = `takaran resep × planned / yield_qty`, setengah dibulatkan ke atas. Seluruh nilainya masuk ke botol yang benar-benar jadi, jadi botol yang gagal menaikkan HPP. Racik ditolak kalau ada bahan yang `unit_cost`-nya belum diketahui, karena HPP botolnya akan terlalu kecil tanpa terlihat. Stok bahan boleh minus.
 - **Kirim dan retur**: nilai yang keluar dari asal masuk utuh ke tujuan. Ditolak kalau `unit_cost` di asal belum diketahui; melebihi stok boleh, dan asalnya menjadi minus.
 - Isian untuk barang yang sudah tidak ada di form (dinonaktifkan, diberi resep, atau habis sejak form dibuka) membuat seluruh form ditolak, supaya tidak ada baris yang hilang tanpa pesan.
+- Form resep membawa isi resep saat dibuka (`seen`). Kalau resepnya sudah berubah sejak itu, simpanannya ditolak dan isi terbarunya ditampilkan, supaya dua tab tidak saling membuang bahan. Isian yang sama persis dengan yang tersimpan tetap dianggap berhasil.
 - ID catatan dibuat saat form dibuka, dan kuncinya diambil sebelum isian diperiksa. ID yang sudah tersimpan langsung menuju catatannya, juga sebelum isian diperiksa. Jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan.
 - Jumlah dan nilai satu barang selalu di bawah 10^12 (`LIMIT`). Perubahan yang melewatinya, termasuk pembatalan, ditolak dengan pesan tanpa menyimpan apa pun. Begitu juga racik yang biayanya menjadi Rp0.
 - **Stok awal** bisa diisi selama bukunya kosong, atau setelah stok awal yang lama dibatalkan, walaupun sebagian barangnya sudah terpakai.
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Dua tab dibuka, tab A menyimpan kopi 400 g, tab B menyimpan kopi 500 g | Tab B ditolak, dan halamannya menampilkan 400 g |
| Tab B lalu mengubah menjadi 500 g dan menyimpan lagi | Tersimpan |
| Simpan tertekan dua kali | Kedua balasan menuju daftar resep |
| Resep dihapus di tab lain, lalu form lama disimpan (salah) | Ditolak, resepnya tidak hidup lagi |
| Dikirim tanpa `seen` padahal resepnya sudah ada (salah) | Ditolak |

## Kriteria selesai

- [ ] Form yang basi tidak mengubah resep dan tidak menulis audit log.
- [ ] Tidak ada migration.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_stock_pages.py tests/test_isolation.py)
(cd backend && .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan: `64 passed`, `No changes detected`, lalu hanya file di "Boleh diubah" dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test atau rumus; laporkan test mana dan angkanya.
