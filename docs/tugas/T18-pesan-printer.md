# T18: Pesan printer gagal tidak menutupi tombol Transaksi baru

- Kotak: A
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T16

## Tujuan

Kalau struk gagal dicetak otomatis, kasir bisa langsung menekan `Transaksi baru`. Sekarang pesan printer menutupi tombol itu sekitar 4 detik.

## Wajib dibaca

- `mobile/lib/ui/success_page.dart`: `build()`
- `mobile/test/tampilan_test.dart`: fungsi `siapkan` dan test `angka kembalian terlihat tanpa menggulir`

## Boleh diubah

- `mobile/lib/ui/success_page.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Hanya `Transaksi baru` yang pindah ke `bottomNavigationBar`. Snackbar mengambang hanya menghindari bagian itu, tidak menghindari isi `body`.
- `Cetak`, `Bagikan`, dan `QR kartu member` tetap di `body`. Kalau ikut dipindah, pesannya naik dan menutupi angka kembalian di HP pendek.
- Label dan `onPressed` semua tombol tidak berubah. Cetak otomatis di `initState` dan isi pesan printer juga tidak berubah.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, `mobile/lib/print`, dan `backend/`.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T18-pesan-printer.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/success_page.dart`**: `Transaksi baru` pindah ke `bottomNavigationBar`. Posisinya di layar tidak berubah.

```diff
--- a/mobile/lib/ui/success_page.dart
+++ b/mobile/lib/ui/success_page.dart
@@ -47,7 +47,7 @@ class _SuccessPageState extends State<SuccessPage> {
     return Scaffold(
       body: SafeArea(
         child: Padding(
-          padding: const EdgeInsets.all(24),
+          padding: const EdgeInsets.fromLTRB(24, 24, 24, 12),
           child: Column(children: [
             Expanded(
               child: Center(
@@ -102,15 +102,18 @@ class _SuccessPageState extends State<SuccessPage> {
                     onPressed: () => shareLines(_lines, url: receiptCardUrl(widget.sale)), icon: const Icon(Icons.share), label: const Text('Bagikan')),
               ),
             ]),
-            const SizedBox(height: 12),
-            TombolUtama(
-              icon: Icons.add,
-              label: 'Transaksi baru',
-              onPressed: () => Navigator.pop(context),
-            ),
           ]),
         ),
       ),
+      // Di bottomNavigationBar, karena hanya bagian itu yang dihindari snackbar (misalnya saat cetak otomatis gagal).
+      bottomNavigationBar: Padding(
+        padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
+        child: TombolUtama(
+          icon: Icons.add,
+          label: 'Transaksi baru',
+          onPressed: () => Navigator.pop(context),
+        ),
+      ),
     );
   }
 }
```

**`mobile/test/tampilan_test.dart`**: satu test baru di kedua ukuran huruf, lewat cetak otomatis yang gagal sungguhan.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -198,6 +198,35 @@ void main() {
       }
     });
 
+    testWidgets('cetak otomatis gagal: pesannya tidak menutupi Transaksi baru dan kembalian, huruf ×$skala', (tester) async {
+      tester.view.devicePixelRatio = 2;
+      tester.view.physicalSize = const Size(360, 640) * 2;
+      tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
+      tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
+      tester.platformDispatcher.textScaleFactorTestValue = skala;
+      addTearDown(tester.view.reset);
+      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+      const printer = MethodChannel('kaffepos/printer');
+      final kanal = tester.binding.defaultBinaryMessenger;
+      kanal.setMockMethodCallHandler(printer,
+          (_) async => throw PlatformException(code: 'io', message: 'read failed, socket might closed or timeout, read ret: -1'));
+      addTearDown(() => kanal.setMockMethodCallHandler(printer, null));
+      await siapkan(tester);
+      final sale = (await tester.runAsync(() async {
+        await state.store.saveSnapshot(1, stampSnapshot());
+        await state.openShift(0);
+        return state.checkout({'method': 'CASH', 'tendered': 1000000, 'change': 50000, 'reference': null});
+      }))!;
+      state.printer.address = 'AA:BB'; // printer sudah dipilih, jadi struk dicetak otomatis
+
+      await tester.pumpWidget(MaterialApp(
+          theme: kasirTheme(), builder: keepAboveSystemBars, home: SuccessPage(state, {...sale, 'local': _sale['local']})));
+      await tester.pumpAndSettle();
+      expect(find.textContaining('Printer gagal (read failed'), findsOneWidget);
+      expect(find.text('Transaksi baru').hitTestable(), findsOneWidget);
+      expect(tester.getRect(find.byType(SnackBar)).overlaps(tester.getRect(find.text('Rp50.000'))), isFalse);
+    });
+
     testWidgets('angka kembalian terlihat tanpa menggulir, huruf ×$skala', (tester) async {
       tester.view.devicePixelRatio = 2;
       tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Cetak otomatis gagal (salah), 360×640 dp, huruf 1,0× dan 1,3× | Pesan `Printer gagal (…). Transaksi tetap tersimpan; cetak ulang dari Riwayat.` tampil; `Transaksi baru` bisa diketuk dan `Rp50.000` tidak tertutup |
| Cetak otomatis berhasil | Tidak ada pesan, tampilan sama seperti sebelum kartu ini |

## Kriteria selesai

- [ ] Test `cetak otomatis gagal: pesannya tidak menutupi Transaksi baru dan kembalian` lulus di kedua ukuran huruf.
- [ ] Test `angka kembalian terlihat tanpa menggulir` tetap lulus tanpa diubah.
- [ ] Tidak ada baris test yang dihapus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/member_test.dart test/pages_test.dart test/tampilan_test.dart)
git diff -- mobile/test | grep "^-[^-]"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+53: All tests passed!`, lalu kosong, lalu `No issues found!`, lalu hanya dua file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
