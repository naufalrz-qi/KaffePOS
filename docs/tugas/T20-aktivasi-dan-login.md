# T20: Layar aktivasi, unduh data, dan login memakai judul besar

- Kotak: B
- Fitur: Layar pendukung kasir (Paket 3)
- Bergantung pada: T19

## Tujuan

Kasir langsung tahu apa yang harus dilakukan di layar awal: satu judul besar, penjelasan pendek, dan tombol utama di bawah. Tombol `Aktifkan` tetap terlihat saat keyboard terbuka.

## Wajib dibaca

- `docs/RENCANA-UI.md` bagian 2 (gaya visual)
- `mobile/lib/ui/start_pages.dart`: `ActivationPage`, `DownloadPage`, `_StaffCard`, dan `LoginPage`
- `mobile/lib/ui/widgets.dart`: `TombolUtama`
- `mobile/test/pages_test.dart`: `_state`, `_app`, `_waitFor`, dan test `scan QR aktivasi`

## Boleh diubah

- `mobile/lib/ui/widgets.dart` (ubah)
- `mobile/lib/ui/start_pages.dart` (ubah)
- `mobile/test/pages_test.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `LayarTugas` menerima `konteks` (tulisan kecil di header), `aksi`, `peringatan`, `judul`, `penjelasan`, `isi`, dan `bawah`. Isi `bawah` ada di `bottomNavigationBar`, karena hanya bagian itu yang dihindari pesan di bawah layar, dan naik di atas keyboard.
- Di layar aktivasi, menekan `Aktifkan` menutup keyboard dulu. Tanpa itu pesan error di bawah kolom tertutup tombol di huruf 1,3×.
- Di layar login, header menampilkan nama outlet. Kartu staf tetap dua kolom, dan method `_login` tidak berubah.
- Layar unduh data dan device dicabut tetap menjalankan `state.syncNow` dan `state.resetDevice`, tanpa langkah tambahan.
- Layar kamera hanya berubah di gaya huruf petunjuknya.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, `mobile/lib/print`, dan `backend/`.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T20-aktivasi-dan-login.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/widgets.dart`**: widget baru `LayarTugas`. Dipakai di sini dan di T21.

```diff
--- a/mobile/lib/ui/widgets.dart
+++ b/mobile/lib/ui/widgets.dart
@@ -79,6 +79,53 @@ class TombolUtama extends StatelessWidget {
       );
 }
 
+/// Kerangka layar dengan satu tugas: judul besar, penjelasan, isian, dan tombol utama di bawah.
+class LayarTugas extends StatelessWidget {
+  const LayarTugas({
+    super.key,
+    required this.konteks,
+    this.aksi,
+    this.peringatan,
+    required this.judul,
+    required this.penjelasan,
+    this.isi = const [],
+    this.bawah = const [],
+  });
+
+  final String konteks, judul, penjelasan; // konteks = tulisan kecil di header, mis. nama outlet
+  final List<Widget>? aksi;
+  final Widget? peringatan; // selebar layar, di atas judul
+  final List<Widget> isi, bawah;
+
+  @override
+  Widget build(BuildContext context) {
+    final huruf = Theme.of(context).textTheme;
+    return Scaffold(
+      appBar: AppBar(title: Text(konteks), titleTextStyle: huruf.titleMedium?.copyWith(color: Warna.teksRedup), actions: aksi),
+      body: ListView(children: [
+        ?peringatan,
+        Padding(
+          padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
+          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
+            Text(judul, style: huruf.headlineSmall),
+            const SizedBox(height: 8),
+            Text(penjelasan, style: huruf.bodyLarge?.copyWith(color: Warna.teksRedup)),
+            const SizedBox(height: 24),
+            ...isi,
+          ]),
+        ),
+      ]),
+      // Di atas keyboard (viewInsets), dan di bottomNavigationBar karena hanya bagian itu yang dihindari snackbar.
+      bottomNavigationBar: bawah.isEmpty
+          ? null
+          : Padding(
+              padding: EdgeInsets.fromLTRB(16, 4, 16, 12 + MediaQuery.viewInsetsOf(context).bottom),
+              child: Column(mainAxisSize: MainAxisSize.min, children: bawah),
+            ),
+    );
+  }
+}
+
 /// Tombol ikon di atas label untuk baris tiga tombol. Ikon di samping label membuat
 /// "Bagikan" turun ke baris kedua di layar 360 dp.
 class StackedButton extends StatelessWidget {
```

**`mobile/lib/ui/start_pages.dart`**: tiga layar awal memakai `LayarTugas`.

```diff
--- a/mobile/lib/ui/start_pages.dart
+++ b/mobile/lib/ui/start_pages.dart
@@ -38,6 +38,7 @@ class _ActivationPageState extends State<ActivationPage> {
   }
 
   Future<void> _submit() async {
+    FocusScope.of(context).unfocus(); // keyboard menutupi pesan error di bawah kolom
     setState(() {
       _busy = true;
       _error = null;
@@ -60,35 +61,18 @@ class _ActivationPageState extends State<ActivationPage> {
   }
 
   @override
-  Widget build(BuildContext context) => Scaffold(
-        appBar: AppBar(title: const Text('Aktivasi HP kasir')),
-        body: ListView(padding: const EdgeInsets.all(24), children: [
-          const CircleAvatar(
-            radius: 44,
-            backgroundColor: Warna.aksenLembut,
-            child: Icon(Icons.local_cafe, size: 48, color: Warna.aksen),
-          ),
-          const SizedBox(height: 12),
-          Text(appName,
-              textAlign: TextAlign.center,
-              style: Theme.of(context).textTheme.headlineSmall),
-          const SizedBox(height: 16),
-          const Text('Minta kode atau QR aktivasi ke owner (menu Device di dashboard). Kode berlaku 15 menit, '
-              'hanya bisa dipakai sekali, dan aktivasi butuh internet.'),
-          const SizedBox(height: 16),
+  Widget build(BuildContext context) => LayarTugas(
+        konteks: appName,
+        judul: 'Aktifkan HP kasir',
+        penjelasan: 'Minta kode atau QR ke owner, di menu Device pada dashboard. Berlaku 15 menit, sekali pakai, dan butuh internet.',
+        isi: [
           TextField(
             controller: _code,
             maxLength: 8,
             textCapitalization: TextCapitalization.characters,
             textAlign: TextAlign.center,
-            style: const TextStyle(fontSize: 28, letterSpacing: 6),
-            decoration: InputDecoration(labelText: 'Kode aktivasi', errorText: _error),
-          ),
-          const SizedBox(height: 8),
-          TombolUtama(
-            icon: Icons.link,
-            label: _busy ? 'Menghubungi server…' : 'Aktifkan',
-            onPressed: _busy ? null : _submit,
+            style: Theme.of(context).textTheme.headlineSmall?.copyWith(letterSpacing: 6),
+            decoration: InputDecoration(labelText: 'Kode aktivasi', errorText: _error, errorMaxLines: 4),
           ),
           const SizedBox(height: 8),
           OutlinedButton.icon(
@@ -96,7 +80,14 @@ class _ActivationPageState extends State<ActivationPage> {
             icon: const Icon(Icons.qr_code_scanner),
             label: const Text('Scan QR'),
           ),
-        ]),
+        ],
+        bawah: [
+          TombolUtama(
+            icon: Icons.link,
+            label: _busy ? 'Menghubungi server…' : 'Aktifkan',
+            onPressed: _busy ? null : _submit,
+          ),
+        ],
       );
 }
 
@@ -145,7 +136,7 @@ class _ScanCodePageState extends State<ScanCodePage> {
           ),
           Padding(
             padding: const EdgeInsets.all(16),
-            child: Text(_hint, textAlign: TextAlign.center, style: const TextStyle(fontSize: 16)),
+            child: Text(_hint, textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyLarge),
           ),
         ]),
       );
@@ -158,26 +149,16 @@ class DownloadPage extends StatelessWidget {
   final AppState state;
 
   @override
-  Widget build(BuildContext context) => Scaffold(
-        appBar: AppBar(title: const Text(appName)),
-        body: Center(
-          child: Padding(
-            padding: const EdgeInsets.all(24),
-            child: Column(mainAxisSize: MainAxisSize.min, children: [
-              Icon(state.revoked ? Icons.block : Icons.cloud_download_outlined,
-                  size: 72, color: state.revoked ? Warna.diBahaya : Warna.aksen),
-              const SizedBox(height: 16),
-              Text(state.revoked ? 'Device ini sudah dicabut owner.' : 'Data menu belum terunduh. Pastikan ada internet.',
-                  textAlign: TextAlign.center, style: const TextStyle(fontSize: 16)),
-              const SizedBox(height: 16),
-              if (state.revoked)
-                FilledButton.icon(
-                    onPressed: state.resetDevice, icon: const Icon(Icons.restart_alt), label: const Text('Reset & aktivasi ulang'))
-              else
-                FilledButton.icon(onPressed: state.syncNow, icon: const Icon(Icons.refresh), label: const Text('Coba lagi')),
-            ]),
-          ),
-        ),
+  Widget build(BuildContext context) => LayarTugas(
+        konteks: appName,
+        judul: state.revoked ? 'Device ini sudah dicabut owner' : 'Data menu belum terunduh',
+        penjelasan: state.revoked ? 'Untuk memakainya lagi, minta kode aktivasi baru ke owner.' : 'Pastikan ada internet, lalu coba lagi.',
+        bawah: [
+          if (state.revoked)
+            TombolUtama(icon: Icons.restart_alt, label: 'Reset & aktivasi ulang', onPressed: state.resetDevice)
+          else
+            TombolUtama(icon: Icons.refresh, label: 'Coba lagi', onPressed: state.syncNow),
+        ],
       );
 }
 
@@ -203,11 +184,10 @@ class _StaffCard extends StatelessWidget {
                 backgroundColor: Warna.aksenLembut,
                 foregroundColor: Warna.diAksenLembut,
                 child: Text(staff.name.isEmpty ? '?' : staff.name[0].toUpperCase(),
-                    style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
+                    style: Theme.of(context).textTheme.titleLarge?.copyWith(color: Warna.diAksenLembut)),
               ),
               const SizedBox(height: 8),
-              Text(staff.name,
-                  maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
+              Text(staff.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.titleMedium),
               Text(_roleLabels[staff.role] ?? staff.role, style: const TextStyle(color: Warna.teksRedup)),
             ]),
           ),
@@ -231,17 +211,11 @@ class LoginPage extends StatelessWidget {
   @override
   Widget build(BuildContext context) {
     final snap = state.snapshot!;
-    return Scaffold(
-      appBar: AppBar(title: const Text('Siapa yang jaga?')),
-      body: ListView(padding: const EdgeInsets.all(16), children: [
-        Card(
-          child: ListTile(
-            leading: const Icon(Icons.storefront),
-            title: Text(snap.outlet.name, style: const TextStyle(fontWeight: FontWeight.w600)),
-            subtitle: const Text('Pilih namamu, lalu masukkan PIN'),
-          ),
-        ),
-        const SizedBox(height: 12),
+    return LayarTugas(
+      konteks: snap.outlet.name,
+      judul: 'Siapa yang jaga?',
+      penjelasan: 'Pilih namamu, lalu masukkan PIN.',
+      isi: [
         GridView.count(
           crossAxisCount: 2,
           shrinkWrap: true,
@@ -251,7 +225,7 @@ class LoginPage extends StatelessWidget {
           childAspectRatio: 1.1,
           children: [for (final s in snap.staff) _StaffCard(s, onTap: () => _login(context, s))],
         ),
-      ]),
+      ],
     );
   }
 }
```

**`mobile/test/pages_test.dart`**: satu test baru untuk aktivasi yang gagal.

```diff
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -18,6 +18,7 @@ import 'package:kasir/ui/widgets.dart';
 import 'package:material_ui/material_ui.dart';
 import 'package:mobile_scanner/mobile_scanner.dart';
 
+import 'fake_server.dart';
 import 'fixtures.dart';
 
 Future<AppState> _state(WidgetTester tester) async {
@@ -53,6 +54,18 @@ void main() {
     expect(tester.testTextInput.isVisible, isFalse);
   });
 
+  testWidgets('aktivasi gagal: keyboard ditutup supaya pesan error di bawah kolom terlihat', (tester) async {
+    final store = (await tester.runAsync(memoryStore))!;
+    final state = AppState(store: store, api: Api('http://server/api/v1', client: FakeServer().client), autoSync: false);
+    await tester.pumpWidget(_app(ActivationPage(state)));
+    await tester.enterText(find.byType(TextField), 'SALAH123');
+    expect(tester.testTextInput.isVisible, isTrue);
+    await tester.tap(find.text('Aktifkan'));
+    await _waitFor(tester, find.text('Kode aktivasi salah, kedaluwarsa, atau sudah dipakai'));
+    expect(tester.testTextInput.isVisible, isFalse);
+    expect(state.activated, isFalse);
+  });
+
   testWidgets('tile produk menunjukkan jumlah yang sudah masuk keranjang', (tester) async {
     final state = await _state(tester);
     await tester.pumpWidget(_app(PosPage(state)));
```

**`mobile/test/tampilan_test.dart`**: layar device dicabut dan test keyboard terbuka. Daftar `isian` ditambah lagi di T21 dan T23.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -71,6 +71,7 @@ void main() {
     'riwayat': () => HistoryPage(state),
     'member': () => MemberPage(state),
     'tutup shift': () => CloseShiftPage(state),
+    'device dicabut': () => DownloadPage(state..revoked = true), // terakhir, karena mengubah state
   };
 
   for (final ukuran in const [Size(360, 640), Size(360, 760), Size(800, 1280)]) {
@@ -92,6 +93,38 @@ void main() {
     }
   }
 
+  /// Layar dengan satu isian: tombol utama → layarnya.
+  final isian = <String, Widget Function()>{
+    'Aktifkan': () => ActivationPage(state),
+  };
+
+  for (final skala in const [1.0, 1.3]) {
+    testWidgets('isian dan tombol utama terlihat saat keyboard terbuka di 360×640, huruf ×$skala', (tester) async {
+      tester.view.physicalSize = const Size(720, 1280);
+      tester.view.devicePixelRatio = 2;
+      tester.platformDispatcher.textScaleFactorTestValue = skala;
+      addTearDown(tester.view.reset);
+      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+      await siapkan(tester);
+      for (final MapEntry(key: label, value: buat) in isian.entries) {
+        tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
+        tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
+        tester.view.viewInsets = FakeViewPadding.zero;
+        await tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), builder: keepAboveSystemBars, home: buat()));
+        await tester.tap(find.byType(TextField));
+        tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
+        tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
+        await tester.pumpAndSettle();
+        expect(tester.takeException(), isNull, reason: label);
+        final tombol = tester.getRect(find.widgetWithText(TombolUtama, label));
+        final kolom = tester.getRect(find.byType(EditableText));
+        expect(tombol.bottom, lessThanOrEqualTo(340), reason: '$label di atas keyboard');
+        expect(kolom.bottom, lessThanOrEqualTo(tombol.top), reason: '$label tidak menutupi isian');
+        expect(kolom.top, greaterThanOrEqualTo(tester.getRect(find.byType(AppBar)).bottom), reason: 'isian layar $label');
+      }
+    });
+  }
+
   final lembar = <String, void Function(BuildContext)>{
     'kas masuk / keluar': (context) => askCashMove(context, state),
     'diskon': (context) => askDiscount(context, 1250000),
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Kode `SALAH123` (salah), lalu `Aktifkan` | Keyboard tertutup, `Kode aktivasi salah, kedaluwarsa, atau sudah dipakai` tampil di bawah kolom, HP belum aktif |
| QR yang bukan kode aktivasi (salah) | `Itu bukan QR aktivasi Arunika Kaffe.` di layar kamera, seperti sekarang |
| Kolom kode diketuk di 360×640 dp, huruf 1,3×, keyboard 300 dp | Kolom dan tombol `Aktifkan` terlihat, tidak saling menutupi |
| Device dicabut dan data menu belum ada | Judul `Device ini sudah dicabut owner`, tombol `Reset & aktivasi ulang` |

## Kriteria selesai

- [ ] Test `aktivasi gagal: keyboard ditutup supaya pesan error di bawah kolom terlihat` lulus.
- [ ] Test `isian dan tombol utama terlihat saat keyboard terbuka di 360×640` lulus di kedua ukuran huruf.
- [ ] Test `scan QR aktivasi: QR lain diabaikan, kode yang benar langsung dipakai` lulus tanpa diubah.
- [ ] Isi method `_login` sama dengan sebelum kartu ini.
- [ ] Tidak ada baris test yang dihapus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/pages_test.dart test/tampilan_test.dart)
_isi_login() { awk '/Future<void> _login\(/,/^  }/'; }; diff <(git show HEAD:mobile/lib/ui/start_pages.dart | _isi_login) <(_isi_login < mobile/lib/ui/start_pages.dart) && echo "isi_login sama"
git diff -- mobile/test | grep "^-[^-]"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+43: All tests passed!`, lalu `isi_login sama`, lalu kosong, lalu `No issues found!`, lalu hanya empat file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Perintah pembanding `_login` mengeluarkan baris apa pun selain `isi_login sama`.
