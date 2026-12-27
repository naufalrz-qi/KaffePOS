# T83: Gerbang stok outlet

- Kotak: C
- Fitur: Stok outlet (Paket 9)
- Bergantung pada: T75, T76, T77, T78, T79, T80, T81, T82

## Tujuan

Memastikan stok outlet sama dengan botol yang benar-benar ada, penjualan tidak pernah hilang karena stok, dan harga modal tidak bocor ke manager, sebelum HPP ini dipakai laporan laba di Paket 10. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

## Wajib dibaca

- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 1, 2, 3, dan 7
- `docs/DESAIN-TEKNIS.md`: §5 bagian push, §7.6, dan §8.1
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- Seluruh perubahan T75–T82: `git show` untuk setiap commit yang tampil di blok 1

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Semua percobaan dilakukan di folder sementara `gerbang-t83` di luar proyek. Setelah laporan selesai, hapus folder itu saja.

## Kontrak

- `backend/.env` berisi sandi database. Isinya tidak boleh ditampilkan, disalin, atau ditulis di laporan. `jalankan.py` membacanya langsung ke memori.
- Server beta yang sedang berjalan di Docker (`deploy/`) tidak boleh disentuh. Isinya data asli.
- Percobaan memakai database sementara berawalan `test_kaffepos_gerbang`, yang dihapus sendiri oleh skripnya.
- T75–T82 tidak boleh mengubah `mobile/`, `shared/`, `deploy/`, `backend/loyalty/`, `backend/core/`, dan `backend/reports/`.

## Langkah

1. Jalankan semua perintah di "Cara cek" berurutan, lalu bandingkan dengan hasil yang diharapkan.
2. Baca `backend/stock/selling.py`, `count`, `waste`, dan `recounted` di `backend/stock/warehouse.py`, serta semua yang memakai `is_owner` atau `docs(` di `backend/stock/views.py`, baris demi baris, lalu cocokkan dengan §7.6. Hitung sendiri dengan tangan minimal empat kejadian yang tidak ada di test: penjualan dan void yang sama-sama terlambat lewat dua hitungan, void dari hari kemarin setelah HPP berubah, dua baris menu yang sama dalam satu transaksi, dan hitungan yang dibatalkan setelah ada penjualan terlambat.
3. Lihat gambar di `gerbang-t83/gambar`, minimal `375-manager_botol`, `375-manager_hitung`, `375-hitung_form`, `375-hitung_salah`, `375-catatan_hitung`, `375-catatan_rusak`, `375-daftar`, `1280-daftar`, dan `1280-owner_hitung`. Di gambar manager tidak boleh ada angka rupiah.
4. Coba juga masukan di luar contoh: alasan berisi `<b>` dan emoji, ID catatan outlet lain dan usaha lain di isian `id`, manager yang membatalkan catatan kirim lewat alamatnya langsung, manager yang outletnya baru saja dicabut, menu yang dimatikan stoknya saat HP masih mengirim penjualannya, dan produk yang dihapus dari daftar tetapi masih dijual HP lama.
5. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah).
6. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi pemilik usaha, dan apakah sudah ada sebelum T75. Pisahkan pelanggaran "Kriteria selesai" dari saran.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Ribuan langkah acak: dua HP yang terlambat mengirim, void, kirim, rusak, botol hilang, dan hitung stok | Stok di buku selalu sama dengan botol yang benar-benar ada, dan selisih tiap hitungan sama dengan botol yang benar-benar tidak tercatat |
| Dua HP mengirim 60 penjualan sambil dashboard mengirim, membatalkan, mencatat rusak, dan mem-void | Tidak ada permintaan yang gagal atau saling mengunci, dan stoknya tepat |
| Hitung stok saat dua HP sedang mengirim | Stok akhir = hasil hitung dikurangi yang terjual sesudahnya |
| Semua kiriman HP diulang persis sama | `duplicate`, stok tidak berubah lagi |
| Penjualan dengan jumlah atau nilai yang terlalu besar (salah) | Tetap diterima, bertanda, dan stoknya tidak berubah |
| 100 penjualan dalam satu kiriman | Selesai jauh di bawah batas tunggu HP |
| Manager membuka halaman stok selain Stok sekarang dan Hitung dan rusak (salah) | 403, dan outlet lain 404 |

## Kriteria selesai

- [ ] Hanya file yang disebut di T75–T82 yang berubah.
- [ ] Migration hanya menambah kolom, index, dan pilihan. Transaksi dan stok yang sudah ada tidak berubah.
- [ ] Penjualan dan void tidak pernah ditolak atau hilang karena stok.
- [ ] Stok outlet sama dengan botol yang benar-benar ada, juga kalau datanya terlambat dan saat bersamaan.
- [ ] HPP di transaksi sama dengan nilai yang keluar dari buku stok, dan HPP yang belum diketahui tidak pernah dicatat sebagai nol.
- [ ] Mengirim ulang event yang sama tidak pernah mengubah stok dua kali.
- [ ] Manager hanya melihat outletnya, tanpa HPP dan nilai rupiah. HPP tidak pernah sampai ke HP kasir.
- [ ] Isian salah ditolak dengan pesan jelas, tanpa menyimpan apa pun dan tanpa status 500.
- [ ] Mengirim 100 penjualan selesai kurang dari 10 detik.
- [ ] Tidak ada halaman yang lebih lebar dari layarnya di 320, 360, 375, 768, 960, 1024, dan 1280 px.
- [ ] Semua perusakan di blok 5 tertangkap test.
- [ ] Suite penuh server lulus.

## Cara cek

Jalankan dari folder utama proyek, satu blok demi satu blok. Butuh Node 22 ke atas dan Chrome atau Edge.

Blok 1, lingkup perubahan:

```bash
git log --oneline -E --grep='^T(7[5-9]|8[0-2]):'
C=$(git log --format=%h -E --grep='^T(7[5-9]|8[0-2]):'); git show --format= --name-only $C -- . ':!docs/tugas' | sort -u | wc -l
git show --format= --name-only $C -- mobile shared deploy backend/loyalty backend/core backend/reports | wc -l
```

Blok 2, siapkan folder sementara. Skripnya diambil dari bagian "Skrip" di bawah:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t83"; mkdir -p "$KERJA/alat"
awk -v d="$KERJA/alat" '/^```[a-z]+ [a-z_]+[.](py|mjs)$/{f=d"/"$2;next} /^```$/{f=""} f{print > f}' docs/tugas/T83-gerbang-stok-outlet.md
git clone -q . "$KERJA/salinan"; ls "$KERJA/alat"
```

Blok 3, outlet tiruan dengan kode yang sebenarnya, di database memori. Sekitar 30 detik:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t83"; PY="$PWD/backend/.venv/Scripts/python.exe"
for benih in 11 12 13 14; do "$PY" "$KERJA/alat/acak.py" "$KERJA/salinan/backend" $benih 25 & done; wait
```

Blok 4, permintaan bersamaan, angka ekstrem, dan tampilan. Kecepatan diukur sendiri sesudahnya, supaya tidak terganggu. Keempat test hanya ada di salinan:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t83"; PY="$PWD/backend/.venv/Scripts/python.exe"; cp "$KERJA"/alat/test_*.py "$KERJA/salinan/backend/tests/"
uji() { DB_NAME="kaffepos_gerbang_$1" "$PY" "$KERJA/alat/jalankan.py" backend "$KERJA/salinan/backend" -o addopts=-q --create-db -s "tests/$2" 2>&1 | grep 'PUSH\|VOID\|passed\|failed'; }
uji bersamaan test_bersamaan.py & uji ekstrem test_ekstrem.py & HASIL="$KERJA/hasil" uji halaman test_halaman_outlet.py & wait
uji cepat test_cepat.py
rm "$KERJA"/salinan/backend/tests/test_{bersamaan,ekstrem,cepat,halaman_outlet}.py
node "$KERJA/alat/ukur.mjs" "$KERJA/hasil" "$KERJA/gambar"
```

Blok 5, rusak kode di salinan. Sekitar 5 menit, jadi jalankan di belakang:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t83"; PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe "$KERJA/alat/rusak.py" backend "$KERJA/salinan/backend" "$KERJA/rusak"
```

Blok 6, suite penuh:

```bash
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -3; DB_NAME=test_kaffepos .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan:

- Blok 1: delapan commit (T75–T82), lalu `34`, lalu `0`.
- Blok 2: `acak.py`, `jalankan.py`, `rusak.py`, `test_bersamaan.py`, `test_cepat.py`, `test_ekstrem.py`, `test_halaman_outlet.py`, `ukur.mjs`.
- Blok 3: empat baris yang berakhir `SEMUA LULUS`.
- Blok 4: `2 passed`, `3 passed`, dan `1 passed` dengan urutan bebas, lalu tiga baris waktu dan `1 passed`. Saat kartu ini dibuat, 100 penjualan selesai dalam 2,3 detik (sebelum Paket 9: 0,9 detik). Sesudahnya tujuh baris `31 halaman, 0 salah`, lalu semua baris `keyboard` berakhir `semua isi menu terjangkau true`.
- Blok 5: `69 dari 69 perusakan tertangkap`.
- Blok 6: `470 passed`, `No changes detected`, dan tidak ada file yang berubah selain di `docs/tugas/`. Jumlah test boleh lebih besar kalau ada pekerjaan lain yang masuk, asal tidak ada yang gagal.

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
"""acak.py <backend> <benih> <detik>. Meniru outlet sungguhan: botol yang benar-benar ada, HP yang terlambat mengirim, void, kiriman, barang
rusak, botol yang hilang, dan hitung stok. Pembandingnya jumlah botol yang benar-benar ada. Kode server dipakai apa adanya, di database memori."""
import os, random, sys, time, uuid
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
os.environ.update(DB_PASSWORD="x", SECRET_KEY="x" * 50, DJANGO_SECRET_KEY="x" * 50, DEBUG="1", DJANGO_DEBUG="1"); os.chdir(sys.argv[1])
from django.conf import settings
import kaffepos.settings as st
isi = {k: getattr(st, k) for k in dir(st) if k.isupper()}
isi["DATABASES"] = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
settings.configure(**isi)
import django; django.setup()
from collections import defaultdict
from datetime import timedelta
from django.apps import apps
from django.db import connection
from django.db.models import Sum
from django.utils import timezone
from api.push import process_event
from catalog.models import Category, ModifierGroup, ModifierOption, Product
from core.models import Device, Outlet, Tenant, User
from core.tenancy import activate_tenant
from sales.models import Sale, SaleItem
from sales.shifts import void_sale
from stock import ledger as L, warehouse as W
from stock.models import Item, StockDoc, StockEntry
connection.disable_constraint_checking()
with connection.schema_editor() as ed:
    for m in apps.get_models():
        if not m._meta.proxy and m._meta.managed: ed.create_model(m)
usaha = Tenant.objects.create(name="Uji"); activate_tenant(usaha.pk)
K, D = StockEntry.Kind, StockDoc.Kind; r = random.Random(int(sys.argv[2])); selesai = time.time() + float(sys.argv[3]); salah = {}; hitung = defaultdict(int)
owner = User.objects.create(username="o", tenant=usaha); kategori = Category.objects.create(name="k"); grup = ModifierGroup.objects.create(name="g")
opsi = ModifierOption.objects.create(group=grup, name="x", cost=700)
def cek(benar, jenis, info):
    if not benar: salah.setdefault(jenis, []).append(info)
while time.time() < selesai:
    hitung["usaha"] += 1; n = hitung["usaha"]; jejak = []
    outlet = Outlet.objects.create(code=f"o{n}", name="o"); hp = [Device.objects.create(outlet=outlet, name="h", number=n * 10 + i) for i in range(2)]
    menu = [Product.objects.create(category=kategori, name=f"m{n}{i}", price=1) for i in range(2)]
    air = Product.objects.create(category=kategori, name="air", price=1, track_stock=False, cost=r.choice([None, 0, 2500]))
    ada = {m.pk: r.choice([0, 0, r.randint(1, 20)]) for m in menu}  # botol yang benar-benar ada, sejak sebelum fitur stok dipasang
    luput = dict(ada)  # berapa botol yang ada di outlet tetapi tidak diketahui buku stok
    mulai, menit, antre, shift, jual, hitungan = timezone.now() - timedelta(days=30), 0, [[], []], [uuid.uuid4(), uuid.uuid4()], [], []
    pukul = lambda: mulai + timedelta(minutes=menit)
    for m in menu: L.receive(Item.bottle(m).pk, K.OPENING, 10_000, 10_000 * r.randint(5_000, 9_000))
    def kejadian(i, jenis, data): antre[i].append((uuid.uuid4(), jenis, data))
    def kirim(i, banyak):
        for e in [antre[i].pop(0) for _ in range(min(banyak, len(antre[i])))]:
            for _ in range(r.choice([1, 1, 2])):  # HP mengirim ulang kalau jawabannya hilang
                h = process_event(hp[i], *e); cek(h["status"] in ("ok", "duplicate"), "event ditolak", (h, jejak[:]))
            jejak.append(f"sampai:{e[1]}")
    for i in (0, 1): kejadian(i, "shift.opened", {"shift_id": str(shift[i]), "staff_id": str(owner.pk), "opened_at": mulai.isoformat(), "opening_cash": 0})
    for _ in range(r.randint(10, 40)):
        menit += 1; hitung["langkah"] += 1; undi = r.random(); i = r.randrange(2); m = r.choice(menu); barang = Item.bottle(m, outlet)
        def doc(jenis): return StockDoc(kind=jenis, business_date=pukul().date(), at=pukul(), actor=owner, outlet=outlet)
        if undi < .35:
            pilih = [(p, r.randint(1, 3), r.random() < .3) for p in r.sample([*menu, air], r.randint(1, 3))]; pk = str(uuid.uuid4()); total = sum(q for _, q, _ in pilih)
            for p, q, _ in pilih:
                if p != air: ada[p.pk] -= q
            if any(v < 0 for v in ada.values()):  # tidak bisa menjual botol yang tidak ada
                for p, q, _ in pilih:
                    if p != air: ada[p.pk] += q
                continue
            kejadian(i, "sale.completed", {"sale_id": pk, "shift_id": str(shift[i]), "staff_id": str(owner.pk), "receipt_no": pk[:8], "created_at": pukul().isoformat(),
                "pricing": {"tax_enabled": False, "tax_rate_bp": 0, "tax_inclusive": False, "rounding_unit": 0}, "subtotal": total, "tax_total": 0, "rounding": 0, "total": total,
                "items": [{"id": str(uuid.uuid4()), "product_id": str(p.pk), "name": "x", "qty": q, "unit_price": 1, "modifiers": [{"option_id": str(opsi.pk), "group_name": "g", "name": "x", "price_delta": 0}] if x else []} for p, q, x in pilih],
                "payments": [{"id": str(uuid.uuid4()), "method": "CASH", "amount": total}]})
            jual.append((pk, i, pilih)); jejak.append(f"jual {[(p.name, q) for p, q, _ in pilih]}")
        elif undi < .45 and jual:
            pk, i, pilih = jual.pop(r.randrange(len(jual))); jejak.append("void")
            for p, q, _ in pilih:
                if p != air: ada[p.pk] += q
            if r.random() < .3 and Sale.objects.filter(pk=pk).exists(): void_sale(Sale.objects.get(pk=pk), by=owner, at=pukul(), reason="x")  # dari dashboard
            else: kejadian(i, "sale.voided", {"sale_id": pk, "staff_id": str(owner.pk), "voided_at": pukul().isoformat(), "reason": "x"})
        elif undi < .6:
            q = r.randint(1, 20); W.move(doc(D.SEND), [(m, q)]); ada[m.pk] += q; jejak.append(f"kirim {m.name} {q}")
        elif undi < .65 and ada[m.pk]:
            q = r.randint(1, ada[m.pk]); W.waste(doc(D.WASTE), [(barang, q)]); ada[m.pk] -= q; jejak.append(f"rusak {m.name} {q}")
        elif undi < .7 and ada[m.pk]:
            ada[m.pk] -= 1; luput[m.pk] -= 1; jejak.append(f"hilang {m.name}")
        elif undi < .8:
            isian = []
            for p in r.sample(menu, r.randint(1, 2)):
                b = Item.bottle(p, outlet)
                if b.unit_cost is not None or ada[p.pk] > b.qty: isian.append((b, ada[p.pk], Item.bottle(p).unit_cost))
            if isian:
                d = doc(D.COUNT); W.count(d, isian); hitungan.append((d, {b.product_id: luput[b.product_id] for b, *_ in isian})); jejak.append(f"hitung {[(b.product.name, q) for b, q, _ in isian]}")
                for b, *_ in isian: luput[b.product_id] = 0; hitung["dihitung"] += 1
        elif undi < .83 and hitungan and not W.recounted(hitungan[-1][0]):
            d, beda = hitungan.pop(); cek(W.cancel(d, owner), "batal hitung", jejak[:]); jejak.append("batal hitung")
            for p, q in beda.items(): luput[p] += q
        else: kirim(i, r.randint(1, 6))
    for i in (0, 1): kirim(i, 10**6)  # akhirnya semua HP online
    for m in menu:
        b = Item.bottle(m, outlet); s = b.entries.aggregate(q=Sum("qty"), v=Sum("value"))
        cek((s["q"] or 0, s["v"] or 0) == (b.qty, b.value), "buku tidak cocok", jejak[:]); cek(b.qty != 0 or b.value == 0, "habis tapi bernilai", jejak[:])
        cek(b.qty == ada[m.pk] - luput[m.pk], "stok beda dari botol yang ada", (m.name, b.qty, ada[m.pk], luput[m.pk], jejak[:]))
    for d, beda in hitungan:  # selisih tiap hitungan = botol yang benar-benar tidak tercatat, walaupun sebagian datanya terlambat
        dapat = {k: q for k, q in d.entries.exclude(kind__in=L.DERIVED).values_list("item__product").annotate(q=Sum("qty"))}
        cek({k: v for k, v in dapat.items() if v} == {k: v for k, v in beda.items() if v}, "selisih salah", (dapat, beda, jejak[:]))
    jadi = SaleItem.objects.filter(sale__outlet=outlet, sale__status="COMPLETED"); hitung["item"] += jadi.count()
    cek(not Sale.objects.filter(outlet=outlet).exclude(flags="").exists(), "ada tanda", jejak[:])
    tambahan = sum(700 * i.qty * i.modifiers.count() for i in jadi.filter(product_id__in=ada) if i.cost is not None)
    buku = StockEntry.objects.filter(sale__outlet=outlet).exclude(kind=K.COST_FIX).aggregate(v=Sum("value"))["v"] or 0
    cek((jadi.filter(product_id__in=ada).aggregate(v=Sum("cost"))["v"] or 0) - tambahan == -buku, "HPP transaksi beda dari buku stok", jejak[:])
    cek(all(i.cost == (None if air.cost is None else i.qty * (air.cost + 700 * i.modifiers.count())) for i in jadi.filter(product_id=air.pk)), "HPP manual", jejak[:])
print(dict(hitung), "SEMUA LULUS" if not salah else "GAGAL")
for k, v in salah.items(): print(k, len(v)); print("   contoh terpendek:", min(v, key=lambda x: len(str(x))))
```

```python test_bersamaan.py
"""Percobaan Gerbang: dua HP mengirim penjualan sambil dashboard mengirim botol, menghitung, membatalkan, dan mem-void, di database yang sebenarnya."""
import json
import threading
import uuid
from datetime import timedelta

import pytest
from django.db import connection, connections
from django.db.models import Sum
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import Device, Outlet, Tenant, User, token_hash
from core.tenancy import tenant_context
from sales.models import Sale, SaleItem
from stock import ledger
from stock.models import Item, StockBook, StockDoc, StockEntry

Kind = StockEntry.Kind
PUTARAN, PER_KIRIM = 6, 5


def serentak(*kerja):
    mulai, gagal = threading.Barrier(len(kerja)), []

    def jalan(f):
        try:
            mulai.wait()
            f()
        except Exception as e:  # noqa: BLE001
            gagal.append(repr(e)[:600])
        finally:
            connections.close_all()
    benang = [threading.Thread(target=jalan, args=(f,)) for f in kerja]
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
    with tenant_context(t.pk):
        owner = User.objects.create_user(username="o", tenant=t, role=User.Role.OWNER)
        kategori, outlet = Category.objects.create(name="K"), Outlet.objects.create(code="A", name="Gerobak")
        es, latte = [Product.objects.create(category=kategori, name=n, price=1) for n in ("Es", "Latte")]
        hp = [Device.objects.create(outlet=outlet, name=f"HP {n}", token_hash=token_hash(f"t{n}"), activated_at=timezone.now()) for n in (1, 2)]
        for menu in (es, latte):
            ledger.receive(Item.bottle(menu).pk, Kind.OPENING, 10_000, 80_000_000)
    waktu = lambda: timezone.now().isoformat()  # noqa: E731

    def push(n, kejadian):
        """Kirim, lalu kirim ulang persis sama seperti HP yang kehilangan jawabannya."""
        isi = {"pending_after": 0, "events": [{"id": str(uuid.uuid4()), "type": j, "data": d} for j, d in kejadian]}
        for harap in ("ok", "duplicate"):
            r = Client().post("/api/v1/sync/push", json.dumps(isi), content_type="application/json", HTTP_AUTHORIZATION=f"Bearer t{n}", HTTP_X_APP_VERSION="1")
            assert r.status_code == 200, r.content[:500]
            assert {x["status"] for x in r.json()["results"]} == {harap}, r.json()

    def jual(shift, *barang):
        pk, total = str(uuid.uuid4()), sum(q for _, q in barang)
        return pk, ("sale.completed", {
            "sale_id": pk, "shift_id": shift, "staff_id": str(owner.pk), "receipt_no": pk[:18], "created_at": waktu(), "subtotal": total, "tax_total": 0, "rounding": 0, "total": total,
            "pricing": {"tax_enabled": False, "tax_rate_bp": 0, "tax_inclusive": False, "rounding_unit": 0},
            "items": [{"id": str(uuid.uuid4()), "product_id": str(m.pk), "name": m.name, "qty": q, "unit_price": 1, "modifiers": []} for m, q in barang],
            "payments": [{"id": str(uuid.uuid4()), "method": "CASH", "amount": total}]})
    void = lambda pk: ("sale.voided", {"sale_id": pk, "staff_id": str(owner.pk), "voided_at": waktu(), "reason": "x"})  # noqa: E731
    klien = [Client() for _ in range(3)]
    [c.force_login(owner) for c in klien]

    def kirim(n, url, **data):
        r = klien[n].post(url, {"id": uuid.uuid4(), "business_date": timezone.localdate()} | data)
        assert r.status_code == 302, (url, r.status_code, r.content.decode()[1500:9000])
        return r.url

    # Shift lama yang sudah ditutup, supaya penjualannya boleh di-void dari dashboard
    lama, struk = str(uuid.uuid4()), []
    kejadian = [("shift.opened", {"shift_id": lama, "staff_id": str(owner.pk), "opened_at": waktu(), "opening_cash": 0})]
    for _ in range(PUTARAN):
        pk, e = jual(lama, (es, 2), (latte, 1))
        struk.append(pk), kejadian.append(e)
    push(1, [*kejadian, ("shift.closed", {"shift_id": lama, "staff_id": str(owner.pk), "closed_at": waktu(), "counted_cash": 0})])

    def kasir(n):
        shift = str(uuid.uuid4())
        push(n, [("shift.opened", {"shift_id": shift, "staff_id": str(owner.pk), "opened_at": waktu(), "opening_cash": 0})])
        for _ in range(PUTARAN):
            semua = [jual(shift, *([(es, 2), (latte, 1)] if n == 1 else [(latte, 1), (es, 2)])) for _ in range(PER_KIRIM)]  # urutan barangnya terbalik
            push(n, [e for _, e in semua] + [void(semua[0][0])])

    def pengirim():
        for i in range(PUTARAN):
            url = kirim(0, reverse("kirim_create", args=[outlet.pk]), **{f"qty_{es.pk.hex}": 20, f"qty_{latte.pk.hex}": 10})
            if i % 2:
                kirim(0, url, cancel=1)

    def pembatal():
        for pk in struk:
            kirim(1, reverse("transaksi_detail", args=[pk]), alasan="x")

    def penghitung():
        for i in range(PUTARAN):
            url = kirim(2, reverse("rusak_create", args=[outlet.pk]), note="Tumpah", **{f"qty_{es.pk.hex}": 1})
            if i % 2:
                kirim(2, url, cancel=1)
    kirim(0, reverse("kirim_create", args=[outlet.pk]), **{f"qty_{es.pk.hex}": 100, f"qty_{latte.pk.hex}": 100})
    serentak(lambda: kasir(1), lambda: kasir(2), pengirim, pembatal, penghitung)
    with tenant_context(t.pk):
        laku, dikirim = 2 * PUTARAN * (PER_KIRIM - 1), PUTARAN // 2
        barang = {(i.product_id, i.outlet_id): i for i in Item.objects.all()}
        assert [barang[m.pk, outlet.pk].qty for m in (es, latte)] == [100 + 20 * dikirim - 2 * laku - PUTARAN // 2, 100 + 10 * dikirim - laku]
        assert StockBook.objects.count() == 1 and not Sale.objects.exclude(flags="").exists()
        for i in barang.values():
            assert (i.qty, i.value) == tuple(i.entries.aggregate(q=Sum("qty"), v=Sum("value")).values()), str(i)
        hpp = SaleItem.objects.filter(sale__status="COMPLETED").aggregate(v=Sum("cost"))["v"]
        assert hpp == -StockEntry.objects.exclude(sale=None).exclude(kind=Kind.COST_FIX).aggregate(v=Sum("value"))["v"] == 8000 * 3 * laku

    # Menghitung saat dua HP sedang mengirim: stok akhirnya = hasil hitung dikurangi yang terjual sesudahnya
    batas = []

    def hitung():
        for i in range(PUTARAN):
            batas.append(kirim(2, reverse("hitung_create", args=[outlet.pk]), **{f"qty_{es.pk.hex}": 500 + i, f"qty_{latte.pk.hex}": 700 + i}))
    serentak(lambda: kasir(1), lambda: kasir(2), hitung)
    with tenant_context(t.pk):
        akhir = StockDoc.objects.filter(kind="COUNT").latest("at")
        assert akhir.at > timezone.now() - timedelta(minutes=5) and len(set(batas)) == PUTARAN
        sesudah = Sale.objects.filter(status="COMPLETED", created_at__gt=akhir.at).values_list("pk", flat=True)
        batal = Sale.objects.filter(status="VOIDED", created_at__lte=akhir.at, voided_at__gt=akhir.at).values_list("pk", flat=True)
        for menu, dasar, per in ((es, 500, 2), (latte, 700, 1)):
            i = Item.bottle(menu, outlet)
            assert i.qty == dasar + PUTARAN - 1 - per * (len(sesudah) - len(batal)), (i.qty, len(sesudah), len(batal))
            assert (i.qty, i.value) == tuple(i.entries.aggregate(q=Sum("qty"), v=Sum("value")).values())
```

```python test_ekstrem.py
"""Percobaan Gerbang: angka sah yang paling kecil dan paling besar lewat form outlet dan penjualan HP, berurutan acak. Tidak boleh ada
status 500, penjualan tidak boleh hilang, yang ditolak tidak boleh menyimpan apa pun, dan buku stok selalu cocok."""
import random
import time
import uuid
from datetime import timedelta

import pytest
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from sales.models import Sale
from stock import ledger
from stock.models import Item, StockDoc, StockEntry
from tests.test_api_push import kasir, push, sale_event, sale_voided, shift_opened  # noqa: F401


@pytest.mark.parametrize("benih", [1, 2, 3])
def test_angka_ekstrem(owner_client, auth, kasir, outlet, benih):  # noqa: F811
    r, selesai, hitung = random.Random(benih), time.time() + 12, {"tersimpan": 0, "ditolak": 0, "ditandai": 0}
    bahan = Item.objects.create(name="Bahan")
    menu = [Product.objects.create(category=Category.objects.get_or_create(name="K")[0], name=n, price=1, cost=c, track_stock=t)
            for n, c, t in (("Es", None, True), ("Latte", None, True), ("Air", 10**8, False))]
    ledger.receive(Item.bottle(menu[0]).pk, "OPENING", 10**6, 10**11)
    ledger.receive(Item.bottle(menu[0], outlet).pk, "SEND", 10**5, 10**10)
    shift, jual, nomor = uuid.uuid4(), [], 0
    push(owner_client, auth, shift_opened(shift, kasir))
    angka = lambda batas: r.choice([1, r.randint(1, 1000), batas // 10, batas])  # noqa: E731
    halaman = [reverse(f"{n}_list") for n in ("bahan", "botol", "kirim", "hitung")]
    gerak = lambda: (StockEntry.objects.count(), StockDoc.objects.filter(cancelled_at=None).count())  # noqa: E731

    def kirim(url, isi):
        sebelum = gerak()
        h = owner_client.post(url, isi)  # galat apa pun langsung menggagalkan test
        assert h.status_code in (200, 302)
        if h.status_code == 200:
            assert sebelum == gerak() and 'class="errorlist' in h.content.decode(), (url, isi)
        hitung["ditolak" if sebelum == gerak() else "tersimpan"] += 1
    while time.time() < selesai:
        undi, m = r.random(), r.choice(menu[:2])
        tempat = r.choice([[], [outlet.pk]])
        barang = r.choice([m, bahan]) if not tempat else m
        batas = 10**9 if barang == bahan else 10**5
        doc = {"id": uuid.uuid4(), "business_date": timezone.localdate() - timedelta(r.choice([0, 0, 90])), "note": "x"}
        if undi < .35:
            nomor += 1
            jenis, data = sale_event(uuid.uuid4(), shift, kasir, receipt=f"R{nomor}")
            data["items"] = [data["items"][0] | {"id": str(uuid.uuid4()), "product_id": str(p.pk), "qty": angka(10**8), "unit_price": 1, "modifiers": []} for p in r.sample(menu, 2)]
            data["subtotal"] = data["total"] = data["payments"][0]["amount"] = sum(i["qty"] for i in data["items"])
            data |= {"member": None, "created_at": (timezone.now() - timedelta(minutes=r.choice([0, 60]))).isoformat()}
            assert push(owner_client, auth, (jenis, data))[0] == ["ok"]
            jual.append(data["sale_id"])
            hitung["ditandai"] += "stock_failed" in Sale.objects.get(pk=data["sale_id"]).flags
        elif undi < .45 and jual:
            assert push(owner_client, auth, sale_voided(jual.pop(r.randrange(len(jual))), kasir))[0] == ["ok"]
        elif undi < .6:
            kirim(reverse("hitung_create", args=tempat), doc | {f"qty_{barang.pk.hex}": r.choice([0, angka(batas)])})
        elif undi < .7:
            kirim(reverse("rusak_create", args=tempat), doc | {f"qty_{barang.pk.hex}": angka(batas)})
        elif undi < .8:
            kirim(reverse(r.choice(["kirim_create", "retur_create"]), args=[outlet.pk]), doc | {f"qty_{m.pk.hex}": angka(10**5)})
        elif undi < .85:
            assert owner_client.post(reverse("minimum", args=tempat), {f"min_{m.pk.hex}": r.choice(["", 0, angka(10**5)])}).status_code == 302
        elif catatan := list(StockDoc.objects.filter(cancelled_at=None)):
            kirim(reverse("catatan", args=[r.choice(catatan).pk]), {"cancel": 1})
        if r.random() < .3:
            assert owner_client.get(r.choice(halaman)).status_code == 200
        for i in Item.objects.annotate(q=Sum("entries__qty"), v=Sum("entries__value")):
            assert (i.qty, i.value) == (i.q or 0, i.v or 0) and abs(i.value) < ledger.LIMIT > abs(i.qty), i
    for url in [*halaman, *(reverse("catatan", args=[d.pk]) for d in StockDoc.objects.all()[:30]), *(reverse("bahan_stok", args=[i.pk]) for i in Item.objects.all())]:
        assert owner_client.get(url).status_code == 200
    print("HASIL", benih, hitung, Sale.objects.count(), nomor)
    assert min(hitung.values()) > 3 and Sale.objects.count() == nomor
```

```python test_cepat.py
"""Percobaan Gerbang: lama mengirim 100 penjualan sekaligus, dan lama void saat buku stoknya sudah tebal."""
import time
import uuid

from django.utils import timezone

from catalog.models import Category, Product
from stock.models import Item, StockEntry
from tests.test_api_push import kasir, push, sale_event, sale_voided, shift_opened  # noqa: F401


def test_lama_push(client, auth, kasir, outlet):  # noqa: F811
    shift, menu = uuid.uuid4(), [Product.objects.create(category=Category.objects.get_or_create(name="K")[0], name=f"m{n}", price=18_000) for n in range(3)]
    push(client, auth, shift_opened(shift, kasir))
    hasil = []
    for putaran in range(3):
        semua = []
        for n in range(100):
            jenis, data = sale_event(uuid.uuid4(), shift, kasir, receipt=f"R{putaran}-{n}")
            contoh = data["items"][0]
            data["items"] = [contoh | {"id": str(uuid.uuid4()), "product_id": str(m.pk), "qty": 1, "modifiers": []} for m in menu]
            data |= {"member": None, "subtotal": 54_000, "total": 54_000}
            data["payments"][0]["amount"] = 54_000
            semua.append((jenis, data))
        mulai = time.perf_counter()
        assert set(push(client, auth, *semua)[0]) == {"ok"}
        hasil.append(round(time.perf_counter() - mulai, 2))
    print("PUSH 100 penjualan x 3 barang (detik):", hasil)
    if not hasattr(StockEntry.Kind, "SALE"):  # sebelum Paket 9
        return
    botol = Item.bottle(menu[0], outlet)
    StockEntry.objects.bulk_create([StockEntry(tenant_id=botol.tenant_id, item=botol, kind="SEND" if n % 2 else "SALE", qty=1 if n % 2 else -1, value=0, ref=f"x{n}",
                                               business_date=timezone.localdate()) for n in range(36_000)], batch_size=200)
    mulai = time.perf_counter()
    assert push(client, auth, sale_voided(semua[0][1]["sale_id"], kasir))[0] == ["ok"]
    print("VOID dengan buku 36.300 baris:", (biasa := round(time.perf_counter() - mulai, 2)), "detik")
    mulai = time.perf_counter()
    assert push(client, auth, *[sale_voided(s[1]["sale_id"], kasir) for s in semua[1:6]])[0] == ["ok"] * 5
    print("5 VOID sekaligus:", round(time.perf_counter() - mulai, 2), "detik")
    assert max(hasil) < 10 and biasa < 5  # jauh di bawah batas tunggu HP
```

```python test_halaman_outlet.py
"""Menyimpan halaman yang baru atau berubah di Paket 9 ke file untuk diukur di browser."""
import os
import re
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, ModifierGroup, ModifierOption, Product
from core.models import Outlet, User
from stock import ledger
from stock.models import Item, StockEntry
from tests.factories import make_staff

Kind = StockEntry.Kind


@pytest.fixture
def isi(tctx, owner, outlet):
    kategori = Category.objects.create(name="Kopi")
    es, latte, air, panjang = [Product.objects.create(category=kategori, name=n, price=p, track_stock=t, cost=c) for n, p, t, c in (
        ("Es Kopi Susu", 18_000, True, None), ("Latte gula aren literan untuk keluarga", 95_000, True, None), ("Air Mineral", 5000, False, 2500), ("Menu" + "x" * 60, 10**9, True, None))]
    tetap = Outlet.objects.create(code="TKO01", name="Toko Kemang Raya Selatan")
    baru = Outlet.objects.create(code="BARU", name="Gerai" + "x" * 75)
    susu, kopi = [Item.objects.create(name=n, unit=u, min_qty=m) for n, u, m in (("Susu UHT", "ml", 5000), ("Kopi arabika Gayo giling halus untuk espresso", "g", 5000))]
    ledger.receive(susu.pk, Kind.OPENING, 10**9 - 1, 10**11), ledger.receive(kopi.pk, Kind.OPENING, 500, 115_000), ledger.issue(kopi.pk, Kind.USE, 900)
    for menu, harga in ((es, 8_374), (latte, 41_000), (panjang, 400_000)):
        ledger.receive(Item.bottle(menu).pk, Kind.OPENING, 100_000, 100_000 * harga)
        ledger.receive(Item.bottle(menu, outlet).pk, Kind.SEND, 20, 20 * harga)
    ledger.issue(Item.bottle(latte, outlet).pk, Kind.SALE, 25)
    ledger.receive(Item.bottle(panjang, baru).pk, Kind.SEND, 99_999, 99_999 * 400_000)
    Item.objects.filter(product=es).update(min_qty=40)
    group = ModifierGroup.objects.create(name="Tambahan", **({"min_select": 0} if hasattr(ModifierGroup, "min_select") else {}))
    ModifierOption.objects.create(group=group, name="Extra shot", price_delta=5000, cost=1200)
    return {"es": es, "latte": latte, "air": air, "panjang": panjang, "susu": susu, "kopi": kopi, "outlet": outlet, "tetap": tetap, "baru": baru, "owner": owner, "tenant": tctx}


def test_simpan_halaman(isi):
    hasil = Path(os.environ["HASIL"])
    hasil.mkdir(parents=True, exist_ok=True)
    owner, manager, sendiri = Client(), Client(), Client()
    owner.force_login(isi["owner"])
    manager.force_login(make_staff(isi["tenant"], isi["outlet"], "Sari", User.Role.MANAGER))
    kosong = make_staff(isi["tenant"], isi["outlet"], "Rini", User.Role.MANAGER)
    kosong.outlets.clear()
    sendiri.force_login(kosong)
    o, es, latte, panjang = isi["outlet"], isi["es"], isi["latte"], isi["panjang"]
    qty = lambda **x: {f"qty_{isi[k].pk.hex}": v for k, v in x.items()}  # noqa: E731

    def simpan(nama, klien, url, data=None):
        r = klien.post(url, data, follow=True) if data else klien.get(url)
        assert r.status_code == 200, nama
        teks = r.content.decode()
        if klien is not owner:  # tidak ada harga modal di halaman manager
            assert not re.search(r"HPP|Nilai|8\.374|41\.000|400\.000", teks.split("<main")[1]), nama
        (hasil / f"{nama}.html").write_text(teks, encoding="utf-8")

    def catat(klien, url, **data):
        r = klien.post(url, {"id": uuid.uuid4(), "business_date": timezone.localdate()} | data)
        assert r.status_code == 302, r.content.decode()
        return r.url
    for nama, klien in (("owner", owner), ("manager", manager), ("sendiri", sendiri)):
        for halaman in ("botol", "hitung"):
            simpan(f"{nama}_{halaman}_awal", klien, reverse(f"{halaman}_list"))
    hitung, rusak = reverse("hitung_create", args=[o.pk]), reverse("rusak_create", args=[o.pk])
    simpan("minimum", owner, reverse("minimum", args=[o.pk]))
    simpan("minimum_salah", owner, reverse("minimum"), {f"min_{es.pk.hex}": "abc", f"min_{panjang.pk.hex}": 10**7})
    simpan("hitung_gudang", owner, reverse("hitung_create"))
    simpan("hitung_form", manager, hitung)
    simpan("hitung_salah", manager, reverse("hitung_create", args=[o.pk]), {"id": uuid.uuid4(), "note": "", **qty(es="-1", latte="1,5")})
    simpan("hitung_kosong", manager, hitung, {"id": uuid.uuid4(), "note": ""})
    lama = catat(manager, hitung, **qty(es=18, latte=0, panjang=20))
    simpan("catatan_hitung", manager, lama)
    simpan("catatan_hitung_owner", owner, lama)
    simpan("catatan_hitung_gudang", owner, catat(owner, reverse("hitung_create"), note="Tutup bulan", **qty(susu=10**9 - 5, kopi=100, es=99_990, panjang=100_000)))
    catat(manager, hitung, **qty(es=17))
    simpan("hitung_tidak_bisa_batal", manager, lama, {"cancel": 1})
    simpan("rusak_form", manager, rusak)
    simpan("rusak_salah", manager, rusak, {"id": uuid.uuid4(), "business_date": "2020-01-01", "note": "", **qty(es=0)})
    simpan("catatan_rusak", manager, catat(manager, rusak, note="Tumpah karena gerobaknya tersenggol motor di depan stasiun", **qty(es=2, panjang=1)))
    simpan("catatan_rusak_gudang", owner, catat(owner, reverse("rusak_create"), note="x" * 200, **qty(susu=10**9 - 5, es=3)))
    batal = catat(manager, rusak, note="Salah", **qty(es=1))
    simpan("catatan_rusak_batal", manager, batal, {"cancel": 1})
    simpan("kirim_terlambat", owner, reverse("kirim_create", args=[o.pk]), {"id": uuid.uuid4(), "business_date": timezone.localdate() - timedelta(2), "note": "", **qty(es=5)})
    for nama, klien in (("owner", owner), ("manager", manager)):
        for halaman in ("botol", "hitung"):
            simpan("daftar" if (nama, halaman) == ("owner", "botol") else f"{nama}_{halaman}", klien, reverse(f"{halaman}_list"))
    for nama, menu, lokasi in (("es", es, o), ("minus", latte, o), ("panjang", panjang, isi["baru"])):
        simpan(f"riwayat_{nama}", owner, reverse("bahan_stok", args=[Item.bottle(menu, lokasi).pk]))
    simpan("produk_form", owner, reverse("produk_update", args=[isi["air"].pk]))
    simpan("opsi_form", owner, reverse("opsi_create"))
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
        ...[...document.querySelectorAll("tr:has(td.barang)")].map((b) => b.querySelector(".angka, .aksi")).filter((e) => e && innerWidth >= 375 && e.getBoundingClientRect().right - 12 > wadah(e).getBoundingClientRect().right).map(lebarnya)];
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
L, W, M, F, V, S = (f"stock/{n}.py" for n in ("ledger", "warehouse", "models", "forms", "views", "selling"))
T, G, H = "stock/templates/stock/", "dashboard/templates/dashboard/_menu.html", "sales/shifts.py"
RUSAK = [
    ("penjualan tidak mengurangi stok", "api/push.py", "    selling.sell(sale)\n", ""),
    ("void tidak mengembalikan stok", H, "    selling.unsell(sale, by, at)\n", ""),
    ("push tidak mengunci buku stok lebih dulu", "api/api.py", "        StockBook.lock()", "        pass"),
    ("void tidak mengunci buku stok lebih dulu", H, "    StockBook.lock()", "    pass"),
    ("void dari HP tidak ikut mengunci", "api/push.py", 'MOVES_STOCK = {"sale.completed", "sale.voided"}', 'MOVES_STOCK = {"sale.completed"}'),
    ("stok yang gagal menggagalkan penjualan", S, '        sale.add_flags("stock_failed")', "        raise"),
    ("stok yang gagal tidak ditandai", S, '        sale.add_flags("stock_failed")', "        pass"),
    ("stok yang gagal tersimpan separuh", S, "        with transaction.atomic():\n            yield", "        yield"),
    ("push yang sudah batal seluruhnya dianggap berhasil", S, "if transaction.get_rollback():", "if False:"),
    ("menu tanpa stok ikut mengurangi stok", S, "if menu and menu.track_stock:", "if menu:"),
    ("botol diambil dari gudang", S, "Item.bottle(menu, sale.outlet)", "Item.bottle(menu)"),
    ("jumlah botol per item diabaikan", S, "Kind.SALE, item.qty, ref", "Kind.SALE, 1, ref"),
    ("tanggal penjualan tidak dipakai", S, "sale=sale, actor=sale.staff, business_date=sale.business_date", "sale=sale, actor=sale.staff"),
    ("entri tidak terhubung ke penjualannya", S, "sale=sale, actor=sale.staff, business", "actor=sale.staff, business"),
    ("HPP yang belum diketahui dicatat nol", S, "None if entry.item.unit_cost is None else -entry.value", "-entry.value"),
    ("HPP manual tidak dikali jumlah", S, "cost = menu.cost * item.qty", "cost = menu.cost"),
    ("HPP modifier tidak dikali jumlah", S, "cost += item.qty * sum(", "cost += sum("),
    ("HPP modifier saja dianggap lengkap", S, "if cost is not None:", "if cost is not None or item.modifiers.exists():"),
    ("tanggal void memakai hari ini", S, "sale=sale, actor=actor, business_date=sale.business_date", "sale=sale, actor=actor"),
    ("penjualan terlambat mengubah hasil hitung", S, "        _absorb(sale, sale.created_at, entries)\n", ""),
    ("void terlambat mengubah hasil hitung", S, "_absorb(sale, at, [", "list(["),
    ("penjualan sesudah dihitung dianggap terlambat", S, "cancelled_at=None, at__gt=at", "cancelled_at=None"),
    ("hitungan yang batal ikut dibetulkan", S, "outlet=sale.outlet_id, cancelled_at=None, ", "outlet=sale.outlet_id, "),
    ("yang dibetulkan hitungan terakhir", S, 'order_by("pk").first()', 'order_by("-pk").first()'),
    ("penjualan terlambat tanpa HPP jadi botol gratis", S, "first is None or entry.item.unit_cost is None", "first is None"),
    ("pembetulan stok awal dicatat sebagai selisih", S, "ledger.receive(entry.item_id, first.kind,", "ledger.receive(entry.item_id, Kind.COUNT,"),
    ("tanda transaksi tertulis dobel", "sales/models.py", 'dict.fromkeys(filter(None, [*self.flags.split(","), *flags]))', "filter(None, [self.flags, *flags])"),
    ("hitungan yang cocok tidak dicatat", W, "if missing >= 0:", "if missing > 0:"),
    ("hasil hitung tidak disimpan", W, '_origin(doc) | {"counted": counted}', "_origin(doc)"),
    ("stok awal dari hitungan dicatat sebagai selisih", W, "(Kind.OPENING, guess) if item.unit_cost is None", "(Kind.COUNT, guess) if item.unit_cost is None"),
    ("perkiraan HPP tidak dipakai", W, "(Kind.OPENING, guess)", "(Kind.OPENING, 0)"),
    ("kelebihan botol dinilai nol", W, "(Kind.COUNT, item.unit_cost)", "(Kind.COUNT, 0)"),
    ("barang rusak dicatat sebagai hitung stok", W, "Kind.WASTE, qty, **", "Kind.COUNT, qty, **"),
    ("angka tercatat memakai hasil hitung", W, 'row["counted"] - row["qty"]', 'row["counted"]'),
    ("hitungan yang batal tetap memperingatkan", W, "counted__isnull=False, doc__cancelled_at=None, ", "counted__isnull=False, "),
    ("peringatan melihat barang lain", W, 'item__in=doc.entries.values("item")).exclude', ").exclude"),
    ("catatan bertanggal mundur tanpa peringatan", W, "Q(business_date__gt=doc.business_date) | ", ""),
    ("pembatalan sesudah dihitung tanpa peringatan", W, " | Q(doc__at__gt=doc.at)", ""),
    ("hitungan lama bisa dibatalkan", V, "if names and doc.kind == StockDoc.Kind.COUNT:", "if False:"),
    ("catatan yang sudah batal tetap memperingatkan", V, "[] if doc.cancelled_at else warehouse", "warehouse"),
    ("simpan tidak memperingatkan", V, "            warn_recounted(self.request, ", "            str(("),
    ("stok awal dari hitungan bisa dibatalkan di halaman barang", V, "if opening and not opening.doc_id:", "if opening:"),
    ("manager melihat semua catatan", V, "    if user.role != User.Role.OWNER:\n        found", "    if False:\n        found"),
    ("manager melihat catatan gudang lain jenis", V, "found.filter(kind__in=PLACE_KINDS, outlet", "found.filter(outlet"),
    ("manager melihat catatan outlet lain", V, "PLACE_KINDS, outlet__in=allowed_outlets(user))", "PLACE_KINDS)"),
    ("manager melihat outlet lain", V, "return allowed_outlets(user).filter(", "return Outlet.objects.filter("),
    ("manager melihat stok gudang", V, "        if self.is_owner:\n            places", "        if True:\n            places"),
    ("manager membuka form gudang", V, "        if not self.is_owner:\n            raise PermissionDenied\n", ""),
    ("semua tab tampil untuk manager", V, "if self.is_owner or name in self.manager_tabs", ""),
    ("manager mengubah stok minimum", V, "class MinimumEdit(AtPlace, StockPage,", "class MinimumEdit(ReportAccess, AtPlace, StockPage,"),
    ("stok minimum tidak masuk audit log", V, "        if changes:\n            record(", "        if False:\n            record("),
    ("stok minus dianggap menipis", V, "any(0 <= i.qty < i.min_qty", "any(i.qty < i.min_qty"),
    ("bahan menipis tidak tampil", V, 'qty__lt=F("min_qty")', 'qty__lt=-F("min_qty")'),
    ("riwayat penjualan tidak diringkas", V, "item.entries.filter(sale=None).select", "item.entries.select"),
    ("menu tanpa stok bisa diracik", V, "Recipe.objects.filter(product__in=stocked_menus())", "Recipe.objects.filter(product__is_active=True)"),
    ("menu tanpa stok tetap di daftar", M, "is_active=True, track_stock=True)", "is_active=True)"),
    ("botol sisa menu tanpa stok hilang dari daftar", M, " | models.Q(pk__in=also)", ""),
    ("barang yang belum pernah masuk dihitung tanpa pesan", F, "                if guess is None:", "                if False:"),
    ("perkiraan HPP tidak melihat gudang", F, "return stored.unit_cost if stored and stored.unit_cost is not None else ", "return "),
    ("bahan muncul di hitungan outlet", F, "ingredients = [] if outlet else", "ingredients ="),
    ("bahan nonaktif yang masih ada tidak bisa dihitung", F, "Q(is_active=True) | ~Q(qty=0)", "Q(is_active=True)"),
    ("hasil hitung nol ditolak", F, 'label, least = "Hasil hitung", 0', 'label, least = "Hasil hitung", 1'),
    ("barang rusak tanpa alasan", F, 'label="Alasan", max_length', 'label="Alasan", required=False, max_length'),
    ("barang rusak outlet tercatat di gudang", F, "StockDoc.Kind.WASTE, self.outlet", "StockDoc.Kind.WASTE, None"),
    ("nilai rupiah tampil untuk manager", T + "catatan.html", '{% if view.is_owner %}<td class="angka">{% if l.value', '{% if True %}<td class="angka">{% if l.value'),
    ("HPP gudang tampil untuk manager", T + "botol_list.html", '{% if view.is_owner %}<td class="angka">{{ r.gudang.cost_label', '{% if True %}<td class="angka">{{ r.gudang.cost_label'),
    ("menu Stok tidak ditandai", G, "retur hitung rusak catatan", "retur catatan"),
    ("HPP tidak bisa diisi di form produk", "dashboard/urls.py", '"track_stock", "cost", ', '"track_stock", '),
    ("tambahan HPP tidak bisa diisi di form opsi", "dashboard/urls.py", '"price_delta", "cost", ', '"price_delta", '),
]
CRUD = "tests/test_dashboard_crud.py::"
TEST = ["tests/test_stock_sale.py", "tests/test_stock_count.py", "tests/test_isolation.py", CRUD + "test_manager_cannot_open_master_data_pages",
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
        hasil = pytest(folder, db, "--reuse-db", dulu=TEST[0 if berkas in (S, H) or "/push" in berkas else 1 if berkas in (W, F, V) else -1])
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
