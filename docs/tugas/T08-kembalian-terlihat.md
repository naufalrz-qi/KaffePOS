# T08: Angka kembalian terlihat walau huruf HP diperbesar

- Kotak: A
- Fitur: Fondasi gaya app kasir (Paket 1)
- Bergantung pada: T07

## Tujuan

Di HP lebar 360 dp dengan huruf diperbesar 1,3×, kasir langsung melihat angka kembalian di layar Pembayaran dan layar Berhasil tanpa menggulir. Ini memperbaiki temuan Gerbang T06 putaran kedua.

## Wajib dibaca

- `mobile/lib/ui/payment_page.dart` baris 57–80: tombol nominal cepat dan kotak kembalian
- `mobile/lib/ui/success_page.dart` baris 48–84: isi layar Berhasil
- `mobile/test/tampilan_test.dart`: seluruh file, tempat menambah test

## Boleh diubah

- `mobile/lib/ui/payment_page.dart` (ubah)
- `mobile/lib/ui/success_page.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah, hanya menambah)

File lain tidak boleh diubah.

## Kontrak

- Teks kembalian di kedua layar dibungkus `FittedBox(fit: BoxFit.scaleDown)`, jadi mengecil di satu baris dan tidak turun baris.
- Tombol nominal cepat (`ActionChip`) memakai `labelStyle: const TextStyle(fontSize: 14)`. Hanya ukurannya yang ditulis, supaya jenis huruf dan warna tetap mengikuti tema.
- `mobile/lib/ui/theme.dart` tidak diubah, supaya tombol pilihan di lembar opsi tidak ikut mengecil.
- Method `_pay` di `payment_page.dart` tidak disentuh, begitu juga hitungan `enough`, `tendered - total`, dan `total - tendered`.
- Susunan layar tidak berubah. Memindahkan tempat kembalian adalah bagian Paket 2.
- Test yang sudah ada di `tampilan_test.dart` tidak diubah.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan tidak boleh berubah satu huruf pun, karena dicari oleh test.
- Tidak menambah paket di `pubspec.yaml`.
- Nama dan komentar kode memakai Bahasa Indonesia, seperti di diff.

## Langkah

Cara membaca blok diff: baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi dan tidak berubah. Tanda `+`/`-` di kolom pertama tidak ikut ditulis ke file. Angka di `@@` adalah nomor baris sebelum dan sesudah.

1. `mobile/lib/ui/payment_page.dart`:

```diff
@@ -63,4 +63,5 @@
             for (final v in quickAmounts(total))
               ActionChip(
+                labelStyle: const TextStyle(fontSize: 14), // 16 membuat tombolnya turun baris di huruf besar
                 label: Text(v == total ? 'Uang pas' : ribuan(v)),
                 onPressed: () => setState(() => _tendered.text = '$v'),
@@ -75,7 +76,12 @@
                 borderRadius: BorderRadius.circular(16),
               ),
-              child: Text(enough ? 'Kembalian ${rp(tendered - total)}' : 'Kurang ${rp(total - tendered)}',
-                  style: TextStyle(
-                      fontSize: 24, fontWeight: FontWeight.bold, color: enough ? Warna.diAksenLembut : Warna.diBahaya)),
+              // Mengecil, bukan turun baris: angka kembalian tidak boleh tertutup tombol Selesai.
+              child: FittedBox(
+                fit: BoxFit.scaleDown,
+                alignment: Alignment.centerLeft,
+                child: Text(enough ? 'Kembalian ${rp(tendered - total)}' : 'Kurang ${rp(total - tendered)}',
+                    style: TextStyle(
+                        fontSize: 24, fontWeight: FontWeight.bold, color: enough ? Warna.diAksenLembut : Warna.diBahaya)),
+              ),
             ),
         ] else ...[
```

2. `mobile/lib/ui/success_page.dart`:

```diff
@@ -71,5 +71,9 @@
                         padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                         decoration: const BoxDecoration(color: Warna.aksenLembut, borderRadius: BorderRadius.all(Radius.circular(999))),
-                        child: Text('Kembalian ${rp(pay['change'] as int)}', style: text.headlineSmall?.copyWith(color: Warna.diAksenLembut)),
+                        // Mengecil, bukan turun baris: angka kembalian harus terlihat tanpa menggulir.
+                        child: FittedBox(
+                          fit: BoxFit.scaleDown,
+                          child: Text('Kembalian ${rp(pay['change'] as int)}', style: text.headlineSmall?.copyWith(color: Warna.diAksenLembut)),
+                        ),
                       ),
                     ],
```

3. `mobile/test/tampilan_test.dart`: tambahkan test baru tepat sebelum test `judul dialog 20 dan memakai jenis huruf tema`.

```diff
@@ -134,4 +134,38 @@
   }
 
+  /// Kembalian harus utuh tanpa menggulir. Tidak meluber saja belum cukup: isinya bisa tergulir ke balik tombol.
+  for (final skala in const [1.0, 1.3]) {
+    testWidgets('angka kembalian terlihat tanpa menggulir, huruf ×$skala', (tester) async {
+      tester.view.devicePixelRatio = 2;
+      tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
+      tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
+      tester.platformDispatcher.textScaleFactorTestValue = skala;
+      addTearDown(tester.view.reset);
+      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+      await siapkan(tester);
+      final [esKopi, americano] = state.snapshot!.products;
+      state.cart
+        ..clear()
+        ..add(esKopi, const [], qty: 6)
+        ..add(americano, const []); // Rp123.000: enam nominal cepat, jumlah terbanyak
+
+      Future<void> periksa(double tinggi, Widget halaman, String kembalian, Type area) async {
+        tester.view.physicalSize = Size(360, tinggi) * 2;
+        await tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), builder: keepAboveSystemBars, home: halaman));
+        if (halaman is PaymentPage) await tester.tap(find.text('200.000'));
+        await tester.pumpAndSettle();
+        expect(tester.getRect(find.text(kembalian)).bottom, lessThanOrEqualTo(tester.getRect(find.byType(area)).bottom),
+            reason: '$kembalian di tinggi $tinggi');
+      }
+
+      for (final tinggi in const [720.0, 760.0]) {
+        await periksa(tinggi, PaymentPage(state), 'Kembalian Rp77.000', ListView);
+      }
+      for (final tinggi in const [640.0, 760.0]) {
+        await periksa(tinggi, SuccessPage(state, _sale), 'Kembalian Rp50.000', SingleChildScrollView);
+      }
+    });
+  }
+
   test('judul dialog 20 dan memakai jenis huruf tema', () {
     final tema = kasirTheme();
```

## Contoh input dan hasil

Layar lebar 360 dp, huruf 1,3×, bar sistem 24 dan 48 dp.

| Input | Hasil |
|---|---|
| Pembayaran, tinggi 760, total Rp123.000, ketuk `200.000` | `Kembalian Rp77.000` utuh di satu baris, di atas tombol `Selesai` |
| Pembayaran, tinggi 720 (batas terkecil yang dijamin), input sama | `Kembalian Rp77.000` utuh |
| Berhasil, tinggi 640, member dengan `QR kartu member`, kembalian 50.000 | `Kembalian Rp50.000` utuh di atas tombol `QR kartu member` |
| Pembayaran, total Rp50.000, diterima 40000 (salah) | `Kurang Rp10.000`, `Selesai` mati, sama seperti sebelumnya |

## Kriteria selesai

- [ ] Dua test `angka kembalian terlihat tanpa menggulir, huruf ×...` lulus.
- [ ] `FittedBox` ada satu kali di `success_page.dart`, dan bertambah satu di `payment_page.dart`.
- [ ] Hanya tiga file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek.

```bash
(cd mobile && flutter test -r failures-only test/tampilan_test.dart test/pages_test.dart test/member_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
grep -c "FittedBox" mobile/lib/ui/payment_page.dart mobile/lib/ui/success_page.dart
```

Hasil yang diharapkan: `+38: All tests passed!`, lalu `No issues found!`, lalu `mobile/lib/ui/payment_page.dart:2` dan `mobile/lib/ui/success_page.dart:1`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- Baris berawalan `-` di diff tidak ditemukan persis di file.
- Test baru masih gagal setelah semua langkah selesai. Tulis teks kembalian dan tinggi layarnya di laporan.
- Test menulis bahwa file `roboto-regular.ttf` tidak ditemukan. Jangan menambah font ke proyek.
