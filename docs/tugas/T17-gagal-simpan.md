# T17: Pesan gagal simpan tidak menutupi tombol Selesai

- Kotak: B
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T15

## Tujuan

Kalau transaksi gagal disimpan, kasir bisa membaca pesannya dan langsung menekan `Selesai` lagi. Sekarang pesannya menutupi tombol dan angka kembalian sekitar 4 detik (temuan 1 Gerbang T16).

## Wajib dibaca

- `mobile/lib/ui/payment_page.dart`: `build()` dan `_pay`
- `mobile/lib/ui/widgets.dart`: fungsi `snack`
- `mobile/lib/ui/success_page.dart`: `initState`
- `docs/tugas/PAPAN.md`: bagian Catatan, temuan 1

## Boleh diubah

- `mobile/lib/ui/payment_page.dart` (ubah)
- `mobile/lib/ui/widgets.dart` (ubah)
- `mobile/lib/ui/success_page.dart` (ubah)
- `mobile/test/pages_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Method `_pay` tidak boleh berubah satu huruf pun.
- Syarat aktif dan label tombol utama tidak berubah: `_busy || (cash && tendered < total) ? null : () => _pay(total, tendered)`.
- Baris kembalian dan tombol utama berada di `bottomNavigationBar`, dengan jarak bawah `12 + MediaQuery.viewInsetsOf(context).bottom`. Ini mencabut larangan di Kontrak T13. Larangan itu dibuat karena `bottomNavigationBar` tertutup keyboard, dan `viewInsets` mengatasi hal itu. Snackbar mengambang hanya menghindari `bottomNavigationBar`, tidak menghindari isi `body`.
- Semua pesan lewat `snack` paling banyak 5 baris, lalu dipotong dengan `…`. Tanpa batas ini, pesan error database yang ratusan huruf keluar dari atas layar saat keyboard terbuka. Pesan tetap di app paling panjang 3 baris, dan pesan printer dengan rincian error 5 baris, keduanya di huruf 1,3×.
- Layar Berhasil membersihkan pesan dari layar sebelumnya. Tanpa ini, kasir yang mencoba lagi dan berhasil masih melihat "Transaksi gagal disimpan" di layar Berhasil, dan bisa memasukkan transaksi yang sama dua kali.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, dan `backend/`.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T17-gagal-simpan.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/payment_page.dart`**: kembalian dan tombol utama pindah ke `bottomNavigationBar`. `_pay` tidak ikut berubah.

```diff
--- a/mobile/lib/ui/payment_page.dart
+++ b/mobile/lib/ui/payment_page.dart
@@ -37,44 +37,41 @@ class _PaymentPageState extends State<PaymentPage> {
     final huruf = Theme.of(context).textTheme;
     return Scaffold(
       appBar: AppBar(title: const Text('Pembayaran')),
-      // Kembalian dan tombol utama di luar daftar yang bisa digulir, dan di atas keyboard: keduanya selalu terlihat.
-      body: Column(children: [
-        Expanded(
-          child: ListView(padding: const EdgeInsets.all(16), children: [
-            Text('Total · ${cart.itemCount} item',
-                textAlign: TextAlign.center, style: huruf.bodyMedium?.copyWith(color: Warna.teksRedup)),
-            FittedBox(fit: BoxFit.scaleDown, child: Text(rp(total), style: huruf.displaySmall)),
-            const SizedBox(height: 12),
-            Row(children: [
-              for (final m in snap.paymentMethods)
-                Expanded(
-                  child: Padding(
-                    padding: const EdgeInsets.symmetric(horizontal: 3),
-                    child: _MethodTile(m, selected: m == _method, onTap: () => setState(() => _method = m)),
-                  ),
-                ),
-            ]),
-            const SizedBox(height: 16),
-            GerakMasuk(
-              key: ValueKey(_method),
-              durasi: Durations.short4,
-              pudar: 0.2,
-              child: cash ? _tunai(total, tendered) : _nonTunai(qris),
-            ),
-          ]),
-        ),
-        Padding(
-          padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
-          child: Column(children: [
-            if (cash) ...[_kembalian(total, tendered), const SizedBox(height: 8)],
-            TombolUtama(
-              icon: Icons.check,
-              label: cash ? 'Selesai' : 'Sudah dibayar',
-              onPressed: _busy || (cash && tendered < total) ? null : () => _pay(total, tendered),
+      body: ListView(padding: const EdgeInsets.all(16), children: [
+        Text('Total · ${cart.itemCount} item',
+            textAlign: TextAlign.center, style: huruf.bodyMedium?.copyWith(color: Warna.teksRedup)),
+        FittedBox(fit: BoxFit.scaleDown, child: Text(rp(total), style: huruf.displaySmall)),
+        const SizedBox(height: 12),
+        Row(children: [
+          for (final m in snap.paymentMethods)
+            Expanded(
+              child: Padding(
+                padding: const EdgeInsets.symmetric(horizontal: 3),
+                child: _MethodTile(m, selected: m == _method, onTap: () => setState(() => _method = m)),
+              ),
             ),
-          ]),
+        ]),
+        const SizedBox(height: 16),
+        GerakMasuk(
+          key: ValueKey(_method),
+          durasi: Durations.short4,
+          pudar: 0.2,
+          child: cash ? _tunai(total, tendered) : _nonTunai(qris),
         ),
       ]),
+      // Kembalian dan tombol utama selalu terlihat: di luar daftar yang bisa digulir, di atas keyboard (viewInsets),
+      // dan di bottomNavigationBar karena hanya bagian itu yang dihindari snackbar.
+      bottomNavigationBar: Padding(
+        padding: EdgeInsets.fromLTRB(16, 4, 16, 12 + MediaQuery.viewInsetsOf(context).bottom),
+        child: Column(mainAxisSize: MainAxisSize.min, children: [
+          if (cash) ...[_kembalian(total, tendered), const SizedBox(height: 8)],
+          TombolUtama(
+            icon: Icons.check,
+            label: cash ? 'Selesai' : 'Sudah dibayar',
+            onPressed: _busy || (cash && tendered < total) ? null : () => _pay(total, tendered),
+          ),
+        ]),
+      ),
     );
   }
 
```

**`mobile/lib/ui/widgets.dart`**: semua pesan singkat dibatasi 5 baris.

```diff
--- a/mobile/lib/ui/widgets.dart
+++ b/mobile/lib/ui/widgets.dart
@@ -139,8 +139,9 @@ class ReceiptPaper extends StatelessWidget {
       );
 }
 
-void snack(BuildContext context, String message) =>
-    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
+/// Pesan singkat di bawah layar. Paling banyak 5 baris: pesan error database bisa ratusan huruf dan menutupi layar.
+void snack(BuildContext context, String message) => ScaffoldMessenger.of(context)
+    .showSnackBar(SnackBar(content: Text(message, maxLines: 5, overflow: TextOverflow.ellipsis)));
 
 /// Kolom nominal Rupiah: hanya angka, huruf besar.
 class MoneyField extends StatelessWidget {
```

**`mobile/lib/ui/success_page.dart`**: pesan dari layar sebelumnya dibersihkan.

```diff
--- a/mobile/lib/ui/success_page.dart
+++ b/mobile/lib/ui/success_page.dart
@@ -24,6 +24,8 @@ class _SuccessPageState extends State<SuccessPage> {
   @override
   void initState() {
     super.initState();
+    // Pesan "Transaksi gagal disimpan" dari percobaan sebelumnya tidak boleh ikut tampil di layar Berhasil.
+    WidgetsBinding.instance.addPostFrameCallback((_) => ScaffoldMessenger.of(context).clearSnackBars());
     final printer = widget.state.printer;
     if (printer.autoPrint && printer.address != null) _print();
   }
```

**`mobile/test/pages_test.dart`**: satu test baru yang membuat penyimpanan gagal sungguhan, lalu mencoba lagi.

```diff
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -289,6 +289,41 @@ void main() {
     expect(find.text('Kembalian'), findsNothing); // selain tunai tidak ada kembalian
   });
 
+  testWidgets('transaksi gagal disimpan: pesannya tidak menutupi Selesai, dan bisa langsung dicoba lagi', (tester) async {
+    tester.view.devicePixelRatio = 2;
+    tester.view.physicalSize = const Size(360, 640) * 2;
+    tester.platformDispatcher.textScaleFactorTestValue = 1.3;
+    addTearDown(tester.view.reset);
+    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+    final state = await _state(tester);
+    await tester.runAsync(() async {
+      await state.store.saveSnapshot(1, snapshotJson());
+      await state.openShift(0);
+      await state.store.db.execute('PRAGMA query_only = 1'); // simpan gagal sungguhan, pesannya ratusan huruf
+    });
+    state.cart.add(state.snapshot!.products[1], const []); // 15.000
+    await tester.pumpWidget(_app(PaymentPage(state)));
+    await tester.enterText(find.byType(TextField), '50000');
+    tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp: ruang untuk pesan paling sempit
+    await tester.pumpAndSettle();
+
+    final gagal = find.textContaining('Transaksi gagal disimpan');
+    await tester.tap(find.text('Selesai'));
+    await _waitFor(tester, gagal);
+    await tester.pumpAndSettle();
+    expect(tester.takeException(), isNull);
+    expect(tester.getRect(gagal).top, greaterThanOrEqualTo(0), reason: 'awal pesan terbaca');
+    expect(find.text('Rp35.000').hitTestable(), findsOneWidget);
+    expect(find.text('Selesai').hitTestable(), findsOneWidget);
+
+    await tester.runAsync(() => state.store.db.execute('PRAGMA query_only = 0'));
+    await tester.tap(find.text('Selesai'));
+    await _waitFor(tester, find.text('Transaksi baru'));
+    await tester.pumpAndSettle();
+    expect(gagal, findsNothing, reason: 'pesan gagal tidak ikut ke layar Berhasil');
+    expect((await tester.runAsync(state.history))!.length, 1);
+  });
+
   testWidgets('berhasil: tunai menonjolkan kembalian, selain tunai menonjolkan total', (tester) async {
     final state = await _state(tester);
     Future<void> buka(Map<String, Object?> bayar) => tester.pumpWidget(_app(SuccessPage(state, key: UniqueKey(), {
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Simpan gagal (salah), 360×640 dp, huruf 1,3×, keyboard terbuka | Pesan `Transaksi gagal disimpan: …` paling banyak 5 baris dan awalnya terbaca; `Selesai` dan `Rp35.000` tetap terlihat dan bisa diketuk |
| Setelah itu `Selesai` diketuk lagi dan berhasil | Layar Berhasil tanpa pesan gagal; di riwayat hanya ada 1 transaksi |
| Total 123.000, diterima 200.000, 360×640 dp, huruf 1,3×, keyboard 300 dp | `Rp77.000` dan `Selesai` di atas keyboard, sama seperti sebelum kartu ini |

## Kriteria selesai

- [ ] Test `transaksi gagal disimpan: pesannya tidak menutupi Selesai, dan bisa langsung dicoba lagi` lulus.
- [ ] Test `kembalian dan tombol Selesai selalu terlihat di layar Pembayaran` tetap lulus tanpa diubah.
- [ ] Isi method `_pay` sama dengan sebelum kartu ini.
- [ ] Tidak ada baris test yang dihapus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/member_test.dart test/pages_test.dart test/tampilan_test.dart)
_isi_pay() { awk '/Future<void> _pay\(int/,/^  }/'; }; diff <(git show HEAD:mobile/lib/ui/payment_page.dart | _isi_pay) <(_isi_pay < mobile/lib/ui/payment_page.dart) && echo "_pay sama"
git diff -- mobile/test | grep "^-[^-]"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+51: All tests passed!`, lalu `_pay sama`, lalu kosong, lalu `No issues found!`, lalu hanya empat file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Perintah pembanding `_pay` mengeluarkan baris apa pun selain `_pay sama`.
