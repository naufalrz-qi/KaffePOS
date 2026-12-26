# T14: Layar Berhasil menonjolkan kembalian

- Kotak: A
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T13

## Tujuan

Setelah pembayaran tunai, angka terbesar di layar adalah kembalian, karena itu yang dibutuhkan kasir saat itu. Selain tunai, angka terbesarnya tetap total.

## Wajib dibaca

- `mobile/lib/ui/success_page.dart`: method `build`
- `mobile/test/tampilan_test.dart`: konstanta `_sale` dan test `angka kembalian terlihat tanpa menggulir`

## Boleh diubah

- `mobile/lib/ui/success_page.dart` (ubah)
- `mobile/test/pages_test.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Tunai: label `Kembalian`, angkanya berukuran 40, lalu `Total Rp52.000 · diterima Rp100.000` berukuran 16.
- Selain tunai: label `Total`, angkanya berukuran 40, tanpa baris `diterima`.
- Tunai ditentukan dari `pay['change']` yang tidak null. Uang pas menampilkan `Kembalian` `Rp0`.
- Cetak otomatis, tombol `QR kartu member`, `Cetak`, `Bagikan`, dan `Transaksi baru` tidak berubah.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, dan `backend/`: hitungan uang, sync, PIN, dan hak akses tidak tersentuh.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T14-berhasil.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/success_page.dart`**: tanda centang, judul, dan angka.

```diff
--- a/mobile/lib/ui/success_page.dart
+++ b/mobile/lib/ui/success_page.dart
@@ -37,6 +37,7 @@
   Widget build(BuildContext context) {
     final sale = widget.sale;
     final pay = (sale['payments'] as List).first as Map<String, dynamic>;
+    final kembalian = pay['change'] as int?; // null kalau bukan tunai
     final member = sale['local'] as Map?;
     final cardUrl = receiptCardUrl(sale);
     final text = Theme.of(context).textTheme;
@@ -51,32 +52,22 @@
                 child: SingleChildScrollView(
                   child: Column(children: [
                     const CircleAvatar(
-                      radius: 52,
+                      radius: 36,
                       backgroundColor: Warna.sukses,
-                      child: CircleAvatar(
-                        radius: 38,
-                        backgroundColor: Warna.diSukses,
-                        foregroundColor: Colors.white,
-                        child: Icon(Icons.check_rounded, size: 48),
-                      ),
+                      foregroundColor: Warna.diSukses,
+                      child: Icon(Icons.check_rounded, size: 40),
                     ),
-                    const SizedBox(height: 16),
-                    Text('Berhasil', style: text.headlineMedium),
-                    Text(sale['receipt_no'] as String, style: const TextStyle(color: Warna.teksRedup)),
-                    const SizedBox(height: 16),
-                    Text(rp(sale['total'] as int), style: text.displaySmall),
-                    if (pay['change'] != null) ...[
-                      const SizedBox(height: 8),
-                      Container(
-                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
-                        decoration: const BoxDecoration(color: Warna.aksenLembut, borderRadius: BorderRadius.all(Radius.circular(999))),
-                        // Mengecil, bukan turun baris: angka kembalian harus terlihat tanpa menggulir.
-                        child: FittedBox(
-                          fit: BoxFit.scaleDown,
-                          child: Text('Kembalian ${rp(pay['change'] as int)}', style: text.headlineSmall?.copyWith(color: Warna.diAksenLembut)),
-                        ),
-                      ),
-                    ],
+                    const SizedBox(height: 12),
+                    Text('Berhasil', style: text.titleLarge),
+                    Text(sale['receipt_no'] as String, style: text.bodyMedium?.copyWith(color: Warna.teksRedup)),
+                    const SizedBox(height: 24),
+                    // Angka terbesar adalah yang dibutuhkan kasir sekarang: kembalian kalau tunai, selain itu total.
+                    Text(kembalian == null ? 'Total' : 'Kembalian', style: text.bodyLarge?.copyWith(color: Warna.teksRedup)),
+                    // Mengecil, bukan turun baris: angkanya harus terlihat tanpa menggulir.
+                    FittedBox(fit: BoxFit.scaleDown, child: Text(rp(kembalian ?? sale['total'] as int), style: text.displaySmall)),
+                    if (kembalian != null)
+                      Text('Total ${rp(sale['total'] as int)} · diterima ${rp(pay['tendered'] as int)}',
+                          textAlign: TextAlign.center, style: text.bodyLarge?.copyWith(color: Warna.teksRedup)),
                     if (member != null) ...[
                       const SizedBox(height: 12),
                       Text((member['stamps'] as int) > 0 ? '${member['member']} · +${member['stamps']} stamp' : '${member['member']}',
```

**`mobile/test/pages_test.dart`**: test angka terbesar per metode bayar.

```diff
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -12,6 +12,7 @@
 import 'package:kasir/ui/pos_page.dart';
 import 'package:kasir/ui/shift_pages.dart';
 import 'package:kasir/ui/start_pages.dart';
+import 'package:kasir/ui/success_page.dart';
 import 'package:kasir/ui/theme.dart';
 import 'package:kasir/ui/widgets.dart';
 import 'package:material_ui/material_ui.dart';
@@ -288,6 +289,27 @@
     expect(find.text('Kembalian'), findsNothing); // selain tunai tidak ada kembalian
   });
 
+  testWidgets('berhasil: tunai menonjolkan kembalian, selain tunai menonjolkan total', (tester) async {
+    final state = await _state(tester);
+    Future<void> buka(Map<String, Object?> bayar) => tester.pumpWidget(_app(SuccessPage(state, key: UniqueKey(), {
+          'receipt_no': 'GRB01-3-261119-0042',
+          'total': 52000,
+          'payments': [bayar],
+        })));
+    double? ukuran(String teks) => tester.widget<Text>(find.text(teks)).style?.fontSize;
+
+    await buka({'method': 'CASH', 'tendered': 100000, 'change': 48000});
+    expect(find.text('Kembalian'), findsOneWidget);
+    expect((ukuran('Rp48.000'), ukuran('Total Rp52.000 · diterima Rp100.000')), (40, 16));
+
+    await buka({'method': 'CASH', 'tendered': 52000, 'change': 0}); // uang pas
+    expect(ukuran('Rp0'), 40);
+
+    await buka({'method': 'QRIS', 'tendered': null, 'change': null});
+    expect(find.text('Kembalian'), findsNothing);
+    expect(ukuran('Rp52.000'), 40);
+  });
+
   testWidgets('tutup shift: kas seharusnya & selisih baru tampil setelah hitungan dikonfirmasi', (tester) async {
     final state = await _state(tester);
     await tester.runAsync(() async {
```

**`mobile/test/tampilan_test.dart`**: teks kembalian yang dicari, karena label dan angkanya kini terpisah.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -216,7 +216,7 @@
       }
 
       for (final tinggi in const [640.0, 760.0]) {
-        await periksa(tinggi, SuccessPage(state, _sale), 'Kembalian Rp50.000', SingleChildScrollView);
+        await periksa(tinggi, SuccessPage(state, _sale), 'Rp50.000', SingleChildScrollView);
       }
     });
   }
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Tunai, total 52.000, diterima 100.000 | `Kembalian`, `Rp48.000` (40), `Total Rp52.000 · diterima Rp100.000` (16) |
| Tunai, uang pas 52.000 | `Kembalian`, `Rp0` (40) |
| QRIS, total 52.000 | `Total`, `Rp52.000` (40), tidak ada kata `Kembalian` |
| QRIS, `change` dan `tendered` null (nilai kosong) | Layar tampil normal, tidak error |

## Kriteria selesai

- [ ] Test `berhasil: tunai menonjolkan kembalian, selain tunai menonjolkan total` lulus.
- [ ] Test `angka kembalian terlihat tanpa menggulir` tetap lulus di kedua ukuran huruf.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/member_test.dart test/pages_test.dart test/tampilan_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+50: All tests passed!`, lalu `No issues found!`, lalu hanya tiga file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Layar Berhasil error pada metode selain tunai.
