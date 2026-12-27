# T56: Gerbang buku stok

- Kotak: C
- Fitur: Buku stok (Paket 7)
- Bergantung pada: T52, T53, T54, T55, T57, T58, T59, T60

## Tujuan

Memastikan stok dan HPP selalu benar sebelum pembelian, racik, dan penjualan dibangun di atasnya. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

## Wajib dibaca

- `docs/RENCANA-STOK-KEUANGAN.md`: bagian 2, 3, dan 7
- `docs/DESAIN-TEKNIS.md`: §7.6
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- Seluruh perubahan T52–T60: perintah pertama di "Cara cek", tanpa `--stat`

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Semua percobaan dilakukan di folder sementara `gerbang-t56` di luar proyek. Setelah laporan selesai, hapus folder itu saja.

## Kontrak

- `backend/.env` berisi sandi database. Isinya tidak boleh ditampilkan, disalin, atau ditulis di laporan. `jalankan.py` membacanya langsung ke memori.
- Server beta yang sedang berjalan di Docker (`deploy/`) tidak boleh disentuh. Isinya data asli.
- Temuan yang sudah tercatat sebagai "untuk Paket 8" atau "di luar paket" di Catatan papan tidak perlu dilaporkan lagi.
- Percobaan memakai database sementara berawalan `test_kaffepos_gerbang`, yang dihapus sendiri oleh skripnya.
- `mobile/`, `shared/`, `deploy/`, `backend/api/`, dan `backend/sales/` tidak boleh berubah sejak sebelum T52.

## Langkah

1. Jalankan semua perintah di "Cara cek" berurutan, lalu bandingkan dengan hasil yang diharapkan.
2. Baca `backend/stock/ledger.py` baris demi baris dan cocokkan dengan §7.6. Hitung sendiri dengan tangan minimal empat urutan yang tidak ada di test: satu dengan stok minus, satu membatalkan barang masuk setelah sebagian terpakai, satu membatalkan barang keluar, dan satu dengan dua pembatalan.
3. Lihat gambar di `gerbang-t56/gambar`, minimal `375-daftar`, `375-stok_minus`, `375-stok_salah`, `1280-daftar`, dan `keyboard-960`.
4. Coba juga masukan di luar contoh: nama berisi `<b>` dan emoji, angka dengan titik ribuan di semua form dashboard yang berisi harga, tarif pajak, atau stok, form dikirim tanpa isi, dan `cancel` saat tidak ada stok awal.
5. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah).
6. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi pemilik usaha, dan apakah sudah ada sebelum T52. Pisahkan pelanggaran "Kriteria selesai" dari saran.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Ribuan urutan acak beli, keluar, dan batal | Buku stok selalu cocok, dan hasilnya sama dengan pembanding yang ditulis terpisah |
| Form Ubah bahan disimpan 20 kali sambil 100 pembelian masuk | Tidak ada pembelian yang hilang, dan tidak ada permintaan yang gagal |
| Ketik harga `18.000` | Tersimpan 18.000, bukan 18 |
| Ketik harga `18.00` atau `18,000` (salah) | Ditolak dengan pesan, harga lama tetap |
| Enam permintaan stok awal pada saat yang sama | Hanya satu yang tercatat |
| Enam pencatat menggerakkan satu bahan bersamaan | Tidak ada gerakan yang hilang |
| Stok 1.000.000.000 ml seharga 100.000.000.000 | Tampil utuh, tanpa menggeser halaman |
| Manager membuka halaman stok (salah) | 403 |

## Kriteria selesai

- [ ] Hanya file yang disebut di T52–T55 dan T57–T60 yang berubah.
- [ ] Migration hanya membuat dua tabel baru. Tabel lama tidak berubah.
- [ ] Jumlah dan nilai stok selalu sama dengan jumlah buku stok, juga di urutan acak dan saat bersamaan.
- [ ] HPP stok yang ada selalu di antara harga beli terendah dan tertinggi yang masih sah, dan nilai stok tidak pernah melebihi total harga barang masuk yang masih sah.
- [ ] Setelah pembatalan, stok, nilai, dan HPP sama seperti kalau entri itu tidak pernah ada.
- [ ] Harga modal hanya terlihat oleh owner. Manager 403, usaha lain 404.
- [ ] Gerakan stok tidak menaikkan versi data menu di HP.
- [ ] Angka dengan titik ribuan tersimpan utuh di semua form harga, tarif pajak, dan stok. Angka yang meragukan ditolak.
- [ ] Isian salah ditolak dengan pesan jelas, tanpa menyimpan apa pun dan tanpa status 500.
- [ ] Tidak ada halaman yang lebih lebar dari layarnya di 320, 360, 375, 768, 960, 1024, dan 1280 px, dan semua isi menu terjangkau.
- [ ] Semua perusakan di blok 5 tertangkap test.
- [ ] Suite penuh server lulus.

## Cara cek

Jalankan dari folder utama proyek, satu blok demi satu blok. Butuh Node 22 ke atas dan Chrome atau Edge.

Blok 1, lingkup perubahan:

```bash
AWAL="$(git log --format=%H --grep='^T52:' | tail -1)^"; git diff --stat "$AWAL" HEAD -- . ':!docs/tugas'
git diff --name-only "$AWAL" HEAD -- mobile shared deploy backend/api backend/sales backend/loyalty backend/core | wc -l
```

Blok 2, siapkan folder sementara. Skripnya diambil dari bagian "Skrip" di bawah:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t56"; mkdir -p "$KERJA/alat"
awk -v d="$KERJA/alat" '/^```[a-z]+ [a-z_]+[.](py|mjs)$/{f=d"/"$2;next} /^```$/{f=""} f{print > f}' docs/tugas/T56-gerbang-buku-stok.md
git clone -q . "$KERJA/salinan"; ls "$KERJA/alat"
```

Blok 3, urutan acak dengan kode yang sebenarnya, di database memori. Sekitar 30 detik:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t56"; PY="$PWD/backend/.venv/Scripts/python.exe"
for benih in 11 12 13 14; do "$PY" "$KERJA/alat/acak.py" "$KERJA/salinan/backend" $benih 25 & done; wait
```

Blok 4, permintaan bersamaan, lalu tampilan. Kedua test hanya ada di salinan:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t56"; PY="$PWD/backend/.venv/Scripts/python.exe"; cp "$KERJA"/alat/test_*.py "$KERJA/salinan/backend/tests/"
uji() { DB_NAME="kaffepos_gerbang_$1" "$PY" "$KERJA/alat/jalankan.py" backend "$KERJA/salinan/backend" -o addopts=-q --create-db "tests/$2" 2>&1 | tail -1; }
uji bersamaan test_bersamaan.py & HASIL="$KERJA/hasil" uji halaman test_halaman_stok.py & wait
rm "$KERJA"/salinan/backend/tests/test_bersamaan.py "$KERJA"/salinan/backend/tests/test_halaman_stok.py
node "$KERJA/alat/ukur.mjs" "$KERJA/hasil" "$KERJA/gambar"
```

Blok 5, rusak kode di salinan. Sekitar satu setengah menit:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t56"; PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe "$KERJA/alat/rusak.py" backend "$KERJA/salinan/backend" "$KERJA/rusak"
```

Blok 6, suite penuh:

```bash
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -3; .venv/Scripts/python.exe manage.py makemigrations --check --dry-run)
git status --porcelain
```

Hasil yang diharapkan:

- Blok 1: 4 file di `docs/` dan 20 file di `backend/`, lalu `0`.
- Blok 2: `acak.py`, `jalankan.py`, `rusak.py`, `test_bersamaan.py`, `test_halaman_stok.py`, `ukur.mjs`.
- Blok 3: empat baris yang berakhir `SEMUA LULUS`.
- Blok 4: `2 passed` dan `1 passed`, tujuh baris `11 halaman, 0 salah`, lalu semua baris `keyboard` berakhir `semua isi menu terjangkau true`.
- Blok 5: `28 dari 28 perusakan tertangkap`.
- Blok 6: `337 passed`, `No changes detected`, dan tidak ada file yang berubah selain di `docs/tugas/`.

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
"""Buku stok yang sebenarnya, dijalankan di database sementara di memori: ribuan urutan acak beli/keluar/batal."""
import os, random, sys, time
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
os.environ.update(DB_PASSWORD="x", SECRET_KEY="x" * 50, DJANGO_SECRET_KEY="x" * 50, DEBUG="1", DJANGO_DEBUG="1"); os.chdir(sys.argv[1])
from django.conf import settings
import kaffepos.settings as st
isi = {k: getattr(st, k) for k in dir(st) if k.isupper()}
isi["DATABASES"] = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
settings.configure(**isi)
import django; django.setup()
from decimal import Decimal
from fractions import Fraction
from django.db import connection
from django.db.models import Sum
from core.models import Outlet, Tenant, User
from core.tenancy import activate_tenant
from stock import ledger as L
from stock.models import Item, StockEntry
connection.disable_constraint_checking()
with connection.schema_editor() as ed:
    for m in (Tenant, Outlet, User, Item, StockEntry): ed.create_model(m)
t = Tenant.objects.create(name="Uji"); activate_tenant(t.pk)
K = StockEntry.Kind; r = random.Random(int(sys.argv[2])); selesai = time.time() + float(sys.argv[3]); salah = {}; n = langkah = 0
def cek(benar, jenis, info):
    if not benar: salah.setdefault(jenis, []).append(info)
def harusnya(hidup):
    """Pembanding yang ditulis terpisah: rata-rata bergerak dengan pecahan utuh, hanya dari entri yang tidak dibatalkan."""
    q, v, h = 0, Fraction(0), None
    for e in sorted(hidup, key=lambda e: e.pk):
        if e.qty > 0:
            v = Fraction(e.value, e.qty) * (q + e.qty) if q < 0 else v + e.value
            q += e.qty; h = Fraction(e.value, e.qty) if q <= 0 else v / q
        else:
            k = -e.qty; punya = max(0, min(k, q))
            v -= (v * punya / q if punya else 0) + (h or 0) * (k - punya); q -= k
    return q, v, h
while time.time() < selesai:
    n += 1; it = Item.objects.create(name=f"b{n}"); jejak = []; hidup = []
    mode = n % 3
    for _ in range(r.randint(3, 25)):
        langkah += 1; aksi = r.random()
        if aksi < .4:
            q = r.randint(1, 300); h = {0: r.randint(9000, 14000), 1: r.randint(1, 40), 2: r.choice([10, 12, 100])}[mode]
            v = max(1, q * h + r.randint(-q // 3, q // 3)); e = L.receive(it.pk, K.PURCHASE, q, v); jejak.append(("beli", q, v))
            hidup.append(e)
        elif aksi < .75 or not hidup:
            q = r.randint(1, 200); e = L.issue(it.pk, K.USE, q); jejak.append(("keluar", q, e.value)); hidup.append(e)
        else:
            e = hidup.pop(r.randrange(len(hidup))); L.cancel(e); jejak.append(("batal", e.qty, e.value))
            cek(L.cancel(e) is None, "batal dua kali", jejak[:])
        it = Item.objects.get(pk=it.pk); s = it.entries.aggregate(q=Sum("qty"), v=Sum("value"))
        harga = [Decimal(e.value) / e.qty for e in hidup if e.qty > 0]
        cek((s["q"], s["v"]) == (it.qty, it.value), "buku tidak cocok", jejak[:])
        cek(it.qty != 0 or it.value == 0, "habis tapi bernilai", (it.value, jejak[:]))
        cek(it.qty <= 0 or it.value >= 0, "nilai minus", (it.qty, it.value, jejak[:]))
        cek(it.qty <= 0 or it.unit_cost is not None, "ada stok tanpa HPP", jejak[:])
        q, v, h = harusnya(hidup)
        cek(q == it.qty and abs(v - it.value) <= 30, "beda dari pembanding", (it.qty, it.value, q, round(float(v), 2), jejak[:]))
        cek((h is None) == (it.unit_cost is None), "HPP tertinggal", (it.unit_cost, h, jejak[:]))
        cek(it.qty <= 0 or it.value <= sum(e.value for e in hidup if e.qty > 0), "nilai melebihi uang yang dibayar", (it.value, jejak[:]))
        if harga and it.unit_cost is not None and it.qty > 0:
            lo, hi = min(harga), max(harga); tol = Decimal(langkah and 30) / it.qty + Decimal("0.01")
            cek(lo - tol <= it.unit_cost <= hi + tol, "HPP di luar harga beli sah", (round(it.unit_cost, 2), round(lo, 2), round(hi, 2), it.qty, jejak[:]))
            cek(abs(it.value - it.unit_cost * it.qty) <= 30, "nilai jauh dari HPP x stok", (it.value, it.unit_cost, it.qty, jejak[:]))
    cek(L.is_blank(it) == (not hidup), "is_blank", jejak[:])
print(f"{n} barang, {langkah} langkah;", "SEMUA LULUS" if not salah else "GAGAL")
for k, v in salah.items(): print(k, len(v)); print("   contoh terpendek:", min(v, key=lambda x: len(str(x))))
```

```python test_bersamaan.py
"""Percobaan Gerbang: permintaan yang datang bersamaan ke database yang sebenarnya."""
import threading

import pytest
from django.db import connection, connections, transaction
from django.db.models import Sum
from django.test import Client
from django.urls import reverse

from core.models import Tenant, User
from core.tenancy import tenant_context
from stock import ledger
from stock.models import Item, StockEntry

Kind = StockEntry.Kind


def serentak(kerja, jumlah):
    mulai, gagal = threading.Barrier(jumlah), []

    def jalan(n):
        try:
            mulai.wait()
            kerja(n)
        except Exception as e:  # noqa: BLE001
            gagal.append(repr(e)[:300])
        finally:
            connections.close_all()
    benang = [threading.Thread(target=jalan, args=(n,)) for n in range(jumlah)]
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
    klien = [Client() for _ in range(6)]
    [c.force_login(owner) for c in klien]
    url = reverse("bahan_stok", args=[kopi.pk])
    status = []
    serentak(lambda n: status.append(klien[n].post(url, {"opening": 1, "qty": 1000, "value": 180_000}).status_code), 6)
    with tenant_context(t.pk):
        assert status == [302] * 6 and kopi.entries.count() == 1
    serentak(lambda n: klien[n].post(url, {"cancel": 1}), 6)
    with tenant_context(t.pk):
        assert kopi.entries.count() == 2 and ledger.is_blank(kopi)

    def gerak(n):
        with tenant_context(t.pk):
            for i in range(15):
                with transaction.atomic():
                    ledger.receive(susu.pk, Kind.PURCHASE, 10, 100 + n) if (n + i) % 2 else ledger.issue(susu.pk, Kind.USE, 7)
    serentak(gerak, 6)
    ubah = reverse("bahan_update", args=[kopi.pk])

    def catat(n):  # satu orang menyimpan form Ubah berulang kali, yang lain mencatat pembelian
        with tenant_context(t.pk):
            for i in range(20):
                if n == 0:
                    assert klien[0].post(ubah, {"name": f"Kopi {i}", "unit": "g", "min_qty": i, "is_active": "on"}).status_code == 302
                else:
                    with transaction.atomic():
                        ledger.receive(kopi.pk, Kind.PURCHASE, 10, 1000)
    serentak(catat, 6)
    with tenant_context(t.pk):
        kopi.refresh_from_db()
        assert (kopi.name, kopi.qty, kopi.value, kopi.unit_cost) == ("Kopi 19", 1000, 100_000, 100)
        susu.refresh_from_db()
        assert susu.entries.exclude(kind=Kind.COST_FIX).count() == 90
        assert (susu.qty, susu.value) == tuple(susu.entries.aggregate(q=Sum("qty"), v=Sum("value")).values())
        assert susu.qty == 45 * 10 - 45 * 7
```

```python test_halaman_stok.py
"""Menyimpan halaman Stok ke file untuk diukur di browser."""
import os
from pathlib import Path

from django.urls import reverse

from stock import ledger
from stock.models import Item, StockEntry

Kind = StockEntry.Kind


def test_simpan_halaman(owner_client, owner, tctx):
    hasil = Path(os.environ["HASIL"])
    hasil.mkdir(parents=True, exist_ok=True)

    def simpan(nama, url, data=None):
        r = owner_client.post(url, data) if data else owner_client.get(url)
        assert r.status_code == 200, nama
        (hasil / f"{nama}.html").write_text(r.content.decode(), encoding="utf-8")
    daftar, baru = reverse("bahan_list"), reverse("bahan_create")
    simpan("daftar_kosong", daftar)
    simpan("tambah", baru)
    simpan("tambah_salah", baru, {"name": "", "unit": "kg", "min_qty": -1})
    kopi, susu, botol = [Item.objects.create(name=n, unit=u, min_qty=m) for n, u, m in
                         (("Kopi arabika Gayo giling halus untuk espresso", "g", 5000), ("Susu UHT", "ml", 0), ("Botol 250 ml", "pcs", 200))]
    panjang = Item.objects.create(name="Bahan" + "x" * 55, unit="ml")
    Item.objects.create(name="Sirup lama", is_active=False)
    simpan("stok_kosong", reverse("bahan_stok", args=[kopi.pk]))
    simpan("stok_salah", reverse("bahan_stok", args=[kopi.pk]), {"opening": 1, "qty": 0, "value": "abc"})
    ledger.receive(kopi.pk, Kind.OPENING, 1000, 180_000, actor=owner)
    ledger.issue(susu.pk, Kind.USE, 3000, actor=owner)
    ledger.receive(botol.pk, Kind.OPENING, 1000, 1_250_000, actor=owner)
    ledger.receive(panjang.pk, Kind.OPENING, 10**9, 10**11, actor=owner)
    simpan("stok_menipis", reverse("bahan_stok", args=[kopi.pk]))
    simpan("stok_minus", reverse("bahan_stok", args=[susu.pk]))
    ledger.receive(susu.pk, Kind.PURCHASE, 12_000, 216_000, actor=owner)
    simpan("stok_ramai", reverse("bahan_stok", args=[susu.pk]))
    simpan("stok_panjang", reverse("bahan_stok", args=[panjang.pk]))
    ledger.issue(susu.pk, Kind.USE, 20_000, actor=owner)
    simpan("daftar", daftar)
    simpan("ubah", reverse("bahan_update", args=[susu.pk]))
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
      return { lebar: d.scrollWidth, pico, luar, kecil, pudar, miring, keluar, dempet, geser, header: h ? Math.round(h.getBoundingClientRect().height) : 0 }; })()`);
    if (r.lebar > lebar || !r.pico || r.luar || r.kecil || r.pudar.length || r.miring.length || r.keluar.length || r.dempet || r.geser.length || r.header > 72) { salah++; console.log(`SALAH ${lebar} ${nama}`, JSON.stringify(r)); }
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
L, M, V = "stock/ledger.py", "stock/models.py", "stock/views.py"
G, D, F, C = "dashboard/templates/dashboard/_menu.html", "stock/templates/stock/bahan_list.html", "dashboard/forms.py", "dashboard/crud.py"
RUSAK = [
    ("stok minus tidak dinilai ulang", L, "was_minus = item.qty < 0", "was_minus = False"),
    ("koreksi HPP tidak ditulis di buku", L, "    if fix:\n", "    if False:\n"),
    ("koreksi HPP kehilangan tanggal dan pencatat", L, 'ref=f"{Kind.COST_FIX}:{uuid.uuid4()}", **extra)',
     'ref=f"{Kind.COST_FIX}:{uuid.uuid4()}", item=item, business_date=timezone.localdate())'),
    ("barang keluar dihitung dari HPP lama", L, "(half_up(item.value * owned, item.qty) if owned else 0)", "_worth(item.unit_cost, owned)"),
    ("kelebihan keluar tidak dinilai", L, " + _worth(item.unit_cost, qty - owned)", ""),
    ("entri bisa dibatalkan dua kali", L, "    if _cancelled(entry):\n        return None\n", ""),
    ("pembatalan bisa dibatalkan", L, "    if entry.kind in DERIVED:", "    if False:"),
    ("entri yang dibatalkan ikut dihitung", L, "if pk != entry.pk and pk not in void:", "if pk not in void:"),
    ("pembatalan sebelumnya dilupakan", L, "if pk != entry.pk and pk not in void:", "if pk != entry.pk:"),
    ("urutan buku terbalik saat dihitung ulang", L, '.order_by("pk").values_list', '.order_by("-pk").values_list'),
    ("selisih pembatalan tidak dikoreksi", L, "fix = item.value - (before - entry.value)", "fix = 0"),
    ("stok awal dianggap kosong terus", L, "return entries.count() == 2 * entries.filter(kind=Kind.CANCEL).count()", "return True"),
    ("form Ubah menimpa saldo", M, 'kwargs["update_fields"] = [f.name for f in self._meta.fields if f.editable]', "pass"),
    ("nama kembar diterima", M, "if Item.objects.filter(name=self.name)", "if False and Item.objects.filter(name=self.name)"),
    ("satuan bisa diubah", M, "if self.entries.exists() and", "if False and"),
    ("minus tidak didahulukan dari menipis", D, "{% elif b.is_low and b.is_active %}", "{% endif %}{% if b.is_low and b.is_active %}"),
    ("titik ribuan dibuang diam-diam", F, 'if isinstance(value, str) and "." in value:', "if False:"),
    ("angka yang meragukan diterima", F, r'r"-?[1-9]\d{0,2}(\.\d{3})+"', r'r"[-\d.]+"'),
    ("tarif pajak membaca 1.000 sebagai 1", F, 'field_classes = {"tax_rate_bp": NumberField}', "field_classes = {}"),
    ("harga produk membaca 18.000 sebagai 18", C, ", field_classes=numbers)", ")"),
    ("harga stok awal membaca 180.000 sebagai 180", V, "value = NumberField(label", "value = forms.IntegerField(label"),
    ("manager bisa membuka daftar", V, "class ItemList(OwnerRequired, ListView)", "class ItemList(ListView)"),
    ("manager bisa membuka stok", V, "class ItemStock(OwnerRequired, TemplateView)", "class ItemStock(TemplateView)"),
    ("stok awal bisa diisi dua kali", V, "if not ledger.is_blank(item):", "if False:"),
    ("bahan usaha lain terlihat", V, "Item.objects.order_by", "Item.all_tenants.order_by"),
    ("jumlah nol diterima", V, "qty = NumberField(min_value=1,", "qty = NumberField("),
    ("menu Stok tidak ditandai", G, 'bagian|slice:":5" == "bahan"', "bagian == 0"),
    ("tanda Minus hilang dari daftar", D, "{% if b.qty < 0 %} <mark", "{% if False %} <mark"),
]
CRUD = "tests/test_dashboard_crud.py::"
TEST = ["tests/test_stock.py", "tests/test_stock_pages.py", "tests/test_isolation.py::test_dashboard_never_shows_other_tenant",
        "tests/test_dashboard_tampilan.py::test_menu_menandai_halaman_yang_dibuka", CRUD + "test_manager_cannot_open_master_data_pages",
        CRUD + "test_angka_boleh_diketik_dengan_titik_ribuan", CRUD + "test_angka_yang_meragukan_ditolak"]
antre = Queue()


def pytest(folder, db, *opsi):
    r = subprocess.run([sys.executable, str(alat), str(asli), str(folder), "-o", "addopts=-q", "-x", *opsi, *TEST], capture_output=True,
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


with ThreadPoolExecutor(4) as pekerja:
    list(pekerja.map(siapkan, range(4)))
    semua = list(pekerja.map(coba, RUSAK))
    list(pekerja.map(lambda n: pytest(kerja / f"rusak{n}", f"kaffepos_gerbang_rusak{n}", "--create-db"), range(4)))  # menghapus database sementaranya
for nama, hasil in semua:
    print(f"{hasil:<12} {nama}")
print(f"{sum(h == 'tertangkap' for _, h in semua)} dari {len(RUSAK)} perusakan tertangkap")
```
