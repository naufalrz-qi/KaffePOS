# T21: Tombol buka dan tutup shift terlihat saat keyboard terbuka

- Kotak: B
- Fitur: Layar pendukung kasir (Paket 3)
- Bergantung pada: T20

## Tujuan

Kasir mengetik uang modal atau uang fisik, lalu langsung menekan tombolnya tanpa menutup keyboard. Sekarang tombol `Tutup shift` tertutup keyboard. Dialog pendukungnya juga tidak lagi memotong teks di tempat sempit.

## Wajib dibaca

- `mobile/lib/ui/start_pages.dart`: `OpenShiftPage`
- `mobile/lib/ui/shift_pages.dart`: `_CashMoveDialog` dan `CloseShiftPage`
- `mobile/lib/ui/widgets.dart`: `LayarTugas`, `EmptyState`, `MoneyField`, `confirm`, dan `askText`
- `mobile/lib/ui/sync_status.dart`
- `docs/PRD.md`: K-03, K-05, dan K-27

## Boleh diubah

- `mobile/lib/ui/start_pages.dart` (ubah)
- `mobile/lib/ui/shift_pages.dart` (ubah)
- `mobile/lib/ui/sync_status.dart` (ubah)
- `mobile/lib/ui/widgets.dart` (ubah)
- `mobile/test/pages_test.dart` (ubah)
- `mobile/test/sync_status_test.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Method `_open`, `_reset`, dan `_close` tidak berubah. Dialog konfirmasi tutup shift dan isi rekapnya juga tetap.
- Kas seharusnya dan selisih tetap baru tampil setelah shift ditutup (PRD K-05). Layar tutup shift tidak boleh menampilkan angka apa pun selain yang diketik kasir.
- `Buka shift` mati kalau `_busy` atau `state.needsUpdate`. `Tutup shift` mati kalau `_busy` atau kolomnya kosong. `0` adalah hitungan yang sah.
- Kartu `Versi aplikasi terlalu lama` di buka shift dihapus, karena `PeringatanSync` sudah menampilkan pesan yang sama.
- Baris status sync tetap terlihat di buka shift dan bisa diketuk untuk sync (PRD K-27).
- Buka shift tetap tanpa `autofocus`.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, `mobile/lib/print`, dan `backend/`.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T21-buka-tutup-shift.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/start_pages.dart`**: buka shift memakai `LayarTugas`. Peringatan sync pindah ke atas, baris status tetap di bawah tombol.

```diff
--- a/mobile/lib/ui/start_pages.dart
+++ b/mobile/lib/ui/start_pages.dart
@@ -271,8 +271,9 @@ class _OpenShiftPageState extends State<OpenShiftPage> {
   @override
   Widget build(BuildContext context) {
     final state = widget.state;
-    return Scaffold(
-      appBar: AppBar(title: Text('Halo, ${state.staff!.name}'), actions: [
+    return LayarTugas(
+      konteks: 'Buka shift',
+      aksi: [
         TextButton.icon(
           onPressed: state.logout,
           icon: const Icon(Icons.switch_account),
@@ -287,36 +288,23 @@ class _OpenShiftPageState extends State<OpenShiftPage> {
             ),
           ],
         ),
-      ]),
-      body: ListView(padding: const EdgeInsets.all(24), children: [
-        if (state.needsUpdate) ...[
-          const Card(
-            child: ListTile(
-              leading: Icon(Icons.system_update),
-              title: Text('Versi aplikasi terlalu lama'),
-              subtitle: Text('Update aplikasi dulu sebelum membuka shift baru.'),
-            ),
-          ),
-          const SizedBox(height: 16),
-        ],
-        Card(
-          child: ListTile(
-            leading: const Icon(Icons.storefront),
-            title: Text(state.snapshot!.outlet.name, style: const TextStyle(fontWeight: FontWeight.w600)),
-            subtitle: const Text('Hitung uang modal di laci/kantong, lalu buka shift.'),
-          ),
-        ),
-        const SizedBox(height: 16),
-        // Tanpa autofocus: halaman ini juga dibangun di belakang rekap tutup shift, dan keyboard tidak boleh muncul di sana.
-        MoneyField(controller: _cash, label: 'Modal awal'),
-        const SizedBox(height: 16),
+      ],
+      peringatan: PeringatanSync(state),
+      judul: 'Halo, ${state.staff!.name}',
+      penjelasan: 'Hitung uang modal di laci atau kantong, lalu buka shift di ${state.snapshot!.outlet.name}.',
+      // Tanpa autofocus: halaman ini juga dibangun di belakang rekap tutup shift, dan keyboard tidak boleh muncul di sana.
+      isi: [MoneyField(controller: _cash, label: 'Modal awal')],
+      bawah: [
         TombolUtama(
           icon: Icons.play_arrow,
           label: 'Buka shift',
           onPressed: _busy || state.needsUpdate ? null : _open,
         ),
-      ]),
-      bottomNavigationBar: SafeArea(child: SyncStatusBar(state)),
+        InkWell(
+          onTap: state.syncNow,
+          child: Padding(padding: const EdgeInsets.symmetric(vertical: 14), child: BarisSync(state)),
+        ),
+      ],
     );
   }
 }
```

**`mobile/lib/ui/shift_pages.dart`**: tutup shift memakai `LayarTugas`. Dialog kas diberi jarak, dan keyboard di kolom Jumlah punya tombol lanjut.

```diff
--- a/mobile/lib/ui/shift_pages.dart
+++ b/mobile/lib/ui/shift_pages.dart
@@ -41,7 +41,9 @@ class _CashMoveDialogState extends State<_CashMoveDialog> {
             selected: {_direction},
             onSelectionChanged: (s) => setState(() => _direction = s.first),
           ),
-          MoneyField(controller: _amount, label: 'Jumlah', autofocus: true, onChanged: (_) => setState(() {})),
+          const SizedBox(height: 8),
+          MoneyField(controller: _amount, label: 'Jumlah', autofocus: true, aksiKeyboard: TextInputAction.next, onChanged: (_) => setState(() {})),
+          const SizedBox(height: 8),
           TextField(
             controller: _note,
             maxLength: 120,
@@ -77,24 +79,18 @@ class _CloseShiftPageState extends State<CloseShiftPage> {
   var _busy = false;
 
   @override
-  Widget build(BuildContext context) => Scaffold(
-        appBar: AppBar(title: const Text('Tutup shift')),
-        body: ListView(padding: const EdgeInsets.all(16), children: [
-          const Text('Hitung semua uang tunai di laci, termasuk modal awal. Kas seharusnya dan selisihnya tampil '
-              'setelah shift ditutup.', style: TextStyle(fontSize: 16)),
-          const SizedBox(height: 16),
-          MoneyField(controller: _counted, label: 'Uang fisik dihitung', onChanged: (_) => setState(() {})),
-        ]),
-        bottomNavigationBar: SafeArea(
-          child: Padding(
-            padding: const EdgeInsets.all(12),
-            child: TombolUtama(
-              icon: Icons.lock_clock,
-              label: 'Tutup shift',
-              onPressed: _busy || _counted.text.isEmpty ? null : _close,
-            ),
+  Widget build(BuildContext context) => LayarTugas(
+        konteks: 'Tutup shift',
+        judul: 'Hitung uang tunai',
+        penjelasan: 'Semua uang di laci atau kantong, termasuk modal awal. Kas seharusnya dan selisihnya tampil setelah shift ditutup.',
+        isi: [MoneyField(controller: _counted, label: 'Uang fisik dihitung', onChanged: (_) => setState(() {}))],
+        bawah: [
+          TombolUtama(
+            icon: Icons.lock_clock,
+            label: 'Tutup shift',
+            onPressed: _busy || _counted.text.isEmpty ? null : _close,
           ),
-        ),
+        ],
       );
 
   Future<void> _close() async {
```

**`mobile/lib/ui/sync_status.dart`**: `SyncStatusBar` dihapus karena buka shift adalah pemakai terakhirnya.

```diff
--- a/mobile/lib/ui/sync_status.dart
+++ b/mobile/lib/ui/sync_status.dart
@@ -73,22 +73,6 @@ class PeringatanSync extends StatelessWidget {
   }
 }
 
-/// Gabungan peringatan dan baris status, untuk layar yang headernya tidak memuat status. Ketuk untuk sync sekarang.
-class SyncStatusBar extends StatelessWidget {
-  const SyncStatusBar(this.state, {super.key});
-
-  final AppState state;
-
-  @override
-  Widget build(BuildContext context) => Column(mainAxisSize: MainAxisSize.min, children: [
-        PeringatanSync(state),
-        InkWell(
-          onTap: state.syncNow,
-          child: Padding(padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14), child: BarisSync(state)),
-        ),
-      ]);
-}
-
 /// Data yang ditolak server (status REJECTED) beserta alasannya (PRD K-27).
 class SyncProblemsPage extends StatelessWidget {
   const SyncProblemsPage(this.state, {super.key});
```

**`mobile/lib/ui/widgets.dart`**: dialog bisa digulir, dan `MoneyField` serta `EmptyState` memakai ukuran huruf dari tema.

```diff
--- a/mobile/lib/ui/widgets.dart
+++ b/mobile/lib/ui/widgets.dart
@@ -32,7 +32,7 @@ class EmptyState extends StatelessWidget {
           child: Column(mainAxisSize: MainAxisSize.min, children: [
             Icon(icon, size: 64, color: Warna.garisIsian),
             const SizedBox(height: 12),
-            Text(message, textAlign: TextAlign.center, style: const TextStyle(fontSize: 16, color: Warna.teksRedup)),
+            Text(message, textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: Warna.teksRedup)),
           ]),
         ),
       );
@@ -192,20 +192,22 @@ void snack(BuildContext context, String message) => ScaffoldMessenger.of(context
 
 /// Kolom nominal Rupiah: hanya angka, huruf besar.
 class MoneyField extends StatelessWidget {
-  const MoneyField({super.key, required this.controller, required this.label, this.onChanged, this.autofocus = false});
+  const MoneyField({super.key, required this.controller, required this.label, this.onChanged, this.autofocus = false, this.aksiKeyboard});
 
   final TextEditingController controller;
   final String label;
   final ValueChanged<String>? onChanged;
   final bool autofocus;
+  final TextInputAction? aksiKeyboard; // `next` kalau masih ada isian lain di bawahnya
 
   @override
   Widget build(BuildContext context) => TextField(
         controller: controller,
         autofocus: autofocus,
         keyboardType: TextInputType.number,
+        textInputAction: aksiKeyboard,
         inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(9)],
-        style: const TextStyle(fontSize: 24),
+        style: Theme.of(context).textTheme.headlineSmall,
         decoration: InputDecoration(labelText: label, prefixText: 'Rp '),
         onChanged: onChanged,
       );
@@ -232,6 +234,7 @@ Future<bool> confirm(BuildContext context, String title, String message) async {
   final ok = await showDialog<bool>(
     context: context,
     builder: (ctx) => AlertDialog(
+      scrollable: true, // di tempat sempit teksnya bisa digulir, tidak terpotong diam-diam
       title: Text(title),
       content: Text(message),
       actions: [
@@ -249,6 +252,7 @@ Future<String?> askText(BuildContext context, String title, {String initial = ''
   return showDialog<String>(
     context: context,
     builder: (ctx) => AlertDialog(
+      scrollable: true, // isian tetap terjangkau saat keyboard terbuka
       title: Text(title),
       content: SizedBox(width: 320, child: TextField(controller: controller, autofocus: true, maxLength: maxLength)),
       actions: [
```

**`mobile/test/pages_test.dart`**: tiga test baru.

```diff
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -54,6 +54,40 @@ void main() {
     expect(tester.testTextInput.isVisible, isFalse);
   });
 
+  testWidgets('versi terlalu lama: buka shift mati, peringatannya satu dan tampil di atas', (tester) async {
+    final state = await _state(tester);
+    await tester.pumpWidget(_app(OpenShiftPage(state)));
+    TombolUtama tombol() => tester.widget(find.byType(TombolUtama));
+    expect(tombol().onPressed, isNotNull);
+    expect(find.textContaining('Gerobak Sudirman'), findsOneWidget);
+
+    state.minAppVersion = '9.0.0';
+    await tester.pumpWidget(_app(OpenShiftPage(state)));
+    expect(tombol().onPressed, isNull);
+    final pesan = find.textContaining('Versi aplikasi terlalu lama');
+    expect(pesan, findsOneWidget);
+    expect(tester.getRect(pesan).bottom, lessThan(tester.getRect(find.text('Halo, Andi')).top));
+  });
+
+  testWidgets('tutup shift tidak bisa ditekan selama uang fisik belum diisi', (tester) async {
+    final state = await _state(tester);
+    await tester.pumpWidget(_app(CloseShiftPage(state)));
+    VoidCallback? tekan() => tester.widget<TombolUtama>(find.byType(TombolUtama)).onPressed;
+    expect(tekan(), isNull);
+    await tester.enterText(find.byType(TextField), '0'); // laci kosong tetap hitungan yang sah
+    await tester.pump();
+    expect(tekan(), isNotNull);
+  });
+
+  testWidgets('kas masuk/keluar: keyboard di Jumlah punya tombol lanjut ke Catatan', (tester) async {
+    final state = await _state(tester);
+    await tester.pumpWidget(_app(Scaffold(
+        body: Builder(builder: (context) => TextButton(onPressed: () => askCashMove(context, state), child: const Text('buka'))))));
+    await tester.tap(find.text('buka'));
+    await tester.pumpAndSettle();
+    expect(tester.testTextInput.setClientArgs!['inputAction'], 'TextInputAction.next');
+  });
+
   testWidgets('aktivasi gagal: keyboard ditutup supaya pesan error di bawah kolom terlihat', (tester) async {
     final store = (await tester.runAsync(memoryStore))!;
     final state = AppState(store: store, api: Api('http://server/api/v1', client: FakeServer().client), autoSync: false);
```

**`mobile/test/sync_status_test.dart`**: memakai `PeringatanSync` dan `BarisSync` langsung. Test tinggi `SyncStatusBar` dihapus bersama widget-nya.

```diff
--- a/mobile/test/sync_status_test.dart
+++ b/mobile/test/sync_status_test.dart
@@ -15,7 +15,7 @@ void main() {
       ..revoked = true
       ..clockSkewMs = 6 * 60 * 1000
       ..rejectedCount = 2;
-    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SyncStatusBar(state))));
+    await tester.pumpWidget(MaterialApp(home: Scaffold(body: Column(children: [PeringatanSync(state), BarisSync(state)]))));
     expect(find.text('Offline · menunggu 3 · belum sync'), findsOneWidget);
     expect(find.textContaining('dicabut'), findsOneWidget);
     expect(find.textContaining('data dikirim nanti'), findsNothing); // device dicabut: tidak akan terkirim
@@ -28,7 +28,7 @@ void main() {
       ..clockSkewMs = 0
       ..rejectedCount = 0
       ..lastSyncAt = DateTime.utc(2026, 11, 19, 3, 5);
-    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SyncStatusBar(state))));
+    await tester.pumpWidget(MaterialApp(home: Scaffold(body: Column(children: [PeringatanSync(state), BarisSync(state)]))));
     expect(find.text('Online · menunggu 3 · sync 10:05'), findsOneWidget);
     expect(find.descendant(of: find.byType(PeringatanSync), matching: find.byType(Text)), findsNothing);
   });
@@ -48,13 +48,4 @@ void main() {
     expect(find.text('1 data ditolak server. Lihat menu Masalah sync.'), findsOneWidget);
     expect(warna(), Warna.bahaya);
   });
-
-  testWidgets('bar status sebagai bottomNavigationBar setinggi isinya, tidak memenuhi layar', (tester) async {
-    final store = (await tester.runAsync(memoryStore))!;
-    final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false);
-    await tester.pumpWidget(MaterialApp(
-      home: Scaffold(body: const Text('isi halaman'), bottomNavigationBar: SyncStatusBar(state)),
-    ));
-    expect(tester.getSize(find.byType(SyncStatusBar)).height, lessThan(100));
-  });
 }
```

**`mobile/test/tampilan_test.dart`**: layar shift ditutup, dua dialog, dan posisi mendatar.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -71,6 +71,7 @@ void main() {
     'riwayat': () => HistoryPage(state),
     'member': () => MemberPage(state),
     'tutup shift': () => CloseShiftPage(state),
+    'shift ditutup': () => ShiftClosedPage(state, List.filled(40, 'Kas seharusnya           100.000')),
     'device dicabut': () => DownloadPage(state..revoked = true), // terakhir, karena mengubah state
   };
 
@@ -96,6 +97,8 @@ void main() {
   /// Layar dengan satu isian: tombol utama → layarnya.
   final isian = <String, Widget Function()>{
     'Aktifkan': () => ActivationPage(state),
+    'Buka shift': () => OpenShiftPage(state),
+    'Tutup shift': () => CloseShiftPage(state),
   };
 
   for (final skala in const [1.0, 1.3]) {
@@ -128,6 +131,9 @@ void main() {
   final lembar = <String, void Function(BuildContext)>{
     'kas masuk / keluar': (context) => askCashMove(context, state),
     'diskon': (context) => askDiscount(context, 1250000),
+    'catatan': (context) => askText(context, 'Nama pelanggan / no. antrean'),
+    'konfirmasi': (context) => confirm(context, 'Tutup shift?',
+        'Uang fisik Rp1.250.000. Setelah ditutup, angka ini tidak bisa diubah dan shift tidak bisa dibuka lagi.'),
     'pilih opsi': (context) => showModalBottomSheet<void>(
           context: context,
           isScrollControlled: true,
@@ -161,7 +167,7 @@ void main() {
           await tester.tap(find.text('buka'));
           await tester.pumpAndSettle();
           expect(tester.takeException(), isNull, reason: nama);
-          final tombol = nama == 'pilih opsi' ? 'Pilih Ukuran, Tingkat kemanisan' : 'Simpan';
+          final tombol = switch (nama) { 'pilih opsi' => 'Pilih Ukuran, Tingkat kemanisan', 'konfirmasi' => 'Ya', _ => 'Simpan' };
           expect(find.widgetWithText(FilledButton, tombol).hitTestable(), findsOneWidget, reason: '$nama: tombol $tombol terlihat');
         }
       });
@@ -194,6 +200,27 @@ void main() {
     });
   }
 
+  testWidgets('dialog tidak meluber di posisi mendatar dengan keyboard terbuka', (tester) async {
+    tester.view.physicalSize = const Size(1280, 720);
+    tester.view.devicePixelRatio = 2;
+    tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
+    tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
+    tester.view.viewInsets = const FakeViewPadding(bottom: 400); // keyboard 200 dp
+    addTearDown(tester.view.reset);
+    await siapkan(tester);
+    for (final nama in ['catatan', 'konfirmasi']) {
+      await tester.pumpWidget(MaterialApp(
+        key: ValueKey(nama),
+        theme: kasirTheme(),
+        builder: keepAboveSystemBars,
+        home: Scaffold(body: Builder(builder: (context) => TextButton(onPressed: () => lembar[nama]!(context), child: const Text('buka')))),
+      ));
+      await tester.tap(find.text('buka'));
+      await tester.pumpAndSettle();
+      expect(tester.takeException(), isNull, reason: nama);
+    }
+  });
+
   testWidgets('mencari menu dengan keyboard terbuka: produk masih terlihat utuh di 360×640, huruf ×1.3', (tester) async {
     tester.view.physicalSize = const Size(720, 1280);
     tester.view.devicePixelRatio = 2;
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Kolom uang diketuk di 360×640 dp, huruf 1,3×, keyboard 300 dp | Kolom dan tombol utama terlihat, tidak saling menutupi |
| Uang fisik kosong (salah) | `Tutup shift` mati |
| Uang fisik `0` | `Tutup shift` aktif |
| Versi app di bawah versi minimum (salah) | `Buka shift` mati, satu peringatan `Versi aplikasi terlalu lama. …` di atas judul |
| Dialog konfirmasi di posisi mendatar 640×360 dp dengan keyboard | Tidak meluber, teksnya bisa digulir |

## Kriteria selesai

- [ ] Test `isian dan tombol utama terlihat saat keyboard terbuka di 360×640` lulus di kedua ukuran huruf, termasuk untuk `Buka shift` dan `Tutup shift`.
- [ ] Test `versi terlalu lama: buka shift mati, peringatannya satu dan tampil di atas` lulus.
- [ ] Test `tutup shift tidak bisa ditekan selama uang fisik belum diisi` lulus.
- [ ] Test `dialog tidak meluber di posisi mendatar dengan keyboard terbuka` lulus.
- [ ] Test `tutup shift: kas seharusnya & selisih baru tampil setelah hitungan dikonfirmasi` lulus tanpa diubah.
- [ ] Isi method `_open`, `_reset`, dan `_close` sama dengan sebelum kartu ini.
- [ ] `SyncStatusBar` tidak ada lagi di `mobile/`.
- [ ] Baris test yang dihapus hanya 11: 10 di `sync_status_test.dart` dan 1 di `tampilan_test.dart`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/pages_test.dart test/sync_status_test.dart test/tampilan_test.dart)
_isi_open() { awk '/Future<void> _open\(\)/,/Widget build/'; }; diff <(git show HEAD:mobile/lib/ui/start_pages.dart | _isi_open) <(_isi_open < mobile/lib/ui/start_pages.dart) && echo "isi_open sama"
_isi_close() { awk '/Future<void> _close\(\)/,/^  }/'; }; diff <(git show HEAD:mobile/lib/ui/shift_pages.dart | _isi_close) <(_isi_close < mobile/lib/ui/shift_pages.dart) && echo "isi_close sama"
grep -rn "SyncStatusBar" mobile/lib mobile/test
git diff -- mobile/test | grep -c "^-[^-]"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+49: All tests passed!`, lalu `isi_open sama` (termasuk `_reset`), lalu `isi_close sama`, lalu kosong, lalu `11`, lalu `No issues found!`, lalu hanya tujuh file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Perintah pembanding mengeluarkan baris apa pun selain `isi_open sama` dan `isi_close sama`.
