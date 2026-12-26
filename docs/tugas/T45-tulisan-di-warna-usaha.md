# T45: Tulisan di kartu terbaca di atas warna usaha apa pun

- Kotak: A
- Fitur: Kartu member (Paket 6)
- Bergantung pada: T44

## Tujuan

Dengan warna usaha oranye, hijau, atau biru muda, tulisan putih di kartu sekarang sulit dibaca (kontras sekitar 3:1). Setelah kartu ini, tulisannya otomatis hitam atau putih, mana yang lebih kontras.

## Wajib dibaca

- `backend/card/views.py`: `_ink`, `manifest`, dan pemakaian `_ink` di `_page` dan `icon`
- `backend/card/templates/card/base.html`: `--ink` dan `body`
- `backend/tests/test_card.py`: `opened` dan `test_username_is_escaped_and_ink_is_readable`
- `backend/core/models.py`: `Tenant.primary_color`

## Boleh diubah

- `backend/card/views.py` (ubah)
- `backend/tests/test_card.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `_ink(tenant)` mengembalikan `"#000"` atau `"#fff"`. Pilihannya memakai terang relatif WCAG: di atas 0,179 berarti hitam. Hasilnya minimal 4,5:1 untuk warna apa pun.
- Tanpa usaha (`tenant is None`) tetap `"#fff"`.
- Warna gelapnya berubah dari `#1c1512` menjadi `#000`, karena `#1c1512` hanya mencapai 4,2:1 di sebagian warna. Karena itu satu test lama ikut berubah.
- Huruf di ikon layar utama memakai fungsi yang sama, jadi ikut berubah untuk usaha tanpa logo.
- `background_color` di manifest menjadi `#f1f5f9`, sama dengan latar halaman. Ini warna layar pembuka saat kartu dibuka dari layar utama Android.

Aturan proyek yang berlaku:

- Semua CSS tetap ditulis di dalam halaman. Service worker hanya menyimpan alamat `/k/…`, jadi file CSS terpisah hilang saat offline. Tidak ada JavaScript dan paket baru.
- Teks privasi dan persetujuan (`_privasi.html`, `aktivasi.html`, `loyalty/terms.py`) tidak berubah. Kalau berubah, `VERSION` di `loyalty/terms.py` harus naik.
- Teks lain ditulis persis seperti di diff. Yang tidak disebut di kartu ini tidak berubah.
- Tidak mengubah `mobile/`, `backend/api`, model, migration, dan `urls.py`.
- Nama dan komentar baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T45-tulisan-di-warna-usaha.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/card/views.py`**: `_ink` dan warna layar pembuka.

```diff
diff --git a/backend/card/views.py b/backend/card/views.py
index ddc11ff..df1b5f7 100644
--- a/backend/card/views.py
+++ b/backend/card/views.py
@@ -31,11 +31,11 @@ def _message(request, title, text, tenant=None, status=200, **ctx):
 
 
 def _ink(tenant):
-    """Warna tulisan yang terbaca di atas warna usaha."""
+    """Hitam atau putih, mana yang lebih kontras di atas warna usaha. Selalu minimal 4,5:1 (WCAG AA)."""
     if tenant is None:
         return "#fff"
-    r, g, b = bytes.fromhex(tenant.primary_color[1:])
-    return "#1c1512" if (r * 299 + g * 587 + b * 114) / 1000 > 150 else "#fff"
+    r, g, b = (c / 3294.6 if c < 11 else ((c / 255 + .055) / 1.055) ** 2.4 for c in bytes.fromhex(tenant.primary_color[1:]))
+    return "#000" if .2126 * r + .7152 * g + .0722 * b > .179 else "#fff"
 
 
 def with_member(view):
@@ -131,7 +131,7 @@ def manifest(request, member):
     tenant, url = member.tenant, reverse("card", args=[request.card_key])
     return JsonResponse({
         "name": f"Kartu {tenant.name}", "short_name": tenant.name[:12], "lang": "id", "start_url": url, "scope": "/",
-        "display": "standalone", "background_color": "#faf6f0", "theme_color": tenant.primary_color,
+        "display": "standalone", "background_color": "#f1f5f9", "theme_color": tenant.primary_color,
         "icons": [{"src": reverse("card_icon", args=[tenant.pk, n]), "sizes": f"{n}x{n}", "type": "image/png"}
                   for n in (192, 512)],
     }, content_type="application/manifest+json")
```

**`backend/tests/test_card.py`**: dua test baru, dan satu nilai di test lama: `--ink: #1c1512` menjadi `--ink: #000`.

```diff
diff --git a/backend/tests/test_card.py b/backend/tests/test_card.py
index 449d76c..55af354 100644
--- a/backend/tests/test_card.py
+++ b/backend/tests/test_card.py
@@ -1,5 +1,6 @@
 import io
 import json
+import re
 from datetime import timedelta
 
 import pytest
@@ -133,4 +134,17 @@ def test_username_is_escaped_and_ink_is_readable(web, member):
     Member.objects.update(username="<script>x")
     Tenant.objects.update(primary_color="#ffee00")
     page = web.get(opened(web)).content.decode()
-    assert "<script>x" not in page and "--ink: #1c1512" in page
+    assert "<script>x" not in page and "--ink: #000" in page
+
+
+@pytest.mark.parametrize("warna, tulisan", [("#6f4e37", "#fff"), ("#e11d48", "#fff"), ("#000000", "#fff"), ("#f97316", "#000"),
+                                            ("#16A34A", "#000"), ("#0ea5e9", "#000"), ("#ffffff", "#000")])
+def test_tulisan_kartu_terbaca_di_warna_usaha(web, member, warna, tulisan):
+    Tenant.objects.update(primary_color=warna)
+    assert f"--brand: {warna}; --ink: {tulisan};" in web.get(opened(web)).content.decode()
+
+
+def test_layar_pembuka_sewarna_dengan_halaman(web, member):
+    url = opened(web)
+    latar = re.search(r"body { margin: 0; background: (#\w+);", web.get(url).content.decode())[1]
+    assert json.loads(web.get(f"{url}manifest.webmanifest").content)["background_color"] == latar
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| `#6f4e37` (bawaan) | `#fff`, sama seperti sekarang |
| `#e11d48` | `#fff` |
| `#f97316`, `#16A34A`, `#0ea5e9` | `#000` |
| `#ffffff` | `#000` |
| Warna `oranye` diisi di halaman Usaha (salah) | Ditolak dengan pesan yang sudah ada: `Format warna: #RRGGBB.` |

## Kriteria selesai

- [ ] Tujuh kasus `test_tulisan_kartu_terbaca_di_warna_usaha` lulus.
- [ ] `test_layar_pembuka_sewarna_dengan_halaman` lulus.
- [ ] Di test lama, hanya nilai `--ink` yang berubah, dan `import re` bertambah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_card.py)
grep -c "1c1512\|faf6f0" backend/card/views.py backend/tests/test_card.py
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `18 passed`, lalu dua baris berakhiran `:0`, lalu hanya `test_card.py` di daftar test, lalu hanya dua file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
