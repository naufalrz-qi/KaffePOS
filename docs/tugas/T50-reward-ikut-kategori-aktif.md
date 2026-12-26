# T50: Kartu member tidak menawarkan menu yang kategorinya nonaktif

- Kotak: A
- Fitur: Kartu member (Paket 6)
- Bergantung pada: T49

## Tujuan

App kasir hanya menampilkan menu kalau menu dan kategorinya aktif, tetapi kartu member hanya memeriksa menunya. Akibatnya kartu bisa menulis `siap ditukar!` untuk menu yang tidak ada di app kasir. Setelah kartu ini, aturannya ada di satu tempat dan sama dengan app kasir.

## Wajib dibaca

- `backend/loyalty/models.py`: kelas `StampRule`, fungsi `at`
- `backend/card/views.py`: fungsi `card`, isian `choices`
- `backend/api/snapshot.py`: baris `products =`, aturan menu di app kasir
- `backend/tests/test_card.py`: `test_reward_tanpa_pilihan_menu`

## Boleh diubah

- `backend/loyalty/models.py` (ubah)
- `backend/card/views.py` (ubah)
- `backend/tests/test_card.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Pilihan reward yang bisa ditukar = menu yang dipilih owner, menunya aktif, dan kategorinya aktif. Urut nama.
- Aturan itu ditulis sekali di `StampRule.choices()`, dan kartu member memakainya.
- Penukaran di server (`backend/loyalty/stamps.py`), data untuk app kasir, dan halaman Stamp tidak berubah.
- Pembatasan menu per outlet tidak ikut dihitung, karena kartu member berlaku di semua outlet.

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
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T50-reward-ikut-kategori-aktif.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/loyalty/models.py`**: fungsi baru `choices` di `StampRule`.

```diff
diff --git a/backend/loyalty/models.py b/backend/loyalty/models.py
index aebe259..9c1b99f 100644
--- a/backend/loyalty/models.py
+++ b/backend/loyalty/models.py
@@ -85,6 +85,10 @@ class StampRule(TenantScoped):
         """Aturan yang berlaku pada waktu itu; None = program stamp belum dimulai."""
         return cls.objects.filter(effective_from__lte=when or timezone.now()).order_by("-version").first()
 
+    def choices(self):
+        """Pilihan reward yang bisa ditukar sekarang: menu dan kategorinya aktif, sama seperti menu di app kasir."""
+        return self.reward_products.filter(is_active=True, category__is_active=True).order_by("name")
+
 
 class StampLedger(TenantScoped):
     """Hanya ditambah lewat stamps.post(), tidak pernah diubah. Saldo member = jumlah `qty`."""
```

**`backend/card/views.py`**: `choices` memakai fungsi itu.

```diff
diff --git a/backend/card/views.py b/backend/card/views.py
index cd77970..ea321cd 100644
--- a/backend/card/views.py
+++ b/backend/card/views.py
@@ -98,7 +98,7 @@ def card(request, member):
                  qr=mark_safe(segno.make(f"KP1:{member.code}", micro=False).svg_inline(border=2, light="#fff", omitsize=True)),
                  per=per, filled=filled, left=per - filled, slots=[n < filled for n in range(per)],
                  rewards=balance // per if per else 0,
-                 choices=rule.reward_products.filter(is_active=True).order_by("name") if rule else [],
+                 choices=rule.choices() if rule else [],
                  expires=(shift_months(member.last_activity_at, rule.expiry_months)
                           if rule and rule.expiry_months and balance else None))
     page.set_cookie(COOKIE, request.card_key, max_age=YEAR, httponly=True, samesite="Lax", secure=request.is_secure())
```

**`backend/tests/test_card.py`**: satu test baru.

```diff
diff --git a/backend/tests/test_card.py b/backend/tests/test_card.py
index f7de506..4e03414 100644
--- a/backend/tests/test_card.py
+++ b/backend/tests/test_card.py
@@ -199,3 +199,12 @@ def test_kunci_kartu_tidak_membuka_kartu_member_lain(web, member, halaman):
         assert r.status_code == 410 and "sitikopi" not in r.content.decode()
     siti.refresh_from_db()
     assert siti.anonymized_at is None
+
+
+def test_menu_di_kategori_nonaktif_tidak_ditawarkan(web, member):
+    url = opened(web)
+    Member.objects.update(stamp_balance=13)
+    assert "1 menu gratis siap ditukar!" in web.get(url).content.decode()
+    Category.objects.update(is_active=False)
+    page = web.get(url).content.decode()
+    assert "1 menu gratis tersimpan" in page and "Pilihannya:" not in page
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| 13 stamp, aturan 10, menu dan kategorinya aktif | `1 menu gratis siap ditukar!` dan nama menunya |
| 13 stamp, aturan 10, menu aktif, kategorinya nonaktif | `1 menu gratis tersimpan`, tanpa `Pilihannya:` |
| Program stamp belum dimulai (salah) | Kartu tetap terbuka tanpa kotak reward, sama seperti sekarang |

## Kriteria selesai

- [ ] `test_menu_di_kategori_nonaktif_tidak_ditawarkan` lulus.
- [ ] `test_reward_tanpa_pilihan_menu` tetap lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_card.py)
grep -c "rule.choices()" backend/card/views.py
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `29 passed`, lalu `1`, lalu hanya `test_card.py` yang bertambah barisnya, lalu hanya tiga file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
