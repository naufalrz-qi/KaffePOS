# T23: Layar member, kartu QR, dan printer punya satu tombol utama di bawah

- Kotak: B
- Fitur: Layar pendukung kasir (Paket 3)
- Bergantung pada: T22

## Tujuan

Di setiap keadaan hanya ada satu tombol utama, selalu di tempat yang sama. Di layar member tombolnya mengikuti hasil pencarian: `Scan kartu`, `Pakai untuk transaksi ini`, atau `Daftarkan`.

## Wajib dibaca

- `mobile/lib/ui/member_page.dart`
- `mobile/lib/ui/printer_page.dart`
- `mobile/lib/ui/widgets.dart`: `TombolUtama` dan `StackedButton`
- `mobile/test/member_test.dart`: `open`, `app`, `waitFor`, dan test `daftar member`
- `docs/PRD.md`: K-21, K-22, dan K-25

## Boleh diubah

- `mobile/lib/ui/member_page.dart` (ubah)
- `mobile/lib/ui/printer_page.dart` (ubah)
- `mobile/test/member_test.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Alur dan semua method (`_scan`, `_use`, `_search`, `_register`, `_reissue`, `_showCard`, `_loadPaired`, `_testPrint`) tidak berubah.
- `Daftarkan` tetap mati sampai username terisi dan `Pelanggan setuju` dicentang (PRD K-22).
- Setelah ada hasil pencarian, `Scan kartu` tetap bisa dipakai lewat ikon di header.
- Saat offline dan nomornya belum diketahui, `Sudah member, pakai nomor ini` tampil sebagai tombol bergaris, dan tombol utamanya `Daftarkan`.
- `Cetak tes` mati selama printer belum dipilih.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, `mobile/lib/print`, dan `backend/`.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T23-member-dan-printer.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/member_page.dart`**: tombol utama pindah ke bawah. QR kartu sedikit lebih kecil supaya keterangannya terlihat tanpa menggulir.

```diff
--- a/mobile/lib/ui/member_page.dart
+++ b/mobile/lib/ui/member_page.dart
@@ -79,23 +79,21 @@ class _MemberPageState extends State<MemberPage> {
 
   @override
   Widget build(BuildContext context) => Scaffold(
-        appBar: AppBar(title: const Text('Member')),
+        appBar: AppBar(title: const Text('Member'), actions: [
+          if (_found != null || _newPhone != null)
+            IconButton(tooltip: 'Scan kartu', onPressed: _scan, icon: const Icon(Icons.qr_code_scanner)),
+        ]),
         body: ListView(padding: const EdgeInsets.all(16), children: [
-          TombolUtama(
-            icon: Icons.qr_code_scanner,
-            label: 'Scan kartu',
-            onPressed: _scan,
-          ),
-          const SizedBox(height: 20),
           TextField(
             controller: _phone,
             keyboardType: TextInputType.phone,
             textInputAction: TextInputAction.search,
             inputFormatters: [LengthLimitingTextInputFormatter(24)],
-            style: const TextStyle(fontSize: 22),
+            style: Theme.of(context).textTheme.titleLarge,
             decoration: InputDecoration(
               labelText: 'No HP pelanggan',
               errorText: _error,
+              errorMaxLines: 3,
               suffixIcon: IconButton(tooltip: 'Cari', onPressed: _search, icon: const Icon(Icons.search)),
             ),
             onSubmitted: (_) => _search(),
@@ -104,21 +102,38 @@ class _MemberPageState extends State<MemberPage> {
           if (_found?.code != null) ..._foundView(_found!),
           if (_newPhone != null) ..._registerView(),
         ]),
+        bottomNavigationBar: Padding(
+          padding: EdgeInsets.fromLTRB(16, 4, 16, 12 + MediaQuery.viewInsetsOf(context).bottom),
+          child: _tombol(),
+        ),
+      );
+
+  /// Satu tombol utama, mengikuti hasil pencarian.
+  Widget _tombol() {
+    if (_newPhone != null) {
+      return TombolUtama(
+        icon: Icons.person_add_alt,
+        label: 'Daftarkan',
+        onPressed: _agreed && _username.text.trim().isNotEmpty ? _register : null,
       );
+    }
+    final member = _found;
+    return member != null
+        ? TombolUtama(icon: Icons.check, label: 'Pakai untuk transaksi ini', onPressed: () => _use(member))
+        : TombolUtama(icon: Icons.qr_code_scanner, label: 'Scan kartu', onPressed: _scan);
+  }
 
   List<Widget> _foundView(Member m) => [
         Card(
           child: ListTile(
             leading: const Icon(Icons.loyalty, color: Warna.aksen),
-            title: Text(m.username!, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
+            title: Text(m.username!, style: Theme.of(context).textTheme.titleLarge),
             subtitle: Text(m.blocked
                 ? 'Kartu diblokir: tidak dapat stamp'
                 : '${m.balance} stamp${m.rewards > 0 ? ' · ${m.rewards} reward siap ditukar' : ''}'),
           ),
         ),
         const SizedBox(height: 8),
-        FilledButton(onPressed: () => _use(m), child: const Text('Pakai untuk transaksi ini')),
-        const SizedBox(height: 8),
         OutlinedButton.icon(
             onPressed: () => _reissue(m), icon: const Icon(Icons.qr_code_2), label: const Text('Buat QR kartu baru (ganti HP)')),
       ];
@@ -127,16 +142,16 @@ class _MemberPageState extends State<MemberPage> {
         if (_found != null) ...[
           const Text('Tidak ada internet, jadi belum ketahuan nomor ini sudah terdaftar atau belum.'),
           const SizedBox(height: 8),
-          FilledButton(onPressed: () => _use(_found!), child: const Text('Sudah member, pakai nomor ini')),
+          OutlinedButton(onPressed: () => _use(_found!), child: const Text('Sudah member, pakai nomor ini')),
           const SizedBox(height: 24),
         ],
         Text(_found == null ? 'Nomor ini belum terdaftar. Daftarkan?' : 'Atau daftarkan sebagai member baru:',
-            style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
+            style: Theme.of(context).textTheme.titleMedium),
         const SizedBox(height: 8),
         TextField(
           controller: _username,
           maxLength: 30,
-          decoration: const InputDecoration(labelText: 'Username', helperText: 'Bebas, tidak harus nama asli'),
+          decoration: const InputDecoration(labelText: 'Username', helperText: 'Bebas, tidak harus nama asli', helperMaxLines: 2),
           onChanged: (_) => setState(() {}),
         ),
         const SizedBox(height: 8),
@@ -144,7 +159,7 @@ class _MemberPageState extends State<MemberPage> {
           child: Padding(
             padding: const EdgeInsets.all(16),
             child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
-              const Text('Bacakan ke pelanggan:', style: TextStyle(fontWeight: FontWeight.bold)),
+              Text('Bacakan ke pelanggan:', style: Theme.of(context).textTheme.titleSmall),
               const SizedBox(height: 4),
               Text(state.stampRule!.termsSummary),
             ]),
@@ -156,10 +171,6 @@ class _MemberPageState extends State<MemberPage> {
           controlAffinity: ListTileControlAffinity.leading,
           title: const Text('Pelanggan setuju'),
         ),
-        FilledButton(
-          onPressed: _agreed && _username.text.trim().isNotEmpty ? _register : null,
-          child: const Text('Daftarkan'),
-        ),
       ];
 }
 
@@ -173,15 +184,15 @@ class CardQrPage extends StatelessWidget {
   @override
   Widget build(BuildContext context) => Scaffold(
         appBar: AppBar(title: Text('Kartu $name')),
-        body: ListView(padding: const EdgeInsets.all(24), children: [
-          const Text('Minta pelanggan scan QR ini pakai kamera HP-nya.',
-              textAlign: TextAlign.center, style: TextStyle(fontSize: 18)),
-          const SizedBox(height: 16),
+        body: ListView(padding: const EdgeInsets.fromLTRB(24, 8, 24, 8), children: [
+          Text('Minta pelanggan scan QR ini pakai kamera HP-nya.',
+              textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyLarge),
+          const SizedBox(height: 12),
           Center(
             child: QrImageView(
-                data: url, size: 260, backgroundColor: Colors.white, padding: const EdgeInsets.all(16), semanticsLabel: 'QR kartu member'),
+                data: url, size: 232, backgroundColor: Colors.white, padding: const EdgeInsets.all(16), semanticsLabel: 'QR kartu member'),
           ),
-          const SizedBox(height: 16),
+          const SizedBox(height: 12),
           ListenableBuilder(
             listenable: state,
             builder: (_, _) => Text(
@@ -191,17 +202,25 @@ class CardQrPage extends StatelessWidget {
               textAlign: TextAlign.center,
             ),
           ),
-          const SizedBox(height: 24),
-          OutlinedButton.icon(
-            onPressed: () async {
-              final error = await state.printer.printLines(cardLines(name, state.printer.width), qr: url);
-              if (error != null && context.mounted) snack(context, error);
-            },
-            icon: const Icon(Icons.print_outlined),
-            label: const Text('Cetak QR'),
-          ),
-          const SizedBox(height: 8),
-          FilledButton(onPressed: () => Navigator.pop(context), child: const Text('Selesai')),
         ]),
+        bottomNavigationBar: Padding(
+          padding: const EdgeInsets.all(12),
+          child: Row(children: [
+            Expanded(
+              child: StackedButton(
+                icon: Icons.print_outlined,
+                label: 'Cetak QR',
+                onPressed: () async {
+                  final error = await state.printer.printLines(cardLines(name, state.printer.width), qr: url);
+                  if (error != null && context.mounted) snack(context, error);
+                },
+              ),
+            ),
+            const SizedBox(width: 8),
+            Expanded(
+              child: StackedButton(icon: Icons.check, label: 'Selesai', filled: true, onPressed: () => Navigator.pop(context)),
+            ),
+          ]),
+        ),
       );
 }
```

**`mobile/lib/ui/printer_page.dart`**: `Cetak tes` pindah ke bawah, pesan error berwarna peringatan.

```diff
--- a/mobile/lib/ui/printer_page.dart
+++ b/mobile/lib/ui/printer_page.dart
@@ -4,6 +4,7 @@ import 'package:material_ui/material_ui.dart';
 import '../app/app_state.dart';
 import '../print/escpos.dart';
 import '../print/printer.dart';
+import 'theme.dart';
 import 'widgets.dart';
 
 /// Pilih printer yang sudah di-pair, lebar kertas, cetak otomatis, dan lembar uji (docs/printer.md).
@@ -73,9 +74,10 @@ class _PrinterPageState extends State<PrinterPage> {
             OutlinedButton.icon(
               onPressed: _loadPaired,
               icon: const Icon(Icons.bluetooth_searching),
-              label: const Text('Tampilkan printer yang sudah di-pair'),
+              label: const Text('Tampilkan printer yang di-pair'),
             ),
-            if (_error != null) Padding(padding: const EdgeInsets.all(8), child: Text(_error!)),
+            if (_error != null)
+              Padding(padding: const EdgeInsets.all(8), child: Text(_error!, style: const TextStyle(color: Warna.diPeringatan))),
             for (final d in _devices)
               ListTile(
                 leading: const Icon(Icons.bluetooth),
@@ -84,13 +86,11 @@ class _PrinterPageState extends State<PrinterPage> {
                 trailing: d.address == printer.address ? const Icon(Icons.check) : null,
                 onTap: () => printer.choose(d),
               ),
-            const SizedBox(height: 16),
-            FilledButton.icon(
-              onPressed: printer.address == null ? null : _testPrint,
-              icon: const Icon(Icons.print),
-              label: const Text('Cetak tes'),
-            ),
           ]),
+          bottomNavigationBar: Padding(
+            padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
+            child: TombolUtama(icon: Icons.print, label: 'Cetak tes', onPressed: printer.address == null ? null : _testPrint),
+          ),
         ),
       );
 }
```

**`mobile/test/member_test.dart`**: satu test baru untuk tombol yang mengikuti hasil pencarian.

```diff
--- a/mobile/test/member_test.dart
+++ b/mobile/test/member_test.dart
@@ -15,6 +15,7 @@ import 'package:kasir/ui/member_page.dart';
 import 'package:kasir/ui/payment_page.dart';
 import 'package:kasir/ui/success_page.dart';
 import 'package:kasir/ui/theme.dart';
+import 'package:kasir/ui/widgets.dart';
 import 'package:material_ui/material_ui.dart';
 import 'package:qr_flutter/qr_flutter.dart';
 
@@ -250,6 +251,29 @@ void main() {
     expect((state.cart.member!.code, find.byType(MemberPage).evaluate().length), ('K7F3X9QA', 0));
   });
 
+  testWidgets('layar member: satu tombol utama di bawah, mengikuti hasil pencarian', (tester) async {
+    final (state, server) = (await tester.runAsync(open))!;
+    server.members[phone] = {'code': 'K7F3X9QA', 'username': 'budikopi', 'stamp_balance': 12, 'rewards_available': 1, 'blocked': false};
+    await tester.pumpWidget(app(MemberPage(state)));
+    String tombol() => tester.widget<TombolUtama>(find.byType(TombolUtama)).label;
+    Future<void> cari(String noHp, Finder hasil) async {
+      await tester.enterText(find.byType(TextField).first, noHp);
+      await tester.tap(find.byTooltip('Cari'));
+      await waitFor(tester, hasil);
+      await tester.pumpAndSettle();
+    }
+
+    expect((tombol(), find.byTooltip('Scan kartu').evaluate().length), ('Scan kartu', 0));
+    await cari('081234567890', find.text('budikopi'));
+    expect((tombol(), find.byTooltip('Scan kartu').evaluate().length), ('Pakai untuk transaksi ini', 1));
+    await cari('081299999999', find.textContaining('belum terdaftar'));
+    expect((tombol(), find.byTooltip('Scan kartu').evaluate().length), ('Daftarkan', 1));
+    server.offline = true;
+    await cari('081288888888', find.textContaining('Tidak ada internet'));
+    expect(tombol(), 'Daftarkan');
+    expect(find.widgetWithText(OutlinedButton, 'Sudah member, pakai nomor ini'), findsOneWidget);
+  });
+
   testWidgets('keranjang: tukar reward mati saat offline, dan pembayaran tertahan kalau stamp gagal dipotong', (tester) async {
     final (state, server) = (await tester.runAsync(open))!;
     state.cart
```

**`mobile/test/tampilan_test.dart`**: layar printer, QR kartu, dan member.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -13,6 +13,7 @@ import 'package:kasir/ui/member_page.dart';
 import 'package:kasir/ui/modifier_sheet.dart';
 import 'package:kasir/ui/payment_page.dart';
 import 'package:kasir/ui/pos_page.dart';
+import 'package:kasir/ui/printer_page.dart';
 import 'package:kasir/ui/shift_pages.dart';
 import 'package:kasir/ui/start_pages.dart';
 import 'package:kasir/ui/success_page.dart';
@@ -72,6 +73,8 @@ void main() {
     'riwayat': () => HistoryPage(state),
     'member': () => MemberPage(state),
     'tutup shift': () => CloseShiftPage(state),
+    'printer': () => PrinterPage(state),
+    'QR kartu': () => CardQrPage(state, 'https://card.uji/a/x', 'budikopi'),
     'shift ditutup': () => ShiftClosedPage(state, List.filled(40, 'Kas seharusnya           100.000')),
     'device dicabut': () => DownloadPage(state..revoked = true), // terakhir, karena mengubah state
   };
@@ -100,6 +103,7 @@ void main() {
     'Aktifkan': () => ActivationPage(state),
     'Buka shift': () => OpenShiftPage(state),
     'Tutup shift': () => CloseShiftPage(state),
+    'Scan kartu': () => MemberPage(state),
   };
 
   for (final skala in const [1.0, 1.3]) {
@@ -315,6 +319,25 @@ void main() {
       expect(tester.getRect(find.byType(SnackBar)).overlaps(tester.getRect(find.text('Rp50.000'))), isFalse);
     });
 
+    testWidgets('QR kartu dan keterangannya terlihat utuh tanpa menggulir di 360×640, huruf ×$skala', (tester) async {
+      tester.view.physicalSize = const Size(720, 1280);
+      tester.view.devicePixelRatio = 2;
+      tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
+      tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
+      tester.platformDispatcher.textScaleFactorTestValue = skala;
+      addTearDown(tester.view.reset);
+      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+      await siapkan(tester);
+      state.pending = 1; // keterangan terpanjang
+      await tester.pumpWidget(MaterialApp(
+          theme: kasirTheme(), builder: keepAboveSystemBars, home: CardQrPage(state, 'https://card.uji/a/${'x' * 43}', 'budikopi')));
+      expect(tester.getRect(find.textContaining('Baru bisa dibuka')).bottom,
+          lessThanOrEqualTo(tester.getRect(find.byType(ListView)).bottom));
+      for (final label in ['Cetak QR', 'Selesai']) {
+        expect(find.widgetWithText(StackedButton, label).hitTestable(), findsOneWidget);
+      }
+    });
+
     testWidgets('riwayat dikelompokkan per hari, void dicoret dan diberi label, huruf ×$skala', (tester) async {
       tester.view.physicalSize = const Size(720, 1520);
       tester.view.devicePixelRatio = 2;
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Layar member baru dibuka | Tombol utama `Scan kartu`, tanpa ikon scan di header |
| No HP `0812` (salah) | `No HP tidak lengkap. Contoh: 0812 3456 7890` terbaca utuh |
| No HP terdaftar | Kartu member dan tombol utama `Pakai untuk transaksi ini` |
| No HP belum terdaftar, `Pelanggan setuju` belum dicentang (salah) | `Daftarkan` mati |
| QR kartu di 360×640 dp, huruf 1,3×, HP offline | QR, keterangan `Baru bisa dibuka …`, `Cetak QR`, dan `Selesai` terlihat tanpa menggulir |

## Kriteria selesai

- [ ] Test `layar member: satu tombol utama di bawah, mengikuti hasil pencarian` lulus.
- [ ] Test `QR kartu dan keterangannya terlihat utuh tanpa menggulir di 360×640` lulus di kedua ukuran huruf.
- [ ] Test `daftar member: tidak bisa disimpan sebelum pelanggan setuju` dan `member terdaftar: cocokkan username, lalu dipasang ke transaksi` lulus tanpa diubah.
- [ ] Isi semua method di Kontrak sama dengan sebelum kartu ini.
- [ ] Tidak ada baris test yang dihapus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/member_test.dart test/tampilan_test.dart)
_isi_member() { awk '/Future<void> _scan\(\)/,/Widget build/'; }; diff <(git show HEAD:mobile/lib/ui/member_page.dart | _isi_member) <(_isi_member < mobile/lib/ui/member_page.dart) && echo "isi_member sama"
_isi_printer() { awk '/Future<void> _loadPaired\(\)/,/Widget build/'; }; diff <(git show HEAD:mobile/lib/ui/printer_page.dart | _isi_printer) <(_isi_printer < mobile/lib/ui/printer_page.dart) && echo "isi_printer sama"
git diff -- mobile/test | grep "^-[^-]"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+43: All tests passed!`, lalu `isi_member sama`, lalu `isi_printer sama`, lalu kosong, lalu `No issues found!`, lalu hanya empat file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Perintah pembanding mengeluarkan baris apa pun selain `isi_member sama` dan `isi_printer sama`.
