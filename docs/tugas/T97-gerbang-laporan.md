# T97: Gerbang arus kas dan laporan

- Kotak: C
- Fitur: Arus kas dan laporan (Paket 11)
- Bergantung pada: T90, T91, T92, T93, T94, T95, T96, T98

## Tujuan

Memastikan semua laporan saling cocok: arus kas dengan laba rugi, nilai stok dengan buku stok di setiap tanggal, dan file Excel dengan halamannya. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

## Wajib dibaca

- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 7
- `docs/DESAIN-TEKNIS.md`: §7.6, §7.7, §7.8, dan §8.1
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- Seluruh perubahan T90–T96 dan T98: `git show` untuk setiap commit yang tampil di blok 1

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Semua percobaan dilakukan di folder sementara `gerbang-t97` di luar proyek. Setelah laporan selesai, hapus folder itu saja.

## Kontrak

- `backend/.env` berisi sandi database. Isinya tidak boleh ditampilkan, disalin, atau ditulis di laporan. `jalankan.py` membacanya langsung ke memori.
- Server beta yang sedang berjalan di Docker (`deploy/`) tidak boleh disentuh. Isinya data asli.
- Percobaan memakai database sementara berawalan `test_kaffepos_gerbang`, yang dihapus sendiri oleh skripnya.
- T90–T96 dan T98 tidak boleh mengubah `mobile/`, `shared/`, `deploy/`, `backend/api/`, `backend/card/`, `backend/catalog/`, `backend/core/`, `backend/loyalty/`, dan `backend/sales/`, dan tidak menambah migration.

## Langkah

1. Jalankan semua perintah di "Cara cek" berurutan, lalu bandingkan dengan hasil yang diharapkan.
2. Baca `cashflow()` di `backend/finance/queries.py` dan seluruh `backend/stock/reports.py` baris demi baris, lalu cocokkan dengan §7.7 dan §7.8. Hitung sendiri dengan tangan minimal empat kejadian yang tidak ada di test: pembelian bulan lalu yang dibayar kemarin lalu dibatalkan hari ini, penjualan kemarin yang di-void hari ini, kategori yang dipindah ke luar laba rugi setelah dipakai, dan stok awal yang dibatalkan lalu diisi ulang di tanggal lain.
3. Lihat gambar di `gerbang-t97/gambar`, minimal `375-arus_kas`, `375-stok_nilai`, `375-kartu_kopi`, `375-stok_beli`, `375-lama_kas_keluar`, `1280-arus_kas`, `1280-stok_beli`, `1280-stok_racik`, dan `1280-stok_rusak`.
4. Unduh ketiga jenis file Excel dari test atau server sementara, lalu bandingkan minimal dua lembar dengan halamannya.
5. Coba juga masukan di luar contoh: nama barang dan pemasok berisi `<b>` dan emoji, `dari` tahun 1 dan 9999, tanggal ngawur, `outlet` milik usaha lain, kartu stok barang usaha lain, dan manager yang membuka semua alamat baru.
6. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah).
7. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi pemilik usaha, dan apakah sudah ada sebelum T90. Pisahkan pelanggaran "Kriteria selesai" dari saran.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Ribuan langkah acak: beli, bayar, racik, kirim, jual, void, rusak, hitung stok, batal, kas, dan pengeluaran | Arus bersih − laba bersih = pajak − pengeluaran di luar laba rugi − pembelian dibayar + HPP + rusak + selisih + koreksi |
| Nilai stok di setiap tanggal | Nilai yang masuk sampai tanggal itu dikurangi HPP, rusak, selisih, dan koreksi sampai tanggal itu |
| Kartu stok di rentang acak | Sisa awal dan akhirnya sama dengan nilai stok di tanggal itu, dan sisa berjalannya cocok di setiap baris |
| Rusak dan selisih | Sama dengan baris di Laba rugi, di setiap kolom |
| Data setahun: 73.000 transaksi, 153.000 gerakan stok, 7.000 catatan gudang | Setiap halaman dan unduhan selesai kurang dari 10 detik |
| Manager membuka alamat baru mana pun (salah) | 403 |

## Kriteria selesai

- [ ] Hanya file yang disebut di T90–T96 dan T98 yang berubah, tanpa migration.
- [ ] Arus kas cocok dengan transaksi, shift, pembelian, dan pengeluaran di semua langkah acak.
- [ ] Setoran ke owner, kas masuk, dan beli bahan dari laci tidak pernah dihitung dua kali, dan jumlahnya selalu disebutkan.
- [ ] Nilai stok hari ini sama dengan jumlah nilai semua barang sekarang.
- [ ] Yang dibatalkan tidak dihitung di tanggal mana pun. Pengecualiannya barang yang terlanjur terpakai dengan harga yang salah: koreksinya bertanggal pembatalan (batas yang diterima pengguna, lihat T98), halamannya menjelaskan itu, dan mengikuti saran di halaman membetulkan semua tanggal.
- [ ] Harga rata-rata tidak pernah tampil minus, di halaman maupun di Excel.
- [ ] Laba rugi dan Margin tidak berubah dari sebelum paket ini.
- [ ] Isi Excel sama dengan halamannya, dan tidak ada teks yang berubah menjadi rumus.
- [ ] Hanya owner yang bisa membuka laporan dan unduhannya, dan hanya data usahanya sendiri.
- [ ] Isian salah ditolak dengan pesan jelas, tanpa status 500.
- [ ] Tidak ada halaman yang lebih lebar dari layarnya di 320, 360, 375, 768, 960, 1024, dan 1280 px, dan tidak ada kolom nama yang patah per huruf.
- [ ] Semua perusakan di blok 5 tertangkap test.
- [ ] Suite penuh server lulus.

## Cara cek

Jalankan dari folder utama proyek, satu blok demi satu blok. Butuh Node 22 ke atas, Chrome atau Edge, dan internet.

Blok 1, lingkup perubahan:

```bash
git log --oneline -E --grep='^T9[0-68]:'
C=$(git log --format=%h -E --grep='^T9[0-68]:'); git show --format= --name-only $C -- . ':!docs/tugas' | sort -u | wc -l
git show --format= --name-only $C -- mobile shared deploy backend/api backend/card backend/catalog backend/core backend/loyalty backend/sales '*/migrations/*' | wc -l
```

Blok 2, siapkan folder sementara. Skripnya diambil dari bagian "Skrip" di bawah:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t97"; mkdir -p "$KERJA/alat"
awk -v d="$KERJA/alat" '/^```[a-z]+ [a-z_]+[.](py|mjs)$/{f=d"/"$2;next} /^```$/{f=""} f{print > f}' docs/tugas/T97-gerbang-laporan.md
git clone -q . "$KERJA/salinan"; ls "$KERJA/alat"
```

Blok 3, usaha tiruan dengan kode yang sebenarnya, di database memori. Sekitar 45 detik:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t97"; PY="$PWD/backend/.venv/Scripts/python.exe"
for benih in 41 42 43 44; do PYTHONIOENCODING=utf-8 "$PY" "$KERJA/alat/acak_lapor.py" "$KERJA/salinan/backend" $benih 40 & done; wait
```

Blok 4, tampilan dan kecepatan. Kedua test hanya ada di salinan:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t97"; PY="$PWD/backend/.venv/Scripts/python.exe"; cp "$KERJA"/alat/test_*.py "$KERJA/salinan/backend/tests/"
uji() { DB_NAME="kaffepos_gerbang_$1" "$PY" "$KERJA/alat/jalankan.py" backend "$KERJA/salinan/backend" -o addopts=-q --create-db -s "tests/$2" 2>&1 | grep 'LAMA\|passed\|failed'; }
HASIL="$KERJA/hasil" uji halaman test_halaman_lapor.py; uji cepat test_cepat_lapor.py
rm "$KERJA"/salinan/backend/tests/test_{cepat,halaman}_lapor.py
sed -i 's,cdn.jsdelivr.net/npm,unpkg.com,; s,href="/pico-2.1.1.css",href="../salinan/backend/dashboard/pico-2.1.1.blue.min.css",' "$KERJA"/hasil/*.html
node "$KERJA/alat/ukur.mjs" "$KERJA/hasil" "$KERJA/gambar"
```

Baris `sed` hanya mengubah halaman uji, supaya CSS-nya bisa dibuka dari file. CSS-nya diambil dari unpkg kalau dashboard masih memakai jsdelivr, atau dari salinan kalau dashboard sudah menyajikannya sendiri.

Blok 5, rusak kode di salinan. Sekitar 6 menit, jadi jalankan di belakang:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t97"; PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe "$KERJA/alat/rusak_lapor.py" backend "$KERJA/salinan/backend" "$KERJA/rusak"
```

Blok 6, suite penuh:

```bash
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -3; DB_NAME=test_kaffepos .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan:

- Blok 1: delapan commit (T90–T96 dan T98), lalu `35`, lalu `0`.
- Blok 2: `acak_lapor.py`, `jalankan.py`, `rusak_lapor.py`, `test_cepat_lapor.py`, `test_halaman_lapor.py`, `ukur.mjs`.
- Blok 3: empat baris yang berakhir `SEMUA LULUS`.
- Blok 4: `1 passed`, lalu dua puluh baris waktu dan `1 passed`. Saat kartu ini dibuat, halaman setahun paling lama terbuka dalam 1,2 detik dan unduhan setahun 2,6 detik. Sesudahnya tujuh baris `38 halaman, 0 salah`, lalu semua baris `keyboard` berakhir `semua isi menu terjangkau true`.
- Blok 5: `70 dari 70 perusakan tertangkap`.
- Blok 6: `573 passed`, `No changes detected`, dan tidak ada file yang berubah selain di `docs/tugas/`. Jumlah test boleh lebih besar kalau ada pekerjaan lain yang masuk, asal tidak ada yang gagal.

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

```python acak_lapor.py
"""acak_lapor.py <backend> <benih> <detik>. Usaha acak: gudang, dua outlet, penjualan dengan diskon, pajak, dan pembulatan, void, kas, pengeluaran.
Pembandingnya buku kecil yang diisi terpisah di skrip ini. Kode server dipakai apa adanya, di database memori."""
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
from datetime import date
from django.core.exceptions import ValidationError
from django.db import transaction
from finance import queries as F
from finance import excel as XF
from stock import excel as XS, reports as R
from reports.filters import PeriodFilter
from finance.models import Expense, ExpenseCategory
from sales.models import CashMovement, Shift
from sales.totals import compute_totals
from stock.models import Recipe, RecipeLine
AWAL = timezone.localdate() - timedelta(days=9); SEMUA = (AWAL, timezone.localdate())
def isi_kolom(p, judul):
    baris = {b["label"]: b["cells"] for b in p["rows"]}
    return baris.get(judul, [0] * len(p["columns"]))
while time.time() < selesai:
    hitung["usaha"] += 1; n = hitung["usaha"]; usaha = Tenant.objects.create(name=f"u{n}"); activate_tenant(usaha.pk)
    owner = User.objects.create(username=f"o{n}", tenant=usaha, role="OWNER"); kategori = [Category.objects.create(name=x) for x in "AB"]
    grup = ModifierGroup.objects.create(name="g"); opsi = ModifierOption.objects.create(group=grup, name="x", cost=r.choice([None, 700]))
    outlets = [Outlet.objects.create(code=f"{c}{n}", name=c, tax_enabled=r.random() < .6, tax_rate_bp=1100, tax_inclusive=r.random() < .5, rounding_unit=r.choice([0, 100, 500])) for c in "xy"]
    hp = [Device.objects.create(outlet=o, name="h", number=i + 1) for i, o in enumerate(outlets)]
    menu = [Product.objects.create(category=r.choice(kategori), name=f"m{i}", price=1) for i in range(3)]
    air = Product.objects.create(category=kategori[0], name="air", price=1, track_stock=False, cost=r.choice([None, 0, 2500]))
    bahan = [Item.objects.create(name=f"b{i}") for i in range(2)]; resep = Recipe.objects.create(product=menu[0], yield_qty=r.randint(3, 10))
    for b in bahan: RecipeLine.objects.create(recipe=resep, item=b, qty=r.randint(10, 500))
    kats = [ExpenseCategory.objects.create(name=x, in_profit=m) for x, m in (("Gaji", True), ("Bensin", True), ("Pribadi", False))]
    uang, pajak, luar_laba, bayar, beli, buka_batal = defaultdict(int), defaultdict(int), defaultdict(int), {}, {}, []
    masuk = defaultdict(int)  # nilai yang masuk ke buku stok dari luar: stok awal dan pembelian yang tidak dibatalkan
    bersih, biaya, selisih, belum = defaultdict(int), defaultdict(int), defaultdict(int), [0, 0]; shift, jual, catatan = {}, [], []
    def hari(): return AWAL + timedelta(r.randint(0, 9))
    def doc(jenis, o=None): return StockDoc(kind=jenis, business_date=hari(), actor=owner, outlet=o)
    def push(i, jenis, data):
        h = process_event(hp[i], uuid.uuid4(), jenis, data); cek(h["status"] == "ok", "event ditolak", h)
    def buka(i):
        shift[i] = uuid.uuid4(); push(i, "shift.opened", {"shift_id": str(shift[i]), "staff_id": str(owner.pk), "opened_at": f"{hari()}T03:00:00+00:00", "opening_cash": 100_000})
    for i in (0, 1): buka(i)
    for b in r.sample(bahan, r.randint(0, 2)):
        v = r.randint(1, 10**6); h = hari(); e = L.receive(b.pk, K.OPENING, r.randint(1, 10**5), v, business_date=h); masuk["awal", h] += v; buka_batal.append((e, h, v))
    for _ in range(r.randint(20, 60)):
        hitung["langkah"] += 1; undi = r.random(); i = r.randrange(2); o = outlets[i]; m = r.choice(menu)
        if undi < .3:
            baris = [{"id": str(uuid.uuid4()), "product_id": str(p.pk), "name": p.name, "category_name": p.category.name, "qty": r.randint(1, 3), "unit_price": r.choice([0, r.randint(1, 60_000)]), "discount": 0, "is_reward": False,
                      "modifiers": [{"option_id": str(opsi.pk), "group_name": "g", "name": "x", "price_delta": r.randint(0, 5000)}] if r.random() < .3 else []} for p in r.sample([*menu, air], r.randint(1, 4))]
            harga = lambda b: b["qty"] * (b["unit_price"] + sum(x["price_delta"] for x in b["modifiers"]))
            for b in baris: b["discount"] = r.choice([0, 0, harga(b), r.randint(0, harga(b))])
            aturan = {"tax_enabled": o.tax_enabled, "tax_rate_bp": o.tax_rate_bp, "tax_inclusive": o.tax_inclusive, "rounding_unit": o.rounding_unit}
            potong = r.choice([0, 0, r.randint(0, sum(harga(b) - b["discount"] for b in baris))]); t = compute_totals(baris, potong, **aturan); pk = str(uuid.uuid4())
            push(i, "sale.completed", {"sale_id": pk, "shift_id": str(shift[i]), "staff_id": str(owner.pk), "receipt_no": pk[:8], "created_at": timezone.now().isoformat(), "pricing": aturan, "order_discount": potong, **t, "items": baris,
                "payments": [{"id": str(uuid.uuid4()), "method": "CASH", "amount": t["total"]}]})
            s = Sale.objects.get(pk=pk); jual.append((pk, i, t["total"] - t["tax_total"], t["tax_total"])); bersih[i] += t["total"] - t["tax_total"]; uang[i] += t["total"]; pajak[i] += t["tax_total"]; cek(s.flags == "", "tanda", s.flags)
        elif undi < .36 and jual:
            pk, k, v, tax = jual.pop(r.randrange(len(jual))); uang[k] -= v + tax; pajak[k] -= tax; void_sale(Sale.objects.get(pk=pk), by=owner, at=timezone.now(), reason="x"); bersih[k] -= v
        elif undi < .44:
            b = r.choice([*bahan, *(Item.bottle(p) for p in menu)]); v = r.randint(1, 2 * 10**6); d = doc(D.PURCHASE); d.supplier, d.paid_on = r.choice(["", "Toko", "toko", "CV"]), r.choice([None, d.business_date, hari()])
            W.purchase(d, [(b, r.randint(1, 10_000 if b in bahan else 100), v)]); masuk[d.pk, d.business_date] = v; beli[d.pk] = (d.supplier.casefold(), v, d.paid_on); catatan.append(d)
        elif undi < .5:
            d = doc(D.COOK); d.product, d.planned = menu[0], r.randint(1, 30)
            try:
                with transaction.atomic(): W.cook(d, resep, r.randint(1, 30))
                catatan.append(d); hitung["racik"] += 1
            except ValidationError: hitung["racik ditolak"] += 1
        elif undi < .6: d = doc(r.choice([D.SEND, D.SEND, D.RETURN]), o); W.move(d, [(m, r.randint(1, 20))]); catatan.append(d)
        elif undi < .66:
            tempat = r.choice([None, o]); d = doc(D.WASTE, tempat); W.waste(d, [(r.choice([Item.bottle(m, tempat), *([] if tempat else bahan)]), r.randint(1, 9))]); catatan.append(d)
        elif undi < .74:
            tempat = r.choice([None, o]); b = Item.bottle(m, tempat); d = doc(D.COUNT, tempat); q = r.randint(0, 30); tebak = r.randint(1, 9000) if b.unit_cost is None else None
            if b.unit_cost is None and q <= b.qty: continue  # form menolak tebakan HPP yang tidak dipakai
            W.count(d, [(b, q, tebak)]); catatan.append(d); masuk[d.pk, d.business_date] = d.entries.filter(kind=K.OPENING).aggregate(v=Sum("value"))["v"] or 0
        elif undi < .8 and catatan:
            d = catatan.pop(r.randrange(len(catatan)))
            try:
                with transaction.atomic(): W.cancel(d, owner)
                masuk.pop((d.pk, d.business_date), None); beli.pop(d.pk, None); hitung["batal"] += 1
            except ValidationError: hitung["batal ditolak"] += 1; catatan.append(d)
        elif undi < .86:
            k = r.choice(kats); tempat = r.choice([None, 0, 1]); v = r.randint(1, 10**6); batal = r.random() < .2
            Expense.objects.create(business_date=hari(), category=k, outlet=None if tempat is None else outlets[tempat], amount=v, actor=owner, cancelled_at=timezone.now() if batal else None)
            if k.in_profit and not batal: biaya[k.name, tempat] += v
            elif not batal: luar_laba[tempat] += v
        elif undi < .94:
            v = r.randint(1, 200_000); arah = r.choice(["IN", "OUT", "OUT", "OUT"]); pk = str(uuid.uuid4())
            push(i, "cash.moved", {"id": pk, "shift_id": str(shift[i]), "staff_id": str(owner.pk), "at": timezone.now().isoformat(), "direction": arah, "amount": v, "note": "x"})
            jenis = r.choice(["", "DEPOSIT", "PURCHASE", *kats]) if arah == "OUT" else None
            if jenis == "": belum[0] += 1; belum[1] += v
            elif jenis in ("DEPOSIT", "PURCHASE"): CashMovement.objects.filter(pk=pk).update(purpose=jenis)
            elif jenis:
                CashMovement.objects.filter(pk=pk).update(purpose="EXPENSE", category=jenis)
                if jenis.in_profit: biaya[jenis.name, i] += v
                else: luar_laba[i] += v
        else:
            Shift.objects.filter(pk=shift[i]).update(closed_at=timezone.now(), expected_cash=r.randint(0, 10**6), counted_cash=r.randint(0, 10**6)); buka(i)
    if buka_batal and r.random() < .3:
        e, h, v = r.choice(buka_batal)
        try:
            with transaction.atomic(): L.cancel(e, actor=owner)
            masuk["awal", h] -= v; hitung["stok awal batal"] += 1
        except ValidationError: pass
    for s in Shift.objects.exclude(closed_at=None): selisih[outlets.index(s.outlet)] += s.counted_cash - s.expected_cash  # void ikut mengubah kas seharusnya
    p = F.profit(outlets, *SEMUA); kol = {0: 1, 1: 2}; baris_p = {b["label"]: b["cells"] for b in p["rows"]}
    cek(p["columns"] == ["Total", "x", "y", "Umum"], "kolom", p["columns"])
    for i in (0, 1):
        cek(baris_p["Penjualan bersih"][kol[i]] == bersih[i], "penjualan", n); cek(baris_p["Selisih kas shift"][kol[i]] == selisih[i], "kas", n)
    for nama in ("Gaji", "Bensin", "Pribadi"):
        cek(isi_kolom(p, nama) == [-sum(biaya[nama, t] for t in (None, 0, 1)), *(-biaya[nama, t] for t in (0, 1, None))], "biaya", (nama, isi_kolom(p, nama), dict(biaya)))
    cek([p["unsorted"]["n"], p["unsorted"]["total"] or 0] == belum, "belum dipilih", n)
    jadi = list(SaleItem.objects.filter(sale__outlet__in=outlets, sale__status="COMPLETED").select_related("sale").prefetch_related("modifiers")); hitung["item"] += len(jadi)
    luar = sum(i.cost for i in jadi if i.cost is not None and i.product_id == air.pk) + sum((opsi.cost or 0) * i.qty * len(i.modifiers.all()) for i in jadi if i.cost is not None and i.product_id != air.pk)
    nilai = Item.objects.aggregate(v=Sum("value"))["v"] or 0
    keluar = -(baris_p["HPP terjual"][0] + baris_p["Rusak dan selisih stok"][0] + baris_p["Koreksi HPP"][0])
    cek(keluar - luar == sum(masuk.values()) - nilai, "pemeriksaan silang stok", (n, keluar - luar, sum(masuk.values()) - nilai)); cek(p["missing"] == sum(i.qty for i in jadi if i.cost is None), "tanpa HPP", n)
    for b in p["rows"]:
        if b["label"] != "Margin kotor": cek(b["cells"][0] == sum(b["cells"][1:]), "total kolom", b)
    cek([sum(b["cells"][k] for b in p["rows"] if b["label"] not in ("Laba kotor", "Margin kotor", "Laba bersih")) for k in range(4)] == p["rows"][-1]["cells"], "jumlah ke bawah", n)
    for i in (0, 1):  # disaring satu outlet = kolom outlet itu
        satu = F.profit([outlets[i]], *SEMUA, general=False)
        cek({b["label"]: b["cells"][0] for b in satu["rows"] if b["cells"][0]} == {b["label"]: b["cells"][kol[i]] for b in p["rows"] if b["cells"][kol[i]]}, "saringan outlet", (n, i))
    if n % 4 == 0:  # sepuluh hari dijumlahkan = satu rentang
        harian = [F.profit(outlets, AWAL + timedelta(h), AWAL + timedelta(h)) for h in range(10)]
        for judul in ("Penjualan bersih", "Laba kotor", "Rusak dan selisih stok", "Koreksi HPP", "Selisih kas shift", "Laba bersih"):
            cek([sum(x) for x in zip(*(isi_kolom(h, judul) for h in harian))] == isi_kolom(p, judul), "jumlah harian", (n, judul))
    for daftar, laba_k in ((outlets, baris_p["Laba kotor"][0]), ([outlets[0]], baris_p["Laba kotor"][1])):
        ids = [x.pk for x in daftar]; g = F.margins(ids, *SEMUA); cek(g["total"]["gross"] == laba_k, "margin total", n)
        for bagian in ("menus", "categories"): cek(all(sum(b[k] for b in g[bagian]) == g["total"][k] for k in ("gross", "net", "cost", "qty", "missing")), "jumlah " + bagian, n)
        cek(g["total"]["qty"] == sum(i.qty for i in jadi if i.sale.outlet_id in ids), "terjual", n)
    # Arus kas: pembandingnya buku kecil di atas, lalu hubungannya dengan laba rugi
    a = F.cashflow(outlets, *SEMUA); baris_a = {b["label"]: b["cells"] for b in a["rows"]}; dibayar = sum(v for _, v, h in beli.values() if h)
    for i in (0, 1): cek(isi_kolom(a, "Tunai")[kol[i]] == uang[i], "uang masuk", (n, isi_kolom(a, "Tunai"), dict(uang)))
    cek(a["bought"] == dibayar and isi_kolom(a, "Pembelian dibayar") == [-dibayar, 0, 0, -dibayar], "pembelian dibayar", n)
    cek(isi_kolom(a, "Pribadi") == [-sum(luar_laba.values()), -luar_laba[0], -luar_laba[1], -luar_laba[None]], "di luar laba rugi", n)
    for b in a["rows"]: cek(b["cells"][0] == sum(b["cells"][1:]), "total kolom arus", b)
    cek([sum(b["cells"][k] for b in a["rows"] if b["label"] not in ("Uang masuk", "Uang keluar", "Arus bersih")) for k in range(4)] == a["rows"][-1]["cells"], "arus ke bawah", n)
    cek(a["net"] - p["net"] == sum(pajak.values()) - sum(luar_laba.values()) - dibayar + keluar, "arus dibanding laba", (n, a["net"] - p["net"]))
    cek(sum(d.total for d in F.unpaid()) == sum(v for _, v, h in beli.values() if h is None), "belum dibayar", n)
    for i in (0, 1):
        satu = F.cashflow([outlets[i]], *SEMUA, general=False)
        cek({b["label"]: b["cells"][0] for b in satu["rows"] if b["cells"][0]} == {b["label"]: b["cells"][kol[i]] for b in a["rows"] if b["cells"][kol[i]]}, "arus satu outlet", (n, i))
    # Nilai stok per tanggal, dibanding buku kecil dan laba rugi sampai tanggal itu
    for h in range(-1, 10):
        tgl = AWAL + timedelta(h); w = R.worth(outlets, tgl, tgl, True); q = F.profit(outlets, AWAL - timedelta(1), tgl)
        jual_h = SaleItem.objects.filter(sale__outlet__in=outlets, sale__status="COMPLETED", sale__business_date__lte=tgl).prefetch_related("modifiers")
        luar_h = sum(i.cost for i in jual_h if i.cost is not None and i.product_id == air.pk) + sum((opsi.cost or 0) * i.qty * len(i.modifiers.all()) for i in jual_h if i.cost is not None and i.product_id != air.pk)
        beban = -sum(isi_kolom(q, x)[0] for x in ("HPP terjual", "Rusak dan selisih stok", "Koreksi HPP")) - luar_h
        cek(w["total"] == sum(v for (_, t), v in masuk.items() if t <= tgl) - beban, "nilai stok per tanggal", (n, h, w["total"]))
        cek(w["total"] == w["all_goods"] + w["in_store"] + w["in_outlets"] == sum(R.worth([o], tgl, tgl, False)["total"] for o in outlets) + R.worth([], tgl, tgl, True)["total"], "nilai per bagian", n)
        cek(w["before"] == (R.worth(outlets, tgl - timedelta(1), tgl - timedelta(1), True)["total"]), "nilai awal", (n, h))
    sekarang = {i.pk: (i.qty, i.value) for i in Item.objects.all() if i.qty or i.value}
    cek({i.pk: (q, v) for i, q, v in R.balances(outlets, SEMUA[1], True)} == sekarang, "stok sekarang", n)
    x, y = sorted(r.sample(range(10), 2)); x, y = AWAL + timedelta(x), AWAL + timedelta(y); hitung["kartu"] += 1
    awal_, akhir_ = ({i.pk: (q, v) for i, q, v in R.balances(outlets, t, True)} for t in (x - timedelta(1), y))
    for b in Item.objects.all():
        c = R.card(b, x, y); cek((c["first"], c["last"]) == (awal_.get(b.pk, (0, 0)), akhir_.get(b.pk, (0, 0))), "kartu stok", (n, str(b)))
        q, v = c["first"]
        for g in c["rows"]:
            if not g["gone"]: q, v = q + g["qty"], v + g["value"]
            cek((g["left"], g["worth"]) == (q, v), "sisa berjalan", n)
        cek([g["date"] for g in c["rows"]] == sorted(g["date"] for g in c["rows"]), "urutan kartu", n)
    # Laporan stok lain
    d = R.damage(outlets, *SEMUA, True); baris_r = isi_kolom(p, "Rusak dan selisih stok")
    cek(d["total"]["value"] == baris_r[0] == sum(b["value"] for b in d["goods"]) == sum(b["value"] for b in d["places"]), "rusak dibanding laba rugi", n)
    cek({b["name"]: b["value"] for b in d["places"] if b["value"]} == {k: v for k, v in zip(("x", "y", "Gudang"), baris_r[1:]) if v}, "rusak per lokasi", n)
    b = R.purchases(*SEMUA); toko = defaultdict(int)
    for nama, v, _ in beli.values(): toko[nama] += v
    cek(b["total"] == sum(toko.values()) == sum(g["value"] for g in b["goods"]) and b["unpaid"] == sum(v for _, v, h in beli.values() if h is None), "total belanja", n)
    cek({"" if g["name"] == "Tanpa nama" else g["name"].casefold(): g["value"] for g in b["shops"]} == dict(toko) and sum(len(g["docs"]) for g in b["shops"]) == len(beli), "per pemasok", n)
    racik = [c for c in catatan if c.kind == "COOK"]; m = R.cooking(*SEMUA)
    cek(sum(g["times"] for g in m) == len(racik) and sum(g["planned"] for g in m) == sum(c.planned for c in racik), "racik", n)
    cek(sum(g["cost"] for g in m) == -(StockEntry.objects.filter(kind="USE", doc__cancelled_at=None).aggregate(v=Sum("value"))["v"] or 0), "biaya racik", n)
    f = PeriodFilter({"dari": AWAL, "sampai": SEMUA[1], "outlet": r.choice(["", outlets[0].pk])}, owner); cek(f.is_valid(), "filter", f.errors)
    for x in (XF, XS):
        for judul, kepala, isi_ in x.content(f, **f.cleaned_data)[1]: cek(all(len(g) == len(kepala) for g in isi_), "lebar lembar Excel", judul)
print(dict(hitung), "SEMUA LULUS" if not salah else "GAGAL")
for k, v in salah.items(): print(k, len(v)); print("   contoh terpendek:", min(v, key=lambda x: len(str(x))))
```

```python test_cepat_lapor.py
"""Percobaan Gerbang: lama membuka halaman dan unduhan Paket 11 kalau datanya sudah setahun
(2 outlet, 73.000 transaksi, 146.000 gerakan stok, 3.000 pembelian, 2.000 racik, 100 bahan)."""
import time
import uuid
from datetime import timedelta

from django.db import connection
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import Outlet
from finance.models import Expense, ExpenseCategory
from sales.models import CashMovement, Payment, Sale, SaleItem
from stock import ledger, warehouse
from stock.models import Item, StockDoc, StockEntry
from tests.factories import make_sale, make_shift, make_staff

ANGKA = "SELECT TOP (%s) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS k FROM sys.all_columns a CROSS JOIN sys.all_columns b"
ID = "LOWER(REPLACE(CONVERT(char(36), NEWID()), '-', ''))"


def gandakan(model, pk, banyak, **ubah):
    """Salin satu baris menjadi `banyak`, langsung di SQL Server. `ubah`: kolom → rumus dari nomor urut k."""
    kolom = [f.column for f in model._meta.concrete_fields if f.column != "id" or not f.get_internal_type().endswith("AutoField")]
    isi = ", ".join(ubah.get(k, f"s.[{k}]") for k in kolom)
    with connection.cursor() as c:
        c.execute(f"INSERT INTO [{model._meta.db_table}] ({', '.join(f'[{k}]' for k in kolom)}) SELECT {isi} FROM [{model._meta.db_table}] s CROSS JOIN ({ANGKA}) n WHERE s.id = %s",
                  [banyak, model._meta.pk.get_db_prep_value(pk, connection)])


def test_lama_laporan(owner_client, owner, tctx, outlet):
    hari = timezone.localdate()
    awal = hari - timedelta(364)
    tanggal = f"DATEADD(day, n.k %% 365, '{awal}')"
    lain = Outlet.objects.create(code="TKO01", name="Toko Kemang")
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=awal, counted=1, expected=1)
    jual = make_sale(shift, 36_000)
    menu = Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es", price=1)
    botol, gudang = Item.bottle(menu, outlet), Item.bottle(menu)
    ledger.receive(botol.pk, "OPENING", 10**6, 10**9, business_date=awal)
    bahan = [Item.objects.create(name=f"Bahan {i:03}") for i in range(100)]
    for b in bahan:
        ledger.receive(b.pk, "OPENING", 10**6, 10**7, business_date=awal)
    daftar = "CASE n.k %% 100 " + " ".join(f"WHEN {i} THEN '{b.pk.hex}'" for i, b in enumerate(bahan)) + " END"
    entri = StockEntry.objects.create(item=botol, kind="SALE", qty=-1, value=-1000, ref="x", business_date=awal, sale=jual)
    kas = CashMovement.objects.create(id=uuid.uuid4(), shift=shift, staff=owner, at=timezone.now(), direction="OUT", amount=1000)
    biaya = Expense.objects.create(business_date=awal, category=ExpenseCategory.ready()[0], amount=1000, actor=owner)
    beli = StockDoc(kind="PURCHASE", business_date=awal, supplier="Toko", paid_on=awal, actor=owner)
    warehouse.purchase(beli, [(bahan[0], 1000, 50_000)])
    racik = StockDoc.objects.create(kind="COOK", business_date=awal, product=menu, planned=10, actor=owner)
    hasil = StockEntry.objects.create(item=gudang, kind="COOK", qty=9, value=9000, ref="y", business_date=awal, doc=racik)
    pecah = StockDoc.objects.create(kind="WASTE", business_date=awal, outlet=lain, actor=owner)
    rusak = StockEntry.objects.create(item=Item.bottle(menu, lain), kind="WASTE", qty=-1, value=-1000, ref="z", business_date=awal, doc=pecah)
    item, bayar = jual.items.get(), jual.payments.get()
    gandakan(Sale, jual.pk, 73_000, id=ID, receipt_no="CONCAT('G', n.k)", business_date=tanggal)
    with connection.cursor() as c:
        for model, pk, ganda, isi in ((SaleItem, item.pk, 2, {"name": "CONCAT('Menu ', ABS(CHECKSUM(x.id)) % 40)", "cost": "8000"}), (Payment, bayar.pk, 1, {})):
            kolom, isi = [f.column for f in model._meta.concrete_fields], {"id": ID, "sale_id": "x.id"} | isi
            c.execute(f"INSERT INTO {model._meta.db_table} ({', '.join(f'[{k}]' for k in kolom)}) SELECT {', '.join(isi.get(k, f's.[{k}]') for k in kolom)} FROM {model._meta.db_table} s "
                      f"CROSS JOIN (SELECT TOP {ganda} 0 AS k FROM sys.objects) n CROSS JOIN sales_sale x WHERE s.id = '{pk.hex}' AND x.receipt_no LIKE 'G%'")
        gandakan(StockEntry, entri.pk, 146_000, ref="CONCAT('G', n.k)", business_date=tanggal)
        for doc, isi, banyak, kode in ((beli, beli.entries.get(), 3_000, "B"), (racik, hasil, 2_000, "R"), (pecah, rusak, 2_000, "P")):  # satu entri per catatan
            gandakan(StockDoc, doc.pk, banyak, id=f"CONVERT(char(32), CONCAT('{ord(kode):x}', RIGHT(CONCAT(REPLICATE('0', 30), n.k), 30)))", business_date=tanggal)
            gandakan(StockEntry, isi.pk, banyak, ref=f"CONCAT('{kode}', n.k)", business_date=tanggal, doc_id=f"CONCAT('{ord(kode):x}', RIGHT(CONCAT(REPLICATE('0', 30), n.k), 30))",
                     **({"item_id": daftar} if kode == "B" else {}))
        c.execute("EXEC sp_updatestats")
    gandakan(CashMovement, kas.pk, 2_000, id=ID), gandakan(Expense, biaya.pk, 3_000, id=ID, business_date=tanggal)
    assert StockEntry.objects.count() > 153_000 and StockDoc.objects.count() == 7_003
    setahun, sebulan = {"dari": awal, "sampai": hari}, {"dari": hari - timedelta(30), "sampai": hari}
    for nama, *args in (("arus_kas",), ("stok_nilai",), ("stok_beli",), ("stok_racik",), ("stok_rusak",), ("bahan_kartu", botol.pk), ("bahan_kartu", bahan[0].pk),
                        ("keuangan_excel",), ("stok_excel",), ("kartu_excel", botol.pk)):
        for judul, saring in (("setahun", setahun), ("sebulan", sebulan)):
            lama = []
            for _ in range(2):
                mulai = time.perf_counter()
                r = owner_client.get(reverse(nama, args=args), saring)
                lama.append(round(time.perf_counter() - mulai, 2))
            assert r.status_code == 200
            print(f"LAMA {nama} {judul}: {lama} detik, {len(r.content) // 1024} KB")
            assert min(lama) < 10, nama
```

```python test_halaman_lapor.py
"""Menyimpan halaman yang baru atau berubah di Paket 11 ke file untuk diukur di browser."""
import os
import uuid
from datetime import timedelta
from pathlib import Path

from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from core.models import Outlet
from finance.models import Expense, ExpenseCategory
from sales.models import CashMovement, Payment, Sale
from stock import ledger, warehouse
from stock.models import Item, Recipe, RecipeLine, StockDoc
from tests.factories import make_sale, make_shift, make_staff

HARI = timezone.localdate()


def test_simpan_halaman(owner_client, owner, tctx, outlet):
    hasil = Path(os.environ["HASIL"])
    hasil.mkdir(parents=True, exist_ok=True)
    halaman = ("arus_kas", "stok_nilai", "stok_beli", "stok_racik", "stok_rusak")

    def simpan(nama, url, **saring):
        r = owner_client.get(url, {"dari": HARI - timedelta(9), "sampai": HARI} | saring)
        assert r.status_code == 200, nama
        (hasil / f"{nama}.html").write_text(r.content.decode(), encoding="utf-8")
    simpan("daftar", reverse("laporan"))
    for nama in halaman:
        simpan(f"{nama}_kosong", reverse(nama))
    toko, gerai = Outlet.objects.create(code="TKO01", name="Toko Kemang Raya Selatan"), Outlet.objects.create(code="BARU", name="Gerai" + "x" * 75)
    andi, budi, cici = [make_shift(o, make_staff(tctx, o, n), day=HARI, counted=c, expected=e) for o, n, c, e in
                        ((outlet, "Andi", 95_000, 100_000), (toko, "Budi Santoso Wijaya", 10**9, 1), (gerai, "C" * 60, None, None))]
    for shift, total in ((andi, 1_836_000), (budi, 10**10), (cici, 18_000)):
        jual = make_sale(shift, total)
    Payment.objects.create(id=uuid.uuid4(), sale=jual, method="TRANSFER", amount=18_000)
    kategori = {k.name: k for k in ExpenseCategory.ready()} | {"z": ExpenseCategory.objects.create(name="z" * 40)}
    for nama, tempat, jumlah in (("Gaji", None, 1_500_000), ("z", gerai, 10**10), ("Ambil pribadi", None, 7_000)):
        Expense.objects.create(business_date=HARI, category=kategori[nama], outlet=tempat, amount=jumlah, actor=owner)
    for shift, jumlah, isi in ((andi, 15_000, {}), (budi, 9 * 10**9, {"purpose": "PURCHASE"}), (cici, 500_000, {"purpose": "DEPOSIT"}), (andi, 20_000, {"direction": "IN"})):
        CashMovement.objects.create(id=uuid.uuid4(), shift=shift, staff=shift.staff, at=timezone.now(), amount=jumlah, note="v" * 120, **({"direction": "OUT"} | isi))
    kopi, susu, panjang = Item.objects.create(name="Biji kopi arabika Gayo"), Item.objects.create(name="Susu", unit="ml"), Item.objects.create(name="Bahan" + "x" * 55, unit="pcs")
    es, menu = [Product.objects.create(category=Category.objects.create(name=n[:5]), name=n, price=18_000) for n in ("Es Kopi Susu Gula Aren", "Menu" + "x" * 56)]
    catat = lambda jenis, hari=0, o=None, **x: StockDoc(kind=jenis, business_date=HARI - timedelta(hari), outlet=o, actor=owner, **x)  # noqa: E731
    ledger.receive(kopi.pk, "OPENING", 5_000, 900_000, business_date=HARI - timedelta(9), actor=owner)
    for i, (toko_, dibayar, isi) in enumerate((("Toko Jaya Abadi", None, [(kopi, 10_000, 1_850_000), (susu, 24_000, 456_000)]), ("s" * 60, HARI, [(panjang, 1, 10**10)]), ("", HARI, [(kopi, 1_000, 210_000)]))):
        warehouse.purchase(catat("PURCHASE", 7 - i, supplier=toko_, paid_on=dibayar), isi)
    salah = catat("PURCHASE", 4, supplier="Salah")
    warehouse.purchase(salah, [(kopi, 1, 5)]), warehouse.cancel(salah, owner)
    resep = Recipe.objects.create(product=es, yield_qty=50)
    RecipeLine.objects.create(recipe=resep, item=kopi, qty=900), RecipeLine.objects.create(recipe=resep, item=susu, qty=6_000)
    warehouse.cook(catat("COOK", 3, product=es, planned=100), resep, 97), warehouse.cook(catat("COOK", 2, product=es, planned=50), resep, 50)
    ledger.receive(Item.bottle(menu).pk, "OPENING", 10**6, 10**10, business_date=HARI - timedelta(5), actor=owner)
    warehouse.move(catat("SEND", 2, outlet), [(es, 40)]), warehouse.move(catat("SEND", 2, gerai), [(es, 20), (menu, 500_000)])
    warehouse.waste(catat("WASTE", 1, gerai), [(Item.bottle(menu, gerai), 400_000)]), warehouse.waste(catat("WASTE", 1), [(kopi, 250), (panjang, 1)])
    warehouse.count(catat("COUNT", 0, outlet), [(Item.bottle(es, outlet), 38, None)]), warehouse.count(catat("COUNT"), [(susu, 6_200, None)])
    assert Sale.objects.count() == 3
    for nama in halaman:
        simpan(nama, reverse(nama))
    simpan("arus_kas_satu", reverse("arus_kas"), outlet=outlet.pk), simpan("stok_nilai_satu", reverse("stok_nilai"), outlet=gerai.pk)
    simpan("filter_salah", reverse("stok_beli"), sampai=HARI - timedelta(20))
    for nama, item in (("kopi", kopi), ("botol", Item.bottle(menu, gerai)), ("kosong", Item.objects.create(name="Gula"))):
        simpan(f"kartu_{nama}", reverse("bahan_kartu", args=[item.pk]))
    simpan("bahan_stok", reverse("bahan_stok", args=[kopi.pk]))
    # Halaman lama yang gayanya ikut berubah: kolom nama sekarang punya lebar minimum
    for nama in ("keuangan", "margin", "pengeluaran_list", "pengeluaran_create", "kas_keluar", "biaya_list", "botol_list", "bahan_list", "minimum", "pembelian_list", "resep_list",
                 "racik_list", "hitung_list", "laporan_produk", "laporan_void", "device_list", "member_list", "audit"):
        simpan(f"lama_{nama}", reverse(nama))
    for item in (kopi, susu):
        simpan(f"catatan_{item.unit}", reverse("catatan", args=[item.entries.filter(doc__kind="PURCHASE").first().doc_id]))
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
const foto = async (nama) => { if (gambar) { await js(`document.getAnimations().forEach((a) => a.finish())`); mkdirSync(gambar, { recursive: true }); writeFileSync(join(gambar, nama + ".png"), Buffer.from((await kirim("Page.captureScreenshot", { captureBeyondViewport: true, clip: { x: 0, y: 0, scale: 1, ...(await js(`({ width: innerWidth, height: document.documentElement.scrollHeight })`)) } })).result.data, "base64")); } };
await kirim("Page.enable"); await kirim("Emulation.setFocusEmulationEnabled", { enabled: true });

// 1. Lebar halaman, gaya, dan tinggi header
const semua = readdirSync(hasil).filter((f) => f.endsWith(".html") && !f.startsWith("_")).map((f) => f.slice(0, -5));
for (const [lebar, tinggi] of [[320, 640], [360, 760], [375, 812], [768, 1024], [960, 700], [1024, 768], [1280, 800]]) {
  let salah = 0;
  for (const nama of semua) {
    await buka(nama, lebar, tinggi);
    const r = await js(`(() => { const d = document.documentElement, h = document.querySelector("header");
      const pico = getComputedStyle(d).getPropertyValue("--pico-line-height").trim() !== "";
      const luar = [...document.querySelectorAll("table")].filter((t) => !t.closest(".overflow-auto")).length;
      const teks = [...document.querySelectorAll("body *")].filter((e) => !["STYLE", "SCRIPT", "OPTION"].includes(e.tagName) && [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) && e.getClientRects().length);
      const kecil = teks.filter((e) => parseFloat(getComputedStyle(e).fontSize) < 14).length;
      const warna = (c) => c.match(/[\\d.]+/g).map(Number), terang = (c) => c.slice(0, 3).map((v) => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((t, v, i) => t + v * [0.2126, 0.7152, 0.0722][i], 0);
      const latar = (e) => { for (; e; e = e.parentElement) { const c = warna(getComputedStyle(e).backgroundColor); if (c.length < 4 || c[3] === 1) return c; } return [255, 255, 255]; };
      const pudar = teks.filter((e) => { const [a, b] = [terang(warna(getComputedStyle(e).color)), terang(latar(e))].sort((x, y) => y - x); return (a + 0.05) / (b + 0.05) < 4.5; }).map((e) => e.tagName + ":" + e.textContent.trim().slice(0, 15));
      const tepi = (e) => { const r = document.createRange(); r.selectNodeContents(e.querySelector("mark, strong") ?? e); return r.getBoundingClientRect().right; };
      const miring = [...document.querySelectorAll("table")].flatMap((t) => [...t.querySelectorAll("thead .angka")].flatMap((h) => [...t.querySelectorAll("tbody tr")].filter((b) => b.cells[h.cellIndex]?.classList.contains("angka") && b.cells[h.cellIndex].textContent.trim() && Math.abs(tepi(b.cells[h.cellIndex]) - tepi(h)) > 1).map((b) => h.textContent + ":" + b.cells[h.cellIndex].textContent.trim())));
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
        ...[...document.querySelectorAll(".overflow-auto tbody td:not(.angka, .aksi, [colspan], :has(select))")].filter((e) => digeser(e) && e.offsetWidth > (e.matches(".barang") ? 7 * 16 + 1 : 180)).map(lebarnya),
        ...[...document.querySelectorAll("th.angka")].filter((e) => digeser(e) && kotak(e).width > 9 * 16 - 24 + 1).map(lebarnya),
        ...[...document.querySelectorAll("tr:has(td.barang)")].map((b) => b.querySelector(".angka, .aksi")).filter((e) => e && innerWidth >= 375 && e.getBoundingClientRect().right - 12 > wadah(e).getBoundingClientRect().right).map(lebarnya)];
      // Kolom teks yang terlalu sempit untuk isinya: teksnya patah per huruf, jadi barisnya sangat tinggi
      const patah = [...document.querySelectorAll("tbody td")].filter((e) => { const teks = e.textContent.trim(); return teks.length > 12 && e.offsetWidth < 80 && kotak(e).height > 6 * 24; }).map(lebarnya);
      return { patah, lebar: d.scrollWidth, pico, luar, kecil, pudar, miring, keluar, dempet, geser, dorong, header: h ? Math.round(h.getBoundingClientRect().height) : 0 }; })()`);
    if (r.lebar > lebar || !r.pico || r.luar || r.kecil || r.pudar.length || r.miring.length || r.keluar.length || r.dempet || r.geser.length || r.dorong.length || r.patah.length || r.header > 72) { salah++; console.log(`SALAH ${lebar} ${nama}`, JSON.stringify(r)); }
    if (gambar && (lebar === 375 || lebar === 1280 || false)) await foto(`${lebar}-${nama}`);
  }
  console.log(`${lebar} px: ${semua.length} halaman, ${salah} salah`);
}

// 4. Menu dengan keyboard
const fokus = () => js(`(() => { const e = document.activeElement; return e.tagName + ":" + e.textContent.trim().slice(0, 12); })()`);
for (const [lebar, tinggi, sel] of [[320, 640, ".sempit"], [375, 812, ".sempit"], [960, 700, ".lebar details"], [1280, 800, ".lebar details"]]) {
  await buka("daftar", lebar, tinggi);
  const jejak = [];
  for (let i = 0; i < 8 && !(await fokus()).startsWith("SUMMARY"); i++) { await tombol("Tab", 9); jejak.push(await fokus()); }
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

```python rusak_lapor.py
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
Q, FX, R, SV, SX = "finance/queries.py", "finance/excel.py", "stock/reports.py", "stock/views.py", "stock/excel.py"
X, RV, C, G = "reports/excel.py", "reports/views.py", "reports/filters.py", "dashboard/templates/dashboard/"
RUSAK = [
    ("kolom nama tanpa lebar minimum", "finance/templates/finance/kas_keluar.html", '<td class="tempat">', "<td>"),
    ("arus kas memuat transaksi void", Q, "    sales = sales_between(ids, dari, sampai).filter(status=Sale.Status.COMPLETED)\n    received", "    sales = sales_between(ids, dari, sampai)\n    received"),
    ("metode bayar tertukar outletnya", Q, '.values_list("method", "sale__outlet").annotate(', '.values_list("method", "sale__device").annotate('),
    ("arus kas tanpa selisih kas", Q, '), ("Selisih kas shift", _short(ids, days))]\n    outgoing', ')]\n    outgoing'),
    ("pengeluaran di luar laba rugi hilang dari arus kas", Q, "outgoing, bought, taken = _spent(ids, days, general),", "outgoing, bought, taken = _spent(ids, days, general, category__in_profit=True),"),
    ("laba rugi memuat yang di luar laba rugi", Q, "_spent(ids, days, general, category__in_profit=True)", "_spent(ids, days, general)"),
    ("pembelian dihitung di tanggal beli", Q, "doc__paid_on__range=days", "business_date__range=days"),
    ("pembelian batal ikut dibayar", Q, "entries.filter(kind=Kind.PURCHASE, doc__cancelled_at=None)", "entries.filter(kind=Kind.PURCHASE)"),
    ("entri lain di catatan pembelian ikut", Q, "entries.filter(kind=Kind.PURCHASE, doc__cancelled_at=None)", "entries.filter(doc__cancelled_at=None)"),
    ("pembelian menambah kas", Q, "Counter({None: -bought})", "Counter({None: bought})"),
    ("satu outlet menanggung pembelian", Q, "    if general:\n        bought", "    if True:\n        bought"),
    ("setoran tidak disebut", Q, "moved.get(CashMovement.Purpose.DEPOSIT, 0)", "0"),
    ("kas masuk tidak disebut", Q, '_moves(ids, days, CashMovement.Direction.IN).aggregate(n=Sum("amount"))["n"] or 0', "0"),
    ("peringatan beli bahan mati", Q, "general and for_goods > bought", "False"),
    ("peringatan beli bahan tampil per outlet", Q, "general and for_goods > bought", "for_goods > bought"),
    ("peringatan beli bahan saat sudah pas", Q, "for_goods > bought", "for_goods >= bought"),
    ("utang memuat yang sudah dibayar", Q, "kind=StockDoc.Kind.PURCHASE, paid_on=None, cancelled_at=None", "kind=StockDoc.Kind.PURCHASE, cancelled_at=None"),
    ("utang memuat yang batal", Q, "kind=StockDoc.Kind.PURCHASE, paid_on=None, cancelled_at=None", "kind=StockDoc.Kind.PURCHASE, paid_on=None"),
    ("utang tidak urut", Q, '.order_by("business_date", "at")\n\n\ndef _share', '.order_by("-business_date", "at")\n\n\ndef _share'),
    ("total utang hanya yang tampil", "finance/views.py", "sum(doc.total for doc in debts)", "sum(doc.total for doc in debts[:ROWS])"),
    ("utang tampil di satu outlet", "finance/views.py", "if not outlet:  # pembelian", "if True:  # pembelian"),
    ("isi catatan batal ikut nilai stok", R, "StockEntry.objects.exclude(GONE)", "StockEntry.objects"),
    ("koreksi dari catatan batal ikut dibuang", R, " & ~Q(kind=Kind.COST_FIX)", ""),
    ("stok awal batal masih dihitung", R, ".exclude(kind=Kind.CANCEL, doc=None, sale=None).exclude(pk__in=cancelled_openings())", ""),
    ("pembatal stok awal masih dihitung", R, ".exclude(kind=Kind.CANCEL, doc=None, sale=None).exclude(pk__in", ".exclude(pk__in"),
    ("void dianggap stok awal batal", R, "StockEntry.objects.filter(kind=Kind.CANCEL, doc=None, sale=None).values_list", "StockEntry.objects.filter(kind=Kind.CANCEL, doc=None).values_list"),
    ("nilai stok lupa hari terakhir", R, "business_date__lte=day", "business_date__lt=day"),
    ("nilai awal memuat hari pertama", R, "at(outlets, general), business_date__lt=dari", "at(outlets, general), business_date__lte=dari"),
    ("gudang hilang dari nilai stok", R, "return found | Q(item__outlet=None) if general else found", "return found"),
    ("satu outlet memuat gudang", R, "return found | Q(item__outlet=None) if general else found", "return found | Q(item__outlet=None)"),
    ("outlet nonaktif tanpa stok ikut tampil", R, "if o.is_active or o.pk in held", "if True"),
    ("botol gudang dihitung sebagai botol outlet", R, '"in_outlets": all_bottles - in_store', '"in_outlets": all_bottles'),
    ("sisa awal kartu memuat hari pertama", R, "book.filter(business_date__lt=dari)", "book.filter(business_date__lte=dari)"),
    ("harga minus tetap tampil", R, "return None if found is None or found < 0 else found", "return found"),
    ("harga minus tetap tampil di Excel", SX, 'reports.average(c["qty"], c["value"])', 'c["value"] / c["qty"] if c["qty"] else None'),
    ("yang batal mengubah sisa kartu", R, '        if not row["gone"]:', "        if True:"),
    ("tanda batal hilang", R, "gone = entry.pk in void or bool(", "gone = bool("),
    ("tanda batal catatan hilang", R, "gone = entry.pk in void or bool(entry.doc and entry.doc.cancelled_at and entry.kind != Kind.COST_FIX)", "gone = entry.pk in void"),
    ("entri pembatal ikut tampil", R, ".exclude(kind=Kind.CANCEL).select_related(\"actor\", \"doc\")", ".select_related(\"actor\", \"doc\")"),
    ("kartu tidak urut tanggal", R, 'rows.sort(key=lambda row: (row["date"], row["pk"]))', "pass"),
    ("penjualan tidak masuk kartu", R, "book.exclude(sale=None).filter(**days)", "book.none().filter(**days)"),
    ("pembelian batal masuk laporan", R, "kind=Kind.PURCHASE, doc__cancelled_at=None, business_date", "kind=Kind.PURCHASE, business_date"),
    ("pemasok beda huruf dipisah", R, "entry.doc.supplier.casefold()", "entry.doc.supplier"),
    ("belum dibayar salah", R, "if entry.doc.paid_on is None else 0", "if entry.doc.paid_on else 0"),
    ("harga termurah dan termahal tertukar", R, '"low": label(min(prices)), "high": label(max(prices))', '"low": label(max(prices)), "high": label(min(prices))'),
    ("harga terakhir salah", R, "label(prices[-1])", "label(prices[0])"),
    ("racik batal ikut", R, "kind=StockDoc.Kind.COOK, cancelled_at=None", "kind=StockDoc.Kind.COOK"),
    ("bahan racik ikut dihitung sebagai hasil", R, "result = Q(entries__kind=Kind.COOK)", "result = Q()"),
    ("hasil racik terbalik", R, "100 * row['made'] / row['planned']", "100 * row['planned'] / row['made']"),
    ("rusak yang batal ikut", R, "kind__in=[Kind.WASTE, Kind.COUNT], doc__cancelled_at=None", "kind__in=[Kind.WASTE, Kind.COUNT]"),
    ("stok awal dianggap selisih", R, "[Kind.WASTE, Kind.COUNT], doc__cancelled_at", "[Kind.WASTE, Kind.COUNT, Kind.OPENING], doc__cancelled_at"),
    ("barang yang cocok ikut tampil", R, "sorted((row for row in goods.values() if any(row[key] for key in empty))", "sorted((row for row in goods.values())"),
    ("manager bisa membuka laporan stok", SV, "class StockReport(StockPage, PeriodPage):", "class StockReport(ReportAccess, StockPage, PeriodPage):"),
    ("manager bisa mengunduh stok", SV, "class StockExcel(OwnerRequired, PeriodExcel):", "class StockExcel(ReportAccess, PeriodExcel):"),
    ("manager bisa mengunduh kartu", SV, "class ItemCardExcel(ItemByID, OwnerRequired, PeriodExcel):", "class ItemCardExcel(ItemByID, ReportAccess, PeriodExcel):"),
    ("manager bisa mengunduh keuangan", "finance/views.py", "class FinanceExcel(OwnerRequired, PeriodExcel):", "from reports.views import ReportAccess\n\n\nclass FinanceExcel(ReportAccess, PeriodExcel):"),
    ("kartu barang usaha lain terbuka", SV, "Item.objects.select_related(\"product\", \"outlet\").defer(\"product__photo\", \"outlet__qris_image\"), pk=self.kwargs[\"pk\"])\n\n\nclass ItemCard(", "Item.all_tenants.select_related(\"product\", \"outlet\").defer(\"product__photo\", \"outlet__qris_image\"), pk=self.kwargs[\"pk\"])\n\n\nclass ItemCard("),
    ("Excel satu outlet memuat gudang", SX, "days, general = (dari, sampai), not outlet", "days, general = (dari, sampai), True"),
    ("Excel satu outlet memuat Umum", FX, "form.outlet_ids, not outlet", "form.outlet_ids, True"),
    ("Excel satu outlet memuat pengeluaran lain", FX, '**({"outlet": outlet} if outlet else {})', "**{}"),
    ("Excel lupa menandai yang batal", FX, '"Ya" if e.cancelled_at else ""', '""'),
    ("Excel salah satuan harga", SX, "return round(price * size), name", "return round(price), name"),
    ("rumus di Excel dijalankan", X, 'cell.data_type = "s"', "pass"),
    ("karakter kendali menggagalkan Excel", X, 'ILLEGAL_CHARACTERS_RE.sub("", value) if isinstance(value, str) else value', "value"),
    ("filter salah tetap diunduh", RV, "        form = _filter(request, self.filter_class)[1]\n        if not form.is_valid():", "        form = _filter(request, self.filter_class)[1]\n        form.is_valid()\n        if False:"),
    ("tombol unduh hilang", RV, "query=data.urlencode(), excel=self.excel,", "query=data.urlencode(),"),
    ("tombol unduh laporan lama hilang", RV, ', excel=reverse("laporan_excel")', ""),
    ("filter outlet tampil di kartu stok", C, '        del self.fields["outlet"]', "        pass"),
    ("menu Stok tidak ditandai", G + "_menu.html", " stok_rusak", ""),
    ("pindah laporan kehilangan tanggal", "stock/templates/stock/_laporan.html", "?{{ query }}", ""),
]
if len(sys.argv) > 4:
    RUSAK = [r for r in RUSAK if any(kata in r[0] for kata in sys.argv[4:])]
CRUD = "tests/test_dashboard_crud.py::"
TEST = ["tests/test_stock_reports.py", "tests/test_cashflow.py", "tests/test_excel_uang_stok.py", "tests/test_finance.py", "tests/test_isolation.py", CRUD + "test_manager_cannot_open_master_data_pages", "tests/test_dashboard_tampilan.py"]
antre, BANYAK = Queue(), min(7, len(RUSAK))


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
        hasil = pytest(folder, db, "--reuse-db")
        return nama, "tertangkap" if "failed" in hasil else f"LOLOS: {hasil}"
    finally:
        p.write_bytes(semula)
        antre.put((folder, db))


with ThreadPoolExecutor(BANYAK) as pekerja:
    list(pekerja.map(siapkan, range(BANYAK)))
    semua = list(pekerja.map(coba, RUSAK))
    list(pekerja.map(lambda n: pytest(kerja / f"rusak{n}", f"kaffepos_gerbang_rusak{n}", "--create-db"), range(BANYAK)))  # menghapus database sementaranya
for nama, hasil in semua:
    print(f"{hasil:<12} {nama}")
print(f"{sum(h == 'tertangkap' for _, h in semua)} dari {len(RUSAK)} perusakan tertangkap")
```
