# T67: Gerbang gudang

- Kotak: C
- Fitur: Gudang (Paket 8)
- Bergantung pada: T61, T62, T63, T64, T65, T66, T68, T69, T70, T71, T72, T73, T74

## Tujuan

Memastikan pembelian, racik, kirim, dan retur menghasilkan stok dan HPP yang benar sebelum penjualan dari HP ikut mengurangi stok di Paket 9. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

## Wajib dibaca

- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1, 2, 3, dan 7
- `docs/DESAIN-TEKNIS.md`: §7.6
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- Seluruh perubahan T61–T66 dan T68–T74: `git show` untuk setiap commit yang tampil di blok 1

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Semua percobaan dilakukan di folder sementara `gerbang-t67` di luar proyek. Setelah laporan selesai, hapus folder itu saja.

## Putaran ketiga

Putaran pertama menemukan A1, A2, A3 (saran B1, B2, B3), diperbaiki di T68, T69, dan T70. Putaran kedua menemukan P1 (saran S1, S2), diperbaiki di T71, T72, dan T73. Rinciannya di Catatan papan. Semua perintah tetap dijalankan utuh. Pemeriksaan dengan tangan di langkah 2 dan 4 hanya mendalami yang berubah di T71–T73:

- `LIMIT` di `_post` dan semua jalan yang sampai ke sana: stok awal, beli, racik, kirim, retur, dan ketiga macam batal.
- `seen` dan `is_stale` di `RecipeForm`, serta `RecipeEdit`.
- Kelas `barang` di `pembelian_list.html` dan `kirim_list.html`.

Coba ulang cara memunculkan P1, S1, dan S2, lalu cari jalan lain menuju akibat yang sama.

Putaran ini lolos. T74 dikerjakan sesudahnya, hanya mengubah gaya, dan diperiksa dengan blok 1, 4, dan 6.

## Kontrak

- `backend/.env` berisi sandi database. Isinya tidak boleh ditampilkan, disalin, atau ditulis di laporan. `jalankan.py` membacanya langsung ke memori.
- Server beta yang sedang berjalan di Docker (`deploy/`) tidak boleh disentuh. Isinya data asli.
- Percobaan memakai database sementara berawalan `test_kaffepos_gerbang`, yang dihapus sendiri oleh skripnya.
- T61–T66 dan T68–T74 tidak boleh mengubah `mobile/`, `shared/`, `deploy/`, `backend/api/`, `backend/sales/`, `backend/loyalty/`, dan `backend/core/`.

## Langkah

1. Jalankan semua perintah di "Cara cek" berurutan, lalu bandingkan dengan hasil yang diharapkan.
2. Baca `backend/stock/warehouse.py`, `backend/stock/forms.py`, dan `DocCreate` di `backend/stock/views.py` baris demi baris, lalu cocokkan dengan §7.6. Hitung sendiri dengan tangan minimal empat kejadian yang tidak ada di test: racik dengan hasil pembulatan, racik saat bahan minus, retur setelah HPP gudang berubah, dan pembelian yang dibatalkan setelah bahannya diracik lalu botolnya dikirim.
3. Lihat gambar di `gerbang-t67/gambar`, minimal `375-pembelian`, `375-resep_basi`, `375-beli_salah`, `375-catatan_racik`, `375-kirim_salah`, `375-botol`, `375-kirim`, `1280-botol`, dan `1280-kirim`.
4. Coba juga masukan di luar contoh: nama menu dan catatan berisi `<b>` dan emoji, resep yang memakai semua bahan, form dikirim tanpa isi, ID catatan milik usaha lain di isian `id`, alamat retur untuk outlet yang tidak punya botol, dan membatalkan catatan yang sudah batal.
5. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah).
6. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi pemilik usaha, dan apakah sudah ada sebelum T61. Pisahkan pelanggaran "Kriteria selesai" dari saran.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Ribuan urutan acak beli, racik, kirim, retur, jual, dan batal | Buku stok selalu cocok, dan hasilnya sama dengan pembanding yang ditulis terpisah |
| Enam orang membeli, meracik, mengirim, meretur, dan mengubah bahan yang sama bersamaan | Tidak ada gerakan yang hilang dan tidak ada permintaan yang gagal |
| Satu form dikirim enam kali bersamaan | Satu catatan |
| Catatan dibatalkan saat lima orang lain menyimpan tanggal bayarnya | Tidak ada pembayaran yang tercatat setelah batal |
| Contoh rencana bagian 1: takaran 20 botol, jadi 19 | HPP 8.374 per botol |
| Barang di form sudah dinonaktifkan sebelum disimpan (salah) | Ditolak dengan pesan yang menyebut barangnya |
| Resep dibuka di enam tab, lalu disimpan bersamaan dengan isi berbeda | Satu tersimpan, lima diberi tahu dan tidak menimpa |
| Lebih dari 1.000 langkah acak dengan angka sah yang paling kecil dan paling besar | Tersimpan utuh atau ditolak dengan pesan, tidak pernah status 500 |
| Retur sisa terakhir, Simpan tertekan dua kali | Satu catatan, pesan sudah tersimpan |
| Pembelian tanpa total harga (salah) | Ditolak dengan pesan, tanpa menyimpan apa pun |
| Manager membuka halaman stok mana pun (salah) | 403 |

## Kriteria selesai

- [ ] Hanya file yang disebut di T61–T66 dan T68–T74 yang berubah.
- [ ] Migration hanya menambah tabel dan kolom. Data stok yang sudah ada tidak berubah.
- [ ] Jumlah dan nilai stok selalu sama dengan jumlah buku stok, juga di urutan acak dan saat bersamaan.
- [ ] Racik, kirim, dan retur tidak menambah atau menghilangkan nilai.
- [ ] Membatalkan catatan mengembalikan stok, nilai, dan HPP seperti kalau catatan itu tidak pernah ada.
- [ ] HPP tidak pernah tercatat terlalu kecil karena ada harga yang belum diketahui.
- [ ] Tombol Simpan yang tertekan dua kali tidak pernah menggandakan catatan.
- [ ] Harga modal hanya terlihat oleh owner. Manager 403, usaha lain 404.
- [ ] Isian salah ditolak dengan pesan jelas, tanpa menyimpan apa pun dan tanpa status 500.
- [ ] Tidak ada halaman yang lebih lebar dari layarnya di 320, 360, 375, 768, 960, 1024, dan 1280 px.
- [ ] Semua perusakan di blok 5 tertangkap test.
- [ ] Suite penuh server lulus.

## Cara cek

Jalankan dari folder utama proyek, satu blok demi satu blok. Butuh Node 22 ke atas dan Chrome atau Edge.

Blok 1, lingkup perubahan:

```bash
git log --oneline -E --grep='^T(6[1-689]|7[0-4]):'
C=$(git log --format=%h -E --grep='^T(6[1-689]|7[0-4]):'); git show --format= --name-only $C -- . ':!docs/tugas' | sort -u | wc -l
git show --format= --name-only $C -- mobile shared deploy backend/api backend/sales backend/loyalty backend/core | wc -l
```

Blok 2, siapkan folder sementara. Skripnya diambil dari bagian "Skrip" di bawah:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t67"; mkdir -p "$KERJA/alat"
awk -v d="$KERJA/alat" '/^```[a-z]+ [a-z_]+[.](py|mjs)$/{f=d"/"$2;next} /^```$/{f=""} f{print > f}' docs/tugas/T67-gerbang-gudang.md
git clone -q . "$KERJA/salinan"; ls "$KERJA/alat"
```

Blok 3, urutan acak dengan kode yang sebenarnya, di database memori. Sekitar 30 detik:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t67"; PY="$PWD/backend/.venv/Scripts/python.exe"
for benih in 11 12 13 14; do "$PY" "$KERJA/alat/acak.py" "$KERJA/salinan/backend" $benih 25 & done; wait
```

Blok 4, permintaan bersamaan dan angka ekstrem, lalu tampilan. Ketiga test hanya ada di salinan:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t67"; PY="$PWD/backend/.venv/Scripts/python.exe"; cp "$KERJA"/alat/test_*.py "$KERJA/salinan/backend/tests/"
uji() { DB_NAME="kaffepos_gerbang_$1" "$PY" "$KERJA/alat/jalankan.py" backend "$KERJA/salinan/backend" -o addopts=-q --create-db "tests/$2" 2>&1 | tail -1; }
uji bersamaan test_bersamaan.py & uji ekstrem test_ekstrem.py & HASIL="$KERJA/hasil" uji halaman test_halaman_gudang.py & wait
rm "$KERJA"/salinan/backend/tests/test_{bersamaan,ekstrem,halaman_gudang}.py
node "$KERJA/alat/ukur.mjs" "$KERJA/hasil" "$KERJA/gambar"
```

Blok 5, rusak kode di salinan. Sekitar enam menit, jadi jalankan di belakang:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t67"; PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe "$KERJA/alat/rusak.py" backend "$KERJA/salinan/backend" "$KERJA/rusak"
```

Blok 6, suite penuh:

```bash
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -3; DB_NAME=test_kaffepos .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan:

- Blok 1: tiga belas commit (T61–T66 dan T68–T74), lalu `32`, lalu `0`.
- Blok 2: `acak.py`, `jalankan.py`, `rusak.py`, `test_bersamaan.py`, `test_ekstrem.py`, `test_halaman_gudang.py`, `ukur.mjs`.
- Blok 3: empat baris yang berakhir `SEMUA LULUS`.
- Blok 4: `1 passed`, `2 passed`, dan `3 passed` dengan urutan bebas, tujuh baris `35 halaman, 0 salah`, lalu semua baris `keyboard` berakhir `semua isi menu terjangkau true`.
- Blok 5: `66 dari 66 perusakan tertangkap`.
- Blok 6: `421 passed`, `No changes detected`, dan tidak ada file yang berubah selain di `docs/tugas/`. Jumlah test boleh lebih besar kalau ada pekerjaan lain yang masuk sebelum T61, asal tidak ada yang gagal.

## Berhenti jika

- Ada pelanggaran "Kriteria selesai". Tulis di laporan, jangan diperbaiki.
- Skrip gagal karena alatnya, bukan karena kodenya. Laporkan pesannya, dan jangan melonggarkan pemeriksaannya.
- Perintah apa pun menunjuk ke database `kaffepos` tanpa awalan `test_`.

## Skrip

```python jalankan.py
"""jalankan.py <backend proyek> <backend yang diuji> (manage <argumen> | <argumen pytest>). Koneksi database hanya di memori proses ini."""
import os
import sys

asli, uji, *argumen = sys.argv[1:]
for baris in open(os.path.join(asli, ".env"), encoding="utf-8-sig"):
    if "=" in baris and not baris.lstrip().startswith("#"):
        kunci, nilai = baris.split("=", 1)
        os.environ.setdefault(kunci.strip(), nilai.strip())
os.chdir(uji)
sys.path.insert(0, os.getcwd())
sys.dont_write_bytecode = True
if argumen[0] == "manage":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "kaffepos.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(["manage.py", *argumen[1:]])
else:
    import pytest
    sys.exit(pytest.main(["-c", "pytest.ini", "-p", "no:cacheprovider", *argumen]))
```

```python acak.py
"""acak.py <backend> <benih> <detik>. Ribuan urutan acak beli, racik, kirim, retur, jual, dan batal memakai kode yang sebenarnya, di database memori."""
import os, random, sys, time, uuid
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
os.environ.update(DB_PASSWORD="x", SECRET_KEY="x" * 50, DJANGO_SECRET_KEY="x" * 50, DEBUG="1", DJANGO_DEBUG="1"); os.chdir(sys.argv[1])
from django.conf import settings
import kaffepos.settings as st
isi = {k: getattr(st, k) for k in dir(st) if k.isupper()}
isi["DATABASES"] = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
settings.configure(**isi)
import django; django.setup()
from datetime import date
from fractions import Fraction
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.db.models import Sum
from catalog.models import Category, ModifierGroup, Product
from core.models import Outlet, Tenant, User
from core.tenancy import activate_tenant
from stock import ledger as L, warehouse as W
from stock.models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry
connection.disable_constraint_checking()
with connection.schema_editor() as ed:
    for m in (Tenant, Outlet, User, Category, ModifierGroup, Product, StockBook, Item, StockDoc, StockEntry, Recipe, RecipeLine): ed.create_model(m)
activate_tenant(Tenant.objects.create(name="Uji").pk)
K, D = StockEntry.Kind, StockDoc.Kind; r = random.Random(int(sys.argv[2])); selesai = time.time() + float(sys.argv[3]); salah = {}; n = langkah = tolak = 0
owner = User.objects.create(username="o"); kategori = Category.objects.create(name="k"); outlet = [Outlet.objects.create(code=c, name=c) for c in "AB"]
def cek(benar, jenis, info):
    if not benar: salah.setdefault(jenis, []).append(info)
def harusnya(entri):
    """Pembanding yang ditulis terpisah: rata-rata bergerak dengan pecahan utuh."""
    q, v, h = 0, Fraction(0), None
    for jumlah, nilai in entri:
        if jumlah > 0:
            v = Fraction(nilai, jumlah) * (q + jumlah) if q < 0 else v + nilai
            q += jumlah; h = Fraction(nilai, jumlah) if q <= 0 else v / q
        else:
            k = -jumlah; punya = max(0, min(k, q))
            v -= (v * punya / q if punya else 0) + (h or 0) * (k - punya); q -= k
    return q, v, h
while time.time() < selesai:
    n += 1; jejak = []; hidup = []
    bahan = [Item.objects.create(name=f"b{n}{i}") for i in range(3)]; menu = [Product.objects.create(category=kategori, name=f"m{n}{i}", price=1) for i in range(2)]
    resep = {}
    for m in menu:
        resep[m] = Recipe.objects.create(product=m, yield_qty=r.randint(1, 30))
        for b in r.sample(bahan, r.randint(1, 3)): RecipeLine.objects.create(recipe=resep[m], item=b, qty=r.randint(1, 500))
    barang = lambda: [*bahan, *Item.objects.filter(product__in=menu)]
    def doc(kind, **k): return StockDoc(kind=kind, business_date=date(2026, 1, r.randint(1, 28)), actor=owner, **k)
    murah = r.choice([20, 300_000, 300_000])  # sesekali semua bahannya sangat murah, supaya biaya raciknya bisa Rp0
    W.purchase(doc(D.PURCHASE), [(b, 1000, r.randint(1, murah)) for b in bahan])
    for _ in range(r.randint(5, 25)):
        langkah += 1; undi = r.random(); d = None
        tahu = lambda i: Item.objects.get(pk=i.pk).unit_cost is not None
        if undi < .2:
            isian = [(b, r.randint(1, 1000), r.randint(1, 300_000)) for b in r.sample(bahan, r.randint(1, 3))]; d = doc(D.PURCHASE); W.purchase(d, isian)
            cek(sum(e.value for e in d.entries.filter(kind=K.PURCHASE)) == sum(i[2] for i in isian), "nilai pembelian", jejak[:])
        elif undi < .45:
            m = r.choice(menu); lines = list(resep[m].lines.all())
            if all(tahu(l.item) for l in lines):
                rencana = r.randint(1, 60); jadi = r.randint(max(1, rencana // 2), rencana + 2); d = doc(D.COOK, product=m, planned=rencana)
                biaya = sum(float(Item.objects.get(pk=l.item_id).unit_cost) * l.qty * rencana / resep[m].yield_qty for l in lines)
                try:
                    with transaction.atomic(): W.cook(d, resep[m], jadi)
                except ValidationError:  # hanya kalau semua bahannya membulat menjadi Rp0, dan tidak ada yang tersimpan
                    cek(biaya < 3 * len(lines) and not StockDoc.objects.filter(pk=d.pk).exists() and not StockEntry.objects.filter(doc=d.pk).exists(), "racik ditolak", jejak[:]); d = None; tolak += 1
            if d:
                cek(d.entries.get(kind=K.COOK).qty == jadi and d.entries.get(kind=K.COOK).value > 0, "hasil racik", jejak[:])
                cek(all(-e.qty == int(Fraction(l.qty * rencana, resep[m].yield_qty) + Fraction(1, 2)) for l in lines for e in d.entries.filter(kind=K.USE, item=l.item)), "takaran", jejak[:])
        elif undi < .7:
            jenis, o = r.choice([D.SEND, D.SEND, D.RETURN]), r.choice(outlet)
            asal = {m: Item.bottle(m, None if jenis == D.SEND else o) for m in menu}
            pilih = [(m, r.randint(1, 40)) for m in menu if tahu(asal[m])]
            if pilih:
                d = doc(jenis, outlet=o); W.move(d, pilih)
                for m, q in pilih:
                    keluar, masuk = d.entries.filter(kind=jenis, item__product=m).order_by("pk")
                    cek((keluar.qty, masuk.qty, keluar.value) == (-q, q, -masuk.value) and keluar.item_id == asal[m].pk != masuk.item_id, "pindah", jejak[:])
        elif undi < .8:
            i = r.choice(barang()); hidup.append(L.issue(i.pk, K.USE, r.randint(1, 30))); jejak.append("jual")
        elif hidup:
            x = hidup.pop(r.randrange(len(hidup)))
            if isinstance(x, StockDoc):
                sebelum = StockEntry.objects.count(); cek(W.cancel(x, owner) and not W.cancel(x, owner), "batal catatan", jejak[:])
                cek(x.entries.filter(kind=K.CANCEL).count() == x.entries.exclude(kind__in=L.DERIVED).count(), "batal separuh", jejak[:])
            else: L.cancel(x)
            jejak.append(f"batal {getattr(x, 'kind', '')}")
        if d: hidup.append(d); jejak.append(d.kind)
        batal = {int(x.removeprefix("CANCEL:")) for x in StockEntry.objects.filter(item__in=barang(), kind=K.CANCEL).values_list("ref", flat=True)}
        for i in barang():
            i = Item.objects.get(pk=i.pk); s = i.entries.aggregate(q=Sum("qty"), v=Sum("value"))
            cek((s["q"] or 0, s["v"] or 0) == (i.qty, i.value), "buku tidak cocok", (str(i), jejak[:]))
            cek(i.qty != 0 or i.value == 0, "habis tapi bernilai", (i.value, jejak[:]))
            cek(i.qty <= 0 or (i.value >= 0 and i.unit_cost is not None), "ada stok tanpa HPP", (i.qty, i.value, jejak[:]))
            q, v, h = harusnya([(e.qty, e.value) for e in i.entries.exclude(kind__in=L.DERIVED).order_by("pk") if e.pk not in batal])
            cek(q == i.qty and abs(v - i.value) <= 40 and (h is None) == (i.unit_cost is None), "beda dari pembanding", (i.qty, i.value, q, float(v), jejak[:]))
        for x in hidup:
            if isinstance(x, StockDoc) and x.kind != D.PURCHASE:
                cek(sum(x.entries.exclude(kind__in=L.DERIVED).values_list("value", flat=True)) == 0, "nilai hilang saat dipindah", (x.kind, jejak[:]))
print(f"{n} usaha kecil, {langkah} langkah, {tolak} racik tanpa biaya ditolak;", "SEMUA LULUS" if not salah else "GAGAL")
for k, v in salah.items(): print(k, len(v)); print("   contoh terpendek:", min(v, key=lambda x: len(str(x))))
```

```python test_bersamaan.py
"""Percobaan Gerbang: permintaan yang datang bersamaan ke database yang sebenarnya."""
import threading
import time
import uuid

import pytest
from django.db import connection, connections
from django.db.models import Sum
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import AuditLog, Outlet, Tenant, User
from core.tenancy import tenant_context
from stock import ledger
from stock.models import Item, Recipe, RecipeLine, StockBook, StockDoc, StockEntry

Kind = StockEntry.Kind
ORANG = 6


def serentak(kerja):
    mulai, gagal = threading.Barrier(ORANG), []

    def jalan(n):
        try:
            mulai.wait()
            kerja(n)
        except Exception as e:  # noqa: BLE001
            gagal.append(repr(e)[:300])
        finally:
            connections.close_all()
    benang = [threading.Thread(target=jalan, args=(n,)) for n in range(ORANG)]
    [b.start() for b in benang]
    [b.join() for b in benang]
    assert not gagal, gagal


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("snapshot", ["ON", "OFF"])
def test_bersamaan(snapshot):
    nama = connection.settings_dict["NAME"]
    assert nama.startswith("test_kaffepos_gerbang"), nama  # hanya database sementara yang boleh diubah setelannya
    connection.cursor().execute(f"ALTER DATABASE [{nama}] SET READ_COMMITTED_SNAPSHOT {snapshot} WITH ROLLBACK IMMEDIATE")
    connections.close_all()
    t = Tenant.objects.create(name="Uji")
    owner = User.objects.create_user(username="o", tenant=t, role=User.Role.OWNER)
    with tenant_context(t.pk):
        kopi, susu = Item.objects.create(name="Kopi"), Item.objects.create(name="Susu")
        es = Product.objects.create(category=Category.objects.create(name="K"), name="Es", price=18_000)
        gerobak = Outlet.objects.create(code="A", name="Gerobak")
    klien = [Client(raise_request_exception=True) for _ in range(ORANG)]
    [c.force_login(owner) for c in klien]
    isian = lambda **lain: {"id": uuid.uuid4(), "business_date": timezone.localdate()} | lain  # noqa: E731
    beli = lambda **lain: isian(**{f"packs_{kopi.pk.hex}": 1, f"size_{kopi.pk.hex}": 1000, f"value_{kopi.pk.hex}": 200_000}, **lain)  # noqa: E731

    def kirim(n, url, data):
        r = klien[n].post(url, data)
        assert r.status_code == 302, (url, r.status_code, r.content.decode()[-1500:])
        return r.url

    # Perubahan stok yang pertama kali di usaha ini, enam sekaligus: baris kuncinya belum ada
    awal = reverse("bahan_stok", args=[susu.pk])
    serentak(lambda n: kirim(n, awal, {"opening": 1, "qty": 10_000, "value": 180_000}))
    # Satu form yang sama disimpan enam kali bersamaan
    sama = beli()
    serentak(lambda n: kirim(n, reverse("pembelian_create"), sama))
    resep = {"yield_qty": 10, f"qty_{kopi.pk.hex}": 100, f"qty_{susu.pk.hex}": 500}
    serentak(lambda n: kirim(n, reverse("resep", args=[es.pk]), resep))
    with tenant_context(t.pk):
        assert susu.entries.count() == 1 and StockDoc.objects.count() == 1 and kopi.entries.count() == 1
        assert Recipe.objects.count() == 1 and RecipeLine.objects.count() == 2
    # Enam tab yang dibuka bersamaan menyimpan resep yang berbeda-beda: satu yang menang, lima diberi tahu
    dibuka, hasil = klien[0].get(reverse("resep", args=[es.pk])).context["form"]["seen"].value(), []
    serentak(lambda n: hasil.append(kirim(n, reverse("resep", args=[es.pk]), resep | {f"qty_{susu.pk.hex}": 501 + n, "seen": dibuka})))
    assert sorted(hasil) == sorted([reverse("resep_list")] + [reverse("resep", args=[es.pk])] * (ORANG - 1))
    with tenant_context(t.pk):
        RecipeLine.objects.filter(item=susu).update(qty=500)
        ledger.receive(Item.bottle(es).pk, Kind.OPENING, 100, 700_000)
        ledger.receive(Item.bottle(es, gerobak).pk, Kind.OPENING, 100, 700_000)
    # Membatalkan catatan yang tanggal bayarnya sedang diubah lima orang lain
    for _ in range(8):
        lain = beli()
        kirim(0, reverse("pembelian_create"), lain)
        url = reverse("catatan", args=[lain["id"]])

        def bayar_atau_batal(n):
            if n == 0:
                time.sleep(0.03)  # di tengah kiriman pembayaran yang berulang
                kirim(n, url, {"cancel": 1})
            for i in range(8 if n else 0):
                kirim(n, url, {"pay": 1, "paid_on": "" if i % 2 else timezone.localdate()})
        serentak(bayar_atau_batal)
        with tenant_context(t.pk):
            batal = StockDoc.objects.get(pk=lain["id"]).cancelled_at
            assert batal and not AuditLog.objects.filter(object_id=str(lain["id"]), at__gt=batal).exists(), "catatan yang batal masih bisa dibayar"
    # Membatalkan catatan yang sama enam kali bersamaan
    catatan = reverse("catatan", args=[sama["id"]])
    serentak(lambda n: kirim(n, catatan, {"cancel": 1}))
    with tenant_context(t.pk):
        assert kopi.entries.count() == 2 * 9 and ledger.is_blank(kopi)
    kirim(0, reverse("pembelian_create"), beli())

    ulang = 8

    def sibuk(n):
        """Enam orang mengerjakan hal yang berbeda pada barang yang sama."""
        for i in range(ulang):
            if n == 0:
                kirim(n, reverse("bahan_update", args=[kopi.pk]), {"name": f"Kopi {i}", "unit": "g", "min_qty": i, "is_active": "on"})
            elif n == 1:
                kirim(n, reverse("pembelian_create"), beli())
            elif n in (2, 3):
                url = kirim(n, reverse("racik_create", args=[es.pk]), isian(planned=10, made=9))
                if i % 2:
                    kirim(n, url, {"cancel": 1})
            else:
                kirim(n, reverse("kirim_create" if n == 4 else "retur_create", args=[gerobak.pk]), isian(**{f"qty_{es.pk.hex}": 5}))
    serentak(sibuk)
    with tenant_context(t.pk):
        racik = 2 * ulang // 2  # dua orang, separuhnya dibatalkan
        gudang, outlet = Item.bottle(es), Item.bottle(es, gerobak)
        kopi.refresh_from_db(), susu.refresh_from_db()
        assert kopi.name == f"Kopi {ulang - 1}"
        assert (kopi.qty, susu.qty, gudang.qty, outlet.qty) == (1000 * (ulang + 1) - 100 * racik, 10_000 - 500 * racik, 100 + 9 * racik, 100)
        for item in (kopi, susu, gudang, outlet):
            assert (item.qty, item.value) == tuple(item.entries.aggregate(q=Sum("qty"), v=Sum("value")).values()), str(item)
        # Uangnya tidak bertambah dan tidak hilang: semua yang dibeli dan stok awal masih ada di salah satu barang
        masuk = 180_000 + 2 * 700_000 + 200_000 * (ulang + 1)
        koreksi = StockEntry.objects.filter(kind=Kind.COST_FIX).aggregate(v=Sum("value"))["v"] or 0
        assert sum(i.value for i in (kopi, susu, gudang, outlet)) == masuk + koreksi
        assert StockBook.objects.count() == 1
```

```python test_ekstrem.py
"""Percobaan Gerbang: angka sah yang paling kecil dan paling besar lewat semua tombol stok, berurutan acak. Tidak boleh ada
status 500, yang ditolak tidak boleh menyimpan apa pun, dan buku stok selalu cocok."""
import random
import time
import uuid

import pytest
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import Outlet
from stock import ledger
from stock.models import Item, Recipe, StockDoc, StockEntry


@pytest.mark.parametrize("benih", [1, 2, 3])
def test_angka_ekstrem(owner_client, tctx, benih):
    r, selesai, hitung = random.Random(benih), time.time() + 12, {"tersimpan": 0, "ditolak": 0}
    bahan = [Item.objects.create(name=f"Bahan {n}") for n in range(2)]
    kategori = Category.objects.create(name="K")
    menu, jadi = [Product.objects.create(category=kategori, name=n, price=1) for n in ("Racikan", "Beli jadi")]
    outlet = Outlet.objects.create(code="A", name="Gerobak")
    angka = lambda batas: r.choice([1, r.randint(1, 1000), batas // 10, batas])  # noqa: E731
    doc = lambda **isi: {"id": uuid.uuid4(), "business_date": timezone.localdate()} | isi  # noqa: E731
    halaman = [reverse(f"{n}_list") for n in ("bahan", "botol", "pembelian", "resep", "racik", "kirim")]

    def kirim(url, isi):
        sebelum = StockEntry.objects.count(), StockDoc.objects.filter(cancelled_at=None).count(), Item.objects.count()
        h = owner_client.post(url, isi)  # galat apa pun langsung menggagalkan test
        sesudah = StockEntry.objects.count(), StockDoc.objects.filter(cancelled_at=None).count(), Item.objects.count()
        assert h.status_code in (200, 302)
        if h.status_code == 200:
            assert sebelum == sesudah and 'class="errorlist' in h.content.decode(), (url, isi)
        hitung["ditolak" if sebelum == sesudah else "tersimpan"] += 1
    while time.time() < selesai:
        undi, b = r.random(), r.choice(bahan)
        if undi < .15:
            kirim(reverse("bahan_stok", args=[r.choice([b, *Item.objects.exclude(product=None)]).pk]),
                  r.choice([{"cancel": 1}, {"opening": 1, "qty": angka(10**9), "value": angka(10**11)}]))
        elif undi < .4:
            k = r.choice([b, jadi]).pk.hex
            kirim(reverse("pembelian_create"), doc(**{f"packs_{k}": angka(10**5), f"size_{k}": angka(10**6), f"value_{k}": angka(10**11)}))
        elif undi < .5:
            url = reverse("resep", args=[menu.pk])
            isi = {"yield_qty": angka(10**5), "seen": owner_client.get(url).context["form"]["seen"].value()} | {f"qty_{x.pk.hex}": angka(10**7) for x in bahan}
            assert owner_client.post(url, isi).status_code == 302
        elif undi < .7 and Recipe.objects.exists():
            planned = angka(10**5)
            kirim(reverse("racik_create", args=[menu.pk]), doc(planned=planned, made=min(10**5, r.choice([1, planned, 2 * planned]))))
        elif undi < .85:
            kirim(reverse(r.choice(["kirim_create", "retur_create"]), args=[outlet.pk]), doc(**{f"qty_{r.choice([menu, jadi]).pk.hex}": angka(10**5)}))
        elif catatan := list(StockDoc.objects.filter(cancelled_at=None)):
            kirim(reverse("catatan", args=[r.choice(catatan).pk]), {"cancel": 1})
        if r.random() < .3:
            assert owner_client.get(r.choice(halaman)).status_code == 200
        for i in Item.objects.annotate(q=Sum("entries__qty"), v=Sum("entries__value")):
            assert (i.qty, i.value) == (i.q or 0, i.v or 0) and abs(i.value) < ledger.LIMIT > abs(i.qty), i
    for url in [*halaman, *(reverse("catatan", args=[d.pk]) for d in StockDoc.objects.all()[:30]), *(reverse("bahan_stok", args=[i.pk]) for i in Item.objects.all())]:
        assert owner_client.get(url).status_code == 200
    print("HASIL", benih, hitung)
    assert min(hitung.values()) > 10
```

```python test_halaman_gudang.py
"""Menyimpan semua halaman Stok ke file untuk diukur di browser."""
import os
import uuid
from pathlib import Path

from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import Outlet
from stock import ledger
from stock.models import Item, StockDoc, StockEntry

Kind = StockEntry.Kind


def test_simpan_halaman(owner_client, owner, tctx):
    hasil = Path(os.environ["HASIL"])
    hasil.mkdir(parents=True, exist_ok=True)

    def simpan(nama, url, data=None):
        r = owner_client.post(url, data, follow=True) if data else owner_client.get(url)
        assert r.status_code == 200, nama
        (hasil / f"{nama}.html").write_text(r.content.decode(), encoding="utf-8")

    def catat(url, **data):
        r = owner_client.post(url, {"id": uuid.uuid4(), "business_date": timezone.localdate()} | data)
        assert r.status_code == 302, r.content.decode()
        return r.url
    for nama in ("bahan", "botol", "resep", "pembelian", "racik", "kirim"):
        simpan(f"kosong_{nama}", reverse(f"{nama}_list"))
    simpan("kosong_beli", reverse("pembelian_create"))
    kategori = Category.objects.create(name="Kopi")
    es, latte, air, panjang = [Product.objects.create(category=kategori, name=n, price=p) for n, p in (
        ("Es Kopi Susu", 18_000), ("Latte gula aren literan untuk keluarga", 95_000), ("Air Mineral", 5000), ("Menu" + "x" * 60, 10**9))]
    gerobak, tetap = Outlet.objects.create(code="GRB01", name="Gerobak Sudirman"), Outlet.objects.create(code="TKO01", name="Toko Kemang Raya Selatan")
    simpan("resep_tanpa_bahan", reverse("resep", args=[es.pk]))
    bahan = [Item.objects.create(name=n, unit=u, min_qty=m) for n, u, m in (
        ("Kopi arabika Gayo giling halus untuk espresso", "g", 5000), ("Susu UHT", "ml", 0), ("Gula aren", "g", 0), ("Botol 250 ml", "pcs", 200), ("Label", "pcs", 0))]
    simpan("beli", reverse("pembelian_create"))
    beli = {}
    for b, packs, size, value in zip(bahan, (3, 2, 1, 2, 1), (1000, 12_000, 5000, 100, 500), (630_000, 432_000, 85_000, 240_000, 100_000)):
        beli |= {f"packs_{b.pk.hex}": packs, f"size_{b.pk.hex}": size, f"value_{b.pk.hex}": value}
    simpan("beli_salah", reverse("pembelian_create"), {"id": uuid.uuid4(), "business_date": "2020-01-01", f"packs_{bahan[0].pk.hex}": "1,5", f"size_{bahan[1].pk.hex}": 5})
    pembelian = catat(reverse("pembelian_create"), supplier="Toko Bahan Kue Berkah Jaya Abadi", note="Nota 17", **beli)
    catat(reverse("pembelian_create"), paid="on", supplier="Toko" + "x" * 56, **{f"packs_{air.pk.hex}": 2, f"size_{air.pk.hex}": 24, f"value_{air.pk.hex}": 96_000})
    simpan("catatan_beli", pembelian)
    simpan("catatan_bayar_salah", pembelian, {"pay": 1, "paid_on": "2020-01-01"})
    takaran = {f"qty_{b.pk.hex}": q for b, q in zip(bahan, (400, 3000, 300, 20, 20))}
    simpan("resep_baru", reverse("resep", args=[es.pk]))
    simpan("resep_salah", reverse("resep", args=[es.pk]), {"yield_qty": 0, f"qty_{bahan[0].pk.hex}": "abc"})
    for menu in (es, latte, panjang):
        assert owner_client.post(reverse("resep", args=[menu.pk]), takaran | {"yield_qty": 20}).status_code == 302
    simpan("resep_basi", reverse("resep", args=[es.pk]), takaran | {"yield_qty": 40})
    simpan("resep_isi", reverse("resep", args=[es.pk]))
    simpan("resep", reverse("resep_list"))
    racik = reverse("racik_create", args=[es.pk])
    simpan("racik_form", racik)
    simpan("racik_salah", racik, {"id": uuid.uuid4(), "business_date": "", "planned": 20, "made": 100})
    simpan("catatan_racik", catat(racik, planned=20, made=19))
    simpan("catatan_racik_minus", catat(racik, planned=1000, made=990))
    batal = catat(racik, planned=20, made=20)
    owner_client.post(batal, {"cancel": 1})
    simpan("catatan_batal", batal)
    kirim = reverse("kirim_create", args=[gerobak.pk])
    simpan("kirim_form", kirim)
    simpan("kirim_salah", kirim, {"id": uuid.uuid4(), "business_date": timezone.localdate(), f"qty_{latte.pk.hex}": 5})
    simpan("catatan_kirim", catat(kirim, note="Pagi", **{f"qty_{es.pk.hex}": 40, f"qty_{air.pk.hex}": 60}))
    catat(reverse("kirim_create", args=[tetap.pk]), **{f"qty_{es.pk.hex}": 25})
    simpan("retur_kosong", reverse("retur_create", args=[Outlet.objects.create(code="BARU", name="Gerai" + "x" * 75).pk]))
    simpan("retur_hilang", reverse("retur_create", args=[Outlet.objects.get(code="BARU").pk]), {"id": uuid.uuid4(), "business_date": timezone.localdate(), f"qty_{es.pk.hex}": 5})
    catat(reverse("kirim_create", args=[Outlet.objects.get(code="BARU").pk]), **{f"qty_{es.pk.hex}": 1})
    simpan("retur_form", reverse("retur_create", args=[gerobak.pk]))
    catat(reverse("retur_create", args=[gerobak.pk]), **{f"qty_{es.pk.hex}": 3})
    ledger.receive(Item.bottle(panjang).pk, Kind.OPENING, 10**9, 10**11)
    ledger.issue(Item.bottle(es, tetap).pk, Kind.USE, 30)
    for nama, halaman in (("daftar", "bahan"), ("botol", "botol"), ("pembelian", "pembelian"), ("racik", "racik"), ("kirim", "kirim")):
        simpan(nama, reverse(f"{halaman}_list"))
    simpan("stok_botol", reverse("bahan_stok", args=[Item.bottle(es).pk]))
    simpan("stok_bahan", reverse("bahan_stok", args=[bahan[0].pk]))
    assert StockDoc.objects.count() == 9
```

```js ukur.mjs
// ukur.mjs <folder hasil> [folder gambar]. Mengukur tiap halaman di Chrome/Edge tanpa jendela, lalu mencoba menu dengan keyboard.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [hasil, gambar] = process.argv.slice(2).map((p) => resolve(p));
const tunggu = (ms) => new Promise((ok) => setTimeout(ok, ms));
const prog = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"].find(existsSync);
const profil = mkdtempSync(join(tmpdir(), "ukur-"));
const chrome = spawn(prog, ["--headless=new", "--disable-gpu", "--no-first-run", "--remote-debugging-port=0", `--user-data-dir=${profil}`, "about:blank"], { stdio: "ignore" });
let port;
for (let i = 0; i < 100 && !port; i++) { await tunggu(100); try { port = readFileSync(join(profil, "DevToolsActivePort"), "utf8").split("\n")[0]; } catch {} }
const target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page");
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((ok) => (ws.onopen = ok));
let id = 0; const antre = new Map(), acara = new Map();
ws.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.id) { antre.get(m.id)(m); antre.delete(m.id); } else acara.get(m.method)?.(m.params); };
const kirim = (method, params = {}) => new Promise((ok) => { antre.set(++id, ok); ws.send(JSON.stringify({ id, method, params })); });
const js = async (e) => { const r = (await kirim("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true })).result; if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception.description); return r.result.value; };
const buka = async (nama, lebar, tinggi) => {
  await kirim("Emulation.setDeviceMetricsOverride", { width: lebar, height: tinggi, deviceScaleFactor: 1, mobile: lebar < 768 });
  const siap = new Promise((ok) => acara.set("Page.loadEventFired", ok));
  await kirim("Page.navigate", { url: pathToFileURL(join(hasil, nama + ".html")).href }); await siap;
};
const tombol = async (key, code) => { for (const type of ["keyDown", "keyUp"]) await kirim("Input.dispatchKeyEvent", { type, key, code: key, windowsVirtualKeyCode: code, ...(key === "Enter" && type === "keyDown" ? { text: "\r" } : {}) }); };
const foto = async (nama) => { if (gambar) { await js(`document.getAnimations().forEach((a) => a.finish())`); mkdirSync(gambar, { recursive: true }); writeFileSync(join(gambar, nama + ".png"), Buffer.from((await kirim("Page.captureScreenshot")).result.data, "base64")); } };
await kirim("Page.enable"); await kirim("Emulation.setFocusEmulationEnabled", { enabled: true });

// 1. Lebar halaman, gaya, dan tinggi header
const semua = readdirSync(hasil).filter((f) => f.endsWith(".html") && !f.startsWith("_")).map((f) => f.slice(0, -5));
for (const [lebar, tinggi] of [[320, 640], [360, 760], [375, 812], [768, 1024], [960, 700], [1024, 768], [1280, 800]]) {
  let salah = 0;
  for (const nama of semua) {
    await buka(nama, lebar, tinggi);
    const r = await js(`(() => { const d = document.documentElement, h = document.querySelector("header");
      const pico = [...document.styleSheets].some((s) => s.href?.includes("pico@2.1.1") && s.cssRules !== null);
      const luar = [...document.querySelectorAll("table")].filter((t) => !t.closest(".overflow-auto")).length;
      const teks = [...document.querySelectorAll("body *")].filter((e) => !["STYLE", "SCRIPT", "OPTION"].includes(e.tagName) && [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) && e.getClientRects().length);
      const kecil = teks.filter((e) => parseFloat(getComputedStyle(e).fontSize) < 14).length;
      const warna = (c) => c.match(/[\\d.]+/g).map(Number), terang = (c) => c.slice(0, 3).map((v) => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((t, v, i) => t + v * [0.2126, 0.7152, 0.0722][i], 0);
      const latar = (e) => { for (; e; e = e.parentElement) { const c = warna(getComputedStyle(e).backgroundColor); if (c.length < 4 || c[3] === 1) return c; } return [255, 255, 255]; };
      const pudar = teks.filter((e) => { const [a, b] = [terang(warna(getComputedStyle(e).color)), terang(latar(e))].sort((x, y) => y - x); return (a + 0.05) / (b + 0.05) < 4.5; }).map((e) => e.tagName + ":" + e.textContent.trim().slice(0, 15));
      const tepi = (e) => { const r = document.createRange(); r.selectNodeContents(e.querySelector("mark, strong") ?? e); return r.getBoundingClientRect().right; };
      const miring = [...document.querySelectorAll("table")].flatMap((t) => [...t.querySelectorAll("thead .angka")].flatMap((h) => [...t.querySelectorAll("tbody tr")].filter((b) => b.cells[h.cellIndex]?.classList.contains("angka") && Math.abs(tepi(b.cells[h.cellIndex]) - tepi(h)) > 1).map((b) => h.textContent + ":" + b.cells[h.cellIndex].textContent.trim())));
      // Isi kartu yang keluar dari kartunya, label jam yang berdempetan, dan tabel dua kolom (layar lebar) atau struk yang harus digeser
      const kotak = (e) => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };
      const keluar = [...document.querySelectorAll(".ringkas dd")].filter((e) => kotak(e).right > e.closest("article").getBoundingClientRect().right - 15).map((e) => e.textContent);
      const jam = [...document.querySelectorAll(".per-jam li > small:last-child")].filter((e) => getComputedStyle(e).color !== "rgba(0, 0, 0, 0)").map(kotak);
      const dempet = jam.filter((r, i) => i && r.left - jam[i - 1].right < 4).length;
      const geser = [...document.querySelectorAll(".dua .overflow-auto, .struk .overflow-auto")].filter((e) => e.scrollWidth > e.clientWidth && (innerWidth >= 960 || e.closest(".struk"))).map((e) => e.querySelector("th").textContent);
      // Tabel yang harus digeser di HP: kolom teks dan judul angkanya harus sempit, dan angka atau tombol pertama di baris bernama tetap terlihat
      const wadah = (e) => e.closest(".overflow-auto"), digeser = (e) => wadah(e) && wadah(e).scrollWidth > wadah(e).clientWidth;
      const lebarnya = (e) => e.textContent.trim().slice(0, 12) + ":" + e.offsetWidth;
      const dorong = innerWidth < 360 || innerWidth >= 768 ? [] : [
        ...[...document.querySelectorAll(".overflow-auto tbody td:not(.angka, .aksi, [colspan])")].filter((e) => digeser(e) && e.offsetWidth > (e.matches(".barang") ? 7 * 16 + 1 : 180)).map(lebarnya),
        ...[...document.querySelectorAll("th.angka")].filter((e) => digeser(e) && kotak(e).width > 9 * 16 - 24 + 1).map(lebarnya),
        ...[...document.querySelectorAll("tr:has(td.barang)")].map((b) => b.querySelector(".angka, .aksi")).filter((e) => innerWidth >= 375 && e.getBoundingClientRect().right - 12 > wadah(e).getBoundingClientRect().right).map(lebarnya)];
      return { lebar: d.scrollWidth, pico, luar, kecil, pudar, miring, keluar, dempet, geser, dorong, header: h ? Math.round(h.getBoundingClientRect().height) : 0 }; })()`);
    if (r.lebar > lebar || !r.pico || r.luar || r.kecil || r.pudar.length || r.miring.length || r.keluar.length || r.dempet || r.geser.length || r.dorong.length || r.header > 72) { salah++; console.log(`SALAH ${lebar} ${nama}`, JSON.stringify(r)); }
    if (gambar && (lebar === 375 || lebar === 1280 || false)) await foto(`${lebar}-${nama}`);
  }
  console.log(`${lebar} px: ${semua.length} halaman, ${salah} salah`);
}

// 4. Menu dengan keyboard
const fokus = () => js(`(() => { const e = document.activeElement; return e.tagName + ":" + e.textContent.trim().slice(0, 12); })()`);
for (const [lebar, tinggi, sel] of [[320, 640, ".sempit"], [375, 812, ".sempit"], [960, 700, ".lebar details"], [1280, 800, ".lebar details"]]) {
  await buka("daftar", lebar, tinggi);
  const jejak = [];
  for (let i = 0; i < 5 && !(await fokus()).startsWith("SUMMARY"); i++) { await tombol("Tab", 9); jejak.push(await fokus()); }
  await tombol("Enter", 13); const terbuka = await js(`document.querySelector(${JSON.stringify(sel)}).open`);
  await tombol("Tab", 9); jejak.push(await fokus());
  await foto(`keyboard-${lebar}`);
  const muat = await js(`(() => { const r = [...document.querySelectorAll("header button, header a")].filter((e) => e.getClientRects().length).map((e) => e.getBoundingClientRect()); return Math.max(...r.map((x) => x.bottom)) <= document.documentElement.scrollHeight && Math.max(...r.map((x) => x.right)) <= innerWidth; })()`);
  const cincin = await js(`getComputedStyle(document.activeElement).outlineWidth`);
  await js(`document.querySelector(${JSON.stringify(sel)} + " > summary").focus()`); await tombol("Enter", 13);
  console.log(`keyboard ${lebar}: ${jejak.join(" > ")} | terbuka ${terbuka}, tertutup lagi ${!(await js(`document.querySelector(${JSON.stringify(sel)}).open`))}, garis fokus ${cincin}, semua isi menu terjangkau ${muat}`);
  await tombol("Enter", 13);
  for (const type of ["mousePressed", "mouseReleased"]) await kirim("Input.dispatchMouseEvent", { type, x: lebar - (lebar < 768 ? 6 : 40), y: tinggi - 20, button: "left", clickCount: 1 });
  console.log(`klik di luar ${lebar}: tertutup ${!(await js(`document.querySelector(${JSON.stringify(sel)}).open`))}`);
}
await kirim("Browser.close"); await tunggu(500);
try { rmSync(profil, { recursive: true, force: true, maxRetries: 5 }); } catch {}
process.exit(0);
```

```python rusak.py
"""rusak.py <backend proyek> <backend salinan> <folder kerja>. Merusak satu aturan di salinan, lalu memastikan ada test yang gagal.
Empat pekerja, masing-masing dengan salinan dan database sementara sendiri."""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue

asli, salinan, kerja = (Path(a).resolve() for a in sys.argv[1:4])
alat = Path(__file__).with_name("jalankan.py").resolve()
L, W, M, F, V = (f"stock/{n}.py" for n in ("ledger", "warehouse", "models", "forms", "views"))
T, G = "stock/templates/stock/", "dashboard/templates/dashboard/_menu.html"
RUSAK = [
    ("racik memakai jumlah jadi, bukan takaran", W, "half_up(line.qty * doc.planned, recipe.yield_qty)", "half_up(line.qty * made, recipe.yield_qty)"),
    ("hasil racik memakai takaran, bukan jumlah jadi", W, "Kind.COOK, made, cost", "Kind.COOK, doc.planned, cost"),
    ("biaya racik tidak dijumlah", W, "cost -= ledger.issue", "cost = -ledger.issue"),
    ("retur berjalan ke arah kirim", W, "source, target = target, source", "pass"),
    ("nilai kiriman hilang", W, "ledger.receive(target.pk, doc.kind, qty, worth,", "ledger.receive(target.pk, doc.kind, qty, 0,"),
    ("tanggal catatan tidak dipakai", W, ', "business_date": doc.business_date}', "}"),
    ("pencatat tidak tercatat", W, '"actor": doc.actor, ', ""),
    ("catatan bisa dibatalkan dua kali", W, "        return False\n", "        pass\n"),
    ("pembatalan melewatkan sebagian entri", W, '.order_by("-pk"):', '.order_by("-pk")[:1]:'),
    ("stok awal bisa diisi walau ada riwayat", L, "live_opening(item) is None and (is_blank(item) or item.entries.filter(kind=Kind.OPENING).exists())", "live_opening(item) is None"),
    ("stok awal tidak bisa diisi ulang setelah dipakai", L, "(is_blank(item) or item.entries.filter(kind=Kind.OPENING).exists())", "is_blank(item)"),
    ("botol gudang dan outlet tercampur", M, 'str(outlet.pk) if outlet else "gudang"', '"gudang"'),
    ("botol muncul di daftar bahan", M, "super().get_queryset().filter(product=None)", "super().get_queryset()"),
    ("manager bawaan ikut menyaring botol", M, "    objects = TenantManager()  # ditulis ulang supaya tetap menjadi manager bawaan\n", ""),
    ("form Ubah menimpa saldo", M, 'kwargs["update_fields"] = [f.name for f in self._meta.fields if f.editable]', "pass"),
    ("HPP resep tidak dibagi hasil", M, "sum(qty * cost for qty, cost in lines) / self.yield_qty", "sum(qty * cost for qty, cost in lines)"),
    ("HPP resep dihitung walau ada harga kosong", M, "None if any(cost is None for _, cost in lines) else sum(qty * cost", "sum(qty * (cost or 0)"),
    ("baris separuh terisi diterima", F, 'self.add_error(key, "Isi juga yang ini, atau kosongkan semuanya.")', "values[name] = 1"),
    ("form kosong diterima", F, "if self.empty and not self.filled and not self.errors:", "if False:"),
    ("tanggal besok atau terlalu lama diterima", F, "if not today - timedelta(MAX_BACKDATE) <= date <= today:", "if False:"),
    ("bahan nonaktif hilang dari resepnya", F, "if item.is_active or item.pk in used:", "if item.is_active:"),
    ("menu beresep bisa dibeli jadi", F, "is_active=True, recipe=None)", "is_active=True)"),
    ("isi per kemasan tidak dikalikan", F, 'row["packs"] * row["size"]', 'row["packs"]'),
    ("pembelian belum dibayar tercatat lunas", F, 'doc.business_date if self.cleaned_data["paid"] else None', "doc.business_date"),
    ("hasil racik berlebihan diterima", F, "made > 2 * planned", "False"),
    ("racik dengan harga bahan kosong diterima", F, "        if unknown:\n", "        if False:\n"),
    ("kirim dengan HPP kosong diterima", F, "if item is None or item.unit_cost is None:", "if False:"),
    ("stok di form retur diambil dari gudang", F, "source = None if kind == StockDoc.Kind.SEND else outlet", "source = None"),
    ("tanggal bayar sembarang diterima", F, "if date and not self.doc.business_date <= date <= timezone.localdate():", "if False:"),
    ("tombol Simpan tertekan dua kali jadi galat", V, "if saved is None:", "if True:"),
    ("resep tersimpan dobel", V, "recipe.lines.all().delete()", "pass"),
    ("ubah resep tidak masuk audit log", V, 'record(AuditLog.Action.UPDATE, self.product, f"Resep {self.product}: {form.summary()}", actor=self.request.user)', "pass"),
    ("ubah tanggal bayar tidak masuk audit log", V, "record(AuditLog.Action.UPDATE, doc, f", "str(f"),
    ("racik menu nonaktif bisa dibuka", V, "Recipe.objects.filter(product__is_active=True)", "Recipe.objects.all()"),
    ("kirim ke outlet nonaktif bisa dibuka", V, "outlets.filter(is_active=True) if self.kind", "outlets if self.kind"),
    ("catatan yang batal bisa dibayar", V, "== StockDoc.Kind.PURCHASE and not doc.cancelled_at:", "== StockDoc.Kind.PURCHASE:"),
    ("nilai di daftar ikut menghitung bahan keluar", V, 'Q(entries__kind=F("kind"), entries__qty__gt=0)', "Q()"),
    ("manager bisa membuka halaman stok", V, "class StockPage(OwnerRequired):", "class StockPage:"),
    ("resep usaha lain terlihat", V, "Recipe.objects.filter(product__is_active=True)", "Recipe.all_tenants.filter(product__is_active=True)"),
    ("catatan usaha lain terlihat", V, "return StockDoc.objects.select_related", "return StockDoc.all_tenants.select_related"),
    ("baris yang sudah tidak ada dibuang diam-diam", F, "        self._refuse_gone()\n", ""),
    ("baris kosong yang sudah tidak ada ikut menolak", F, "and value.strip() and", "and"),
    ("nama barang usaha lain bocor di pesannya", F, "*Item.ingredients.filter(pk__in=gone)", "*Item.all_tenants.filter(pk__in=gone)"),
    ("nama menu usaha lain bocor di pesannya", F, "*Product.objects.filter(pk__in=gone)", "*Product.all_tenants.filter(pk__in=gone)"),
    ("retur yang kosong tanpa pesan", T + "kirim_form.html", "{{ form.non_field_errors }}<p>", "<p>"),
    ("ID catatan usaha lain jadi galat", F, 'if StockDoc.all_tenants.filter(pk=self.cleaned_data["id"]).exists():', "if False:"),
    ("batas jumlah tidak diperiksa", L, "max(abs(item.qty), ", "max("),
    ("batas nilai stok tidak diperiksa", L, "abs(item.value), abs(value))", "abs(value))"),
    ("batas harga tidak diperiksa", L, "abs(item.value), abs(value))", "abs(item.value))"),
    ("batas angka kurang satu", L, ">= LIMIT:", "> LIMIT:"),
    ("stok awal yang terlalu besar jadi galat", V, "                except ValidationError as error:", "                except ZeroDivisionError as error:"),
    ("batal stok awal yang terlalu besar jadi galat", V, "                except ValidationError:\n                    messages", "                except ZeroDivisionError:\n                    messages"),
    ("batal catatan yang terlalu besar jadi galat", V, "\n            except ValidationError:\n                messages", "\n            except ZeroDivisionError:\n                messages"),
    ("pembatalan yang ditolak tersimpan sebagian", W, "@transaction.atomic\ndef cancel", "def cancel"),
    ("resep yang basi menimpa", V, "if form.is_stale:", "if False:"),
    ("resep yang tertekan dua kali dianggap basi", F, '(self.cleaned_data["seen"], wanted)', '(self.cleaned_data["seen"],)'),
    ("takaran tidak ikut di penanda resep", F, 'f"{pk.hex}:{qty}"', "pk.hex"),
    ("hasil racik tidak ikut di penanda resep", F, "[str(yield_qty), ", "["),
    ("nama pemasok panjang mendorong total", T + "pembelian_list.html", '<td class="barang">', "<td>"),
    ("racik yang ditolak tetap tersimpan sebagian", V, "with transaction.atomic():", "if True:"),
    ("racik tanpa biaya diterima", W, "    if not cost:\n", "    if False:\n"),
    ("nama panjang mendorong angka keluar layar", T + "botol_list.html", '<td class="barang">', "<td>"),
    ("tanda minus hilang di catatan", T + "catatan.html", "{% if e.item.qty < 0 %}", "{% if False %}"),
    ("tanda minus hilang di stok botol", T + "botol_list.html", '<mark class="bahaya">Minus</mark>', ''),
    ("tanda belum dibayar hilang", T + "pembelian_list.html", "elif not d.paid_on", "elif False"),
    ("menu Stok tidak ditandai", G, 'bagian in "bahan bahan_stok', 'bagian in "'),
]
CRUD = "tests/test_dashboard_crud.py::"
TEST = ["tests/test_stock.py", CRUD + "test_manager_cannot_open_master_data_pages", "tests/test_isolation.py",
        "tests/test_dashboard_tampilan.py::test_menu_menandai_halaman_yang_dibuka", "tests/test_stock_pages.py"]
antre = Queue()


def pytest(folder, db, *opsi, dulu=TEST[0]):
    r = subprocess.run([sys.executable, str(alat), str(asli), str(folder), "-o", "addopts=-q", "-x", *opsi, *sorted(TEST, key=lambda x: x != dulu)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=os.environ | {"DB_NAME": db, "PYTHONIOENCODING": "utf-8"})
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:]


def siapkan(n):
    folder, db = kerja / f"rusak{n}", f"kaffepos_gerbang_rusak{n}"
    shutil.copytree(salinan, folder, ignore=shutil.ignore_patterns("__pycache__", ".venv", ".env"), dirs_exist_ok=True)
    hasil = pytest(folder, db, "--create-db", "--reuse-db")
    if "failed" in hasil or "error" in hasil or "passed" not in hasil:
        sys.exit(f"Sebelum dirusak saja sudah gagal: {hasil}")
    antre.put((folder, db))


def coba(isi):
    nama, berkas, a, b = isi
    folder, db = antre.get()
    p = folder / berkas
    semula = p.read_bytes()
    teks = semula.decode("utf-8").replace("\r\n", "\n")
    try:
        if teks.count(a) != 1:
            return nama, f"POLA TIDAK COCOK ({teks.count(a)})"
        p.write_text(teks.replace(a, b), encoding="utf-8", newline="\n")
        hasil = pytest(folder, db, "--reuse-db", dulu=TEST[0 if berkas in (L, M) else -1])
        return nama, "tertangkap" if "failed" in hasil else f"LOLOS: {hasil}"
    finally:
        p.write_bytes(semula)
        antre.put((folder, db))


with ThreadPoolExecutor(4) as pekerja:
    list(pekerja.map(siapkan, range(4)))
    semua = list(pekerja.map(coba, RUSAK))
    list(pekerja.map(lambda n: pytest(kerja / f"rusak{n}", f"kaffepos_gerbang_rusak{n}", "--create-db"), range(4)))  # menghapus database sementaranya
for nama, hasil in semua:
    print(f"{hasil:<12} {nama}")
print(f"{sum(h == 'tertangkap' for _, h in semua)} dari {len(RUSAK)} perusakan tertangkap")
```
