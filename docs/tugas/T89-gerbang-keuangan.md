# T89: Gerbang keuangan

- Kotak: C
- Fitur: Keuangan (Paket 10)
- Bergantung pada: T84, T85, T86, T87, T88

## Tujuan

Memastikan laba rugi bisa dipercaya: tidak ada uang yang dihitung dua kali atau hilang, dan angkanya cocok dengan buku stok. Pemilik usaha akan mengambil keputusan dari halaman ini. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

## Wajib dibaca

- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 4 sampai 7
- `docs/DESAIN-TEKNIS.md`: §7.6, §7.7, dan §8.1
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- Seluruh perubahan T84–T88: `git show` untuk setiap commit yang tampil di blok 1

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Semua percobaan dilakukan di folder sementara `gerbang-t89` di luar proyek. Setelah laporan selesai, hapus folder itu saja.

## Kontrak

- `backend/.env` berisi sandi database. Isinya tidak boleh ditampilkan, disalin, atau ditulis di laporan. `jalankan.py` membacanya langsung ke memori.
- Server beta yang sedang berjalan di Docker (`deploy/`) tidak boleh disentuh. Isinya data asli.
- Percobaan memakai database sementara berawalan `test_kaffepos_gerbang`, yang dihapus sendiri oleh skripnya.
- T84–T88 tidak boleh mengubah `mobile/`, `shared/`, `deploy/`, `backend/api/`, `backend/card/`, `backend/catalog/`, `backend/core/`, `backend/loyalty/`, dan `backend/stock/`.

## Langkah

1. Jalankan semua perintah di "Cara cek" berurutan, lalu bandingkan dengan hasil yang diharapkan.
2. Baca `backend/finance/queries.py` dan `CashOutForm` di `backend/finance/forms.py` baris demi baris, lalu cocokkan dengan §7.7. Hitung sendiri dengan tangan minimal empat kejadian yang tidak ada di test: barang rusak bulan lalu yang dibatalkan bulan ini, penjualan kemarin yang di-void hari ini dari dashboard, kategori yang dipindah ke luar laba rugi setelah dipakai pengeluaran dan kas keluar, dan satu hari di usaha dengan pajak di luar harga, pembulatan 500, serta diskon transaksi.
3. Lihat gambar di `gerbang-t89/gambar`, minimal `375-laba_rugi`, `375-margin`, `375-kas_keluar`, `375-kas_keluar_salah`, `375-daftar`, `375-pengeluaran_salah`, `1280-laba_rugi`, `1280-margin`, dan `1280-kas_keluar_simpan`.
4. Coba juga masukan di luar contoh: catatan berisi `<b>` dan emoji, `dari` tahun 1 dan 9999, `outlet` milik usaha lain, jenis kas untuk kas masuk lewat form buatan sendiri, ID kategori usaha lain di pengeluaran dan kas keluar, membatalkan pengeluaran dengan GET, dan manager yang membuka semua alamat baru.
5. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah).
6. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi pemilik usaha, dan apakah sudah ada sebelum T84. Pisahkan pelanggaran "Kriteria selesai" dari saran.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Ribuan langkah acak: beli, racik, kirim, jual, void, rusak, hitung stok, batal, kas, dan pengeluaran | HPP + rusak + selisih + koreksi = nilai yang masuk ke buku stok − nilai stok sekarang, di luar HPP manual dan tambahan HPP modifier |
| Rentang sepuluh hari dan sepuluh kali satu hari | Jumlahnya sama di setiap baris |
| Semua outlet dan satu outlet | Kolom outlet itu sama persis |
| Margin per menu dan per kategori | Jumlah laba kotornya sama dengan laba rugi, tepat sampai satu Rupiah |
| Tombol Simpan pengeluaran yang sama ditekan delapan kali bersamaan | Satu catatan |
| Data setahun: 73.000 transaksi dan 146.000 item | Setiap halaman terbuka kurang dari 10 detik |
| Manager membuka alamat Keuangan mana pun (salah) | 403 |

## Kriteria selesai

- [ ] Hanya file yang disebut di T84–T88 yang berubah.
- [ ] Migration hanya menambah tabel, kolom, dan index. Kas dan transaksi yang sudah ada tidak berubah.
- [ ] Laba rugi cocok dengan buku stok, transaksi, shift, dan pengeluaran di semua langkah acak.
- [ ] Beli bahan dan setoran ke owner tidak pernah mengurangi laba.
- [ ] Jumlah laba kotor per menu sama dengan laba kotor usaha.
- [ ] Kas keluar yang belum dipilih jenisnya dan item tanpa HPP selalu disebutkan jumlahnya.
- [ ] Hanya owner yang bisa membuka halaman Keuangan, dan hanya data usahanya sendiri.
- [ ] Memilih jenis kas dan membatalkan pengeluaran masuk audit log.
- [ ] Isian salah ditolak dengan pesan jelas, tanpa menyimpan apa pun dan tanpa status 500.
- [ ] Tidak ada halaman yang lebih lebar dari layarnya di 320, 360, 375, 768, 960, 1024, dan 1280 px.
- [ ] Semua perusakan di blok 5 tertangkap test.
- [ ] Suite penuh server lulus.

## Cara cek

Jalankan dari folder utama proyek, satu blok demi satu blok. Butuh Node 22 ke atas, Chrome atau Edge, dan internet.

Blok 1, lingkup perubahan:

```bash
git log --oneline -E --grep='^T8[4-8]:'
C=$(git log --format=%h -E --grep='^T8[4-8]:'); git show --format= --name-only $C -- . ':!docs/tugas' | sort -u | wc -l
git show --format= --name-only $C -- mobile shared deploy backend/api backend/card backend/catalog backend/core backend/loyalty backend/stock | wc -l
```

Blok 2, siapkan folder sementara. Skripnya diambil dari bagian "Skrip" di bawah:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t89"; mkdir -p "$KERJA/alat"
awk -v d="$KERJA/alat" '/^```[a-z]+ [a-z_]+[.](py|mjs)$/{f=d"/"$2;next} /^```$/{f=""} f{print > f}' docs/tugas/T89-gerbang-keuangan.md
git clone -q . "$KERJA/salinan"; ls "$KERJA/alat"
```

Blok 3, usaha tiruan dengan kode yang sebenarnya, di database memori. Sekitar 45 detik:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t89"; PY="$PWD/backend/.venv/Scripts/python.exe"
for benih in 31 32 33 34; do PYTHONIOENCODING=utf-8 "$PY" "$KERJA/alat/acak_uang.py" "$KERJA/salinan/backend" $benih 40 & done; wait
```

Blok 4, permintaan bersamaan dan tampilan. Kecepatan diukur sendiri sesudahnya, supaya tidak terganggu. Ketiga test hanya ada di salinan:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t89"; PY="$PWD/backend/.venv/Scripts/python.exe"; cp "$KERJA"/alat/test_*.py "$KERJA/salinan/backend/tests/"
uji() { DB_NAME="kaffepos_gerbang_$1" "$PY" "$KERJA/alat/jalankan.py" backend "$KERJA/salinan/backend" -o addopts=-q --create-db -s "tests/$2" 2>&1 | grep 'LAMA\|passed\|failed'; }
uji bersamaan test_bersamaan_uang.py & HASIL="$KERJA/hasil" uji halaman test_halaman_uang.py & wait
uji cepat test_cepat_uang.py
rm "$KERJA"/salinan/backend/tests/test_{bersamaan,cepat,halaman}_uang.py
sed -i 's,cdn.jsdelivr.net/npm,unpkg.com,' "$KERJA"/hasil/*.html
node "$KERJA/alat/ukur.mjs" "$KERJA/hasil" "$KERJA/gambar"
```

Baris `sed` hanya mengubah halaman uji, supaya CSS-nya diambil dari unpkg. Isinya dijamin sama oleh `integrity` di halaman. Saat kartu ini dibuat, jsdelivr menolak komputer ini dengan status 403.

Blok 5, rusak kode di salinan. Sekitar 5 menit, jadi jalankan di belakang:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t89"; PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe "$KERJA/alat/rusak.py" backend "$KERJA/salinan/backend" "$KERJA/rusak"
```

Blok 6, suite penuh:

```bash
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -3; DB_NAME=test_kaffepos .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan:

- Blok 1: lima commit (T84–T88), lalu `30`, lalu `0`.
- Blok 2: `acak_uang.py`, `jalankan.py`, `rusak.py`, `test_bersamaan_uang.py`, `test_cepat_uang.py`, `test_halaman_uang.py`, `ukur.mjs`.
- Blok 3: empat baris yang berakhir `SEMUA LULUS`.
- Blok 4: `2 passed` dan `1 passed` dengan urutan bebas, lalu delapan baris waktu dan `1 passed`. Saat kartu ini dibuat, Laba rugi setahun terbuka dalam 0,2 sampai 1,7 detik dan Margin setahun 1,0 detik. Sesudahnya tujuh baris `20 halaman, 0 salah`, lalu semua baris `keyboard` berakhir `semua isi menu terjangkau true`.
- Blok 5: `58 dari 58 perusakan tertangkap`.
- Blok 6: `529 passed`, `No changes detected`, dan tidak ada file yang berubah selain di `docs/tugas/`. Jumlah test boleh lebih besar kalau ada pekerjaan lain yang masuk, asal tidak ada yang gagal.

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

```python acak_uang.py
"""acak_uang.py <backend> <benih> <detik>. Usaha acak: gudang, dua outlet, penjualan dengan diskon, pajak, dan pembulatan, void, kas, pengeluaran.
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
    owner = User.objects.create(username=f"o{n}", tenant=usaha); kategori = [Category.objects.create(name=x) for x in "AB"]
    grup = ModifierGroup.objects.create(name="g"); opsi = ModifierOption.objects.create(group=grup, name="x", cost=r.choice([None, 700]))
    outlets = [Outlet.objects.create(code=f"{c}{n}", name=c, tax_enabled=r.random() < .6, tax_rate_bp=1100, tax_inclusive=r.random() < .5, rounding_unit=r.choice([0, 100, 500])) for c in "xy"]
    hp = [Device.objects.create(outlet=o, name="h", number=i + 1) for i, o in enumerate(outlets)]
    menu = [Product.objects.create(category=r.choice(kategori), name=f"m{i}", price=1) for i in range(3)]
    air = Product.objects.create(category=kategori[0], name="air", price=1, track_stock=False, cost=r.choice([None, 0, 2500]))
    bahan = [Item.objects.create(name=f"b{i}") for i in range(2)]; resep = Recipe.objects.create(product=menu[0], yield_qty=r.randint(3, 10))
    for b in bahan: RecipeLine.objects.create(recipe=resep, item=b, qty=r.randint(10, 500))
    kats = [ExpenseCategory.objects.create(name=x, in_profit=m) for x, m in (("Gaji", True), ("Bensin", True), ("Pribadi", False))]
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
        v = r.randint(1, 10**6); L.receive(b.pk, K.OPENING, r.randint(1, 10**5), v, business_date=hari()); masuk["awal"] += v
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
            s = Sale.objects.get(pk=pk); jual.append((pk, i, t["total"] - t["tax_total"])); bersih[i] += t["total"] - t["tax_total"]; cek(s.flags == "", "tanda", s.flags)
        elif undi < .36 and jual:
            pk, k, v = jual.pop(r.randrange(len(jual))); void_sale(Sale.objects.get(pk=pk), by=owner, at=timezone.now(), reason="x"); bersih[k] -= v
        elif undi < .44:
            b = r.choice([*bahan, *(Item.bottle(p) for p in menu)]); v = r.randint(1, 2 * 10**6); d = doc(D.PURCHASE)
            W.purchase(d, [(b, r.randint(1, 10_000 if b in bahan else 100), v)]); masuk[d.pk] = v; catatan.append(d)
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
            W.count(d, [(b, q, tebak)]); catatan.append(d); masuk[d.pk] = d.entries.filter(kind=K.OPENING).aggregate(v=Sum("value"))["v"] or 0
        elif undi < .8 and catatan:
            d = catatan.pop(r.randrange(len(catatan)))
            try:
                with transaction.atomic(): W.cancel(d, owner)
                masuk.pop(d.pk, None); hitung["batal"] += 1
            except ValidationError: hitung["batal ditolak"] += 1; catatan.append(d)
        elif undi < .86:
            k = r.choice(kats); tempat = r.choice([None, 0, 1]); v = r.randint(1, 10**6); batal = r.random() < .2
            Expense.objects.create(business_date=hari(), category=k, outlet=None if tempat is None else outlets[tempat], amount=v, actor=owner, cancelled_at=timezone.now() if batal else None)
            if k.in_profit and not batal: biaya[k.name, tempat] += v
        elif undi < .94:
            v = r.randint(1, 200_000); arah = r.choice(["IN", "OUT", "OUT", "OUT"]); pk = str(uuid.uuid4())
            push(i, "cash.moved", {"id": pk, "shift_id": str(shift[i]), "staff_id": str(owner.pk), "at": timezone.now().isoformat(), "direction": arah, "amount": v, "note": "x"})
            jenis = r.choice(["", "DEPOSIT", "PURCHASE", *kats]) if arah == "OUT" else None
            if jenis == "": belum[0] += 1; belum[1] += v
            elif jenis in ("DEPOSIT", "PURCHASE"): CashMovement.objects.filter(pk=pk).update(purpose=jenis)
            elif jenis:
                CashMovement.objects.filter(pk=pk).update(purpose="EXPENSE", category=jenis)
                if jenis.in_profit: biaya[jenis.name, i] += v
        else:
            Shift.objects.filter(pk=shift[i]).update(closed_at=timezone.now(), expected_cash=r.randint(0, 10**6), counted_cash=r.randint(0, 10**6)); buka(i)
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
print(dict(hitung), "SEMUA LULUS" if not salah else "GAGAL")
for k, v in salah.items(): print(k, len(v)); print("   contoh terpendek:", min(v, key=lambda x: len(str(x))))
```

```python test_bersamaan_uang.py
"""Percobaan Gerbang: tombol yang tertekan beberapa kali dan dua tab owner yang bekerja bersamaan, di database yang sebenarnya."""
import threading
import uuid
from datetime import timedelta

import pytest
from django.db import connection, connections
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from core.models import AuditLog, Outlet, Tenant, User
from core.tenancy import tenant_context
from finance.models import Expense, ExpenseCategory
from sales.models import CashMovement
from tests.factories import make_shift, make_staff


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
    t, hari = Tenant.objects.create(name="Uji"), timezone.localdate()
    with tenant_context(t.pk):
        owner = User.objects.create_user(username="o", tenant=t, role=User.Role.OWNER)
        shift = make_shift(outlet := Outlet.objects.create(code="A", name="Gerobak"), make_staff(t, outlet), day=hari)
        kas = [CashMovement.objects.create(id=uuid.uuid4(), shift=shift, staff=owner, at=timezone.now(), direction="OUT", amount=1000 + n) for n in range(8)]
    klien = [Client() for _ in range(8)]
    [k.force_login(owner) for k in klien]

    def minta(k, status, cara, *isi):
        r = getattr(k, cara)(*isi)
        assert r.status_code == status, (r.status_code, r.content.decode()[-300:])
    serentak(*(lambda k=k: minta(k, 200, "get", reverse("biaya_list")) for k in klien))  # kategori awal dibuat delapan kali bersamaan
    with tenant_context(t.pk):
        assert ExpenseCategory.objects.count() == 11
        gaji = ExpenseCategory.objects.get(name="Gaji")
    isi = {"id": uuid.uuid4(), "business_date": hari, "category": gaji.pk, "outlet": "", "amount": "1.000", "note": ""}
    serentak(*(lambda k=k: minta(k, 302, "post", reverse("pengeluaran_create"), isi) for k in klien))
    with tenant_context(t.pk):
        satu = Expense.objects.get()
    serentak(*(lambda k=k: minta(k, 302, "post", reverse("pengeluaran_batal", args=[satu.pk])) for k in klien))
    pilih = lambda m, jenis: {f"jenis_{m.pk.hex}": jenis, f"initial-jenis_{m.pk.hex}": ""}  # noqa: E731
    serentak(*(lambda k=k, m=m: minta(k, 302, "post", reverse("kas_keluar"), pilih(m, str(gaji.pk) if m.amount % 2 else "DEPOSIT")) for k, m in zip(klien, kas)),
             *(lambda k=k: minta(k, 200, "get", reverse("keuangan"), {"dari": hari - timedelta(30), "sampai": hari}) for k in [Client() for _ in range(2)] if k.force_login(owner) is None))
    with tenant_context(t.pk):
        assert Expense.objects.get().cancelled_at and AuditLog.objects.filter(detail__endswith="dibatalkan").count() == 1
        assert sorted(CashMovement.objects.values_list("purpose", flat=True)) == ["DEPOSIT"] * 4 + ["EXPENSE"] * 4
        assert AuditLog.objects.filter(detail__startswith="Kas keluar").count() == 8
```

```python test_cepat_uang.py
"""Percobaan Gerbang: lama membuka halaman Keuangan kalau datanya sudah setahun (2 outlet, 73.000 transaksi, 146.000 item)."""
import time
import uuid
from datetime import timedelta

from django.db import connection
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from finance.models import Expense, ExpenseCategory
from sales.models import CashMovement, Sale, SaleItem
from stock import ledger
from stock.models import Item, StockEntry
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


def test_lama_halaman_keuangan(owner_client, owner, tctx, outlet):
    hari = timezone.localdate()
    awal = hari - timedelta(364)
    tanggal = f"DATEADD(day, n.k %% 365, '{awal}')"
    shift = make_shift(outlet, make_staff(tctx, outlet, "Andi"), day=awal, counted=1, expected=1)
    jual = make_sale(shift, 36_000)
    menu = Product.objects.create(category=Category.objects.create(name="Kopi"), name="Es", price=1)
    botol = Item.bottle(menu, outlet)
    ledger.receive(botol.pk, "OPENING", 10**6, 10**9)
    entri = StockEntry.objects.create(item=botol, kind="SALE", qty=-1, value=-1000, ref="x", business_date=awal)
    kas = CashMovement.objects.create(id=uuid.uuid4(), shift=shift, staff=owner, at=timezone.now(), direction="OUT", amount=1000)
    biaya = Expense.objects.create(business_date=awal, category=ExpenseCategory.ready()[0], amount=1000, actor=owner)
    item = jual.items.get()
    gandakan(Sale, jual.pk, 73_000, id=ID, receipt_no="CONCAT('G', n.k)", business_date=tanggal)
    with connection.cursor() as c:
        kolom = [f.column for f in SaleItem._meta.concrete_fields]
        isi = {"id": ID, "sale_id": "x.id", "name": "CONCAT('Menu ', n.k * 20 + ABS(CHECKSUM(x.id)) % 20)", "cost": "8000", "line_total": "18000 + n.k * 999"}
        c.execute(f"INSERT INTO sales_saleitem ({', '.join(f'[{k}]' for k in kolom)}) SELECT {', '.join(isi.get(k, f's.[{k}]') for k in kolom)} FROM sales_saleitem s "
                  f"CROSS JOIN (SELECT 0 AS k UNION ALL SELECT 1) n CROSS JOIN sales_sale x WHERE s.id = '{item.pk.hex}' AND x.receipt_no LIKE 'G%'")
    gandakan(StockEntry, entri.pk, 146_000, ref="CONCAT('G', n.k)", business_date=tanggal)
    gandakan(CashMovement, kas.pk, 2_000, id=ID), gandakan(Expense, biaya.pk, 3_000, id=ID, business_date=tanggal)
    assert SaleItem.objects.count() == 146_001
    for nama in ("keuangan", "margin", "pengeluaran_list", "kas_keluar"):
        for judul, saring in (("setahun", {"dari": awal, "sampai": hari}), ("sebulan", {"dari": hari - timedelta(30), "sampai": hari})):
            lama = []
            for _ in range(2):
                mulai = time.perf_counter()
                r = owner_client.get(reverse(nama), saring)
                lama.append(round(time.perf_counter() - mulai, 2))
            assert r.status_code == 200
            print(f"LAMA {nama} {judul}: {lama} detik, {len(r.content) // 1024} KB")
            assert min(lama) < 10
```

```python test_halaman_uang.py
"""Menyimpan halaman yang baru atau berubah di Paket 10 ke file untuk diukur di browser."""
import os
import uuid
from datetime import timedelta
from pathlib import Path

from django.urls import reverse
from django.utils import timezone

from core.models import Outlet
from finance.models import Expense, ExpenseCategory
from sales.models import CashMovement, SaleItem
from tests.factories import make_sale, make_shift, make_staff

HARI = timezone.localdate()


def test_simpan_halaman(owner_client, owner, tctx, outlet):
    hasil = Path(os.environ["HASIL"])
    hasil.mkdir(parents=True, exist_ok=True)

    def simpan(nama, url, data=None, **saring):
        r = owner_client.post(url, data, follow=True) if data else owner_client.get(url, saring)
        assert r.status_code == 200, nama
        (hasil / f"{nama}.html").write_text(r.content.decode(), encoding="utf-8")
    simpan("laporan_lama", reverse("laporan"))
    for halaman in ("keuangan", "margin", "pengeluaran_list", "kas_keluar", "biaya_list"):
        simpan(f"{halaman}_kosong", reverse(halaman))
    toko, gerai = Outlet.objects.create(code="TKO01", name="Toko Kemang Raya Selatan"), Outlet.objects.create(code="BARU", name="Gerai" + "x" * 75)
    andi, budi, cici = [make_shift(o, make_staff(tctx, o, n), day=HARI, counted=c, expected=e) for o, n, c, e in
                        ((outlet, "Andi", 95_000, 100_000), (toko, "Budi Santoso Wijaya", 10**9, 1), (gerai, "C" * 60, None, None))]
    for shift, total, menu, kategori, qty, hpp in ((andi, 1_836_000, "Es Kopi Susu", "Kopi", 102, 812_000), (andi, 95_000, "Latte gula aren literan untuk keluarga", "Kopi", 1, 96_500),
                                                   (toko and budi, 10**10, "Menu" + "x" * 60, "Kategori" + "y" * 40, 9_999, 4 * 10**9), (cici, 18_000, "Teh", "Non Kopi", 1, None)):
        make_sale(shift, total, items=((menu, kategori, qty),)).items.update(cost=hpp)
    SaleItem.objects.filter(sale=make_sale(andi, 0, items=(("Es Kopi Susu", "Kopi", 1),))).update(cost=7_955, is_reward=True)
    baru = lambda **x: {"name": "Iuran", "in_profit": "on", "is_active": "on"} | x  # noqa: E731
    simpan("biaya_form", reverse("biaya_create"))
    simpan("biaya_salah", reverse("biaya_create"), baru(name="Gaji"))
    owner_client.post(reverse("biaya_create"), baru(name="z" * 40)), owner_client.post(reverse("biaya_create"), {"name": "Lama", "in_profit": "on"})
    simpan("biaya_list", reverse("biaya_list"))
    kategori = {k.name: k for k in ExpenseCategory.objects.all()}
    catat = lambda **x: {"id": uuid.uuid4(), "business_date": HARI, "category": kategori["Gaji"].pk, "outlet": "", "amount": "1.500.000", "note": ""} | x  # noqa: E731
    simpan("pengeluaran_form", reverse("pengeluaran_create"))
    simpan("pengeluaran_salah", reverse("pengeluaran_create"), catat(category="", amount="18.00", business_date=HARI + timedelta(1), outlet="x"))
    for x in ({}, {"category": kategori["z" * 40].pk, "outlet": gerai.pk, "amount": 10**11, "note": "Bayar listrik toko bulan ini lewat aplikasi, struknya di laci"},
              {"category": kategori["Bensin dan parkir"].pk, "outlet": outlet.pk, "amount": 25_000, "note": "w" * 200}, {"category": kategori["Ambil pribadi"].pk}):
        simpan("daftar", reverse("pengeluaran_create"), catat(**x))
    simpan("pengeluaran_batal", reverse("pengeluaran_batal", args=[Expense.objects.first().pk]), {"x": 1})
    ambil = [CashMovement.objects.create(id=uuid.uuid4(), shift=s, staff=s.staff, at=timezone.now(), direction="OUT", amount=n, note=c) for s, n, c in
             ((andi, 15_000, "es batu"), (budi, 10**10, "v" * 120), (cici, 500_000, ""), (andi, 20_000, "Beli gas elpiji dua tabung untuk kompor di toko"))]
    simpan("kas_keluar", reverse("kas_keluar"))
    simpan("laba_rugi", reverse("keuangan"))
    simpan("laba_rugi_satu", reverse("keuangan"), outlet=outlet.pk)
    kunci = [f"jenis_{m.pk.hex}" for m in ambil]
    simpan("kas_keluar_salah", reverse("kas_keluar"), {kunci[0]: "NGAWUR", f"initial-{kunci[0]}": ""})
    simpan("kas_keluar_simpan", reverse("kas_keluar"), {kunci[0]: kategori["z" * 40].pk, f"initial-{kunci[0]}": "", kunci[1]: "DEPOSIT", f"initial-{kunci[1]}": ""})
    simpan("margin", reverse("margin"))
    simpan("filter_salah", reverse("keuangan"), dari=HARI, sampai=HARI - timedelta(1))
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
        ...[...document.querySelectorAll(".overflow-auto tbody td:not(.angka, .aksi, [colspan], :has(select))")].filter((e) => digeser(e) && e.offsetWidth > (e.matches(".barang") ? 7 * 16 + 1 : 180)).map(lebarnya),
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
Q, F, V, M = (f"finance/{n}.py" for n in ("queries", "forms", "views", "models"))
T, G = "finance/templates/finance/", "dashboard/templates/dashboard/_menu.html"
RUSAK = [
    ("penjualan bersih masih memuat pajak", Q, 'F("total") - F("tax_total"))', 'F("total"))'),
    ("transaksi void ikut di laba rugi", Q, "    sales = sales_between(ids, dari, sampai).filter(status=Sale.Status.COMPLETED)", "    sales = sales_between(ids, dari, sampai)"),
    ("transaksi void ikut di margin", Q, "    sales = sales_between(outlet_ids, dari, sampai).filter(status=Sale.Status.COMPLETED)", "    sales = sales_between(outlet_ids, dari, sampai)"),
    ("HPP menambah laba", Q, '"sale__outlet", -F("cost")', '"sale__outlet", F("cost")'),
    ("catatan stok yang batal ikut dihitung", Q, "kind__in=[Kind.WASTE, Kind.COUNT], doc__cancelled_at=None", "kind__in=[Kind.WASTE, Kind.COUNT]"),
    ("barang rusak tidak dihitung", Q, "[Kind.WASTE, Kind.COUNT]", "[Kind.COUNT]"),
    ("selisih hitung stok tidak dihitung", Q, "[Kind.WASTE, Kind.COUNT]", "[Kind.WASTE]"),
    ("stok awal jadi keuntungan", Q, "[Kind.WASTE, Kind.COUNT]", "[Kind.WASTE, Kind.COUNT, Kind.OPENING]"),
    ("koreksi HPP tidak dihitung", Q, "entries.filter(kind=Kind.COST_FIX)", "entries.none()"),
    ("shift yang masih terbuka ikut dihitung", Q, ", closed_at__isnull=False)", ")"),
    ("selisih kas terbalik", Q, 'F("counted_cash") - F("expected_cash")', 'F("expected_cash") - F("counted_cash")'),
    ("kas masuk dianggap pengeluaran", Q, ", direction=CashMovement.Direction.OUT)", ")"),
    ("pengeluaran batal ikut dihitung", Q, "business_date__range=days, cancelled_at=None)", "business_date__range=days)"),
    ("kategori di luar laba rugi ikut dihitung", Q, "rows.filter(category__in_profit=True)", "rows.exclude(category=None)"),
    ("pengeluaran menambah laba", Q, "spent[name][key] -= n", "spent[name][key] += n"),
    ("kas keluar berkategori tidak dihitung", Q, '((paid, "outlet"), (taken, "shift__outlet"))', '((paid, "outlet"),)'),
    ("pengeluaran dashboard tidak dihitung", Q, '((paid, "outlet"), (taken, "shift__outlet"))', '((taken, "shift__outlet"),)'),
    ("gudang dan pengeluaran umum hilang", Q, "return found | Q(**{place: None}) if general else found", "return found"),
    ("satu outlet ikut menanggung Umum", Q, "return found | Q(**{place: None}) if general else found", "return found | Q(**{place: None})"),
    ("outlet nonaktif tanpa angka ikut tampil", Q, "if o.is_active or not general or any(part[o.pk] for part in parts)", "if True"),
    ("outlet nonaktif membuat halaman gagal", Q, "o.is_active or not general or any(", "o.is_active or any("),
    ("outlet nonaktif yang punya angka hilang", Q, " or any(part[o.pk] for part in parts)]", "]"),
    ("laba kotor lupa HPP", Q, 'line("Laba kotor", net, cost, strong=True)', 'line("Laba kotor", net, strong=True)'),
    ("item tanpa HPP tidak disebut", Q, 'missing=Sum("qty", filter=Q(cost=None))', 'missing=Sum("qty", filter=Q(cost=0))'),
    ("menu gratis salah dihitung", Q, 'gifts=Sum("cost", filter=Q(is_reward=True))', 'gifts=Sum("cost")'),
    ("kas yang belum dipilih tidak disebut", Q, 'taken.filter(purpose="")', "taken.none()"),
    ("pecahan Rupiah hilang", Q, "part = net * seen // whole - given", "part = net * weight // whole"),
    ("transaksi tanpa harga menggagalkan margin", Q, "    if not sum(weights):\n        weights = [1] * len(weights)\n", ""),
    ("item tanpa HPP tidak ditandai di margin", Q, "qty if cost is None else 0", "0"),
    ("margin mengabaikan pajak", Q, 'F("sale__total") - F("sale__tax_total")', 'F("sale__total")'),
    ("menu diurutkan terbalik", Q, "-row[\"gross\"]", "row[\"gross\"]"),
    ("ID catatan usaha lain diterima", F, "if Expense.all_tenants.filter(", "if Expense.objects.filter("),
    ("tanggal besok diterima", F, "<= date <= today", "<= date"),
    ("tanggal terlalu lama diterima", F, "if not today - timedelta(MAX_DAYS) <= date <= today", "if not date <= today"),
    ("jumlah nol diterima", F, "min_value=1, max_value=10**11", "min_value=0, max_value=10**11"),
    ("kategori nonaktif bisa dipilih", F, "ExpenseCategory.ready().filter(is_active=True)", "ExpenseCategory.ready()"),
    ("kategori nonaktif bisa dipilih di kas keluar", F, "if category.is_active or pk == now]", "]"),
    ("kategori nonaktif hilang dari yang memakainya", F, "if category.is_active or pk == now]", "if category.is_active]"),
    ("perubahan tab lain tertimpa", F, "initial=now, show_hidden_initial=True,", "initial=now,"),
    ("jenis kas keluar tidak masuk audit", F, "            record(AuditLog.Action.UPDATE, move,", "            (lambda *a, **k: None)(AuditLog.Action.UPDATE, move,"),
    ("kategori tersimpan tanpa jenis Pengeluaran", F, "move.purpose = CashMovement.Purpose.EXPENSE if move.category else value", 'move.purpose = "" if move.category else value'),
    ("kategori lama tertinggal", F, 'update_fields=["purpose", "category"]', 'update_fields=["purpose"]'),
    ("kas masuk bisa diberi jenis", V, "CashMovement.objects.filter(direction=CashMovement.Direction.OUT)", "CashMovement.objects.filter()"),
    ("saringan outlet kas keluar mati", V, ", shift__outlet__in=form.outlet_ids)", ")"),
    ("saringan belum dipilih mati", V, 'found = found.filter(purpose="")', "pass"),
    ("saringan outlet pengeluaran mati", V, "found = found.filter(outlet=outlet)", "pass"),
    ("yang batal masuk total", V, 'filter=Q(cancelled_at=None)', "filter=Q()"),
    ("batal dua kali masuk audit dua kali", V, "Expense.objects.filter(pk=pk, cancelled_at=None).update(", "Expense.objects.filter(pk=pk).update("),
    ("pembatalan tidak masuk audit", V, "            record(AuditLog.Action.UPDATE, expense,", "            (lambda *a, **k: None)(AuditLog.Action.UPDATE, expense,"),
    ("manager bisa membuka keuangan", V, "class FinancePage(OwnerRequired):", "from dashboard.views import ReportAccess\n\n\nclass FinancePage(ReportAccess):"),
    ("kategori awal kembali sesudah dihapus", M, "if not cls.objects.exists():", "if True:"),
    ("kategori awal salah golongan", M, '("Ambil pribadi", False)', '("Ambil pribadi", True)'),
    ("nama kategori kembar diterima", M, "        if ExpenseCategory.objects.filter(name=self.name)", "        if False and ExpenseCategory.objects.filter(name=self.name)"),
    ("nama kategori melihat usaha lain", M, "        if ExpenseCategory.objects.filter(name=self.name)", "        if ExpenseCategory.all_tenants.filter(name=self.name)"),
    ("menu Keuangan tampil untuk manager", G, '{% if request.user.role == "OWNER" %}\n<a href', '{% if True %}\n<a href'),
    ("laba minus salah tulis", "reports/templatetags/rupiah.py", "'-' if value < 0 else ''", "''"),
    ("HP mengirim ulang kas menghapus jenisnya", "api/push.py", "    if CashMovement.objects.filter(pk=d.id).exists():\n        return \"duplicate\"\n", "    CashMovement.objects.filter(pk=d.id).delete()\n"),
    ("tautan peringatan kehilangan tanggal", T + "laba_rugi.html", "?{{ query }}&amp;belum=on", "?belum=on"),
]
if len(sys.argv) > 4:
    RUSAK = [r for r in RUSAK if any(kata in r[0] for kata in sys.argv[4:])]
CRUD = "tests/test_dashboard_crud.py::"
TEST = ["tests/test_finance.py", "tests/test_isolation.py", CRUD + "test_manager_cannot_open_master_data_pages", "tests/test_dashboard_tampilan.py"]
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
