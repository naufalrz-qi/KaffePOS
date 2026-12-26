# T49: Kartu jujur saat pilihan reward kosong, dan data pribadi dijaga test

- Kotak: A
- Fitur: Kartu member (Paket 6)
- Bergantung pada: T48

## Tujuan

Menutup dua saran Gerbang T48. Kalau semua menu pilihan reward dinonaktifkan, pelanggan tidak lagi diberi tahu bahwa rewardnya siap ditukar. Mulai kartu ini ada test yang gagal kalau no HP muncul di halaman kartu mana pun, atau kalau kunci kartu bisa membuka kartu member lain.

## Wajib dibaca

- `backend/card/templates/card/kartu.html`: paragraf `.ready`
- `backend/card/views.py`: fungsi `card`, bagian `rewards` dan `choices`
- `backend/loyalty/stamps.py`: `redeem`, yang menolak menu nonaktif
- `backend/tests/test_card.py`: `TOKEN`, `PHONE`, `opened`, dan fixture `member`

## Boleh diubah

- `backend/card/templates/card/kartu.html` (ubah)
- `backend/tests/test_card.py` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Kalau `rewards` lebih dari 0 dan `choices` kosong, kartu menampilkan `1 menu gratis tersimpan` dan `Pilihan menunya sedang kosong, jadi belum bisa ditukar. Stamp kamu tidak berkurang.` Angkanya mengikuti `rewards`.
- Kalau masih ada minimal satu menu aktif, teksnya sama persis seperti sekarang.
- Aturan penukaran, saldo stamp, dan app kasir tidak berubah. App kasir sudah menampilkan `Tidak ada menu reward yang dijual di outlet ini.`
- Tiga test privasi langsung lulus di kode sekarang.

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
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T49-reward-kosong-dan-test-privasi.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`backend/card/templates/card/kartu.html`**: satu keadaan baru di paragraf reward.

```diff
diff --git a/backend/card/templates/card/kartu.html b/backend/card/templates/card/kartu.html
index 1da1584..efeb213 100644
--- a/backend/card/templates/card/kartu.html
+++ b/backend/card/templates/card/kartu.html
@@ -17,7 +17,8 @@
   <div class="qr" role="img" aria-label="QR member {{ member.code }}">{{ qr }}</div>
   {% if member.is_blocked %}<p class="ready">Kartu ini sedang diblokir. Tanyakan ke kasir.</p>
   {% elif per %}
-  {% if rewards %}<p class="ready"><strong>{{ rewards }} menu gratis siap ditukar!</strong><br>Bilang ke kasir sebelum bayar. Pilihannya: {% for p in choices %}{{ p.name }}{% if not forloop.last %}, {% endif %}{% endfor %}.</p>{% endif %}
+  {% if rewards and not choices %}<p class="ready"><strong>{{ rewards }} menu gratis tersimpan</strong><br>Pilihan menunya sedang kosong, jadi belum bisa ditukar. Stamp kamu tidak berkurang.</p>
+  {% elif rewards %}<p class="ready"><strong>{{ rewards }} menu gratis siap ditukar!</strong><br>Bilang ke kasir sebelum bayar. Pilihannya: {% for p in choices %}{{ p.name }}{% if not forloop.last %}, {% endif %}{% endfor %}.</p>{% endif %}
   <p><strong>{{ filled }} dari {{ per }} stamp</strong><br>{{ left }} stamp lagi untuk 1 menu gratis{% if rewards %} berikutnya{% endif %}</p>
   <ul class="slots" aria-hidden="true">{% for on in slots %}<li{% if on %} class="on"{% endif %}></li>{% endfor %}</ul>
   {% endif %}
```

**`backend/tests/test_card.py`**: tiga test baru, enam kasus.

```diff
diff --git a/backend/tests/test_card.py b/backend/tests/test_card.py
index feb3e7e..f7de506 100644
--- a/backend/tests/test_card.py
+++ b/backend/tests/test_card.py
@@ -168,3 +168,34 @@ def test_stamp_muncul_berurutan_paling_lama_400_ms(web, member, per, isi):
     jeda = [int(n) for n in re.findall(r"animation-delay: (\d+)ms", page)]
     assert len(jeda) == isi == page.count('<li class="on">') and jeda == sorted(set(jeda))
     assert max(jeda, default=0) + 200 <= 400 and "stamp .2s" in page
+
+
+def test_reward_tanpa_pilihan_menu(web, member):
+    url = opened(web)
+    Member.objects.update(stamp_balance=13)
+    Product.objects.update(is_active=False)
+    page = web.get(url).content.decode()
+    assert "1 menu gratis tersimpan" in page and "belum bisa ditukar" in page
+    assert "siap ditukar!" not in page and "Pilihannya:" not in page
+
+
+def test_no_hp_tidak_ada_di_halaman_mana_pun(web, member):
+    jawaban = [web.get(f"/a/{TOKEN}")]
+    url = opened(web)
+    post(member, StampLedger.Kind.ADJUST, 1, reason=PHONE)
+    jawaban += [web.get(f"{url}{p}") for p in ("", "riwayat/", "hapus/", "manifest.webmanifest")]
+    jawaban += [web.get("/", follow=True), web.get("/privasi/")]
+    for r in jawaban:
+        assert r.status_code == 200 and PHONE[3:] not in f"{r.content.decode()}{r.headers}{r.cookies}"
+
+
+@pytest.mark.parametrize("halaman", ["", "riwayat/", "hapus/", "manifest.webmanifest"])
+def test_kunci_kartu_tidak_membuka_kartu_member_lain(web, member, halaman):
+    members.register(phone="+6289876543210", username="sitikopi", at=timezone.now(), consent_version="kasir-1", token="s" * 43)
+    siti = Member.objects.get(username="sitikopi")
+    palsu = opened(web).replace(member.pk.hex, siti.pk.hex) + halaman
+    assert siti.pk.hex in palsu
+    for r in (web.get(palsu), web.post(palsu)):
+        assert r.status_code == 410 and "sitikopi" not in r.content.decode()
+    siti.refresh_from_db()
+    assert siti.anonymized_at is None
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| 13 stamp, aturan 10, menu pilihan aktif | `1 menu gratis siap ditukar!` dan nama menunya |
| 13 stamp, aturan 10, semua menu pilihan nonaktif | `1 menu gratis tersimpan`, tanpa `Pilihannya:` |
| 3 stamp, semua menu pilihan nonaktif | Tidak ada kotak reward, sama seperti sekarang |
| Kunci kartu Budi dengan id Siti, GET atau POST ke `hapus/` (salah) | Status 410, data Siti tidak terhapus |

## Kriteria selesai

- [ ] `test_reward_tanpa_pilihan_menu` lulus.
- [ ] `test_no_hp_tidak_ada_di_halaman_mana_pun` lulus.
- [ ] Empat kasus `test_kunci_kartu_tidak_membuka_kartu_member_lain` lulus.
- [ ] Test lama tidak berubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_card.py)
grep -c "Pilihan menunya sedang kosong" backend/card/templates/card/kartu.html
git diff --stat -- backend/tests
git status --porcelain
```

Hasil yang diharapkan: `28 passed`, lalu `1`, lalu hanya `test_card.py` yang bertambah barisnya, lalu hanya dua file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test gagal. Jangan menyunting test di luar diff kartu ini.
