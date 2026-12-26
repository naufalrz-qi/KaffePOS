# T51: Owner diperingatkan kalau tidak ada menu reward yang aktif

- Kotak: B
- Fitur: Kartu member (Paket 6)
- Bergantung pada: T50

## Tujuan

Owner bisa menonaktifkan menu reward yang terakhir tanpa sadar bahwa member jadi tidak bisa menukar stamp. Setelah kartu ini, kotak peringatan langsung muncul di dashboard setelah menu atau kategorinya disimpan, dan tetap ada sampai dibereskan.

## Wajib dibaca

- `backend/dashboard/templates/dashboard/base.html`: isi `<main>`
- `backend/dashboard/templates/dashboard/_gaya.html`: kelas `.peringatan`
- `backend/loyalty/models.py`: `StampRule.at` dan `StampRule.choices`
- `backend/tests/test_dashboard_member.py`: fixture `product` dan test pertama

## Boleh diubah

- `backend/loyalty/templatetags/__init__.py` (buat)
- `backend/loyalty/templatetags/stamp.py` (buat)
- `backend/dashboard/templates/dashboard/base.html` (ubah)
- `backend/tests/test_dashboard_member.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Kotak muncul di semua halaman dashboard, di atas isi halaman, kalau program stamp sudah dimulai dan `StampRule.choices()` kosong.
- Hanya role Owner yang melihatnya, karena hanya owner yang bisa mengubah menu dan aturan stamp.
- Teksnya: `Tidak ada menu reward yang aktif, jadi member belum bisa menukar stamp. Aktifkan lagi menu dan kategorinya, atau pilih menu lain di halaman Stamp.` Kata `Stamp` adalah tautan ke halaman itu.
- Menyimpan menu atau kategori tidak dihalangi.
- Gayanya memakai kelas `.peringatan` yang sudah ada. Tidak ada CSS baru.
- Biayanya paling banyak dua query kecil per halaman.

Aturan proyek yang berlaku:

- Semua CSS tetap ditulis di dalam halaman. Service worker hanya menyimpan alamat `/k/…`, jadi file CSS terpisah hilang saat offline. Tidak ada JavaScript dan paket baru.
- Teks privasi dan persetujuan (`_privasi.html`, `aktivasi.html`, `loyalty/terms.py`) tidak berubah. Kalau berubah, `VERSION` di `loyalty/terms.py` harus naik.
- Teks lain ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, field model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T51-peringatan-reward-kosong.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/loyalty/templatetags/__init__.py`**: file kosong.

```diff
diff --git a/backend/loyalty/templatetags/__init__.py b/backend/loyalty/templatetags/__init__.py
new file mode 100644
index 0000000..e69de29
```

**`backend/loyalty/templatetags/stamp.py`**: tag `reward_kosong`.

```diff
diff --git a/backend/loyalty/templatetags/stamp.py b/backend/loyalty/templatetags/stamp.py
new file mode 100644
index 0000000..abf3d24
--- /dev/null
+++ b/backend/loyalty/templatetags/stamp.py
@@ -0,0 +1,12 @@
+from django import template
+
+from loyalty.models import StampRule
+
+register = template.Library()
+
+
+@register.simple_tag
+def reward_kosong():
+    """Program stamp jalan, tetapi tidak ada satu pun pilihan reward yang bisa ditukar."""
+    rule = StampRule.at()
+    return rule is not None and not rule.choices().exists()
```

**`backend/dashboard/templates/dashboard/base.html`**: kotak peringatan.

```diff
diff --git a/backend/dashboard/templates/dashboard/base.html b/backend/dashboard/templates/dashboard/base.html
index 9d8ed9e..8e40422 100644
--- a/backend/dashboard/templates/dashboard/base.html
+++ b/backend/dashboard/templates/dashboard/base.html
@@ -1,4 +1,4 @@
-<!doctype html>
+{% load stamp %}<!doctype html>
 <html lang="id" data-theme="light">
 <head>
   <meta charset="utf-8">
@@ -17,6 +17,7 @@
 {% endif %}
 <main class="container">
   {% for message in messages %}<p role="status"><mark class="info">{{ message }}</mark></p>{% endfor %}
+  {% if request.user.role == "OWNER" and request.user.tenant_id %}{% reward_kosong as kosong %}{% if kosong %}<div class="peringatan"><p>Tidak ada menu reward yang aktif, jadi member belum bisa menukar stamp. Aktifkan lagi menu dan kategorinya, atau pilih menu lain di halaman <a href="{% url 'stamp' %}">Stamp</a>.</p></div>{% endif %}{% endif %}
   {% block content %}{% endblock %}
 </main>
 </body>
```

**`backend/tests/test_dashboard_member.py`**: satu test baru dan satu fungsi bantu.

```diff
diff --git a/backend/tests/test_dashboard_member.py b/backend/tests/test_dashboard_member.py
index b9a57d4..6a1b4c2 100644
--- a/backend/tests/test_dashboard_member.py
+++ b/backend/tests/test_dashboard_member.py
@@ -89,3 +89,31 @@ def test_manager_cannot_open_member_pages(client, tctx, member):
                                                 role=User.Role.MANAGER, display_name="M"))
     for path in ("/stamp/", "/member/", f"/member/{member.pk}/"):
         assert client.get(path).status_code == 403
+
+
+def simpan(client, url, **ubah):
+    """Kirim ulang form yang sedang tampil, seperti owner menekan Simpan. Balasannya halaman daftar."""
+    form = client.get(url).context["form"]
+    data = {n: form[n].value() for n in form.fields} | ubah
+    jawaban = client.post(url, {k: v for k, v in data.items() if v is not None and v is not False}, follow=True)
+    assert jawaban.redirect_chain, jawaban.context["form"].errors
+    return jawaban.content.decode()
+
+
+def test_owner_diperingatkan_saat_menu_reward_terakhir_dinonaktifkan(owner_client, tctx, outlet, product):
+    kosong = "Tidak ada menu reward yang aktif"
+    lain = Product.objects.create(category=product.category, name="Latte", price=20000)
+    produk, kategori = (reverse(f"{n}_update", args=[o.pk]) for n, o in (("produk", product), ("kategori", product.category)))
+    assert kosong not in simpan(owner_client, produk, is_active=False)  # program stamp belum dimulai
+    StampRule.objects.create(version=1).reward_products.set([product, lain])
+    assert kosong not in owner_client.get("/").content.decode()  # masih ada Latte
+    Product.objects.filter(pk=lain.pk).update(is_active=False)
+    assert kosong not in simpan(owner_client, produk, is_active=True)
+    assert kosong in simpan(owner_client, produk, is_active=False)
+    assert kosong in owner_client.get("/").content.decode()
+    assert kosong not in simpan(owner_client, produk, is_active=True)
+    assert kosong in simpan(owner_client, kategori, is_active=False)
+    manajer = User.objects.create_user(username="manajer", password="rahasia-123", tenant=tctx, role=User.Role.MANAGER)
+    manajer.outlets.add(outlet)
+    owner_client.force_login(manajer)
+    assert kosong not in owner_client.get("/").content.decode()  # hanya owner yang bisa membereskannya
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Program stamp jalan, menu reward terakhir dinonaktifkan | Halaman daftar Produk langsung menampilkan peringatan |
| Kategori menu reward satu-satunya dinonaktifkan | Halaman daftar Kategori langsung menampilkan peringatan |
| Menunya diaktifkan lagi | Peringatan hilang |
| Dua menu reward, satu masih aktif | Tidak ada peringatan |
| Program stamp belum dimulai | Tidak ada peringatan |
| Manager membuka Beranda saat pilihan reward kosong (salah) | Tidak ada peringatan |

## Kriteria selesai

- [ ] `test_owner_diperingatkan_saat_menu_reward_terakhir_dinonaktifkan` lulus.
- [ ] Test di `tests/test_dashboard_tampilan.py` tetap lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_dashboard_member.py tests/test_dashboard_tampilan.py)
grep -c "reward_kosong as kosong" backend/dashboard/templates/dashboard/base.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `46 passed`, lalu `1`, lalu hanya `test_dashboard_member.py` yang bertambah barisnya, lalu hanya empat file di atas (folder `templatetags` boleh tampil sebagai satu baris `??`) dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
