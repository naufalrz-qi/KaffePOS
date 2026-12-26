# T19: PIN diketik di lembar bawah dengan tombol angka besar

- Kotak: C
- Fitur: Layar pendukung kasir (Paket 3)
- Bergantung pada: T18

## Tujuan

Kasir mengetik PIN dengan jempol satu tangan. Dialog di tengah layar diganti lembar dari bawah dengan enam titik dan tombol angka setinggi 64 dp. Dipakai saat login, void, dan diskon.

Kotak C karena menyangkut login dan hak akses: PIN yang salah kirim atau lembar yang tertutup sendiri membuat kasir tidak bisa masuk.

## Wajib dibaca

- `mobile/lib/ui/widgets.dart`: `askPin` dan `_PinDialog`
- Tiga pemakai `askPin`: `mobile/lib/ui/start_pages.dart` (`_login`), `mobile/lib/ui/history_page.dart` (`_void`), dan `mobile/lib/ui/cart_page.dart` (diskon)
- `mobile/test/widgets_test.dart`: dua test tentang dialog PIN

## Boleh diubah

- `mobile/lib/ui/widgets.dart` (ubah)
- `mobile/test/widgets_test.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `Future<String?> askPin(BuildContext context, String title)` tetap mengembalikan 6 digit sebagai teks, atau `null` kalau dibatalkan. Ketiga pemakainya tidak diubah.
- Angka keenam langsung menutup lembar dan mengirim PIN. Tidak ada tombol "OK".
- Lembar hanya batal lewat `Batal` atau tombol kembali HP. Sentuhan di luar lembar dan tarikan ke bawah tidak menutupnya.
- Pesan PIN salah tetap muncul sebagai pesan di bawah layar setelah lembar tertutup, seperti sekarang. Aturan terkunci 5 menit setelah 5 kali salah (PRD K-02) tidak disentuh.
- PIN tidak pernah ditampilkan sebagai angka, juga tidak dibacakan pembaca layar. Pembaca layar hanya menyebut `PIN terisi 3 dari 6 angka`.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, `mobile/lib/print`, dan `backend/`.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T19-lembar-pin.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/widgets.dart`**: `_PinDialog` diganti `_LembarPin`. Isi `_tap` tidak berubah.

```diff
--- a/mobile/lib/ui/widgets.dart
+++ b/mobile/lib/ui/widgets.dart
@@ -212,20 +212,26 @@ Future<String?> askText(BuildContext context, String title, {String initial = ''
   );
 }
 
-/// Dialog PIN 6 digit dengan tombol angka besar (PRD K-02). Mengembalikan PIN, atau null jika batal.
-Future<String?> askPin(BuildContext context, String title) =>
-    showDialog<String>(context: context, barrierDismissible: false, builder: (_) => _PinDialog(title));
+/// Lembar PIN 6 digit dengan tombol angka besar (PRD K-02). Mengembalikan PIN, atau null jika batal.
+Future<String?> askPin(BuildContext context, String title) => showModalBottomSheet<String>(
+      context: context,
+      isScrollControlled: true,
+      useSafeArea: true,
+      isDismissible: false, // sentuhan yang meleset saat mengetik tidak menutup lembar
+      enableDrag: false,
+      builder: (_) => _LembarPin(title),
+    );
 
-class _PinDialog extends StatefulWidget {
-  const _PinDialog(this.title);
+class _LembarPin extends StatefulWidget {
+  const _LembarPin(this.title);
 
   final String title;
 
   @override
-  State<_PinDialog> createState() => _PinDialogState();
+  State<_LembarPin> createState() => _LembarPinState();
 }
 
-class _PinDialogState extends State<_PinDialog> {
+class _LembarPinState extends State<_LembarPin> {
   var _pin = '';
 
   void _tap(String key) {
@@ -240,45 +246,51 @@ class _PinDialogState extends State<_PinDialog> {
   }
 
   @override
-  Widget build(BuildContext context) => AlertDialog(
-        title: Text(widget.title),
-        content: SizedBox(
-          width: 300,
-          child: Column(mainAxisSize: MainAxisSize.min, children: [
-            Text('●' * _pin.length + '○' * (6 - _pin.length),
-                style: TextStyle(fontSize: 28, letterSpacing: 8, color: Theme.of(context).colorScheme.primary)),
-            const SizedBox(height: 12),
-            for (final row in const [
-              ['1', '2', '3'],
-              ['4', '5', '6'],
-              ['7', '8', '9'],
-              ['batal', '0', 'hapus'],
-            ])
-              Row(children: [
-                for (final key in row)
-                  Expanded(
-                    child: Padding(
-                      padding: const EdgeInsets.all(4),
-                      child: SizedBox(
-                        height: 56,
-                        // Tanpa padding bawaan 24 dp kiri-kanan: di HP 360 dp tombolnya cuma ~69 dp
-                        // dan "Batal" pecah jadi dua baris.
-                        child: FilledButton.tonal(
-                          style: FilledButton.styleFrom(padding: EdgeInsets.zero),
-                          onPressed: () => _tap(key),
-                          child: key == 'hapus'
-                              ? const Icon(Icons.backspace_outlined)
-                              : FittedBox(
-                                  fit: BoxFit.scaleDown,
-                                  child: Text(key == 'batal' ? 'Batal' : key, style: const TextStyle(fontSize: 22)),
-                                ),
-                        ),
-                      ),
-                    ),
-                  ),
-              ]),
-          ]),
+  Widget build(BuildContext context) {
+    final huruf = Theme.of(context).textTheme;
+    return SingleChildScrollView(
+      padding: const EdgeInsets.fromLTRB(16, 24, 16, 16),
+      child: Column(mainAxisSize: MainAxisSize.min, children: [
+        Text(widget.title, textAlign: TextAlign.center, style: huruf.titleLarge),
+        const SizedBox(height: 16),
+        Semantics(
+          label: 'PIN terisi ${_pin.length} dari 6 angka',
+          child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [for (var i = 0; i < 6; i++) _titik(i < _pin.length)]),
+        ),
+        const SizedBox(height: 16),
+        for (final row in const [
+          ['1', '2', '3'],
+          ['4', '5', '6'],
+          ['7', '8', '9'],
+          ['batal', '0', 'hapus'],
+        ])
+          Row(children: [for (final key in row) Expanded(child: Padding(padding: const EdgeInsets.all(4), child: _tombol(key, huruf)))]),
+      ]),
+    );
+  }
+
+  Widget _titik(bool terisi) => Container(
+        width: 16,
+        height: 16,
+        margin: const EdgeInsets.symmetric(horizontal: 8),
+        decoration: BoxDecoration(
+          shape: BoxShape.circle,
+          color: terisi ? Warna.aksen : null,
+          border: Border.all(color: terisi ? Warna.aksen : Warna.garisIsian, width: 2),
+        ),
+      );
+
+  Widget _tombol(String key, TextTheme huruf) => FilledButton(
+        style: FilledButton.styleFrom(
+          fixedSize: const Size.fromHeight(64),
+          padding: EdgeInsets.zero, // padding bawaan 24 dp membuat "Batal" pecah jadi dua baris di HP 360 dp
+          backgroundColor: Warna.latar,
+          foregroundColor: key.length == 1 ? Warna.teks : Warna.teksRedup,
         ),
+        onPressed: () => _tap(key),
+        child: key == 'hapus'
+            ? const Icon(Icons.backspace_outlined, semanticLabel: 'Hapus')
+            : FittedBox(fit: BoxFit.scaleDown, child: Text(key == 'batal' ? 'Batal' : key, style: huruf.headlineSmall)),
       );
 }
 
```

**`mobile/test/widgets_test.dart`**: satu test baru. Dua test lama tetap dan tidak diubah.

```diff
--- a/mobile/test/widgets_test.dart
+++ b/mobile/test/widgets_test.dart
@@ -29,6 +29,31 @@ void main() {
     expect(find.text('PIN Andi'), findsNothing);
   });
 
+  testWidgets('lembar PIN hanya batal lewat Batal atau tombol kembali, bukan karena sentuhan yang meleset', (tester) async {
+    var hasil = <String?>[];
+    await tester.pumpWidget(MaterialApp(
+      home: Builder(
+        builder: (context) =>
+            TextButton(onPressed: () async => hasil.add(await askPin(context, 'PIN Andi')), child: const Text('buka')),
+      ),
+    ));
+    for (final batal in [() => tester.tap(find.text('Batal')), tester.binding.handlePopRoute]) {
+      await tester.tap(find.text('buka'));
+      await tester.pumpAndSettle();
+      await tester.tap(find.widgetWithText(FilledButton, '1'));
+      await tester.pump();
+      expect(find.bySemanticsLabel('PIN terisi 1 dari 6 angka'), findsOneWidget);
+      await tester.tapAt(const Offset(20, 20)); // di luar lembar
+      await tester.drag(find.text('PIN Andi'), const Offset(0, 400));
+      await tester.pumpAndSettle();
+      expect(find.text('PIN Andi'), findsOneWidget);
+      await batal();
+      await tester.pumpAndSettle();
+      expect(find.text('PIN Andi'), findsNothing);
+    }
+    expect(hasil, [null, null]);
+  });
+
   testWidgets('tombol Batal di dialog PIN tetap satu baris di layar 360 dp', (tester) async {
     tester.view.physicalSize = const Size(720, 1600);
     tester.view.devicePixelRatio = 2;
```

**`mobile/test/tampilan_test.dart`**: satu test baru di dua ukuran huruf.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -16,6 +16,7 @@ import 'package:kasir/ui/shift_pages.dart';
 import 'package:kasir/ui/start_pages.dart';
 import 'package:kasir/ui/success_page.dart';
 import 'package:kasir/ui/theme.dart';
+import 'package:kasir/ui/widgets.dart';
 import 'package:material_ui/material_ui.dart';
 
 import 'fixtures.dart';
@@ -134,6 +135,32 @@ void main() {
     }
   }
 
+  for (final skala in const [1.0, 1.3]) {
+    testWidgets('lembar PIN: 12 tombol besar terlihat semua di 360×640, huruf ×$skala', (tester) async {
+      tester.view.physicalSize = const Size(720, 1280);
+      tester.view.devicePixelRatio = 2;
+      tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
+      tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
+      tester.platformDispatcher.textScaleFactorTestValue = skala;
+      addTearDown(tester.view.reset);
+      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+      await tester.pumpWidget(MaterialApp(
+        theme: kasirTheme(),
+        builder: keepAboveSystemBars,
+        home: Builder(builder: (context) => TextButton(onPressed: () => askPin(context, 'PIN manager untuk diskon'), child: const Text('buka'))),
+      ));
+      await tester.tap(find.text('buka'));
+      await tester.pumpAndSettle();
+      expect(tester.takeException(), isNull);
+      final tombol = find.byType(FilledButton).hitTestable();
+      expect(tombol, findsNWidgets(12));
+      for (final t in tombol.evaluate()) {
+        expect((t.size!.width >= 96, t.size!.height), (true, 64.0));
+      }
+      expect(find.text('PIN manager untuk diskon').hitTestable(), findsOneWidget);
+    });
+  }
+
   testWidgets('mencari menu dengan keyboard terbuka: produk masih terlihat utuh di 360×640, huruf ×1.3', (tester) async {
     tester.view.physicalSize = const Size(720, 1280);
     tester.view.devicePixelRatio = 2;
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Ketuk 1 2 3 4 5, hapus, 9 0 | `askPin` mengembalikan `123490` |
| Ketuk 1, lalu sentuh di luar lembar atau tarik ke bawah (salah) | Lembar tetap terbuka, satu titik tetap terisi |
| Ketuk 1, lalu `Batal` atau tombol kembali HP | `askPin` mengembalikan `null` |
| Layar 360×640 dp, huruf 1,3× | 12 tombol terlihat semua, masing-masing 64 dp |

## Kriteria selesai

- [ ] Test `dialog PIN mengembalikan 6 digit yang diketuk (dengan hapus)` dan `tombol Batal di dialog PIN tetap satu baris di layar 360 dp` lulus tanpa diubah.
- [ ] Test `lembar PIN hanya batal lewat Batal atau tombol kembali, bukan karena sentuhan yang meleset` lulus.
- [ ] Test `lembar PIN: 12 tombol besar terlihat semua di 360×640` lulus di kedua ukuran huruf.
- [ ] Isi method `_tap` sama dengan sebelum kartu ini.
- [ ] Tidak ada baris test yang dihapus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/tampilan_test.dart test/widgets_test.dart)
_isi_tap() { awk '/void _tap\(String key\)/,/^  }/'; }; diff <(git show HEAD:mobile/lib/ui/widgets.dart | _isi_tap) <(_isi_tap < mobile/lib/ui/widgets.dart) && echo "isi_tap sama"
git diff -- mobile/test | grep "^-[^-]"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+24: All tests passed!`, lalu `isi_tap sama`, lalu kosong, lalu `No issues found!`, lalu hanya tiga file di atas dan file di `docs/tugas/`.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Perintah pembanding `_tap` mengeluarkan baris apa pun selain `isi_tap sama`.
