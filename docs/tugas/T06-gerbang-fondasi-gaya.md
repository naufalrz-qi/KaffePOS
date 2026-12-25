# T06: Gerbang fondasi gaya app kasir

- Kotak: C
- Fitur: Fondasi gaya app kasir (Paket 1)
- Bergantung pada: T01, T02, T03, T04, T05, T07, T08

## Tujuan

Memastikan pergantian gaya tidak mengubah cara kerja app kasir. Kartu ini hanya memeriksa dan melapor, tidak memperbaiki.

Ini putaran ketiga. Putaran kedua sudah memeriksa seluruh T01–T05 dan T07 pada commit `b9a286b`: semua kriteria terpenuhi, dengan satu temuan yang diperbaiki di T08. Jadi putaran ini hanya mendalami T08; file lain cukup dibuktikan tidak berubah sejak `b9a286b`. Rincian putaran sebelumnya ada di bagian Catatan pada papan.

## Wajib dibaca

- `docs/RENCANA-UI.md` bagian 2, 3, dan "Paket 1"
- `docs/tugas/PAPAN.md`: bagian Asumsi dan Catatan, supaya keputusan yang disengaja dan hal yang sudah dicatat tidak dilaporkan ulang sebagai temuan
- Seluruh perubahan T08: `git diff b9a286b HEAD -- mobile`
- `docs/tugas/T08-kembalian-terlihat.md`: Kontrak dan contoh input

## Boleh diubah

Tidak ada. Temuan ditulis di laporan.

## Kontrak

Hanya 14 file di `mobile/` yang boleh berubah sejak sebelum T01:

- `lib/ui/`: `cart_page.dart`, `history_page.dart`, `member_page.dart`, `modifier_sheet.dart`, `payment_page.dart`, `pos_page.dart`, `shift_pages.dart`, `start_pages.dart`, `success_page.dart`, `sync_status.dart`, `theme.dart`, `widgets.dart`
- `test/`: `theme_test.dart` (hanya bertambah), `tampilan_test.dart` (baru)

Tujuh `TombolUtama` harus punya syarat aktif yang sama dengan tombol lamanya:

| File | Label | `onPressed` |
|---|---|---|
| `cart_page.dart` | `Bayar ${rp(t.total)}` | `cart.isEmpty ? null : () => _pay(context)` |
| `member_page.dart` | `Scan kartu` | `_scan` |
| `payment_page.dart` | `cash ? 'Selesai' : 'Sudah dibayar'` | `_busy \|\| (cash && tendered < total) ? null : () => _pay(total, tendered)` |
| `shift_pages.dart` | `Tutup shift` | `_busy \|\| _counted.text.isEmpty ? null : _close` |
| `start_pages.dart` | `_busy ? 'Menghubungi server…' : 'Aktifkan'` | `_busy ? null : _submit` |
| `start_pages.dart` | `Buka shift` | `_busy \|\| state.needsUpdate ? null : _open` |
| `success_page.dart` | `Transaksi baru` | `() => Navigator.pop(context)` |

Tanda `\|` di tabel berarti `|`.

## Langkah

1. Jalankan semua perintah di "Cara cek" dan bandingkan dengan hasil yang diharapkan.
2. Baca seluruh diff T08. Pastikan hanya `payment_page.dart`, `success_page.dart`, dan `tampilan_test.dart` yang berubah sejak `b9a286b`. Cocokkan tombol di kedua halaman itu dengan tabel di Kontrak.
3. Periksa setiap butir di "Kriteria selesai" dan tulis buktinya (file dan baris, atau hasil perintah). Untuk butir yang hanya menyangkut file di luar T08, buktinya cukup: file itu tidak berubah sejak `b9a286b`.
4. Tulis laporan. Setiap temuan memuat: file dan baris, apa yang salah, dan akibatnya bagi kasir.

## Contoh input dan hasil

| Input | Hasil yang harus tetap berlaku |
|---|---|
| Tunai, total 50000, diterima 100000 | `Kembalian Rp50.000`, `Selesai` aktif |
| Tunai, total 50000, diterima 40000 (salah) | `Kurang Rp10.000`, `Selesai` mati |
| Kode aktivasi salah | Pesan error dari server muncul di bawah kolom kode |
| Offline, 3 data menunggu | Bar kuning: `Offline`, `Menunggu 3`, dan waktu sync terakhir |
| Layar 360×640, keyboard 300 dp, dialog Kas atau Diskon | Tidak meluber, semua kolom bisa dicapai dengan menggulir, `Simpan` terlihat |
| Layar lebar 360 dp, dua grup opsi wajib belum dipilih | `Pilih …` memuat kedua nama grup secara utuh dan tombolnya mati |
| Layar 360×760, huruf 1,3×, tunai, total 123000, ketuk `200.000` | `Kembalian Rp77.000` utuh di atas tombol `Selesai` tanpa menggulir |
| Penjualan tunai 1 produk | Tetap 6 ketukan: produk, bar keranjang, Bayar, Uang pas, Selesai, Transaksi baru |

## Kriteria selesai

- [ ] Hanya 14 file di Kontrak yang berubah, jadi hitungan uang, sync, PIN, dan hak akses (`lib/core`, `lib/data`, `lib/sync`, `lib/app`, `backend/`) tidak tersentuh.
- [ ] Test lama tidak ada yang dihapus, dilewati, atau dilonggarkan.
- [ ] Ketujuh `TombolUtama` cocok dengan tabel di Kontrak.
- [ ] `Online`/`Offline`, `Menunggu`, dan `Sync` selalu tampil di layar jualan dan buka shift (PRD K-27), dan bar tetap bisa diketuk untuk sync (K-26).
- [ ] Produk tanpa opsi wajib tetap masuk keranjang dengan satu ketukan (K-06).
- [ ] Transaksi tetap disimpan sebelum layar Berhasil muncul (K-11): isi method `_pay` di `payment_page.dart` tidak berubah.
- [ ] Semua warna di `lib/ui` berasal dari `Warna`, tema, atau `Colors.white`; satu-satunya pengecualian adalah warna usaha di `ReceiptPaper`.
- [ ] Teks tombol, label, dan pesan tidak berubah.
- [ ] Dialog Kas, dialog Diskon, dan lembar opsi tidak meluber di lebar 360 dp saat keyboard terbuka, dan hitungan diskon (`_amount`, `_bp`) tidak berubah.
- [ ] Angka kembalian terlihat tanpa menggulir di lebar 360 dp, dengan batas yang tertulis di Asumsi pada papan.
- [ ] Suite penuh dan `flutter analyze` bersih.

## Cara cek

Jalankan dari folder utama proyek. `AWAL` adalah commit tepat sebelum T01.

```bash
AWAL="$(git log --format=%H --grep='^T01:' | tail -1)^"; git diff --stat "$AWAL" HEAD -- mobile backend shared; git diff "$AWAL" HEAD -- mobile
AWAL="$(git log --format=%H --grep='^T01:' | tail -1)^"; git diff "$AWAL" HEAD -- mobile/test | grep "^-[^-]"
grep -rnw "Sky" mobile/lib mobile/test
grep -rn "fromHeight(56)" mobile/lib
grep -rn "Color(" mobile/lib/ui | grep -v "lib/ui/theme.dart"
(cd mobile && flutter test -r failures-only 2>&1 | tail -5)
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan, berurutan:

1. 14 file di `mobile/`, tidak ada yang di `backend/` atau `shared/`.
2. Kosong (tidak ada baris test yang dihapus).
3. Kosong.
4. Satu baris, di `mobile/lib/ui/widgets.dart`.
5. Satu baris, `Color(brand!.businessColor)` di `mobile/lib/ui/widgets.dart`.
6. `+125: All tests passed!`
7. `No issues found!`
8. Tidak ada file selain yang di `docs/tugas/`.

## Berhenti jika

- Commit berawalan `T01:` tidak ditemukan di `git log`.
- Ada temuan. Laporkan semuanya sekaligus, jangan diperbaiki.
