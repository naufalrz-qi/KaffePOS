# T48: Gerbang kartu member

- Kotak: C
- Fitur: Kartu member (Paket 6)
- Bergantung pada: T44, T45, T46, T47

## Tujuan

Memastikan kartu member terbaca, tampil utuh saat offline, dan tidak berubah isinya sebelum dibagikan ke pelanggan. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

## Wajib dibaca

- `docs/RENCANA-UI.md`: bagian 2 dan "Paket 6"
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- Seluruh perubahan T44–T47: perintah pertama di "Cara cek", tanpa `--stat`
- `backend/card/views.py`, `backend/card/templates/card/sw.js`, dan `backend/tests/test_card.py`

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Semua percobaan dilakukan di folder sementara `gerbang-t48` di luar proyek. Setelah laporan selesai, hapus folder itu saja.

## Kontrak

Hanya 6 file yang boleh berubah sejak sebelum T44:

- `backend/card/templates/card/`: `base.html`, `kartu.html`, `riwayat.html`
- `backend/card/views.py`
- `backend/tests/`: `test_card.py`, `test_reports_views.py`

`_privasi.html`, `aktivasi.html`, `sw.js`, dan `backend/loyalty/terms.py` tidak boleh berubah.

`backend/.env` berisi sandi database. Isinya tidak boleh ditampilkan, disalin, atau ditulis di laporan.

## Langkah

1. Jalankan semua perintah di "Cara cek" berurutan, lalu bandingkan dengan hasil yang diharapkan.
2. Baca seluruh diff. Di `views.py` hanya `_ink`, `card`, dan `manifest` yang boleh berbeda. Pastikan pemeriksaan kunci, persetujuan, penghapusan data, dan cookie tidak berubah.
3. Lihat gambar di `gerbang-t48/gambar` (nama file: lebar layar, lalu nama halaman). Minimal di 320 dan 375: `kartu_0`, `kartu_5`, `kartu_hadiah`, `kartu_baru`, `kartu_panjang`, `kartu_katapanjang`, `kartu_logo`, `kartu_per50`, `kartu_minus`, `kartu_blokir`, `warna_oranye`, `warna_putih`, `riwayat`, `aktivasi`, `hapus`, `pesan_mati`, dan `privasi`, ditambah `375-offline` dan `kartu_5` di 1280. Cari teks terpotong, elemen bertumpuk, dan tulisan yang sulit dibaca.
4. Coba juga data di luar contoh: logo tinggi dan logo lebar, username satu huruf, 10 pilihan menu gratis, kontak berisi alamat web panjang, dan aturan 1 sampai 50 stamp.
5. Pastikan data pribadi tidak bocor: no HP tidak ada di halaman mana pun, dan kartu orang lain tidak bisa dibuka dengan kunci yang diubah. Sebutkan test yang membuktikannya.
6. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah).
7. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi pelanggan, dan apakah sudah ada sebelum T44. Pisahkan pelanggaran "Kriteria selesai" dari saran.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Kartu dengan 5 dari 10 stamp di 375 × 667 | QR dan semua stamp terlihat tanpa menggulir |
| Warna usaha `#f97316` | Tulisan hitam, kontras minimal 4,5:1 |
| Aturan 50 stamp, 49 terisi | Gerak selesai paling lama 400 ms |
| Kartu dibuka sekali, lalu server mati | Kartu yang sama tampil utuh, termasuk QR dan stamp |
| Kunci kartu palsu (salah) | Status 410, tanpa data member |

## Kriteria selesai

- [ ] Hanya 6 file di Kontrak yang berubah. `mobile/` dan `shared/` tidak tersentuh.
- [ ] Teks, alamat, isian form, QR, dan jumlah stamp di 36 halaman sama dengan sebelum T44. Bedanya hanya letak satu kalimat.
- [ ] Teks privasi, persetujuan, dan `VERSION` tidak berubah.
- [ ] Tidak ada halaman yang lebih lebar dari layarnya di 320, 360, 375, 390, 430, 768, dan 1280 px.
- [ ] QR tidak lebih kecil dari sebelum T44 di semua ukuran, dan paling lebar 260 px.
- [ ] Semua teks minimal 14 px dengan kontras minimal 4,5:1, di delapan warna usaha contoh.
- [ ] Tombol, tautan, dan judul petunjuk setinggi minimal 48 px.
- [ ] Petunjuk pasang terbuka hanya setelah aktivasi, dan hilang saat dibuka dari layar utama. Larangan membagikan alamat selalu terlihat.
- [ ] Stamp muncul sekali, selesai paling lama 400 ms, dan diam kalau gerak dikurangi.
- [ ] Kartu tampil sama persis saat server mati.
- [ ] Kedua belas perusakan tertangkap test.
- [ ] Suite penuh server lulus.

## Cara cek

Jalankan dari folder utama proyek, satu blok demi satu blok. Test backend tidak boleh dijalankan dua kali bersamaan, karena database test-nya satu. Butuh Node 22 ke atas dan Chrome atau Edge.

Blok 1, lingkup perubahan:

```bash
AWAL="$(git log --format=%H --grep='^T44:' | tail -1)^"; git diff --stat "$AWAL" HEAD -- mobile backend shared
git diff "$AWAL" HEAD -- backend/card/views.py | grep "^[-+] "
```

Blok 2, siapkan folder sementara. Skripnya diambil dari bagian "Skrip" di bawah:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t48"; AWAL="$(git log --format=%H --grep='^T44:' | tail -1)^"; AWAL="$(git rev-parse "$AWAL")"
mkdir -p "$KERJA/alat" && awk -v d="$KERJA/alat" '/^```[a-z]+ [a-z_]+[.](py|mjs)$/{f=d"/"$2;next} /^```$/{f=""} f{print > f}' docs/tugas/T48-gerbang-kartu-member.md
for n in lama baru; do git clone -q . "$KERJA/$n" && cp "$KERJA/alat/test_halaman_kartu.py" "$KERJA/$n/backend/tests/"; done; git -C "$KERJA/lama" checkout -q "$AWAL"
ls "$KERJA/alat"
```

Blok 3, bandingkan isi halaman dan ukur tampilannya:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t48"; PY="$PWD/backend/.venv/Scripts/python.exe"; export PYTHONIOENCODING=utf-8
for n in lama baru; do HASIL="$KERJA/hasil/$n" "$PY" "$KERJA/alat/jalankan.py" backend "$KERJA/$n/backend" tests/test_halaman_kartu.py | tail -1; done
"$PY" "$KERJA/alat/banding_kartu.py" "$KERJA/hasil/lama" "$KERJA/hasil/baru"
node "$KERJA/alat/ukur_kartu.mjs" "$KERJA/hasil/lama" "$KERJA/hasil/baru" "$KERJA/gambar"
```

Blok 4, rusak kode di salinan:

```bash
KERJA="$(cygpath -m "${TMPDIR:-/tmp}")/gerbang-t48"; PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe "$KERJA/alat/rusak_kartu.py" backend "$KERJA/baru/backend"
```

Blok 5, suite penuh:

```bash
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan:

- Blok 1: 6 file, semuanya di `backend/`; lalu hanya baris di `_ink`, `card`, dan `manifest`.
- Blok 2: lima nama file skrip.
- Blok 3: dua kali `1 passed`; `36 halaman dibandingkan, 0 beda`; tujuh baris `36 halaman, 0 salah` dengan QR `228 -> 232` di 320 px dan `260 -> 260` di ukuran lain; `kartu_5 375x667` dengan `qr_sampai` dan `stamp_sampai` di bawah 667 dan `petunjuk_terbuka` `false`; `kartu_baru, petunjuk terbuka: true`; `dari layar utama (1 aturan): petunjuk none, larangan membagikan alamat terlihat`; dua baris `gerak no-preference` yang selesai paling lama 400 ms dan `1 kali`; dua baris `gerak reduce` berisi `diam`; `server mati: kartu tampil sama persis`.
- Blok 4: dua belas baris `tertangkap`, lalu `0 lolos`.
- Blok 5: `281 passed`, lalu tidak ada file selain yang di `docs/tugas/`.

Di luar jangkauan kartu ini: ikon layar utama di iPhone dan Android asli (PRD C-07), dan pemeriksaan hukum teks privasi (PRD Q8). Tulis keduanya sebagai belum diperiksa.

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

**`test_halaman_kartu.py`**: menyimpan 36 halaman kartu member dalam berbagai keadaan.

```python test_halaman_kartu.py
"""Menyimpan halaman kartu member dalam banyak keadaan ke folder $HASIL. Dijalankan di salinan, tidak pernah masuk proyek."""
import io
import os
import re
from datetime import timedelta
from pathlib import Path

from django.test import Client
from django.utils import timezone
from PIL import Image

from catalog.models import Category, Product
from core.models import Outlet, Tenant
from loyalty import members
from loyalty.models import CardActivation, Member, StampLedger, StampRule
from loyalty.stamps import post

H, HOST = Path(os.environ["HASIL"]), "card.localhost"


def test_halaman(tctx, settings):
    settings.CARD_HOST, settings.ALLOWED_HOSTS = HOST, [HOST]
    H.mkdir(parents=True, exist_ok=True)
    web = lambda: Client(headers={"host": HOST})
    c, kini = web(), timezone.now()
    kategori = Category.objects.create(name="Kopi")
    produk = [Product.objects.create(category=kategori, name=n, price=1) for n in ("Es Kopi Susu Gula Aren Spesial Arunika", "Kopi Tubruk", "Matcha Latte")]
    members.register(phone="+6281234567890", username="budikopi", at=kini, consent_version="kasir-1", token="t" * 43)
    m = Member.objects.get()

    def simpan(nama, respons):
        assert respons.status_code in (200, 404, 410), (nama, respons.status_code)
        s = respons.content.decode().replace(m.code, "KODE1234"[:len(m.code)])
        (H / f"{nama}.html").write_bytes(re.sub(r"Diperbarui [^.]+ WIB", "Diperbarui 1 Jan, 00:00 WIB", s).encode())

    simpan("pesan_belum", c.get("/")); simpan("pesan_proses", c.get("/a/belum-sync")); simpan("aktivasi", c.get("/a/" + "t" * 43))
    url = c.post("/a/" + "t" * 43, {"setuju": 1})["Location"]
    simpan("pesan_terpakai", web().get("/a/" + "t" * 43))
    kartu = lambda nama, **isi: (Member.objects.filter(pk=m.pk).update(**isi) if isi else None, simpan(nama, c.get(url)))
    kartu("kartu_tanpa_aturan"); simpan("riwayat_kosong", c.get(url + "riwayat/")); simpan("hapus_0", c.get(url + "hapus/")); simpan("privasi", c.get("/privasi/"))
    aturan = StampRule.objects.create(version=1, stamps_per_reward=10, expiry_months=6); aturan.reward_products.set(produk)
    kartu("kartu_baru")
    lama = kini - timedelta(days=3)
    post(m, StampLedger.Kind.ADJUST, 13); kartu("kartu_hadiah", card_activated_at=lama)
    out = Outlet.objects.create(code="GRB", name="Gerobak Sudirman Stasiun MRT Dukuh Atas Pintu Selatan")
    for jenis, n in ((StampLedger.Kind.EARN, 3), (StampLedger.Kind.REDEEM, -10), (StampLedger.Kind.REVERSE_EARN, -1)): post(m, jenis, n, outlet=out)
    simpan("riwayat", c.get(url + "riwayat/")); simpan("hapus", c.get(url + "hapus/"))
    for n in (0, 1, 5, 9): kartu(f"kartu_{n}", stamp_balance=n)
    kartu("kartu_minus", stamp_balance=-2); kartu("kartu_blokir", stamp_balance=4, is_blocked=True); Member.objects.update(is_blocked=False)
    for n, isi in ((1, 3), (7, 6), (50, 149)): StampRule.objects.update(stamps_per_reward=n); kartu(f"kartu_per{n}", stamp_balance=isi)
    StampRule.objects.update(stamps_per_reward=10)
    for nama, warna in (("oranye", "#f97316"), ("biru", "#0ea5e9"), ("hijau", "#16a34a"), ("merah", "#e11d48"), ("kuning", "#ffee00"), ("abu", "#767676"), ("hitam", "#000000"), ("putih", "#ffffff")):
        Tenant.objects.update(primary_color=warna); kartu(f"warna_{nama}", stamp_balance=13)
    b = io.BytesIO(); Image.new("RGBA", (384, 90), "#6f4e37").save(b, "PNG")
    Tenant.objects.update(primary_color="#6f4e37", logo=b.getvalue(), name="Arunika Kaffe dan Roti Bakar Nusantara Cabang Utama")
    kartu("kartu_panjang", username="W" * 30); kartu("kartu_logo", username="budikopi")
    Tenant.objects.update(name="Usaha" * 24, contact="kontak" * 33, logo=None); aturan.reward_products.add(Product.objects.create(category=kategori, name="Menu" * 20, price=1))
    kartu("kartu_katapanjang"); simpan("privasi_kontak", c.get("/privasi/"))
    members.issue_card(m, "n" * 43, CardActivation.Source.POS); simpan("aktivasi_ulang", c.get("/a/" + "n" * 43)); simpan("pesan_mati", c.get(url))
    url = c.post("/a/" + "n" * 43, {"setuju": 1})["Location"]; simpan("pesan_terhapus", c.post(url + "hapus/"))
    (H / "_sw.js").write_bytes(c.get("/sw.js").content)
```

**`banding_kartu.py`**: membandingkan teks, alamat, isian form, QR, dan jumlah stamp dengan versi sebelum T44.

```python banding_kartu.py
"""banding_kartu.py <hasil lama> <hasil baru>. Teks, alamat, isian form, dan QR tiap halaman harus sama. Bedanya hanya letak satu kalimat."""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

lama, baru = map(Path, sys.argv[1:])
PINDAH = "Alamat halaman ini khusus untuk kartu kamu, jadi jangan dibagikan."


class Isi(HTMLParser):
    def __init__(self):
        super().__init__(); self.teks, self.atribut, self.lewati = [], [], 0

    def handle_starttag(self, tag, attrs):
        self.lewati += tag in ("style", "script")
        self.atribut += [(tag, k, v) for k, v in attrs if k in ("href", "action", "method", "name", "value", "required", "d", "onsubmit", "http-equiv", "content", "aria-label")]

    def handle_endtag(self, tag):
        self.lewati -= tag in ("style", "script")

    def handle_data(self, data):
        if not self.lewati:
            self.teks.append(data)


def baca(p):
    s = re.sub(r"/k/[^/\"]+/", "/k/KUNCI/", p.read_text(encoding="utf-8"))
    s = re.sub(r"/ikon/[^/]+/", "/ikon/ID/", re.sub(r'(csrfmiddlewaretoken" value=")\w+', r"\1TOKEN", s))
    isi = Isi(); isi.feed(s)
    teks = " ".join(" ".join(isi.teks).split())
    assert PINDAH not in teks or teks.count(PINDAH) == 1, p.name
    skrip = re.findall(r"<script>.*?</script>", s, re.S)
    return " ".join(teks.replace(PINDAH, "").split()), isi.atribut, skrip, PINDAH in teks, s.count('<li class="on">')


nama = sorted(p.name for p in baru.glob("*.html"))
assert nama == sorted(p.name for p in lama.glob("*.html"))
beda = 0
for n in nama:
    a, b = baca(lama / n), baca(baru / n)
    for bagian, x, y in zip(("teks", "alamat, form, atau QR", "skrip", "kalimat jangan dibagikan", "jumlah stamp"), a, b):
        if x != y:
            beda += 1; print("BEDA", n, bagian)
print(f"{len(nama)} halaman dibandingkan, {beda} beda")
```

**`ukur_kartu.mjs`**: mengukur tampilan di 7 ukuran layar, memeriksa gerak, lalu mematikan server dan membuka kartunya lagi.

```js ukur_kartu.mjs
// ukur_kartu.mjs <hasil lama> <hasil baru> [folder gambar]. Mengukur halaman kartu member di Chrome/Edge tanpa jendela, lalu mencobanya saat server mati.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [lama, baru, gambar] = process.argv.slice(2).map((p) => resolve(p));
let hasil = baru;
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
  await kirim("Page.navigate", { url: nama.startsWith("http") ? nama : pathToFileURL(join(hasil, nama + ".html")).href }); await siap;
};
const foto = async (nama) => { if (gambar) { await js(`document.getAnimations().forEach((a) => a.finish())`); mkdirSync(gambar, { recursive: true }); writeFileSync(join(gambar, nama + ".png"), Buffer.from((await kirim("Page.captureScreenshot")).result.data, "base64")); } };
await kirim("Page.enable"); await kirim("Emulation.setFocusEmulationEnabled", { enabled: true });

const media = (...isi) => kirim("Emulation.setEmulatedMedia", { features: isi.map(([name, value]) => ({ name, value })) });
const lebarQr = `document.querySelector(".qr svg")?.getBoundingClientRect().width ?? 0`;

// 1. Lebar halaman, huruf, kontras, tinggi sentuh, isi yang keluar dari kotaknya, dan ukuran QR
const semua = readdirSync(baru).filter((f) => f.endsWith(".html")).map((f) => f.slice(0, -5));
const kartu = semua.filter((n) => /^(kartu|warna)_/.test(n));
for (const [lebar, tinggi] of [[320, 568], [360, 640], [375, 667], [390, 844], [430, 932], [768, 1024], [1280, 800]]) {
  let salah = 0; hasil = lama; await buka("kartu_5", lebar, tinggi); const qrLama = await js(lebarQr); hasil = baru; let qrBaru;
  for (const nama of semua) {
    await buka(nama, lebar, tinggi); await js(`document.querySelectorAll("details").forEach((d) => (d.open = true)); document.getAnimations().forEach((a) => a.finish())`);
    const r = await js(`(() => { const d = document.documentElement;
      const teks = [...document.querySelectorAll("body *")].filter((e) => !["STYLE", "SCRIPT"].includes(e.tagName) && [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) && e.getClientRects().length);
      const nama = (e) => e.tagName + ":" + e.textContent.trim().slice(0, 15), gaya = getComputedStyle;
      const kecil = teks.filter((e) => parseFloat(gaya(e).fontSize) < 14).map(nama);
      const warna = (c) => c.match(/[\\d.]+/g).map(Number), terang = (c) => c.slice(0, 3).map((v) => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((t, v, i) => t + v * [0.2126, 0.7152, 0.0722][i], 0);
      const latar = (e) => { for (; e; e = e.parentElement) { const c = warna(gaya(e).backgroundColor); if (c.length < 4 || c[3] === 1) return c; } return [255, 255, 255]; };
      const tembus = (e) => { let o = 1; for (; e; e = e.parentElement) o *= gaya(e).opacity; return o; };
      const pudar = teks.filter((e) => { const b = latar(e), o = tembus(e), t = warna(gaya(e).color).slice(0, 3).map((v, i) => v * o + b[i] * (1 - o)); const [x, y] = [terang(t), terang(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05) < 4.5; }).map(nama);
      const pendek = [...document.querySelectorAll("nav a, button, summary, label")].filter((e) => e.getClientRects().length && e.getBoundingClientRect().height < 47.9).map(nama);
      const isi = (e) => { const s = document.createRange(); s.selectNodeContents(e); return s.getBoundingClientRect(); };
      const keluar = teks.filter((e) => { const k = e.closest(".ready, .card, .box, button, main"); return k && isi(e).right > k.getBoundingClientRect().right + 0.5; }).map(nama);
      return { lebar: d.scrollWidth, qr: ${lebarQr}, kecil, pudar, pendek, keluar, gaya: gaya(document.body).backgroundColor }; })()`);
    if (nama === "kartu_5") qrBaru = r.qr;
    const qrSalah = kartu.includes(nama) && (r.qr + 0.5 < qrLama || r.qr > 260.5);
    if (r.lebar > lebar || qrSalah || [r.kecil, r.pudar, r.pendek, r.keluar].some((x) => x.length)) { salah++; console.log("SALAH", lebar, nama, JSON.stringify(r)); }
    if (gambar && [320, 375, 1280].includes(lebar)) { await buka(nama, lebar, tinggi); await foto(`${lebar}-${nama}`); }
  }
  console.log(`${lebar} px: ${semua.length} halaman, ${salah} salah, QR ${Math.round(qrLama)} -> ${Math.round(qrBaru)} px`);
}

// 2. Yang terlihat tanpa menggulir, dan petunjuk pasang
await buka("kartu_5", 375, 667);
console.log("kartu_5 375x667:", await js(`JSON.stringify({ qr_sampai: Math.round(document.querySelector(".qr").getBoundingClientRect().bottom), stamp_sampai: Math.round(document.querySelector(".slots").getBoundingClientRect().bottom), petunjuk_terbuka: document.querySelector("details").open })`));
await buka("kartu_baru", 375, 667); console.log("kartu_baru, petunjuk terbuka:", await js(`document.querySelector("details").open`));
// Chrome tanpa jendela tidak bisa berpura-pura dibuka dari layar utama, jadi aturan standalone-nya diberlakukan langsung.
await buka("kartu_5", 375, 667); const aturan = await js(`[...document.styleSheets].flatMap((s) => [...s.cssRules]).filter((r) => r.media?.mediaText.includes("display-mode: standalone")).map((r) => (r.media.mediaText = "all")).length`);
console.log(`dari layar utama (${aturan} aturan): petunjuk`, await js(`getComputedStyle(document.querySelector(".install")).display + ", larangan membagikan alamat " + (document.querySelector("main > .muted").getClientRects().length > 0 && document.querySelector("main > .muted").textContent.includes("jangan dibagikan") ? "terlihat" : "HILANG")`));

// 3. Gerak stamp
for (const mode of ["no-preference", "reduce"]) for (const nama of ["kartu_9", "kartu_per50"]) {
  await media(["prefers-reduced-motion", mode]); await buka(nama, 375, 667);
  console.log(`gerak ${mode} ${nama}:`, await js(`(() => { const a = document.getAnimations().map((x) => x.effect.getComputedTiming()); return a.length ? a.length + " stamp, selesai " + Math.max(...a.map((t) => t.endTime)) + " ms, " + Math.max(...a.map((t) => t.iterations)) + " kali" : "diam"; })()`));
}
await media();

// 4. Server dimatikan setelah kartu dibuka sekali: salinannya harus tampil utuh
const isiFile = (nama) => readFileSync(join(baru, nama));
const server = createServer((minta, jawab) => { const u = minta.url;
  const [tipe, isi] = u === "/sw.js" ? ["text/javascript", isiFile("_sw.js")] : /^\/k\/[^/]+\/$/.test(u) ? ["text/html; charset=utf-8", isiFile("kartu_hadiah.html")] : [];
  jawab.writeHead(tipe ? 200 : 404, { "Content-Type": tipe ?? "text/plain", Connection: "close" }); jawab.end(isi); });
await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
const alamat = `http://127.0.0.1:${server.address().port}/k/uji/`;
const rupa = `(() => { document.getAnimations().forEach((a) => a.finish()); return JSON.stringify([document.body.innerText, ...[...document.querySelectorAll("main *")].map((e) => { const r = e.getBoundingClientRect(), g = getComputedStyle(e); return [e.tagName, r.x, r.y, r.width, r.height, g.color, g.backgroundColor]; })]); })()`;
await buka(alamat, 375, 667); const daring = await js(rupa);
for (let i = 0; i < 50 && !(await js(`caches.match(location.href).then((r) => !!r)`)); i++) await tunggu(100);
await new Promise((ok) => { server.close(ok); server.closeAllConnections(); });
const mati = await fetch(alamat).then(() => false, () => true);
await buka(alamat, 375, 667); const luring = await js(rupa);
console.log("server mati:", mati && daring === luring && daring.includes("KODE") && luring.includes("svg") ? "kartu tampil sama persis" : "BEDA");
if (gambar) await foto("375-offline");

await kirim("Browser.close").catch(() => {}); await tunggu(300);
try { rmSync(profil, { recursive: true, force: true, maxRetries: 5 }); } catch {}
process.exit(0);
```

**`rusak_kartu.py`**: merusak kode di salinan satu per satu dan memastikan test menangkapnya.

```python rusak_kartu.py
"""rusak_kartu.py <backend proyek> <backend salinan>. Merusak kode di salinan satu per satu; tiap perusakan harus membuat test gagal."""
import subprocess
import sys
from pathlib import Path

asli, uji = map(Path, sys.argv[1:])
K, KARTU, LAPORAN = "card/templates/card/kartu.html", "tests/test_card.py", "tests/test_reports_views.py"
lolos = 0
for berkas, lama, baru, test, pilih in [
    ("card/views.py", "> .179 else", "> .5 else", KARTU, "warna_usaha"),
    ("card/views.py", '"background_color": "#f1f5f9"', '"background_color": "#faf6f0"', KARTU, "layar_pembuka"),
    ("card/views.py", "timedelta(minutes=15)", "timedelta(days=15)", KARTU, "petunjuk_pasang"),
    (K, "{% if baru %} open{% endif %}", "", KARTU, "petunjuk_pasang"),
    (K, " Alamat halaman ini khusus untuk kartu kamu, jadi jangan dibagikan.", "", KARTU, "petunjuk_pasang"),
    (K, "forloop.counter0 filled 200", "forloop.counter0 filled 2000", KARTU, "stamp_muncul"),
    (K, "{% widthratio forloop.counter0 filled 200 %}", "0", KARTU, "stamp_muncul"),
    (K, '<li{% if on %} class="on"{% endif %}>', '<li class="on">', KARTU, "progress"),
    (K, "{{ member.username }}", "{{ member.username|safe }}", KARTU, "escaped"),
    ("card/templates/card/riwayat.html", "{% if e.qty > 0 %}+{% endif %}", "", KARTU, "progress"),
    ("reports/templates/reports/laporan.html", "{{ r.fisik|rupiah }}", "{{ r.modal|rupiah }}", LAPORAN, "angka_tab_shift"),
    ("reports/templates/reports/laporan.html", "{{ r.seharusnya|rupiah }}", "{{ r.fisik|rupiah }}", LAPORAN, "angka_tab_shift"),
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

- Commit berawalan `T44:` tidak ditemukan di `git log`.
- Chrome dan Edge tidak ada, atau Node lebih lama dari 22. Laporkan, jangan memasang apa pun, dan jangan melewati Blok 3.
- Ada temuan. Laporkan semuanya sekaligus, jangan diperbaiki.
