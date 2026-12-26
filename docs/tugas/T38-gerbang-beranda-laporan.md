# T38: Gerbang beranda dan laporan

- Kotak: C
- Fitur: Beranda dan laporan (Paket 5)
- Bergantung pada: T32, T33, T34, T35, T36, T37, T39, T40, T41, T42, T43
- Putaran: ketiga, khusus mendalami T42 dan T43. Putaran pertama diperbaiki di T39–T41, putaran kedua di T42 dan T43

## Tujuan

Memastikan susunan baru beranda, laporan, dan detail transaksi tidak mengubah angka dan hak akses, serta nyaman dipakai di HP. Putaran ini memeriksa ulang temuan putaran kedua. Semua perintah tetap dijalankan, tetapi pembacaan dan percobaan sendiri dibatasi pada perubahan T42 dan T43. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

## Wajib dibaca

- `docs/RENCANA-UI.md`: bagian 2 dan "Paket 5"
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- `docs/tugas/PAPAN.md`: bagian Catatan, temuan putaran pertama dan kedua
- Perubahan T42 dan T43: `git log -p --grep='^T4[23]:' -- backend`
- `backend/reports/queries.py`: `summary`, `by_hour`, dan `device_status`

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Semua percobaan dilakukan di folder sementara `gerbang-t38` di luar proyek. Setelah laporan selesai, hapus folder itu saja.

## Kontrak

Hanya 14 file di `backend/` yang boleh berubah sejak sebelum T32:

- `dashboard/templates/dashboard/_gaya.html`
- `reports/`: `queries.py`, `views.py`, dan di `templates/reports/`: `_filter.html`, `_per_jam.html` (baru), `audit.html`, `beranda.html`, `laporan.html`, `transaksi_detail.html`
- `tests/`: `test_dashboard_crud.py`, `test_dashboard_tampilan.py`, `test_reports_excel.py`, `test_reports_queries.py`, `test_reports_views.py`

`backend/.env` berisi sandi database. Isinya tidak boleh ditampilkan, disalin, atau ditulis di laporan.

## Langkah

1. Jalankan semua perintah di "Cara cek" berurutan, lalu bandingkan dengan hasil yang diharapkan.
2. Baca diff T42 dan T43 sampai habis. Untuk keseluruhan Paket 5, cukup hasil Blok 1: di `queries.py` hanya `by_hour` yang boleh berbeda, dan di `views.py` hanya `Beranda.get_context_data`. Pastikan T42 dan T43 tidak mengubah rumus, URL, atau syarat hak akses.
3. Lihat gambar di `gerbang-t38/gambar` (nama file: lebar layar, lalu nama halaman). Minimal: `beranda`, `beranda_miliar`, `beranda_ramai`, `laporan_miliar`, `laporan_shift`, `transaksi_detail`, `transaksi_void`, dan `member_minus` di 375 dan 1280, ditambah `diagram-320`, `diagram-1280`, `beranda` di 960 dan 1024, serta `beranda_miliar` dan `transaksi_detail` di 320 dan 768. Cari teks terpotong, elemen bertumpuk, label jam yang berdempetan, isian yang tidak sejajar, dan kolom angka yang tidak lurus.
4. Pastikan manager hanya melihat angka outlet miliknya di beranda, laporan, dan Excel: sebutkan test yang membuktikannya. Untuk tab Produk, Shift, dan Void & diskon, test itu ditambahkan di T42.
5. Coba juga data di luar contoh, khusus yang disentuh T42 dan T43: nama device dan outlet yang panjang, judul kolom angka di tabel lain (Per outlet, Produk, Shift, Kelola), diagram dengan mouse, keyboard, dan sentuhan bergantian, omzet miliaran, serta referensi pembayaran 1–60 karakter.
6. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah).
7. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi owner atau manager, dan apakah sudah ada sebelum T32. Tulis juga apakah tiga temuan dan tiga hal kecil putaran kedua sudah beres. Pisahkan pelanggaran "Kriteria selesai" dari saran.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Beranda di 375 × 812 tanpa peringatan | Omzet, tiga angka lain, dan diagram terlihat tanpa menggulir |
| Penjualan jam 8, 9, dan 11 | Jam 10 tampil kosong di diagram, dan bernilai 0 di Excel |
| Omzet miliaran dan 24 jam penjualan di layar 320 px | Tidak ada yang terpotong atau bertumpuk |
| Tanggal `dari` sesudah `sampai` (salah) | Pesan kesalahan, tanpa angka laporan |
| Selisih shift `-5.000` | Lurus dengan angka lain di kolomnya |
| Diskon dan void Rp125.000.000 di layar 320 px | Angkanya tetap di dalam kartu putih, halaman tetap 320 px |
| Penjualan 24 jam di laporan pada layar 960 px | Label jam berselang dan tidak berdempetan |
| Manager dengan satu outlet membuka beranda dan tab Shift | Tidak ada omzet, shift, atau HP outlet lain |
| Klik batang jam 20, lalu tunjuk jam 05 dengan mouse | Hanya angka jam 05 yang tampil |
| Referensi pembayaran 56 karakter di layar 320 px | Struk tidak perlu digeser |
| Manager membuka alamat Kelola langsung (salah) | Ditolak dengan 403 |

## Kriteria selesai

- [ ] Hanya 14 file di Kontrak yang berubah. `mobile/` dan `shared/` tidak tersentuh.
- [ ] Semua angka uang di beranda, laporan, transaksi, dan Excel sama dengan sebelum T32. Excel hanya bertambah baris jam kosong.
- [ ] Teks di 29 halaman lain sama dengan sebelum T32.
- [ ] Omzet di Excel sama dengan omzet di halaman laporan, dan sama dengan jumlah sheet `Harian`, `Outlet`, dan `Per jam`.
- [ ] Tidak ada halaman yang lebih lebar dari layarnya di 320, 360, 375, 768, 960, 1024, dan 1280 px, termasuk dengan diskon dan void ratusan juta.
- [ ] Angka ringkasan tidak keluar dari kartunya, label jam berjarak minimal 4 px, dan tabel di susunan dua kolom tidak perlu digeser mulai 960 px. Omzet belasan miliar tetap di dalam kartunya, dan struk tidak perlu digeser di ukuran mana pun.
- [ ] Beranda dan semua tab laporan manager hanya memuat outletnya, dan ada test yang gagal kalau batas itu rusak.
- [ ] Semua teks minimal 14 px dengan kontras minimal 4,5:1.
- [ ] Di 375 × 812 tanpa peringatan, keempat angka dan sumbu diagram ada di atas 812 px.
- [ ] Angka tiap jam terbaca saat batangnya difokus, dan muat di 320 px. Selalu hanya satu angka jam yang tampil: pilihan keyboard, atau batang yang ditunjuk mouse.
- [ ] Batang tumbuh sekali 300 ms, dan diam kalau gerak dikurangi.
- [ ] Angka minus lurus di kolomnya, dan manager ditolak di 26 alamat Kelola dengan test yang menjaganya.
- [ ] Menu tetap bisa dipakai dengan keyboard di empat ukuran layar.
- [ ] Kedelapan belas perusakan tertangkap test.
- [ ] Suite penuh server lulus.

## Cara cek

Jalankan dari folder utama proyek, satu blok demi satu blok. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu. Butuh Node 22 ke atas, Chrome atau Edge, dan internet untuk memuat Pico.

Blok 1, lingkup perubahan:

```bash
AWAL="$(git log --format=%H --grep='^T32:' | tail -1)^"; git diff --stat "$AWAL" HEAD -- mobile backend shared
git diff "$AWAL" HEAD -- backend/reports/queries.py backend/reports/views.py | grep "^[-+] "
```

Blok 2, siapkan folder sementara. Skripnya diambil dari bagian "Skrip" di bawah:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t38"; AWAL="$(git log --format=%H --grep='^T32:' | tail -1)^"; AWAL="$(git rev-parse "$AWAL")"
mkdir -p "$KERJA/alat" && awk -v d="$KERJA/alat" '/^```[a-z]+ [a-z_]+[.](py|mjs)$/{f=d"/"$2;next} /^```$/{f=""} f{print > f}' docs/tugas/T38-gerbang-beranda-laporan.md
for n in lama baru; do git clone -q . "$KERJA/$n" && cp "$KERJA/alat/test_halaman.py" "$KERJA/$n/backend/tests/"; done; git -C "$KERJA/lama" checkout -q "$AWAL"
ls "$KERJA/alat"
```

Blok 3, bandingkan isi halaman dan ukur tampilannya:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t38"; PY="$PWD/backend/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
for n in lama baru; do HASIL="$KERJA/hasil/$n" "$PY" "$KERJA/alat/jalankan.py" backend "$KERJA/$n/backend" tests/test_halaman.py | tail -1; done
"$PY" "$KERJA/alat/banding.py" "$KERJA/hasil/lama" "$KERJA/hasil/baru"
node "$KERJA/alat/ukur.mjs" "$KERJA/hasil/baru" "$KERJA/gambar"
```

Blok 4, rusak kode di salinan:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t38"; PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe "$KERJA/alat/rusak.py" backend "$KERJA/baru/backend"
```

Blok 5, suite penuh:

```bash
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan:

- Blok 1: 14 file, semuanya di `backend/`; lalu hanya baris di `by_hour` dan `Beranda.get_context_data`.
- Blok 2: lima nama file skrip.
- Blok 3: dua kali `1 passed`; `Excel: 12 sheet, 0 beda, jam kosong yang ditambahkan: ['(10, 0, 0)']`; `49 halaman dibandingkan (20 hanya angka uangnya), 0 beda`; tujuh baris `49 halaman, 0 salah`; keempat `angka` dan `sumbu_jam` di bawah 812; `gerak no-preference: tumbuh 0.3s 1 kali` dan `gerak reduce: diam`; dua baris `diagram` berakhiran `muat true`; `klik jam 20 lalu tunjuk jam 05: 05:00 · 1 transaksi · Rp61.000.000 | batang menyala 1`; `lalu tombol Tab, mouse tetap di jam 05: 21:00 · 1 transaksi · Rp77.000.000 | batang menyala 1`; untuk 320, 375, 960, dan 1280 px, semua nilai menu `true` dan garis fokus `3px`.
- Blok 4: delapan belas baris `tertangkap`, lalu `0 lolos`.
- Blok 5: `268 passed`, lalu tidak ada file selain yang di `docs/tugas/`.

## Skrip

**`jalankan.py`**: menjalankan pytest di salinan. `.env` hanya dibaca ke memori, tidak pernah disalin.

```python jalankan.py
"""jalankan.py <backend proyek> <backend yang diuji> <argumen pytest…>. Koneksi database dimuat ke memori proses ini saja, tidak disalin."""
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
import pytest  # noqa: E402

sys.exit(pytest.main(["-c", "pytest.ini", "-p", "no:cacheprovider", *argumen]))
```

**`test_halaman.py`**: menyimpan 49 halaman dashboard sebagai HTML dengan data contoh yang panjang, dan memastikan Excel sama dengan laporannya.

```python test_halaman.py
"""Simpan semua halaman dashboard sebagai file HTML, dan isi Excel sebagai JSON. Datanya sengaja panjang. Folder hasil: env HASIL."""
import io, json, os
from datetime import timedelta
from pathlib import Path

from PIL import Image
from django.utils import timezone
from openpyxl import load_workbook

from catalog.models import Category, ModifierGroup, ModifierOption, Product
from core.audit import record
from core.models import AuditLog, Device, Outlet, User
from loyalty.models import Member, StampLedger, StampRule
from sales.models import Payment, Sale, Shift
from tests.factories import make_sale, make_shift, make_staff

HASIL = Path(os.environ["HASIL"])


def simpan(nama, r):
    assert r.status_code == 200, (nama, r.status_code)
    HASIL.mkdir(parents=True, exist_ok=True)
    (HASIL / f"{nama}.html").write_bytes(r.content)


def test_render(client, owner_client, tctx, owner):
    kini = timezone.now(); hari = timezone.localdate()
    foto = io.BytesIO(); Image.new("RGB", (480, 300), "#6f4e37").save(foto, "PNG"); foto = foto.getvalue()
    tctx.logo = foto; tctx.save()
    out = Outlet.objects.create(code="GRB01", name="Gerobak Sudirman Stasiun MRT Dukuh Atas Pintu Selatan")
    kmg = Outlet.objects.create(code="KMG", name="Kemang", type="OUTLET")
    kat = Category.objects.create(name="Kopi Susu Kekinian dan Minuman Dingin")
    for n, (nama, harga) in enumerate([("Es Kopi Susu Gula Aren Spesial Arunika", 18000), ("Americano", 15000), ("Biji Kopi 1 kg", 1250000)]):
        p = Product.objects.create(category=kat, name=nama, price=harga, sort=n, earns_stamp=n == 0)
    p.photo = foto; p.save()
    grup = ModifierGroup.objects.create(name="Ukuran", required=True)
    opsi = ModifierOption.objects.create(group=grup, name="Besar", price_delta=5000)
    StampRule.objects.create(version=1).reward_products.set([p])
    andi, budi = make_staff(tctx, out, "Andi"), make_staff(tctx, kmg, "Budi Santoso Wijayakusuma")
    sales = []
    for o, st in ((out, andi), (kmg, budi)):
        sh = make_shift(o, st, day=hari, counted=95000, expected=100000)
        for jam, total in ((8, 36000), (9, 1250000), (11, 54000)):
            sales.append(make_sale(sh, total, hour=jam, method="QRIS" if jam == 9 else "CASH", items=(("Es Kopi Susu Gula Aren Spesial Arunika", kat.name, 2),), modifier=("Ukuran", "Besar", 5000), discount=2000))
        sales.append(make_sale(sh, 18000, voided=True))
    make_shift(kmg, budi, day=hari, closed=False)
    Sale.objects.filter(pk=sales[0].pk).update(created_at=kini)
    d = Device.objects.first(); Device.objects.filter(pk=d.pk).update(name="HP Gerobak Tanjungpriok", activated_at=kini, last_sync_at=kini - timedelta(hours=30), pending_count=3, app_version="1.0.0")
    baru = Device.objects.create(outlet=out, name="HP Kasir Cadangan Gerobak Sudirman"); baru.issue_activation_code()
    cabut = Device.objects.create(outlet=out, name="HP hilang"); Device.objects.filter(pk=cabut.pk).update(activated_at=kini, revoked_at=kini)
    m = Member.objects.create(code="AB12CD34", phone="+6281234567890", username="pelangganpalingsetiasekali123", stamp_balance=-3, is_blocked=True, consent_at=kini, consent_version="2026-12", card_activated_at=kini)
    for n in range(60):
        Member.objects.create(code=f"M{n:07d}", phone=f"+62812000{n:05d}", username=f"member{n}", stamp_balance=n, consent_at=kini, consent_version="2026-12")
    StampLedger.objects.create(member=m, kind="ADJUST", qty=-3, reason="Koreksi karena salah hitung waktu ramai", actor=owner, at=kini, business_date=hari, ref="uji:1")
    record(AuditLog.Action.UPDATE, p, "Es Kopi Susu Gula Aren Spesial Arunika — Harga: 18.000 → 20.000, Aktif: Ya → Tidak", actor=owner)
    c = owner_client
    sale_lunas, sale_void = sales[1], sales[3]; Payment.objects.filter(sale=sale_lunas).update(reference="QRISTANPASPASI" * 4)
    for nama, url in {
        "beranda": "/", "transaksi": "/transaksi/", "transaksi_detail": f"/transaksi/{sale_lunas.pk}/", "transaksi_void": f"/transaksi/{sale_void.pk}/",
        "laporan": "/laporan/", "laporan_produk": "/laporan/produk/", "laporan_shift": "/laporan/shift/", "laporan_void": "/laporan/void-diskon/", "audit": "/audit/",
        "usaha": "/usaha/", "outlet_list": "/outlet/", "outlet_ubah": f"/outlet/{out.pk}/", "kategori_list": "/kategori/", "kategori_ubah": f"/kategori/{kat.pk}/",
        "produk_list": "/produk/", "produk_ubah": f"/produk/{p.pk}/", "modifier_list": "/modifier/", "modifier_ubah": f"/modifier/{grup.pk}/", "opsi_list": "/opsi/", "opsi_ubah": f"/opsi/{opsi.pk}/",
        "staf_list": "/staf/", "staf_ubah": f"/staf/{andi.pk}/", "device_list": "/device/", "device_baru": "/device/baru/", "device_kode": f"/device/{baru.pk}/", "device_aktif": f"/device/{d.pk}/", "device_dicabut": f"/device/{cabut.pk}/",
        "member_list": "/member/", "member_minus": "/member/?minus=1", "member_detail": f"/member/{m.pk}/", "stamp": "/stamp/"}.items():
        simpan(nama, c.get(url))
    # Excel harus sama dengan halaman laporannya
    wb = load_workbook(io.BytesIO(c.get("/laporan/excel/").content))
    omzet = dict(wb["Ringkasan"].iter_rows(min_row=2, max_col=2, values_only=True))["Omzet"]
    for sheet in ("Harian", "Outlet", "Per jam"):
        assert sum(b[2] for b in wb[sheet].iter_rows(min_row=2, values_only=True)) == omzet == c.get("/laporan/").context["s"]["omzet"]
    (HASIL / "excel.json").write_text(json.dumps({ws.title: sorted(str(b) for b in ws.values) for ws in wb}, ensure_ascii=False), encoding="utf-8")
    simpan("member_kartu", c.post(f"/member/{m.pk}/", {"card": 1}))
    simpan("produk_salah", c.post("/produk/baru/", {"name": ""}))
    simpan("staf_salah", c.post("/staf/baru/", {"display_name": "", "pin": "12ab", "role": "OWNER"}))
    r = c.post(f"/member/{m.pk}/", {"qty": 5, "reason": "salah hitung", "adjust": 1}, follow=True); simpan("pesan", r)
    mgr = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx, role=User.Role.MANAGER, display_name="Manager Kemang"); mgr.outlets.add(kmg)
    c.force_login(mgr); simpan("manager", c.get("/")); c.logout()
    # Beranda dalam keadaan lain: tanpa peringatan, jualan 24 jam dengan omzet miliaran, dan belum ada penjualan
    c.force_login(owner)
    Device.objects.update(last_sync_at=kini, pending_count=0); Shift.objects.update(closed_at=kini)
    simpan("beranda_tenang", c.get("/"))
    for jam in range(24):
        make_sale(sh, 1_000 if jam == 3 else 56_000_000 + jam * 1_000_000, hour=jam)
    simpan("beranda_ramai", c.get("/")); simpan("laporan_ramai", c.get("/laporan/"))
    for n, (diskon, batal) in enumerate(((150_000, 150_000), (1_250_000, 1_250_000), (125_000_000, 125_000_000))):
        make_sale(sh, 36_000, discount=diskon); make_sale(sh, batal, voided=True); simpan(f"laporan_diskon{n}", c.get("/laporan/"))
    make_sale(sh, 11_000_000_000); simpan("beranda_miliar", c.get("/")); simpan("laporan_miliar", c.get("/laporan/"))
    simpan("laporan_kemarin", c.get(f"/laporan/?dari={hari - timedelta(1)}&sampai={hari - timedelta(1)}"))
    simpan("laporan_salah", c.get("/laporan/?dari=2026-11-21&sampai=2026-11-01"))
    Sale.objects.update(business_date=hari - timedelta(3)); simpan("beranda_kosong", c.get("/")); c.logout()
    simpan("login", c.get("/login/")); simpan("login_salah", c.post("/login/", {"username": "owner", "password": "salah"}))
```

**`banding.py`**: membandingkan halaman dan Excel lama dengan yang baru.

```python banding.py
"""banding.py <hasil lama> <hasil baru>. Halaman di luar Paket 5 teksnya harus sama; di halaman Paket 5 semua angka uangnya harus sama. Excel hanya boleh bertambah jam kosong."""
import json
import re
import sys
from pathlib import Path

BERUBAH = ("beranda", "laporan", "manager", "transaksi")  # awalan nama halaman yang teksnya memang berubah


def baris(berkas):
    isi = berkas.read_text(encoding="utf-8").split('<main class="container">')[1].split("</main>")[0]
    isi = re.sub(r"<svg.*?</svg>", "", isi, flags=re.S)
    hasil = []
    for potong in re.split(r"</?tr\b[^>]*>", isi):
        teks = re.sub(r"(?<=\d)\.(?=\d{3})", "", re.sub(r"<[^>]+>", " | ", potong))  # 18.000 dan 18000 dianggap sama
        teks = re.sub(r"\d\d:\d\d|\b[A-Z0-9]{8}\b|-[0-9a-f]{6}\b", "#", teks)  # jam, kode, dan username acak
        hasil.append(" ".join(k for k in teks.split() if k != "|"))
    return sorted(hasil)  # baris dengan jam yang sama urutannya memang acak


def uang(berkas):
    return {a for a in re.findall(r"(?<![\d/])(?<!T-)\d{4,}", " ".join(baris(berkas))) if a != "2026"}


lama, baru = map(Path, sys.argv[1:])
nama = sorted(p.name for p in lama.glob("*.html"))
assert nama and nama == sorted(p.name for p in baru.glob("*.html"))
beda = cek_uang = 0
for n in nama:
    if n.startswith(BERUBAH):
        a, b = uang(lama / n), uang(baru / n)
        cek_uang += 1
    else:
        a, b = baris(lama / n), baris(baru / n)
    if a != b:
        beda += 1
        print("BEDA", n, "| lama:", [x[:90] for x in a if x not in b][:3], "| baru:", [x[:90] for x in b if x not in a][:3])
a, b = (json.loads(re.sub(r"(datetime\(\d+, \d+, \d+)[^)]*", r"\1", (x / "excel.json").read_text(encoding="utf-8"))) for x in (lama, baru))
kosong = [x for x in b["Per jam"] if x.endswith(", 0, 0)")]
b["Per jam"] = [x for x in b["Per jam"] if x not in kosong]
print(f"Excel: {len(a)} sheet, {sum(a[k] != b.get(k) for k in a) + len(b.keys() - a.keys())} beda, jam kosong yang ditambahkan: {kosong}")
print(f"{len(nama)} halaman dibandingkan ({cek_uang} hanya angka uangnya), {beda} beda")
```

**`ukur.mjs`**: mengukur tiap halaman di Chrome atau Edge pada 7 ukuran layar, lalu mencoba diagram dan menu.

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
    if (gambar && (lebar === 375 || lebar === 1280 || /ramai|diskon2|^beranda$|miliar|transaksi_detail/.test(nama))) await foto(`${lebar}-${nama}`);
  }
  console.log(`${lebar} px: ${semua.length} halaman, ${salah} salah`);
}

// 2. Beranda di HP tanpa peringatan: omzet, tiga angka lain, dan awal diagram terlihat tanpa menggulir
await buka("beranda_tenang", 375, 812);
console.log("beranda 375x812:", JSON.stringify(await js(`(() => { const y = (s) => [...document.querySelectorAll(s)].map((e) => Math.round(e.getBoundingClientRect().bottom)); return { angka: y(".ringkas dd"), sumbu_jam: y(".per-jam")[0] }; })()`)));

for (const nilai of ["no-preference", "reduce"]) {
  await kirim("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: nilai }] });
  await buka("beranda_tenang", 375, 812);
  console.log(`gerak ${nilai}:`, await js(`(({ animationName: n, animationDuration: d, animationIterationCount: k }) => n === "none" ? "diam" : n + " " + d + " " + k + " kali")(getComputedStyle(document.querySelector(".batang")))`));
}
await kirim("Emulation.setEmulatedMedia", { features: [] });

// 3. Angka tiap jam terbaca saat batangnya difokus
for (const lebar of [320, 1280]) {
  await buka("beranda_ramai", lebar, 800);
  await js(`document.querySelector(".per-jam li:nth-child(4)").focus()`); await tunggu(200);
  console.log(`diagram ${lebar}:`, await js(`(() => { const n = [...document.querySelectorAll(".nilai")].filter((e) => getComputedStyle(e).opacity === "1"); return n.map((e) => e.textContent).join() + " | muat " + (n[0].scrollWidth <= n[0].clientWidth); })()`));
  await foto(`diagram-${lebar}`);
}

// Dengan mouse: klik satu batang lalu tunjuk batang lain, hanya angka batang yang ditunjuk yang tampil
await buka("beranda_ramai", 1280, 800);
const pusat = (n) => js(`(() => { const r = document.querySelector(".per-jam li:nth-child(${n})").getBoundingClientRect(); return [r.x + r.width / 2, r.y + 100]; })()`);
let [x, y] = await pusat(21); for (const type of ["mousePressed", "mouseReleased"]) await kirim("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 });
[x, y] = await pusat(6); await kirim("Input.dispatchMouseEvent", { type: "mouseMoved", x, y }); await tunggu(200);
const tampil = `[...document.querySelectorAll(".per-jam li")].filter((e) => getComputedStyle(e.querySelector(".nilai")).opacity === "1").map((e) => e.querySelector(".nilai").textContent).join(" & ") + " | batang menyala " + [...document.querySelectorAll(".batang")].filter((e) => getComputedStyle(e).opacity === "1").length`;
console.log("klik jam 20 lalu tunjuk jam 05:", await js(tampil));
for (const type of ["keyDown", "keyUp"]) await kirim("Input.dispatchKeyEvent", { type, key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 });
await tunggu(200); console.log("lalu tombol Tab, mouse tetap di jam 05:", await js(tampil));

// 4. Menu dengan keyboard
const fokus = () => js(`(() => { const e = document.activeElement; return e.tagName + ":" + e.textContent.trim().slice(0, 12); })()`);
for (const [lebar, tinggi, sel] of [[320, 640, ".sempit"], [375, 812, ".sempit"], [960, 700, ".lebar details"], [1280, 800, ".lebar details"]]) {
  await buka("beranda", lebar, tinggi);
  const jejak = [];
  for (let i = 0; i < 4 && !(await fokus()).startsWith("SUMMARY"); i++) { await tombol("Tab", 9); jejak.push(await fokus()); }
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
  if (lebar >= 960) console.log(`gulir ${lebar}: header menempel ${await js(`(scrollTo(0, 300), scrollY > 0 && document.querySelector("header").getBoundingClientRect().top === 0)`)}`);
}
await kirim("Browser.close"); await tunggu(500);
try { rmSync(profil, { recursive: true, force: true, maxRetries: 5 }); } catch {}
process.exit(0);
```

**`rusak.py`**: merusak kode di salinan satu per satu dan memastikan test menangkapnya.

```python rusak.py
"""rusak.py <backend proyek> <backend salinan>. Merusak kode di salinan satu per satu; tiap perusakan harus membuat test gagal."""
import subprocess
import sys
from pathlib import Path

asli, uji = map(Path, sys.argv[1:])
R = "reports/templates/reports/"
TAMPILAN, CRUD, LAPORAN = "tests/test_dashboard_tampilan.py", "tests/test_dashboard_crud.py", "tests/test_reports_views.py"
SEMUA = "list(type(outlets[0]).objects.all())"  # semua outlet, bukan hanya milik manager
lolos = 0
for berkas, lama, baru, test, pilih in [
    ("dashboard/crud.py", "class Edit(OwnerRequired):", "class Edit:", CRUD, "manager_cannot and outlet"),
    ("dashboard/views.py", "class DeviceList(OwnerRequired, ", "class DeviceList(", CRUD, "manager_cannot and device"),
    ("dashboard/views.py", "class DeviceCreate(OwnerRequired, ", "class DeviceCreate(", CRUD, "manager_cannot and device"),
    ("dashboard/views.py", "class DeviceDetail(OwnerRequired, ", "class DeviceDetail(", CRUD, "manager_cannot and device"),
    ("dashboard/views.py", "class BusinessUpdate(OwnerRequired, ", "class BusinessUpdate(", CRUD, "manager_cannot and usaha"),
    ("reports/queries.py", "for jam in range(min(ada), max(ada) + 1)]", "for jam in ada]", "tests/test_reports_queries.py", "jam_kosong"),
    (R + "_per_jam.html", "{{ r.transaksi }} transaksi", "", TAMPILAN, "diagram"),
    ("reports/views.py", 'if d["telat"]]', "]", TAMPILAN, "peringatan"),
    ("reports/views.py", "q.sales_today(outlets)", f"q.sales_today({SEMUA})", LAPORAN, "beranda_manager"),
    ("reports/views.py", "q.device_status(ids)", f"q.device_status([o.pk for o in {SEMUA}])", LAPORAN, "beranda_manager"),
    ("reports/views.py", "q.stale_shifts(ids)", f"q.stale_shifts([o.pk for o in {SEMUA}])", LAPORAN, "beranda_manager"),
    ("reports/views.py", "q.shifts_between(form.outlet_ids,", "q.shifts_between(list(type(form.allowed[0]).objects.values_list('pk', flat=True)),", LAPORAN, "tab_laporan_manager"),
    (R + "beranda.html", "{{ s.omzet|rupiah }}", "{{ s.rata_rata|rupiah }}", TAMPILAN, "empat_angka"),
    (R + "beranda.html", "versi {{ d.versi }}", "", TAMPILAN, "versi_device"),
    (R + "beranda.html", "{% if shift_lama or hp_telat %}", "{% if True %}", TAMPILAN, "peringatan"),
    (R + "_filter.html", ' aria-current="true"', "", TAMPILAN, "pilihan_cepat"),
    (R + "laporan.html", "{{ s.void_nilai|rupiah }}", "{{ s.diskon|rupiah }}", TAMPILAN, "ringkasan"),
    (R + "transaksi_detail.html", "{{ i.line_total|rupiah }}", "{{ i.unit_price }}", TAMPILAN, "detail"),
]:
    semula = (uji / berkas).read_bytes()
    rusak = semula.replace(lama.encode(), baru.encode())
    assert rusak != semula, (berkas, lama)
    (uji / berkas).write_bytes(rusak)
    try:
        r = subprocess.run([sys.executable, Path(__file__).with_name("jalankan.py"), asli, uji, test, "-k", pilih],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    finally:
        (uji / berkas).write_bytes(semula)
    akhir = r.stdout.strip().splitlines()[-1]
    tertangkap = " failed" in akhir and "error" not in akhir
    lolos += not tertangkap
    print("tertangkap" if tertangkap else "LOLOS", "|", berkas.rsplit("/", 1)[-1], "|", lama, "|", akhir, flush=True)
print(f"{lolos} lolos")
```

## Berhenti jika

- Commit berawalan `T32:` tidak ditemukan di `git log`.
- Node, Chrome, atau Edge tidak ada, atau internet mati. Jangan melewati Blok 3.
- Ada temuan. Laporkan semuanya sekaligus, jangan diperbaiki.
