# T31: Gerbang fondasi dashboard

- Kotak: C
- Fitur: Fondasi dashboard (Paket 4)
- Bergantung pada: T26, T27, T28, T29, T30

## Tujuan

Memastikan tampilan baru dashboard tidak mengubah angka, isi halaman, dan hak akses, serta nyaman dipakai di HP. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

## Wajib dibaca

- `docs/RENCANA-UI.md`: bagian 2 dan "Paket 4"
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- Seluruh perubahan T26–T30: perintah pertama di "Cara cek", tanpa `--stat`
- `backend/dashboard/views.py`: `OwnerRequired`

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Semua percobaan dilakukan di folder sementara `gerbang-t31` di luar proyek. Setelah laporan selesai, hapus folder itu saja.

## Kontrak

Hanya 14 file di `backend/` yang boleh berubah sejak sebelum T26:

- `dashboard/`: `crud.py`, dan di `templates/dashboard/`: `_gaya.html` (baru), `_menu.html` (baru), `base.html`, `device_list.html`, `list.html`, `login.html`
- `reports/templates/reports/`: `beranda.html`, `laporan.html`, `transaksi.html`, `transaksi_detail.html`
- `loyalty/templates/loyalty/`: `member_detail.html`, `member_list.html`
- `tests/test_dashboard_tampilan.py` (baru)

`backend/.env` berisi sandi database. Isinya tidak boleh ditampilkan, disalin, atau ditulis di laporan.

## Langkah

1. Jalankan semua perintah di "Cara cek" berurutan, lalu bandingkan dengan hasil yang diharapkan.
2. Baca seluruh diff. Pastikan tidak ada query, rumus, URL, atau syarat hak akses yang berubah. Di `crud.py` hanya `import` dan `get_context_data` yang boleh berbeda.
3. Lihat gambar di `gerbang-t31/gambar` (nama file: lebar layar, lalu nama halaman). Minimal: `beranda`, `transaksi_detail`, `transaksi_void`, `laporan_shift`, `produk_list`, `device_list`, `device_kode`, `outlet_ubah`, `staf_salah`, `usaha`, `member_list`, `member_detail`, `stamp`, `login_salah`, dan `manager` di 375 dan 1280, ditambah keempat `keyboard-…`. Cari teks terpotong, elemen bertumpuk, kotak centang yang terpisah dari labelnya, dan kolom angka yang tidak lurus.
4. Pastikan manager tetap ditolak di semua halaman Kelola: sebutkan test yang membuktikannya, bukan hanya menunya yang hilang.
5. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah).
6. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi owner atau manager, dan apakah sudah ada sebelum T26.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Halaman Device di layar 375 px | Halaman tetap 375 px, tabelnya digulir di dalam |
| Tab lalu Enter di HP | Menu terbuka, Tab berikutnya masuk ke `Beranda` |
| Owner mengubah data kasir | Menu tetap menu owner |
| Manager membuka `/produk/` langsung (salah) | Ditolak |
| Owner membuka `/laporan/produk/` | Hanya `Laporan` yang ditandai aktif |
| Omzet beranda sebelum dan sesudah paket ini | Angka yang sama |

## Kriteria selesai

- [ ] Hanya 14 file di Kontrak yang berubah. `mobile/`, `shared/`, dan test lama tidak tersentuh.
- [ ] Teks di 37 halaman sama dengan sebelum T26, kecuali nama toko di dua halaman masuk.
- [ ] Tidak ada halaman yang lebih lebar dari layarnya di 320, 375, 768, 960, dan 1280 px.
- [ ] Semua teks minimal 14 px dengan kontras minimal 4,5:1.
- [ ] Tinggi menu saat tertutup paling besar 72 px di semua ukuran, dan di layar lebar menempel saat halaman digulir.
- [ ] Menu bisa dibuka, dijelajahi, dan ditutup dengan keyboard, dan fokusnya terlihat.
- [ ] Manager tidak melihat `Kelola`, dan tetap ditolak kalau membuka alamatnya langsung.
- [ ] Pico 2.1.1 termuat dengan `integrity`, dan tidak ada CSS, JavaScript, atau huruf dari alamat lain.
- [ ] Kesembilan perusakan tertangkap test.
- [ ] Suite penuh server lulus.

## Cara cek

Jalankan dari folder utama proyek, satu blok demi satu blok. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu. Butuh Node 22 ke atas, Chrome atau Edge, dan internet untuk memuat Pico.

Blok 1, lingkup perubahan:

```bash
AWAL="$(git log --format=%H --grep='^T26:' | tail -1)^"; git diff --stat "$AWAL" HEAD -- mobile backend shared
git diff --name-status "$AWAL" HEAD -- backend/tests mobile shared
grep -ohE "https?://[^\"' ]+" backend/dashboard/templates/dashboard/{base,_gaya,_menu,login}.html | sort -u
```

Blok 2, siapkan folder sementara. Skripnya diambil dari bagian "Skrip" di bawah:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t31"; AWAL="$(git log --format=%H --grep='^T26:' | tail -1)^"; AWAL="$(git rev-parse "$AWAL")"
mkdir -p "$KERJA/alat" && awk -v d="$KERJA/alat" '/^```[a-z]+ [a-z_]+[.](py|mjs)$/{f=d"/"$2;next} /^```$/{f=""} f{print > f}' docs/tugas/T31-gerbang-dashboard.md
for n in lama baru; do git clone -q . "$KERJA/$n" && cp "$KERJA/alat/test_halaman.py" "$KERJA/$n/backend/tests/"; done; git -C "$KERJA/lama" checkout -q "$AWAL"
ls "$KERJA/alat"
```

Blok 3, bandingkan isi halaman dan ukur tampilannya:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t31"; PY="$PWD/backend/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
for n in lama baru; do HASIL="$KERJA/hasil/$n" "$PY" "$KERJA/alat/jalankan.py" backend "$KERJA/$n/backend" tests/test_halaman.py | tail -1; done
"$PY" "$KERJA/alat/banding.py" "$KERJA/hasil/lama" "$KERJA/hasil/baru" | cut -c1-120
node "$KERJA/alat/ukur.mjs" "$KERJA/hasil/baru" "$KERJA/gambar"
```

Blok 4, rusak kode di salinan:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t31"; PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe "$KERJA/alat/rusak.py" backend "$KERJA/baru/backend"
```

Blok 5, suite penuh:

```bash
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan:

- Blok 1: 14 file, semuanya di `backend/`; lalu satu baris `A	backend/tests/test_dashboard_tampilan.py`; lalu satu alamat, `https://cdn.jsdelivr.net/npm/@picocss/pico@2.1.1/css/pico.blue.min.css`.
- Blok 2: lima nama file skrip.
- Blok 3: dua kali `1 passed`; `BEDA` hanya untuk `login.html` dan `login_salah.html`, lalu `37 halaman dibandingkan, 2 beda`; lima baris `37 halaman, 0 salah`; untuk 320, 375, 960, dan 1280 px, semua nilai `true` dan garis fokus `3px`.
- Blok 4: sembilan baris `tertangkap`, lalu `0 lolos`.
- Blok 5: `230 passed`, lalu tidak ada file selain yang di `docs/tugas/`.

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

**`test_halaman.py`**: menyimpan 37 halaman dashboard sebagai HTML, dengan data contoh yang panjang.

```python test_halaman.py
"""Simpan semua halaman dashboard sebagai file HTML. Datanya sengaja panjang. Folder hasil: env HASIL."""
import io, os
from datetime import timedelta
from pathlib import Path

from PIL import Image
from django.utils import timezone

from catalog.models import Category, ModifierGroup, ModifierOption, Product
from core.audit import record
from core.models import AuditLog, Device, Outlet, User
from loyalty.models import Member, StampLedger, StampRule
from sales.models import Sale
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
    d = Device.objects.first(); Device.objects.filter(pk=d.pk).update(activated_at=kini, last_sync_at=kini - timedelta(hours=30), pending_count=3, app_version="1.0.0")
    baru = Device.objects.create(outlet=out, name="HP Kasir Cadangan Gerobak Sudirman"); baru.issue_activation_code()
    cabut = Device.objects.create(outlet=out, name="HP hilang"); Device.objects.filter(pk=cabut.pk).update(activated_at=kini, revoked_at=kini)
    m = Member.objects.create(code="AB12CD34", phone="+6281234567890", username="pelangganpalingsetiasekali123", stamp_balance=-3, is_blocked=True, consent_at=kini, consent_version="2026-12", card_activated_at=kini)
    for n in range(60):
        Member.objects.create(code=f"M{n:07d}", phone=f"+62812000{n:05d}", username=f"member{n}", stamp_balance=n, consent_at=kini, consent_version="2026-12")
    StampLedger.objects.create(member=m, kind="ADJUST", qty=-3, reason="Koreksi karena salah hitung waktu ramai", actor=owner, at=kini, business_date=hari, ref="uji:1")
    record(AuditLog.Action.UPDATE, p, "Es Kopi Susu Gula Aren Spesial Arunika — Harga: 18.000 → 20.000, Aktif: Ya → Tidak", actor=owner)
    c = owner_client
    sale_lunas, sale_void = sales[1], sales[3]
    for nama, url in {
        "beranda": "/", "transaksi": "/transaksi/", "transaksi_detail": f"/transaksi/{sale_lunas.pk}/", "transaksi_void": f"/transaksi/{sale_void.pk}/",
        "laporan": "/laporan/", "laporan_produk": "/laporan/produk/", "laporan_shift": "/laporan/shift/", "laporan_void": "/laporan/void-diskon/", "audit": "/audit/",
        "usaha": "/usaha/", "outlet_list": "/outlet/", "outlet_ubah": f"/outlet/{out.pk}/", "kategori_list": "/kategori/", "kategori_ubah": f"/kategori/{kat.pk}/",
        "produk_list": "/produk/", "produk_ubah": f"/produk/{p.pk}/", "modifier_list": "/modifier/", "modifier_ubah": f"/modifier/{grup.pk}/", "opsi_list": "/opsi/", "opsi_ubah": f"/opsi/{opsi.pk}/",
        "staf_list": "/staf/", "staf_ubah": f"/staf/{andi.pk}/", "device_list": "/device/", "device_baru": "/device/baru/", "device_kode": f"/device/{baru.pk}/", "device_aktif": f"/device/{d.pk}/", "device_dicabut": f"/device/{cabut.pk}/",
        "member_list": "/member/", "member_detail": f"/member/{m.pk}/", "stamp": "/stamp/"}.items():
        simpan(nama, c.get(url))
    simpan("member_kartu", c.post(f"/member/{m.pk}/", {"card": 1}))
    simpan("produk_salah", c.post("/produk/baru/", {"name": ""}))
    simpan("staf_salah", c.post("/staf/baru/", {"display_name": "", "pin": "12ab", "role": "OWNER"}))
    r = c.post(f"/member/{m.pk}/", {"qty": 5, "reason": "salah hitung", "adjust": 1}, follow=True); simpan("pesan", r)
    mgr = User.objects.create_user(username="mgr", password="rahasia-123", tenant=tctx, role=User.Role.MANAGER, display_name="Manager Kemang"); mgr.outlets.add(kmg)
    c.force_login(mgr); simpan("manager", c.get("/")); c.logout()
    simpan("login", c.get("/login/")); simpan("login_salah", c.post("/login/", {"username": "owner", "password": "salah"}))
```

**`banding.py`**: membandingkan teks halaman lama dan baru.

```python banding.py
"""banding.py <hasil lama> <hasil baru>. Teks di isi halaman harus sama; hanya tampilannya yang boleh berubah."""
import re
import sys
from pathlib import Path


def baris(berkas):
    isi = berkas.read_text(encoding="utf-8").split('<main class="container">')[1].split("</main>")[0]
    isi = re.sub(r"<nav>\s*<ul><li><strong>Arunika Kaffe.*?</nav>", "", isi, count=1, flags=re.S)  # menu lama ada di dalam <main>
    isi = re.sub(r"<svg.*?</svg>", "", isi, flags=re.S)
    hasil = []
    for potong in re.split(r"</?tr\b[^>]*>", isi):
        teks = re.sub(r"(?<=\d)\.(?=\d{3})", "", re.sub(r"<[^>]+>", " | ", potong))  # 18.000 dan 18000 dianggap sama
        teks = re.sub(r"\d\d:\d\d|\b[A-Z0-9]{8}\b|-[0-9a-f]{6}\b", "#", teks)  # jam, kode, dan username acak
        hasil.append(" ".join(k for k in teks.split() if k != "|"))
    return sorted(hasil)  # baris dengan jam yang sama urutannya memang acak


lama, baru = map(Path, sys.argv[1:])
nama = sorted(p.name for p in lama.glob("*.html"))
assert nama and nama == sorted(p.name for p in baru.glob("*.html"))
beda = 0
for n in nama:
    a, b = baris(lama / n), baris(baru / n)
    if a != b:
        beda += 1
        print("BEDA", n, "| lama:", [x[:90] for x in a if x not in b][:3], "| baru:", [x[:90] for x in b if x not in a][:3])
print(f"{len(nama)} halaman dibandingkan, {beda} beda")
```

**`ukur.mjs`**: mengukur tiap halaman di Chrome atau Edge pada 5 ukuran layar, lalu mencoba menu dengan keyboard.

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
const foto = async (nama) => { if (gambar) { mkdirSync(gambar, { recursive: true }); writeFileSync(join(gambar, nama + ".png"), Buffer.from((await kirim("Page.captureScreenshot")).result.data, "base64")); } };
await kirim("Page.enable");

// 1. Lebar halaman, gaya, dan tinggi header
const semua = readdirSync(hasil).filter((f) => f.endsWith(".html") && !f.startsWith("_")).map((f) => f.slice(0, -5));
for (const [lebar, tinggi] of [[320, 640], [375, 812], [768, 1024], [960, 700], [1280, 800]]) {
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
      return { lebar: d.scrollWidth, pico, luar, kecil, pudar, header: h ? Math.round(h.getBoundingClientRect().height) : 0 }; })()`);
    if (r.lebar > lebar || !r.pico || r.luar || r.kecil || r.pudar.length || r.header > 72) { salah++; console.log(`SALAH ${lebar} ${nama}`, JSON.stringify(r)); }
    if (gambar && (lebar === 375 || lebar === 1280)) await foto(`${lebar}-${nama}`);
  }
  console.log(`${lebar} px: ${semua.length} halaman, ${salah} salah`);
}

// 2. Menu dengan keyboard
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
D, R, L = "dashboard/templates/dashboard/", "reports/templates/reports/", "loyalty/templates/loyalty/"
TAMPILAN = "tests/test_dashboard_tampilan.py"
lolos = 0
for berkas, lama, baru, test, pilih in [
    (D + "base.html", "pico@2.1.1", "pico@2", TAMPILAN, "pico"),
    (D + "_menu.html", "request.user.role", "user.role", TAMPILAN, "milik_owner"),
    (D + "_menu.html", '|cut:"_create"', "", TAMPILAN, "menandai"),
    (D + "_menu.html", '{% if request.user.role == "OWNER" %}', "{% if True %}", "tests/test_reports_views.py", "manager"),
    (D + "list.html", '<div class="overflow-auto">', "<div>", TAMPILAN, "daftar"),
    ("dashboard/crud.py", "isinstance(f, IntegerField)", "False", TAMPILAN, "daftar"),
    (R + "laporan.html", '<td class="angka">{{ r.fisik|rupiah }}', "<td>{{ r.fisik|rupiah }}", TAMPILAN, "laporan"),
    (R + "transaksi_detail.html", '<mark class="bahaya">', "<mark>", TAMPILAN, "transaksi"),
    (L + "member_detail.html", '<mark class="bahaya">', "<mark>", TAMPILAN, "member"),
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
    print("tertangkap" if tertangkap else "LOLOS", "|", berkas.rsplit("/", 1)[-1], "|", lama, "|", akhir)
print(f"{lolos} lolos")
```

## Berhenti jika

- Commit berawalan `T26:` tidak ditemukan di `git log`.
- Node, Chrome, atau Edge tidak ada, atau internet mati. Jangan melewati Blok 3.
- Ada temuan. Laporkan semuanya sekaligus, jangan diperbaiki.
