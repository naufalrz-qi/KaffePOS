# T07: Dialog Kas, dialog Diskon, dan lembar opsi muat di layar kecil

- Kotak: B
- Fitur: Fondasi gaya app kasir (Paket 1)
- Bergantung pada: T05

## Tujuan

Di HP lebar 360 dp, kasir bisa melihat dan mengisi semua kolom dialog "Kas masuk / keluar" dan "Diskon" saat keyboard terbuka, dan membaca utuh nama opsi yang belum dipilih di lembar opsi. Ini memperbaiki dua temuan Gerbang T06.

## Wajib dibaca

- `mobile/lib/ui/theme.dart`: fungsi `kasirTheme()`
- `mobile/lib/ui/shift_pages.dart` baris 17–61: dialog `_CashMoveDialog`
- `mobile/lib/ui/cart_page.dart` baris 218–280: `askDiscount` dan `_DiscountDialog`
- `mobile/lib/ui/modifier_sheet.dart` baris 48–83: `build` milik lembar opsi
- `mobile/test/tampilan_test.dart`: seluruh file, tempat menambah test

## Boleh diubah

- `mobile/lib/ui/theme.dart` (ubah)
- `mobile/lib/ui/shift_pages.dart` (ubah)
- `mobile/lib/ui/cart_page.dart` (ubah)
- `mobile/lib/ui/modifier_sheet.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah, hanya menambah)

File lain tidak boleh diubah.

## Kontrak

- `kasirTheme()` tetap `ThemeData kasirTheme()` tanpa parameter. Yang berubah hanya judul dialog: `titleTextStyle` memakai `tema.textTheme.titleLarge` (ukuran 20).
- `titleTextStyle` diambil dari `tema.textTheme`, bukan dari variabel `huruf`. Isi `huruf` belum punya `fontFamily` dan warna, sehingga judul dialog kehilangan jenis huruf tema.
- `scrollable: true` hanya ditambahkan di dua dialog: `_CashMoveDialog` dan `_DiscountDialog`. Tiga dialog di `widgets.dart` sudah muat dan tidak diubah.
- Tombol di lembar opsi mengisi sisa lebar baris. Label dan syarat `onPressed`-nya tetap: `missing.isEmpty ? _done : null`.
- Hitungan `_amount` dan `_bp` di `_DiscountDialog` tidak disentuh.
- Test yang sudah ada di `tampilan_test.dart` tidak diubah.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan tidak boleh berubah satu huruf pun, karena dicari oleh test.
- Tidak menambah paket di `pubspec.yaml`.
- Nama dan komentar kode memakai Bahasa Indonesia, seperti di diff.

## Langkah

Cara membaca blok diff: baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi dan tidak berubah. Tanda `+`/`-` di kolom pertama tidak ikut ditulis ke file. Angka di `@@` adalah nomor baris sebelum dan sesudah.

1. `mobile/lib/ui/theme.dart`: hapus baris `dialogTheme` yang lama, lalu pasang `dialogTheme` lewat `copyWith` di akhir fungsi.

```diff
@@ -50,5 +50,5 @@
     labelSmall: _huruf(14),
   );
-  return ThemeData(
+  final tema = ThemeData(
     colorScheme: ColorScheme.fromSeed(
       seedColor: Warna.aksen,
@@ -101,7 +101,11 @@
       border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
     ),
-    dialogTheme: const DialogThemeData(backgroundColor: Warna.permukaan),
     listTileTheme: const ListTileThemeData(iconColor: Warna.teksRedup),
     snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating, backgroundColor: Warna.teks),
   );
+  // Judul dialog bawaan memakai headlineSmall (28), terlalu besar untuk judul. titleLarge diambil dari tema jadi,
+  // karena `huruf` belum memuat jenis huruf dan warnanya.
+  return tema.copyWith(
+    dialogTheme: DialogThemeData(backgroundColor: Warna.permukaan, titleTextStyle: tema.textTheme.titleLarge),
+  );
 }
```

2. `mobile/lib/ui/shift_pages.dart`:

```diff
@@ -32,4 +32,5 @@
     final note = _note.text.trim();
     return AlertDialog(
+      scrollable: true, // isian tetap terjangkau saat keyboard terbuka
       title: const Text('Kas masuk / keluar'),
       content: SizedBox(
```

3. `mobile/lib/ui/cart_page.dart`:

```diff
@@ -244,4 +244,5 @@
   @override
   Widget build(BuildContext context) => AlertDialog(
+        scrollable: true, // isian tetap terjangkau saat keyboard terbuka
         title: Text('Diskon dari ${rp(widget.basis)}'),
         content: SizedBox(
```

4. `mobile/lib/ui/modifier_sheet.dart`:

```diff
@@ -71,9 +71,13 @@
             Padding(padding: const EdgeInsets.symmetric(horizontal: 16), child: Text('$_qty', style: const TextStyle(fontSize: 24))),
             IconButton.filledTonal(onPressed: () => setState(() => _qty++), icon: const Icon(Icons.add)),
+            const SizedBox(width: 12),
           ],
-          const Spacer(),
-          FilledButton(
-            onPressed: missing.isEmpty ? _done : null,
-            child: Text(missing.isEmpty ? 'Tambah' : 'Pilih ${missing.join(', ')}'),
+          // Selebar sisa baris: nama grup yang panjang turun baris, tidak keluar layar.
+          Expanded(
+            child: FilledButton(
+              style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8)),
+              onPressed: missing.isEmpty ? _done : null,
+              child: Text(missing.isEmpty ? 'Tambah' : 'Pilih ${missing.join(', ')}', textAlign: TextAlign.center),
+            ),
           ),
         ]),
```

5. `mobile/test/tampilan_test.dart`: tambahkan dua import, lalu test baru di akhir `main()`.

```diff
@@ -6,7 +6,9 @@
 import 'package:kasir/data/snapshot.dart';
 import 'package:kasir/sync/api.dart';
+import 'package:kasir/ui/app.dart';
 import 'package:kasir/ui/cart_page.dart';
 import 'package:kasir/ui/history_page.dart';
 import 'package:kasir/ui/member_page.dart';
+import 'package:kasir/ui/modifier_sheet.dart';
 import 'package:kasir/ui/payment_page.dart';
 import 'package:kasir/ui/pos_page.dart';
@@ -88,3 +90,53 @@
     }
   }
+
+  final lembar = <String, void Function(BuildContext)>{
+    'kas masuk / keluar': (context) => askCashMove(context, state),
+    'diskon': (context) => askDiscount(context, 1250000),
+    'pilih opsi': (context) => showModalBottomSheet<void>(
+          context: context,
+          isScrollControlled: true,
+          builder: (_) => ModifierSheet(product: state.snapshot!.products.first, groups: [
+            for (final nama in ['Ukuran', 'Tingkat kemanisan'])
+              ModGroup({'id': nama, 'name': nama, 'required': true, 'multi': false, 'options': <Map<String, dynamic>>[]}),
+          ]),
+        ),
+  };
+
+  for (final ukuran in const [Size(360, 640), Size(360, 760)]) {
+    for (final skala in const [1.0, 1.3]) {
+      testWidgets('dialog dan lembar opsi muat saat keyboard terbuka di ${ukuran.width.toInt()}×${ukuran.height.toInt()}, huruf ×$skala',
+          (tester) async {
+        tester.view.physicalSize = ukuran * 2;
+        tester.view.devicePixelRatio = 2;
+        tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
+        tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
+        tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
+        tester.platformDispatcher.textScaleFactorTestValue = skala;
+        addTearDown(tester.view.reset);
+        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+        await siapkan(tester);
+        for (final MapEntry(key: nama, value: buka) in lembar.entries) {
+          await tester.pumpWidget(MaterialApp(
+            key: ValueKey(nama), // dialog sebelumnya ikut tertutup
+            theme: kasirTheme(),
+            builder: keepAboveSystemBars,
+            home: Scaffold(body: Builder(builder: (context) => TextButton(onPressed: () => buka(context), child: const Text('buka')))),
+          ));
+          await tester.tap(find.text('buka'));
+          await tester.pumpAndSettle();
+          expect(tester.takeException(), isNull, reason: nama);
+          final tombol = nama == 'pilih opsi' ? 'Pilih Ukuran, Tingkat kemanisan' : 'Simpan';
+          expect(find.widgetWithText(FilledButton, tombol).hitTestable(), findsOneWidget, reason: '$nama: tombol $tombol terlihat');
+        }
+      });
+    }
+  }
+
+  test('judul dialog 20 dan memakai jenis huruf tema', () {
+    final tema = kasirTheme();
+    final judul = tema.dialogTheme.titleTextStyle!;
+    expect((judul.fontSize, judul.color), (20, Warna.teks));
+    expect(judul.fontFamily, allOf(isNotNull, tema.textTheme.titleLarge!.fontFamily));
+  });
 }
```

## Contoh input dan hasil

Ukuran layar 360 dp lebar, keyboard 300 dp.

| Input | Hasil |
|---|---|
| Dialog Kas masuk / keluar, tinggi 760, huruf 1,0× | Muat (sebelumnya meluber 17 piksel), `Simpan` terlihat |
| Dialog Diskon dari Rp1.250.000, tinggi 640, huruf 1,3× (paling sempit) | Isi dialog bisa digulir, `Simpan` terlihat, tidak meluber |
| Lembar opsi, grup wajib `Ukuran` dan `Tingkat kemanisan` belum dipilih (salah) | Tombol mati bertuliskan `Pilih Ukuran, Tingkat kemanisan`, turun baris dan utuh di dalam layar |
| Lembar opsi, semua grup wajib sudah dipilih | Tombol `Tambah` aktif |
| Diskon tanpa alasan (salah) | `Simpan` tetap mati, sama seperti sebelumnya |

## Kriteria selesai

- [ ] Empat test `dialog dan lembar opsi muat saat keyboard terbuka di ...` lulus.
- [ ] Test `judul dialog 20 dan memakai jenis huruf tema` lulus.
- [ ] `scrollable: true` ada tepat dua kali di `mobile/lib/ui`.
- [ ] `modifier_sheet.dart` tidak lagi memuat `Spacer`.
- [ ] Hanya lima file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek.

```bash
(cd mobile && flutter test -r failures-only test/tampilan_test.dart test/theme_test.dart test/modifier_sheet_test.dart test/pages_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
grep -rn "scrollable: true" mobile/lib/ui
grep -n "Spacer" mobile/lib/ui/modifier_sheet.dart
```

Hasil yang diharapkan: `+39: All tests passed!`, lalu `No issues found!`, lalu dua baris (`cart_page.dart` dan `shift_pages.dart`), lalu `grep` terakhir tidak menampilkan apa pun.

## Berhenti jika

- Baris berawalan `-` di diff tidak ditemukan persis di file.
- Masih ada dialog atau lembar yang meluber setelah semua langkah selesai. Tulis namanya, ukuran layar, dan jumlah pikselnya di laporan.
- Test menulis bahwa file `roboto-regular.ttf` tidak ditemukan. Jangan menambah font ke proyek.
