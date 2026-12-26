# T13: Kembalian dan tombol Selesai selalu terlihat di layar Pembayaran

- Kotak: B
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T12

## Tujuan

Kasir selalu melihat kembalian dan tombol `Selesai`, juga di HP pendek, dengan huruf besar, dan saat keyboard terbuka. Nominal cepat menjadi tombol 56 dp yang sulit meleset, dan isi layar tidak bergeser saat nominal diketuk.

## Wajib dibaca

- `mobile/lib/ui/payment_page.dart`: seluruh file
- `mobile/lib/core/cart.dart`: fungsi `quickAmounts` (1 sampai 6 nominal)
- `mobile/test/tampilan_test.dart`: test `angka kembalian terlihat tanpa menggulir`

## Boleh diubah

- `mobile/lib/ui/payment_page.dart` (ubah)
- `mobile/test/pages_test.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Method `_pay` tidak boleh berubah satu huruf pun.
- Syarat aktif tombol utama tidak berubah: `_busy || (cash && tendered < total) ? null : () => _pay(total, tendered)`. Labelnya tetap `Selesai` untuk tunai dan `Sudah dibayar` untuk lainnya.
- Baris kembalian selalu ada untuk tunai: `Kembalian` `–` saat uang belum diisi, `Kembalian` `Rp77.000` saat cukup, `Kurang` `Rp5.000` berwarna merah saat kurang. Label dan angka sekarang dua teks terpisah.
- Baris kembalian dan tombol utama berada di `body`, di luar daftar yang bisa digulir. Jangan dipindah ke `bottomNavigationBar`, karena bagian itu tertutup keyboard.
- Nominal cepat: grid tiga kolom, tinggi 56 dp. Tiga kolom, bukan dua, supaya enam nominal cukup dua baris di HP pendek.
- Total berukuran 40 tanpa kotak, dengan keterangan `Total · <jumlah> item`.
- Kolom uang tetap tidak fokus sendiri saat layar dibuka.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, dan `backend/`: hitungan uang, sync, PIN, dan hak akses tidak tersentuh.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T13-pembayaran.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/payment_page.dart`**: isi `build()` dan widget tampilan. `_pay` tidak ikut berubah.

```diff
--- a/mobile/lib/ui/payment_page.dart
+++ b/mobile/lib/ui/payment_page.dart
@@ -1,3 +1,5 @@
+import 'dart:typed_data';
+
 import 'package:material_ui/material_ui.dart';
 
 import '../app/app_state.dart';
@@ -27,93 +29,114 @@
   @override
   Widget build(BuildContext context) {
     final snap = widget.state.snapshot!;
-    final total = widget.state.cart.totals(snap.outlet).total;
+    final cart = widget.state.cart;
+    final total = cart.totals(snap.outlet).total;
     final tendered = parseMoney(_tendered.text);
     final cash = _method == 'CASH';
     final qris = snap.outlet.qrisImage;
-    final enough = tendered >= total;
+    final huruf = Theme.of(context).textTheme;
     return Scaffold(
       appBar: AppBar(title: const Text('Pembayaran')),
-      body: ListView(padding: const EdgeInsets.all(16), children: [
-        Card(
-          child: Padding(
-            padding: const EdgeInsets.symmetric(vertical: 12),
-            child: Column(children: [
-              const Text('Total', style: TextStyle(color: Warna.teksRedup)),
-              Text(rp(total), style: Theme.of(context).textTheme.displaySmall),
+      // Kembalian dan tombol utama di luar daftar yang bisa digulir, dan di atas keyboard: keduanya selalu terlihat.
+      body: Column(children: [
+        Expanded(
+          child: ListView(padding: const EdgeInsets.all(16), children: [
+            Text('Total · ${cart.itemCount} item',
+                textAlign: TextAlign.center, style: huruf.bodyMedium?.copyWith(color: Warna.teksRedup)),
+            FittedBox(fit: BoxFit.scaleDown, child: Text(rp(total), style: huruf.displaySmall)),
+            const SizedBox(height: 12),
+            Row(children: [
+              for (final m in snap.paymentMethods)
+                Expanded(
+                  child: Padding(
+                    padding: const EdgeInsets.symmetric(horizontal: 3),
+                    child: _MethodTile(m, selected: m == _method, onTap: () => setState(() => _method = m)),
+                  ),
+                ),
             ]),
-          ),
+            const SizedBox(height: 16),
+            cash ? _tunai(total, tendered) : _nonTunai(qris),
+          ]),
         ),
-        const SizedBox(height: 12),
-        Row(children: [
-          for (final m in snap.paymentMethods)
-            Expanded(
-              child: Padding(
-                padding: const EdgeInsets.symmetric(horizontal: 3),
-                child: _MethodTile(m, selected: m == _method, onTap: () => setState(() => _method = m)),
-              ),
+        Padding(
+          padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
+          child: Column(children: [
+            if (cash) ...[_kembalian(total, tendered), const SizedBox(height: 8)],
+            TombolUtama(
+              icon: Icons.check,
+              label: cash ? 'Selesai' : 'Sudah dibayar',
+              onPressed: _busy || (cash && tendered < total) ? null : () => _pay(total, tendered),
             ),
-        ]),
-        const SizedBox(height: 16),
-        if (cash) ...[
-          // Tanpa autofocus: keyboard akan menutupi tombol Selesai, padahal kasir lebih sering memakai nominal cepat.
-          MoneyField(controller: _tendered, label: 'Uang diterima', onChanged: (_) => setState(() {})),
-          const SizedBox(height: 8),
-          Wrap(spacing: 8, runSpacing: 8, children: [
-            for (final v in quickAmounts(total))
-              ActionChip(
-                labelStyle: const TextStyle(fontSize: 14), // 16 membuat tombolnya turun baris di huruf besar
-                label: Text(v == total ? 'Uang pas' : ribuan(v)),
-                onPressed: () => setState(() => _tendered.text = '$v'),
-              ),
           ]),
-          const SizedBox(height: 16),
-          if (_tendered.text.isNotEmpty)
-            Container(
-              padding: const EdgeInsets.all(16),
-              decoration: BoxDecoration(
-                color: enough ? Warna.aksenLembut : Warna.bahaya,
-                borderRadius: BorderRadius.circular(16),
-              ),
-              // Mengecil, bukan turun baris: angka kembalian tidak boleh tertutup tombol Selesai.
-              child: FittedBox(
-                fit: BoxFit.scaleDown,
-                alignment: Alignment.centerLeft,
-                child: Text(enough ? 'Kembalian ${rp(tendered - total)}' : 'Kurang ${rp(total - tendered)}',
-                    style: TextStyle(
-                        fontSize: 24, fontWeight: FontWeight.bold, color: enough ? Warna.diAksenLembut : Warna.diBahaya)),
-              ),
-            ),
-        ] else ...[
-          if (_method == 'QRIS' && qris != null)
-            Card(child: Padding(padding: const EdgeInsets.all(12), child: Image.memory(qris, height: 300))),
-          if (_method == 'QRIS' && qris == null)
-            const Card(
-              child: ListTile(
-                leading: Icon(Icons.info_outline),
-                title: Text('Gambar QRIS belum diunggah di dashboard. Minta pelanggan scan stiker QRIS.'),
-              ),
-            ),
-          const SizedBox(height: 12),
-          TextField(controller: _reference, maxLength: 60, decoration: const InputDecoration(labelText: 'No. referensi (opsional)')),
-          const ListTile(
-            contentPadding: EdgeInsets.zero,
-            leading: Icon(Icons.verified_outlined),
-            title: Text('Pastikan dana sudah masuk sebelum menekan tombol di bawah.'),
-          ),
-        ],
+        ),
       ]),
-      bottomNavigationBar: SafeArea(
-        child: Padding(
-          padding: const EdgeInsets.all(12),
-          child: TombolUtama(
-            icon: Icons.check,
-            label: cash ? 'Selesai' : 'Sudah dibayar',
-            onPressed: _busy || (cash && tendered < total) ? null : () => _pay(total, tendered),
+    );
+  }
+
+  Widget _tunai(int total, int tendered) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
+        // Tanpa autofocus: keyboard akan menutupi nominal cepat, padahal kasir lebih sering memakainya.
+        MoneyField(controller: _tendered, label: 'Uang diterima', onChanged: (_) => setState(() {})),
+        const SizedBox(height: 8),
+        GridView(
+          shrinkWrap: true,
+          physics: const NeverScrollableScrollPhysics(),
+          padding: EdgeInsets.zero,
+          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
+              crossAxisCount: 3, mainAxisSpacing: 8, crossAxisSpacing: 8, mainAxisExtent: 56),
+          children: [
+            for (final v in quickAmounts(total)) _nominal(v, v == total ? 'Uang pas' : ribuan(v), dipilih: v == tendered),
+          ],
+        ),
+      ]);
+
+  Widget _nonTunai(Uint8List? qris) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
+        if (_method == 'QRIS' && qris != null)
+          Card(child: Padding(padding: const EdgeInsets.all(12), child: Image.memory(qris, height: 300))),
+        if (_method == 'QRIS' && qris == null)
+          const Card(
+            child: ListTile(
+              leading: Icon(Icons.info_outline),
+              title: Text('Gambar QRIS belum diunggah di dashboard. Minta pelanggan scan stiker QRIS.'),
+            ),
           ),
+        const SizedBox(height: 12),
+        TextField(controller: _reference, maxLength: 60, decoration: const InputDecoration(labelText: 'No. referensi (opsional)')),
+        const ListTile(
+          contentPadding: EdgeInsets.zero,
+          leading: Icon(Icons.verified_outlined),
+          title: Text('Pastikan dana sudah masuk sebelum menekan tombol di bawah.'),
+        ),
+      ]);
+
+  Widget _nominal(int nilai, String label, {required bool dipilih}) => OutlinedButton(
+        style: OutlinedButton.styleFrom(
+          side: BorderSide.none,
+          padding: const EdgeInsets.symmetric(horizontal: 8),
+          backgroundColor: dipilih ? Warna.aksenLembut : Warna.permukaan,
+          foregroundColor: dipilih ? Warna.diAksenLembut : Warna.teks,
+        ),
+        onPressed: () => setState(() => _tendered.text = '$nilai'),
+        child: FittedBox(fit: BoxFit.scaleDown, child: Text(label)),
+      );
+
+  /// Selalu ada walau uangnya belum diisi, supaya isi layar tidak bergeser saat nominal diketuk.
+  Widget _kembalian(int total, int tendered) {
+    final huruf = Theme.of(context).textTheme;
+    final kosong = _tendered.text.isEmpty;
+    final kurang = !kosong && tendered < total;
+    final warna = kurang ? Warna.diBahaya : Warna.teks;
+    return Row(children: [
+      Text(kurang ? 'Kurang' : 'Kembalian', style: huruf.bodyLarge?.copyWith(color: warna)),
+      const SizedBox(width: 16),
+      // Mengecil, bukan turun baris: angkanya harus terbaca utuh.
+      Expanded(
+        child: FittedBox(
+          fit: BoxFit.scaleDown,
+          alignment: Alignment.centerRight,
+          child: Text(kosong ? '–' : rp((tendered - total).abs()), style: huruf.headlineMedium?.copyWith(color: warna)),
         ),
       ),
-    );
+    ]);
   }
 
   /// Transaksi disimpan (commit SQLite) dulu, baru layar "Berhasil" muncul (PRD K-11).
@@ -151,18 +174,14 @@
 
   @override
   Widget build(BuildContext context) {
-    final scheme = Theme.of(context).colorScheme;
-    final fg = selected ? scheme.onPrimary : Warna.teks;
+    final fg = selected ? Warna.permukaan : Warna.teks;
     return Semantics(
       button: true,
       selected: selected,
       child: Material(
-        color: selected ? scheme.primary : Colors.white,
+        color: selected ? Warna.aksen : Warna.permukaan,
         clipBehavior: Clip.antiAlias,
-        shape: RoundedRectangleBorder(
-          borderRadius: BorderRadius.circular(14),
-          side: BorderSide(color: selected ? scheme.primary : Warna.garis),
-        ),
+        borderRadius: BorderRadius.circular(12),
         child: InkWell(
           onTap: onTap,
           child: Padding(
```

**`mobile/test/pages_test.dart`**: test kembalian, kurang, dan ukuran tombol nominal.

```diff
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -262,6 +262,32 @@
     expect(find.text('Sudah dibayar'), findsOneWidget);
   });
 
+  testWidgets('pembayaran tunai: kembalian, kurang, dan nominal yang terpilih', (tester) async {
+    final state = await _state(tester);
+    state.cart.add(state.snapshot!.products[1], const []); // 15.000
+    await tester.pumpWidget(_app(PaymentPage(state)));
+    FilledButton selesai() => tester.widget(find.ancestor(of: find.text('Selesai'), matching: find.bySubtype<FilledButton>()));
+    expect((find.text('Kembalian').evaluate().length, find.text('–').evaluate().length), (1, 1));
+    expect(selesai().onPressed, isNull);
+
+    await tester.enterText(find.byType(TextField), '10000');
+    await tester.pump();
+    expect((find.text('Kurang').evaluate().length, find.text('Rp5.000').evaluate().length), (1, 1));
+    expect(selesai().onPressed, isNull);
+
+    await tester.tap(find.text('50.000'));
+    await tester.pump();
+    expect((find.text('Kembalian').evaluate().length, find.text('Rp35.000').evaluate().length), (1, 1));
+    expect(selesai().onPressed, isNotNull);
+    for (final label in ['Uang pas', '20.000', '50.000', '100.000']) {
+      expect(tester.getSize(find.widgetWithText(OutlinedButton, label)).height, 56, reason: label);
+    }
+
+    await tester.tap(find.byIcon(Icons.qr_code_2));
+    await tester.pump();
+    expect(find.text('Kembalian'), findsNothing); // selain tunai tidak ada kembalian
+  });
+
   testWidgets('tutup shift: kas seharusnya & selisih baru tampil setelah hitungan dikonfirmasi', (tester) async {
     final state = await _state(tester);
     await tester.runAsync(() async {
```

**`mobile/test/tampilan_test.dart`**: test kembalian dan `Selesai` selalu terlihat. Bagian Pembayaran di test lama pindah ke sini.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -157,6 +157,47 @@
 
   /// Kembalian harus utuh tanpa menggulir. Tidak meluber saja belum cukup: isinya bisa tergulir ke balik tombol.
   for (final skala in const [1.0, 1.3]) {
+    testWidgets('kembalian dan tombol Selesai selalu terlihat di layar Pembayaran, huruf ×$skala', (tester) async {
+      tester.view.devicePixelRatio = 2;
+      tester.platformDispatcher.textScaleFactorTestValue = skala;
+      addTearDown(tester.view.reset);
+      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+      await siapkan(tester);
+      final [esKopi, americano] = state.snapshot!.products;
+
+      for (final (jumlah, kembalian) in const [(6, 'Rp77.000'), (694, 'Rp7.493.000')]) {
+        state.cart
+          ..clear()
+          ..add(esKopi, const [], qty: jumlah)
+          ..add(americano, const []); // Rp123.000: enam nominal cepat, jumlah terbanyak; dan Rp12.507.000
+        for (final tinggi in const [640.0, 760.0]) {
+          tester.view.physicalSize = Size(360, tinggi) * 2;
+          tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
+          tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
+          tester.view.viewInsets = FakeViewPadding.zero;
+          await tester.pumpWidget(
+              MaterialApp(key: UniqueKey(), theme: kasirTheme(), builder: keepAboveSystemBars, home: PaymentPage(state)));
+          expect(find.text('–').hitTestable(), findsOneWidget); // tempatnya sudah ada sebelum uang diisi
+          final sebelum = [for (final t in [find.text('Uang pas'), find.text('Selesai')]) tester.getRect(t)];
+
+          await tester.enterText(find.byType(TextField), jumlah == 6 ? '200000' : '20000000');
+          await tester.pump();
+          expect(tester.takeException(), isNull);
+          expect([for (final t in [find.text('Uang pas'), find.text('Selesai')]) tester.getRect(t)], sebelum,
+              reason: 'isi layar tidak bergeser');
+          expect(find.text(kembalian).hitTestable(), findsOneWidget, reason: 'tinggi $tinggi');
+
+          tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
+          tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
+          await tester.pumpAndSettle();
+          expect(tester.takeException(), isNull);
+          for (final teks in [kembalian, 'Selesai']) {
+            expect(tester.getRect(find.text(teks)).bottom, lessThanOrEqualTo(tinggi - 300), reason: '$teks di atas keyboard');
+          }
+        }
+      }
+    });
+
     testWidgets('angka kembalian terlihat tanpa menggulir, huruf ×$skala', (tester) async {
       tester.view.devicePixelRatio = 2;
       tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
@@ -165,24 +206,15 @@
       addTearDown(tester.view.reset);
       addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
       await siapkan(tester);
-      final [esKopi, americano] = state.snapshot!.products;
-      state.cart
-        ..clear()
-        ..add(esKopi, const [], qty: 6)
-        ..add(americano, const []); // Rp123.000: enam nominal cepat, jumlah terbanyak
 
       Future<void> periksa(double tinggi, Widget halaman, String kembalian, Type area) async {
         tester.view.physicalSize = Size(360, tinggi) * 2;
         await tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), builder: keepAboveSystemBars, home: halaman));
-        if (halaman is PaymentPage) await tester.tap(find.text('200.000'));
         await tester.pumpAndSettle();
         expect(tester.getRect(find.text(kembalian)).bottom, lessThanOrEqualTo(tester.getRect(find.byType(area)).bottom),
             reason: '$kembalian di tinggi $tinggi');
       }
 
-      for (final tinggi in const [720.0, 760.0]) {
-        await periksa(tinggi, PaymentPage(state), 'Kembalian Rp77.000', ListView);
-      }
       for (final tinggi in const [640.0, 760.0]) {
         await periksa(tinggi, SuccessPage(state, _sale), 'Kembalian Rp50.000', SingleChildScrollView);
       }
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Total 15.000, belum diisi | `Kembalian` `–`, `Selesai` mati |
| Total 15.000, ketuk `50.000` | `Kembalian` `Rp35.000`, `Selesai` aktif |
| Total 15.000, ketik `10000` (kurang) | `Kurang` `Rp5.000`, `Selesai` mati |
| Total 123.000, diterima 200.000, 360×640 dp, huruf 1,3×, keyboard 300 dp | `Rp77.000` dan `Selesai` terlihat di atas keyboard |
| Pilih QRIS | Tidak ada `Kembalian`; tombol `Sudah dibayar` aktif |

## Kriteria selesai

- [ ] Test `kembalian dan tombol Selesai selalu terlihat di layar Pembayaran` lulus di kedua ukuran huruf.
- [ ] Test `pembayaran tunai: kembalian, kurang, dan nominal yang terpilih` lulus.
- [ ] Isi method `_pay` sama dengan sebelum kartu ini.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/member_test.dart test/pages_test.dart test/tampilan_test.dart)
_isi_pay() { awk '/Future<void> _pay\(int/,/^  }/'; }; diff <(git show HEAD:mobile/lib/ui/payment_page.dart | _isi_pay) <(_isi_pay < mobile/lib/ui/payment_page.dart) && echo "_pay sama"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+49: All tests passed!`, lalu `_pay sama`, lalu `No issues found!`, lalu hanya tiga file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Perintah pembanding `_pay` mengeluarkan baris apa pun selain `_pay sama`.
