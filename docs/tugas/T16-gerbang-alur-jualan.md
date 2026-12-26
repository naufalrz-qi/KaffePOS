# T16: Gerbang alur jualan

- Kotak: C
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T09, T10, T11, T12, T13, T14, T15, T17

## Tujuan

Memastikan susunan layar yang baru tidak mengubah cara kerja jualan: hitungan uang, penyimpanan transaksi, dan jumlah ketukan tetap sama. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

Ini putaran kedua. Putaran pertama sudah memeriksa seluruh T09–T15 pada commit `a44a92f`: semua kriteria terpenuhi, dengan satu temuan yang diperbaiki di T17. Jadi putaran ini hanya mendalami T17; file lain cukup dibuktikan tidak berubah sejak `a44a92f`. Rincian putaran pertama ada di bagian Catatan pada papan.

## Wajib dibaca

- `docs/RENCANA-UI.md` bagian 2, 3, dan "Paket 2"
- `docs/tugas/PAPAN.md`: bagian Asumsi dan Catatan, supaya keputusan yang disengaja tidak dilaporkan sebagai temuan
- Seluruh perubahan T17: `git diff a44a92f HEAD -- mobile`
- `docs/tugas/T17-gagal-simpan.md`: Kontrak dan contoh input

## Boleh diubah

Tidak ada. Temuan ditulis di laporan. Percobaan dilakukan di salinan di luar folder proyek, dan salinannya harus memuat `mobile` dan `shared`.

## Kontrak

Hanya 12 file di `mobile/` yang boleh berubah sejak sebelum T09:

- `lib/ui/`: `cart_page.dart`, `modifier_sheet.dart`, `payment_page.dart`, `pos_page.dart`, `success_page.dart`, `sync_status.dart`, `widgets.dart`
- `test/`: `gerak_test.dart` (baru), `modifier_sheet_test.dart`, `pages_test.dart` (hanya bertambah), `sync_status_test.dart`, `tampilan_test.dart`

Tombol utama yang disentuh paket ini harus punya syarat aktif berikut:

| File | Label | `onPressed` |
|---|---|---|
| `cart_page.dart` | `Bayar ${rp(t.total)}` | `cart.isEmpty ? null : () => _pay(context)` |
| `modifier_sheet.dart` | `Tambah · …` atau `Pilih …` | `missing.isEmpty ? () => Navigator.pop(context, _baris) : null` |
| `payment_page.dart` | `cash ? 'Selesai' : 'Sudah dibayar'` | `_busy \|\| (cash && tendered < total) ? null : () => _pay(total, tendered)` |
| `success_page.dart` | `Transaksi baru` | `() => Navigator.pop(context)` |

Tanda `\|` di tabel berarti `|`.

## Langkah

1. Jalankan semua perintah di "Cara cek" dan bandingkan dengan hasil yang diharapkan.
2. Baca seluruh diff T17. Pastikan hanya `payment_page.dart`, `success_page.dart`, `widgets.dart`, dan `pages_test.dart` yang berubah sejak `a44a92f`. Cocokkan tombol di Pembayaran dan Berhasil dengan tabel di Kontrak.
3. Buat salinan di luar folder proyek, lalu rusak kodenya satu per satu dan pastikan test yang disebut gagal:
   - `payment_page.dart`: kembalikan isi `build()` ke versi `a44a92f` → `transaksi gagal disimpan: …`
   - `payment_page.dart`: hapus ` + MediaQuery.viewInsetsOf(context).bottom` → `kembalian dan tombol Selesai selalu terlihat …`
   - `widgets.dart`: hapus `maxLines: 5` dan `overflow: TextOverflow.ellipsis` → `transaksi gagal disimpan: …`
   - `success_page.dart`: hapus baris `clearSnackBars()` → `transaksi gagal disimpan: …`
4. Coba di salinan yang sama, lewat widget test sementara:
   - Penyimpanan gagal untuk tunai, QRIS, dan transfer, dengan pesan pendek dan pesan ratusan huruf. Pakai lebar 360 dp, tinggi 640 dan 760 dp, huruf 1,0× dan 1,3×, bar sistem 24 dan 48 dp, dengan dan tanpa keyboard 300 dp.
   - Cetak otomatis yang gagal di layar Berhasil: pesan printernya harus tetap muncul, tidak ikut terhapus.
   - Posisi mendatar 640×360 dp dengan keyboard 200 dp: tidak meluber.
5. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah). Untuk butir yang hanya menyangkut file di luar T17, buktinya cukup: file itu tidak berubah sejak `a44a92f`.
6. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, akibatnya bagi kasir, dan apakah sudah ada sebelum T09.

## Contoh input dan hasil

| Input | Hasil yang harus berlaku |
|---|---|
| Tunai, total 50.000, diterima 100.000 | `Kembalian` `Rp50.000`, `Selesai` aktif; di layar Berhasil `Rp50.000` berukuran 40 |
| Tunai, total 50.000, diterima 40.000 (salah) | `Kurang` `Rp10.000`, `Selesai` mati |
| Ketuk produk 5 kali tanpa jeda | Jumlah di keranjang 5 |
| Penjualan tunai 1 produk | 6 ketukan: produk, bar keranjang, Bayar, Uang pas, Selesai, Transaksi baru |
| Offline, 3 menunggu | Header `Offline · menunggu 3 · …` dan bar kuning; jualan tetap jalan |
| Grup wajib belum dipilih (salah) | Tombol `Pilih …` mati, item tidak masuk keranjang |
| Penyimpanan transaksi gagal (salah) | Pesan `Transaksi gagal disimpan: …`, tetap di layar Pembayaran, tombol aktif lagi dan bisa langsung diketuk |
| Setelah itu dicoba lagi dan berhasil | Layar Berhasil tanpa pesan gagal, hanya 1 transaksi tersimpan |

## Kriteria selesai

- [ ] Hanya 12 file di Kontrak yang berubah, jadi `lib/core`, `lib/data`, `lib/sync`, `lib/app`, dan `backend/` tidak tersentuh.
- [ ] Isi method `_pay` di `payment_page.dart` sama dengan sebelum T09, jadi transaksi tetap disimpan sebelum layar Berhasil muncul (K-11).
- [ ] Di 360×760 dp tanpa bar sistem, minimal 10 produk tanpa foto terlihat utuh saat bar keranjang tampil.
- [ ] Penjualan tunai 1 produk tetap 6 ketukan, dan produk tanpa opsi wajib tetap masuk keranjang dengan satu ketukan (K-06).
- [ ] Ketukan beruntun 5 kali tanpa jeda menghasilkan jumlah 5.
- [ ] `Online`/`Offline`, jumlah menunggu, dan sync terakhir terlihat di layar jualan saat online, offline, ada peringatan, dan saat mencari (K-27). Mengetuk header menjalankan sync (K-26).
- [ ] Tidak ada opsi yang terpilih sendiri, dan harga di tombol `Tambah` sama dengan harga yang masuk keranjang, termasuk untuk reward.
- [ ] Rincian keranjang tampil kalau ada diskon transaksi, pajak (termasuk yang sudah di dalam harga), atau pembulatan (K-10).
- [ ] Semua gerak buatan sendiri mati saat `disableAnimations` aktif, dan tidak ada animasi tanpa henti.
- [ ] Pesan gagal simpan tidak menutupi `Selesai` dan angka kembalian, juga saat keyboard terbuka.
- [ ] Keempat perusakan di Langkah 3 tertangkap test.
- [ ] Baris test yang dihapus hanya menyangkut teks yang memang berubah di T09, T11, T13, dan T14; tidak ada pemeriksaan yang hilang.
- [ ] Suite penuh app dan server serta `flutter analyze` bersih.

## Cara cek

Jalankan dari folder utama proyek. `AWAL` adalah commit tepat sebelum T09. Dua suite test boleh dijalankan bersamaan.

```bash
AWAL="$(git log --format=%H --grep='^T09:' | tail -1)^"; git diff --stat "$AWAL" HEAD -- mobile backend shared
git diff --stat a44a92f HEAD -- mobile backend shared
AWAL="$(git log --format=%H --grep='^T09:' | tail -1)^"; git diff "$AWAL" HEAD -- mobile/test | grep "^-[^-]"
AWAL="$(git log --format=%H --grep='^T09:' | tail -1)^"; _isi_pay() { awk '/Future<void> _pay\(int/,/^  }/'; }; diff <(git show "$AWAL:mobile/lib/ui/payment_page.dart" | _isi_pay) <(_isi_pay < mobile/lib/ui/payment_page.dart) && echo "_pay sama"
grep -n "fontSize\|Colors\.white" mobile/lib/ui/{pos_page,modifier_sheet,cart_page,payment_page,success_page,sync_status}.dart
grep -rn "Durations\." mobile/lib/ui | grep -v "durasi: \|durasiGerak("
(cd mobile && flutter test -r failures-only 2>&1 | tail -5)
(cd mobile && flutter analyze 2>&1 | tail -3)
(cd backend && .venv/Scripts/python.exe -m pytest 2>&1 | tail -5)
git status --porcelain
```

Hasil yang diharapkan, berurutan:

1. 12 file di `mobile/`, tidak ada yang di `backend/` atau `shared/`.
2. 4 file yang disebut di Langkah 2.
3. 18 baris, semuanya di `modifier_sheet_test.dart`, `sync_status_test.dart`, dan `tampilan_test.dart`.
4. `_pay sama`
5. Kosong.
6. Kosong.
7. `+144: All tests passed!`
8. `No issues found!`
9. `198 passed`
10. Tidak ada file selain yang di `docs/tugas/`.

## Berhenti jika

- Commit berawalan `T09:` tidak ditemukan di `git log`.
- Ada temuan. Laporkan semuanya sekaligus, jangan diperbaiki.
