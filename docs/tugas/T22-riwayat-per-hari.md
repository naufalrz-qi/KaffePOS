# T22: Riwayat dikelompokkan per hari dan void dicoret

- Kotak: B
- Fitur: Layar pendukung kasir (Paket 3)
- Bergantung pada: T21

## Tujuan

Kasir cepat menemukan transaksi di riwayat 7 hari: ada judul `Hari ini`, `Kemarin`, atau tanggalnya, dan nominal rata kanan. Transaksi void tetap menunjukkan nominalnya, dicoret dan diberi label `VOID`.

## Wajib dibaca

- `mobile/lib/ui/history_page.dart`
- `mobile/lib/core/format.dart`: `outletTime`, `jam`, dan `ribuan`
- `mobile/lib/data/sales_store.dart`: `SaleRow` dan `history()`
- `docs/PRD.md`: K-05, K-14, dan K-15

## Boleh diubah

- `mobile/lib/ui/history_page.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Hari dihitung dari jam outlet (`outletTime`), bukan jam UTC dan bukan zona waktu HP.
- `String namaHari(DateTime tanggal, DateTime hariIni)` mengembalikan `Hari ini`, `Kemarin`, atau bentuk `Jumat, 25 Des`. Kedua parameternya tanggal tanpa jam.
- Tidak ada total per hari. Total itu akan membocorkan kas seharusnya sebelum shift ditutup (PRD K-05).
- Daftar tetap `ListView.builder`, dan `payload` hanya dibaca untuk baris yang tampil, karena riwayat bisa ribuan baris.
- Class `SaleDetailPage` tidak berubah: `Void` hanya ada untuk transaksi shift berjalan yang belum void, wajib alasan, dan memakai PIN manager kalau outlet mewajibkan.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, `mobile/lib/print`, dan `backend/`.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T22-riwayat-per-hari.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/history_page.dart`**: kelompok per hari, baris baru, dan fungsi `namaHari`.

```diff
--- a/mobile/lib/ui/history_page.dart
+++ b/mobile/lib/ui/history_page.dart
@@ -25,32 +25,73 @@ class HistoryPage extends StatelessWidget {
               final rows = result.data; // saat dimuat ulang tetap berisi data lama, jadi daftarnya tidak berkedip
               if (rows == null) return const Center(child: CircularProgressIndicator());
               if (rows.isEmpty) return const EmptyState(Icons.receipt_long, 'Belum ada transaksi');
-              final tz = state.snapshot!.outlet.timezone;
-              final error = Theme.of(context).colorScheme.error;
+              final hariIni = _tanggal(state.now());
               return ListView.builder(
                 itemCount: rows.length,
                 itemBuilder: (context, i) {
-                  final s = rows[i];
-                  return ListTile(
-                    leading: CircleAvatar(
-                      backgroundColor: Warna.aksenLembut,
-                      foregroundColor: Warna.diAksenLembut,
-                      child: Icon(paymentIcons[((s.payload['payments'] as List).first as Map)['method']] ?? Icons.receipt_long),
+                  final hari = _tanggal(rows[i].createdAt);
+                  final baris = _baris(context, rows[i]);
+                  if (i > 0 && hari == _tanggal(rows[i - 1].createdAt)) return baris;
+                  return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
+                    Padding(
+                      padding: const EdgeInsets.fromLTRB(16, 16, 16, 4),
+                      child: Semantics(
+                        header: true,
+                        child: Text(namaHari(hari, hariIni),
+                            style: Theme.of(context).textTheme.titleSmall?.copyWith(color: Warna.teksRedup)),
+                      ),
                     ),
-                    title: Text(s.receiptNo),
-                    subtitle: Text('${tanggalJam(outletTime(s.createdAt, tz))}${s.shiftId == state.shift?.id ? ' · shift ini' : ''}'),
-                    trailing: Text(s.voided ? 'VOID' : ribuan(s.total),
-                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: s.voided ? error : null)),
-                    onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => SaleDetailPage(state, s))),
-                  );
+                    baris,
+                  ]);
                 },
               );
             },
           ),
         ),
       );
+
+  /// Tanggal di outlet, tanpa jam.
+  DateTime _tanggal(DateTime t) {
+    final lokal = outletTime(t, state.snapshot!.outlet.timezone);
+    return DateTime.utc(lokal.year, lokal.month, lokal.day);
+  }
+
+  Widget _baris(BuildContext context, SaleRow s) {
+    final huruf = Theme.of(context).textTheme;
+    final waktu = jam(outletTime(s.createdAt, state.snapshot!.outlet.timezone));
+    return ListTile(
+      leading: CircleAvatar(
+        backgroundColor: s.voided ? Warna.bahaya : Warna.aksenLembut,
+        foregroundColor: s.voided ? Warna.diBahaya : Warna.diAksenLembut,
+        child: Icon(paymentIcons[((s.payload['payments'] as List).first as Map)['method']] ?? Icons.receipt_long),
+      ),
+      title: Row(children: [
+        Expanded(child: FittedBox(fit: BoxFit.scaleDown, alignment: Alignment.centerLeft, child: Text(s.receiptNo))),
+        const SizedBox(width: 8),
+        Text(ribuan(s.total),
+            style: s.voided
+                ? huruf.titleMedium?.copyWith(color: Warna.teksRedup, decoration: TextDecoration.lineThrough)
+                : huruf.titleMedium),
+      ]),
+      subtitle: Row(children: [
+        Expanded(child: Text('$waktu${s.shiftId == state.shift?.id ? ' · shift ini' : ''}')),
+        if (s.voided) Text('VOID', style: huruf.titleSmall?.copyWith(color: Warna.diBahaya)),
+      ]),
+      onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => SaleDetailPage(state, s))),
+    );
+  }
 }
 
+const _hari = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'];
+const _bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
+
+/// Judul kelompok di riwayat: "Hari ini", "Kemarin", atau "Kamis, 24 Des".
+String namaHari(DateTime tanggal, DateTime hariIni) => switch (hariIni.difference(tanggal).inDays) {
+      0 => 'Hari ini',
+      1 => 'Kemarin',
+      _ => '${_hari[tanggal.weekday - 1]}, ${tanggal.day} ${_bulan[tanggal.month - 1]}',
+    };
+
 /// Detail struk + void (PRD K-14). Void hanya untuk transaksi shift berjalan.
 class SaleDetailPage extends StatelessWidget {
   const SaleDetailPage(this.state, this.sale, {super.key});
```

**`mobile/test/tampilan_test.dart`**: satu test di dua ukuran huruf, dengan transaksi sungguhan di sekitar tengah malam.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -3,6 +3,7 @@ import 'dart:io';
 import 'package:flutter/services.dart';
 import 'package:flutter_test/flutter_test.dart';
 import 'package:kasir/app/app_state.dart';
+import 'package:kasir/data/sales_store.dart';
 import 'package:kasir/data/snapshot.dart';
 import 'package:kasir/sync/api.dart';
 import 'package:kasir/ui/app.dart';
@@ -314,6 +315,64 @@ void main() {
       expect(tester.getRect(find.byType(SnackBar)).overlaps(tester.getRect(find.text('Rp50.000'))), isFalse);
     });
 
+    testWidgets('riwayat dikelompokkan per hari, void dicoret dan diberi label, huruf ×$skala', (tester) async {
+      tester.view.physicalSize = const Size(720, 1520);
+      tester.view.devicePixelRatio = 2;
+      tester.platformDispatcher.textScaleFactorTestValue = skala;
+      addTearDown(tester.view.reset);
+      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+      await siapkan(tester);
+      var waktu = DateTime.utc(2026, 12, 24, 3);
+      final riwayat = AppState(store: state.store, api: Api('http://server/api/v1'), autoSync: false, clock: () => waktu)
+        ..snapshot = state.snapshot
+        ..staff = state.staff;
+      await tester.runAsync(() async {
+        await riwayat.store.saveSnapshot(1, stampSnapshot());
+        await riwayat.openShift(0);
+        // 16.59 UTC = 23.59 WIB, 17.01 UTC = 00.01 WIB hari berikutnya: dikelompokkan menurut jam outlet.
+        for (final (jam, qty) in [
+          (DateTime.utc(2026, 12, 24, 16, 59), 1),
+          (DateTime.utc(2026, 12, 24, 17, 1), 2),
+          (DateTime.utc(2026, 12, 26, 3), 900),
+          (DateTime.utc(2026, 12, 27, 3), 4),
+        ]) {
+          waktu = jam;
+          riwayat.cart.add(riwayat.snapshot!.products[1], const [], qty: qty);
+          await riwayat.checkout({'method': 'QRIS', 'tendered': null, 'change': null, 'reference': null});
+        }
+        await riwayat.voidSale((await riwayat.history())[1], 'salah pesan');
+      });
+      await tester.pumpWidget(MaterialApp(theme: kasirTheme(), builder: keepAboveSystemBars, home: HistoryPage(riwayat)));
+      for (var i = 0; i < 100 && find.byType(ListTile).evaluate().isEmpty; i++) {
+        await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
+        await tester.pump();
+      }
+      expect(tester.takeException(), isNull);
+
+      final urutan = ['Hari ini', '60.000', 'Kemarin', '13.500.000', 'Jumat, 25 Des', '30.000', 'Kamis, 24 Des', '15.000'];
+      final posisi = [for (final t in urutan) tester.getRect(find.text(t))];
+      expect([for (final p in posisi) p.top], orderedEquals([for (final p in posisi) p.top]..sort()));
+      expect({for (final i in [1, 3, 5, 7]) posisi[i].right.round()}, hasLength(1), reason: 'nominal rata kanan');
+      TextDecoration? coret(String nominal) => tester.widget<Text>(find.text(nominal)).style?.decoration;
+      expect((coret('13.500.000'), coret('60.000')), (TextDecoration.lineThrough, TextDecoration.none));
+      expect(tester.getRect(find.text('VOID')).top, greaterThan(posisi[3].top)); // satu label, di baris yang dicoret
+      expect(find.text('23:59 · shift ini'), findsOneWidget);
+
+      await tester.tap(find.text('60.000'));
+      await tester.pumpAndSettle();
+      expect(tester.takeException(), isNull);
+      final tombolVoid = find.widgetWithText(StackedButton, 'Void');
+      expect(tombolVoid.hitTestable(), findsOneWidget);
+
+      final [terbaru, sudahVoid, ...] = (await tester.runAsync(riwayat.history))!;
+      Future<void> buka(SaleRow s) => tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), home: SaleDetailPage(riwayat, s)));
+      await buka(sudahVoid);
+      expect(tombolVoid, findsNothing);
+      riwayat.shift = null; // shift-nya sudah ditutup
+      await buka(terbaru);
+      expect(tombolVoid, findsNothing);
+    });
+
     testWidgets('angka kembalian terlihat tanpa menggulir, huruf ×$skala', (tester) async {
       tester.view.devicePixelRatio = 2;
       tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Transaksi 24 Des 16.59 UTC dan 17.01 UTC, outlet WIB, dilihat 27 Des | Yang pertama di `Kamis, 24 Des` pukul `23:59`, yang kedua di `Jumat, 25 Des` |
| Transaksi Rp13.500.000 yang sudah void | `13.500.000` dicoret, `VOID` di bawahnya |
| Detail transaksi yang sudah void, atau dari shift yang sudah ditutup (salah) | Tidak ada tombol `Void` |
| Belum ada transaksi | `Belum ada transaksi`, seperti sekarang |

## Kriteria selesai

- [ ] Test `riwayat dikelompokkan per hari, void dicoret dan diberi label` lulus di kedua ukuran huruf.
- [ ] Class `SaleDetailPage` sama dengan sebelum kartu ini.
- [ ] Tidak ada baris test yang dihapus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/pages_test.dart test/tampilan_test.dart)
_isi_detail() { awk '/^class SaleDetailPage/,0'; }; diff <(git show HEAD:mobile/lib/ui/history_page.dart | _isi_detail) <(_isi_detail < mobile/lib/ui/history_page.dart) && echo "isi_detail sama"
git diff -- mobile/test | grep "^-[^-]"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+49: All tests passed!`, lalu `isi_detail sama`, lalu kosong, lalu `No issues found!`, lalu hanya dua file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Perintah pembanding `SaleDetailPage` mengeluarkan baris apa pun selain `isi_detail sama`.
