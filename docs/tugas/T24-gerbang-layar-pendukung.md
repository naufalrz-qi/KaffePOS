# T24: Gerbang layar pendukung kasir

- Kotak: C
- Fitur: Layar pendukung kasir (Paket 3)
- Bergantung pada: T19, T20, T21, T22, T23, T25

## Tujuan

Memastikan tampilan baru tidak mengubah cara kerja login, shift, void, member, dan printer. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

Ini putaran kedua. Putaran pertama sudah memeriksa seluruh T19–T23 pada commit `950b473`: semua kriteria terpenuhi, dengan satu temuan yang diperbaiki di T25. Jadi putaran ini hanya mendalami T25; file lain cukup dibuktikan tidak berubah sejak `950b473`. Rincian putaran pertama ada di bagian Catatan pada papan.

## Wajib dibaca

- `docs/RENCANA-UI.md` bagian 2, 3, dan "Paket 3"
- `docs/tugas/PAPAN.md`: bagian Asumsi, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- `docs/PRD.md`: K-02 dan K-14
- Seluruh perubahan T25: `git diff 950b473 HEAD -- mobile`
- `docs/tugas/T25-kunci-tegak-dan-pesan.md`: Kontrak dan contoh input
- `mobile/lib/ui/success_page.dart`: `initState`

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Percobaan dilakukan di salinan di luar folder proyek, dan salinannya harus memuat `mobile` dan `shared`.

## Kontrak

Hanya 13 file di `mobile/` yang boleh berubah sejak sebelum T19:

- `lib/ui/`: `history_page.dart`, `member_page.dart`, `printer_page.dart`, `shift_pages.dart`, `start_pages.dart`, `sync_status.dart`, `widgets.dart`
- `test/`: `member_test.dart`, `pages_test.dart`, `sync_status_test.dart`, `tampilan_test.dart`, `widgets_test.dart`
- `android/app/src/main/AndroidManifest.xml`

Tombol utama yang disentuh paket ini harus punya syarat aktif berikut:

| File | Label | `onPressed` |
|---|---|---|
| `start_pages.dart` | `Aktifkan` atau `Menghubungi server…` | `_busy ? null : _submit` |
| `start_pages.dart` | `Reset & aktivasi ulang` | `state.resetDevice` |
| `start_pages.dart` | `Coba lagi` | `state.syncNow` |
| `start_pages.dart` | `Buka shift` | `_busy \|\| state.needsUpdate ? null : _open` |
| `shift_pages.dart` | `Tutup shift` | `_busy \|\| _counted.text.isEmpty ? null : _close` |
| `member_page.dart` | `Daftarkan` | `_agreed && _username.text.trim().isNotEmpty ? _register : null` |
| `member_page.dart` | `Pakai untuk transaksi ini` | `() => _use(member)` |
| `member_page.dart` | `Scan kartu` | `_scan` |
| `printer_page.dart` | `Cetak tes` | `printer.address == null ? null : _testPrint` |

Tanda `\|` di tabel berarti `|`.

## Langkah

1. Jalankan semua perintah di "Cara cek" dan bandingkan dengan hasil yang diharapkan.
2. Baca seluruh diff T25. Pastikan hanya `AndroidManifest.xml`, `widgets.dart`, `tampilan_test.dart`, dan `widgets_test.dart` yang berubah sejak `950b473`, dan di `widgets.dart` hanya `snack`.
3. Buat salinan di luar folder proyek, lalu rusak kodenya satu per satu, kembalikan setelah tiap percobaan, dan pastikan test yang disebut gagal:
   - `widgets.dart`: hapus baris `  ..clearSnackBars()` → `pesan terbaru langsung menggantikan pesan lama …`
   - `AndroidManifest.xml`: hapus baris `android:screenOrientation="portrait"` → `app dikunci tegak: …`
4. Coba di salinan yang sama, lewat widget test sementara. Pakai lebar 360 dp, tinggi 640 dan 760 dp, huruf 1,0× dan 1,3×, bar sistem 24 dan 48 dp:
   - Salah PIN 5 kali beruntun di layar login dengan jeda 150 dan 350 ms per angka: `Login dikunci` tampil paling lama 1 detik setelah angka terakhir, tanpa `Sisa … kesempatan`.
   - PIN manager salah dua kali beruntun saat void: pesan terakhir tampil, transaksi tidak berubah.
   - Cetak otomatis gagal di layar Berhasil: pesan printernya tetap muncul dan tidak terhapus.
   - Transaksi gagal disimpan, lalu dicoba lagi dan gagal lagi: pesan gagal tetap terlihat setelah percobaan kedua.
   - Kas keluar dicatat dua kali beruntun: pesan yang tampil sesuai catatan terakhir.
5. Di ukuran tablet mendatar 960×600 dp (keyboard 300 dp) dan 1280×800 dp (keyboard 400 dp), kolom isian di aktivasi, buka shift, tutup shift, member, dan Pembayaran terlihat utuh saat diketik.
6. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah). Untuk butir yang hanya menyangkut file di luar T25, buktinya cukup: file itu tidak berubah sejak `950b473`.
7. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi kasir, dan apakah sudah ada sebelum T19.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| PIN Andi benar | Masuk ke layar buka shift |
| PIN salah 5 kali beruntun (salah) | Terkunci 5 menit, dan pesan terkuncinya langsung tampil (K-02) |
| Uang fisik 95.000, kas seharusnya 100.000 | Dialog hanya menyebut `Rp95.000`; selisih `-5.000` baru ada di rekap |
| Void tanpa alasan (salah) | Transaksi tidak berubah |
| Void dengan PIN manager yang salah (salah) | Transaksi tidak berubah, pesan error tampil |
| Transaksi pukul 00.01 WIB | Masuk kelompok hari itu, bukan hari sebelumnya |
| Daftar member tanpa centang persetujuan (salah) | `Daftarkan` mati, tidak ada data tersimpan (K-22) |

## Kriteria selesai

- [ ] Hanya 13 file di Kontrak yang berubah, jadi `lib/core`, `lib/data`, `lib/sync`, `lib/app`, `lib/print`, dan `backend/` tidak tersentuh.
- [ ] `askPin` tetap mengembalikan 6 digit atau `null`, dan `cart_page.dart` tidak berubah.
- [ ] Method `_login`, `_open`, `_reset`, `_close`, `_void`, dan semua method di layar member dan printer sama dengan sebelum T19.
- [ ] Kas seharusnya dan selisih tidak tampil di mana pun sebelum shift ditutup, termasuk di riwayat (K-05).
- [ ] Status `Online`/`Offline`, jumlah menunggu, dan sync terakhir terlihat di layar buka shift, dan mengetuknya menjalankan sync (K-27).
- [ ] Tombol utama ada di `bottomNavigationBar` di aktivasi, unduh data, buka shift, tutup shift, member, QR kartu, dan printer.
- [ ] `tampilan_test.dart` memuat semua layar di paket ini: aktivasi, unduh data, device dicabut, login, lembar PIN, buka shift, tutup shift, shift ditutup, riwayat, detail transaksi, member, QR kartu, dan printer.
- [ ] Tidak ada gerak buatan sendiri yang baru dan tidak ada animasi tanpa henti.
- [ ] App dikunci tegak di `.MainActivity`, dan kolom isian terlihat utuh di tablet mendatar.
- [ ] Pesan terbaru langsung tampil menggantikan pesan lama, dan tidak ada pesan gagal yang hilang tanpa sempat terlihat.
- [ ] Kedua perusakan di Langkah 3 tertangkap test.
- [ ] Baris test yang dihapus hanya 11 baris dari T21, dan pemeriksaan isi status sync di `sync_status_test.dart` tetap ada.
- [ ] Suite penuh app dan server serta `flutter analyze` bersih.

## Cara cek

Jalankan dari folder utama proyek. `AWAL` adalah commit tepat sebelum T19. Dua suite test boleh dijalankan bersamaan.

```bash
AWAL="$(git log --format=%H --grep='^T19:' | tail -1)^"; git diff --stat "$AWAL" HEAD -- mobile backend shared
git diff --stat 950b473 HEAD -- mobile backend shared
AWAL="$(git log --format=%H --grep='^T19:' | tail -1)^"; git diff "$AWAL" HEAD -- mobile/test | grep "^-[^-]"
AWAL="$(git log --format=%H --grep='^T19:' | tail -1)^"; sama() { diff <(git show "$AWAL:mobile/lib/ui/$1" | awk "$2") <(git show "HEAD:mobile/lib/ui/$1" | awk "$2") && echo "$1 sama"; }; sama widgets.dart '/void _tap\(String key\)/,/^  }/'; sama start_pages.dart '/Future<void> _login\(/,/^  }/'; sama start_pages.dart '/Future<void> _open\(\)/,/Widget build/'; sama shift_pages.dart '/Future<void> _close\(\)/,/^  }/'; sama history_page.dart '/^class SaleDetailPage/,0'; sama member_page.dart '/Future<void> _scan\(\)/,/Widget build/'; sama printer_page.dart '/Future<void> _loadPaired\(\)/,/Widget build/'
grep -n "fontSize" mobile/lib/ui/{start_pages,shift_pages,history_page,member_page,printer_page,widgets,sync_status}.dart
(cd mobile && flutter test -r failures-only 2>&1 | tail -5)
(cd mobile && flutter analyze 2>&1 | tail -3)
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -5)
git status --porcelain
```

Hasil yang diharapkan, berurutan:

1. 13 file di `mobile/`, tidak ada yang di `backend/` atau `shared/`.
2. 4 file yang disebut di Langkah 2.
3. 11 baris: 10 di `sync_status_test.dart` dan 1 di `tampilan_test.dart`.
4. Tujuh baris berakhiran `sama`, tanpa baris lain.
5. Satu baris di `widgets.dart`: huruf struk `monospace` ukuran 13.
6. `+162: All tests passed!`
7. `No issues found!`
8. `198 passed`
9. Tidak ada file selain yang di `docs/tugas/`.

## Berhenti jika

- Commit berawalan `T19:` tidak ditemukan di `git log`.
- Ada temuan. Laporkan semuanya sekaligus, jangan diperbaiki.
