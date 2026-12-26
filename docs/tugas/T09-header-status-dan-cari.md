# T09: Header layar jualan memuat status sync dan pencarian

- Kotak: B
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: -

## Tujuan

Kasir melihat namanya, status sync, dan tombol cari dalam satu header dua baris. Bar status dan kolom cari yang terpisah hilang, jadi menu naik ke atas. Bar kuning atau merah hanya muncul kalau memang ada yang perlu diketahui.

## Wajib dibaca

- `mobile/lib/ui/sync_status.dart`: class `SyncStatusBar`
- `mobile/lib/ui/pos_page.dart`: class `_PosPageState`, method `build`
- `mobile/lib/ui/start_pages.dart` bagian akhir: `OpenShiftPage` tetap memakai `SyncStatusBar`
- `mobile/test/pages_test.dart`: fungsi `_state`, `_app`, dan `_waitFor`

## Boleh diubah

- `mobile/lib/ui/sync_status.dart` (ubah)
- `mobile/lib/ui/pos_page.dart` (ubah)
- `mobile/test/sync_status_test.dart` (ubah)
- `mobile/test/pages_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `BarisSync(state)`: satu baris `Online · menunggu 0 · sync 10:05`, atau `Offline · menunggu 3 · belum sync` kalau belum pernah sync. Mengecil kalau tidak muat, tidak pernah terpotong.
- `PeringatanSync(state)`: tidak tampil kalau online tanpa peringatan. Kuning (`Warna.peringatan`) untuk offline, data tertahan lebih dari 24 jam, jam HP salah, dan versi lama. Merah (`Warna.bahaya`) kalau device dicabut atau ada data ditolak server. Diketuk untuk sync.
- Pesan offline: `Offline. Jualan tetap jalan, data dikirim nanti.` Tidak tampil kalau device dicabut, karena datanya memang tidak akan terkirim. Empat pesan peringatan lain dan pesan versi lama tidak berubah.
- `SyncStatusBar(state)`: `PeringatanSync` di atas `BarisSync`, tetap dipakai layar buka shift.
- Header jualan setinggi 64 dp. Mengetuk nama atau status menjalankan `state.syncNow` (PRD K-26).
- Tombol `Cari menu` mengganti header dengan kolom isian; `Tutup pencarian` atau tombol kembali HP menutupnya dan menghapus kata carinya. Selama mencari, semua kategori ikut dicari, baris kategori disembunyikan, dan `BarisSync` pindah ke bawah header, karena PRD K-27 mewajibkan status selalu terlihat.
- Daftar kosong menampilkan `Menu tidak ditemukan`.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, dan `backend/`: hitungan uang, sync, PIN, dan hak akses tidak tersentuh.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T09-header-status-dan-cari.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/sync_status.dart`**: `SyncStatusBar` dipecah menjadi `BarisSync` dan `PeringatanSync`, lalu menjadi gabungan keduanya.

```diff
--- a/mobile/lib/ui/sync_status.dart
+++ b/mobile/lib/ui/sync_status.dart
@@ -6,9 +6,9 @@
 import 'theme.dart';
 import 'widgets.dart';
 
-/// Indikator sync yang selalu terlihat + peringatan (PRD K-27..K-29). Ketuk untuk sync sekarang.
-class SyncStatusBar extends StatelessWidget {
-  const SyncStatusBar(this.state, {super.key});
+/// Status sync satu baris: Online/Offline, jumlah menunggu, dan sync terakhir (PRD K-27).
+class BarisSync extends StatelessWidget {
+  const BarisSync(this.state, {super.key});
 
   final AppState state;
 
@@ -16,37 +16,55 @@
   Widget build(BuildContext context) {
     final last = state.lastSyncAt;
     final tz = state.snapshot?.outlet.timezone ?? 'Asia/Jakarta';
-    final warnings = [
+    final sync = last == null ? 'belum sync' : 'sync ${jam(outletTime(last, tz))}';
+    return Row(children: [
+      Icon(Icons.circle, size: 8, color: state.online ? Warna.diSukses : Warna.diPeringatan),
+      const SizedBox(width: 6),
+      // Mengecil, bukan terpotong: ketiga keterangannya harus selalu terbaca.
+      Flexible(
+        child: FittedBox(
+          fit: BoxFit.scaleDown,
+          child: Text('${state.online ? 'Online' : 'Offline'} · menunggu ${state.pending} · $sync',
+              style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: Warna.teksRedup)),
+        ),
+      ),
+    ]);
+  }
+}
+
+/// Bar yang hanya muncul saat offline (kuning) atau ada peringatan (PRD K-27..K-29). Merah kalau ada data
+/// yang tidak akan terkirim. Ketuk untuk sync sekarang.
+class PeringatanSync extends StatelessWidget {
+  const PeringatanSync(this.state, {super.key});
+
+  final AppState state;
+
+  @override
+  Widget build(BuildContext context) {
+    final gawat = [
       if (state.revoked) 'Device ini dicabut owner. Data baru tidak bisa dikirim.',
+      if (state.rejectedCount > 0) '${state.rejectedCount} data ditolak server. Lihat menu Masalah sync.',
+    ];
+    final pesan = [
+      ...gawat,
+      if (!state.online && !state.revoked) 'Offline. Jualan tetap jalan, data dikirim nanti.',
       if (state.stalePending) 'Ada data belum terkirim lebih dari 24 jam. Cari sinyal lalu ketuk bar ini.',
       if (state.clockWarning) 'Jam HP selisih lebih dari 5 menit dari server. Perbaiki jam HP.',
-      if (state.rejectedCount > 0) '${state.rejectedCount} data ditolak server. Lihat menu Masalah sync.',
       if (state.needsUpdate) 'Versi aplikasi terlalu lama. Update sebelum buka shift berikutnya.',
     ];
-    // Tenang saat online, kuning saat offline supaya langsung terlihat beda.
-    final fg = state.online ? Warna.teksRedup : Warna.diPeringatan;
-    return Material(
-      color: state.online ? Warna.latar : Warna.peringatan,
-      child: InkWell(
-        onTap: state.syncNow,
-        child: Padding(
-          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
-          child: DefaultTextStyle.merge(
-            style: TextStyle(color: fg),
-            child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
-              Row(children: [
-                Icon(state.online ? Icons.cloud_done : Icons.cloud_off, size: 18, color: fg),
-                const SizedBox(width: 6),
-                Text(state.online ? 'Online' : 'Offline', style: const TextStyle(fontWeight: FontWeight.w600)),
-                const SizedBox(width: 12),
-                Expanded(
-                  child: Wrap(alignment: WrapAlignment.end, spacing: 12, children: [
-                    Text('Menunggu ${state.pending}'),
-                    Text(last == null ? 'Belum pernah sync' : 'Sync ${jam(outletTime(last, tz))}'),
-                  ]),
-                ),
-              ]),
-              for (final w in warnings) Text(w, style: TextStyle(color: Theme.of(context).colorScheme.error)),
+    if (pesan.isEmpty) return const SizedBox.shrink();
+    return Padding(
+      padding: const EdgeInsets.fromLTRB(12, 0, 12, 4),
+      child: Material(
+        color: gawat.isEmpty ? Warna.peringatan : Warna.bahaya,
+        borderRadius: BorderRadius.circular(12),
+        clipBehavior: Clip.antiAlias,
+        child: InkWell(
+          onTap: state.syncNow,
+          child: Padding(
+            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
+            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
+              for (final p in pesan) Text(p, style: TextStyle(color: gawat.isEmpty ? Warna.diPeringatan : Warna.diBahaya)),
             ]),
           ),
         ),
@@ -55,6 +73,22 @@
   }
 }
 
+/// Gabungan peringatan dan baris status, untuk layar yang headernya tidak memuat status. Ketuk untuk sync sekarang.
+class SyncStatusBar extends StatelessWidget {
+  const SyncStatusBar(this.state, {super.key});
+
+  final AppState state;
+
+  @override
+  Widget build(BuildContext context) => Column(mainAxisSize: MainAxisSize.min, children: [
+        PeringatanSync(state),
+        InkWell(
+          onTap: state.syncNow,
+          child: Padding(padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14), child: BarisSync(state)),
+        ),
+      ]);
+}
+
 /// Data yang ditolak server (status REJECTED) beserta alasannya (PRD K-27).
 class SyncProblemsPage extends StatelessWidget {
   const SyncProblemsPage(this.state, {super.key});
```

**`mobile/lib/ui/pos_page.dart`**: header dua baris, kolom cari di tempat header, dan tombol kembali.

```diff
--- a/mobile/lib/ui/pos_page.dart
+++ b/mobile/lib/ui/pos_page.dart
@@ -16,6 +16,8 @@
 import 'theme.dart';
 import 'widgets.dart';
 
+const _tinggiHeader = 64.0;
+
 /// Layar jualan (PRD K-06): kategori, pencarian, grid menu bertombol besar, dan bar keranjang.
 class PosPage extends StatefulWidget {
   const PosPage(this.state, {super.key});
@@ -29,9 +31,15 @@
 class _PosPageState extends State<PosPage> {
   String? _category;
   var _search = '';
+  var _mencari = false;
 
   AppState get state => widget.state;
 
+  void _cari(bool buka) => setState(() {
+        _mencari = buka;
+        _search = '';
+      });
+
   void _open(Widget page) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));
 
   /// Produk tanpa grup wajib masuk keranjang dengan 1 ketukan; tekan lama untuk memilih opsi.
@@ -66,52 +74,30 @@
     final query = _search.toLowerCase();
     final products = [
       for (final p in snap.products)
-        if ((_category == null || p.categoryId == _category) && p.name.toLowerCase().contains(query)) p,
+        if ((_mencari || _category == null || p.categoryId == _category) && p.name.toLowerCase().contains(query)) p,
     ];
-    return Scaffold(
-      appBar: AppBar(
-        title: Row(children: [
-          const Icon(Icons.account_circle),
-          const SizedBox(width: 8),
-          Flexible(child: Text(state.staff!.name, overflow: TextOverflow.ellipsis)),
-        ]),
-        actions: [
-          PopupMenuButton<VoidCallback>(
-            onSelected: (action) => action(),
-            itemBuilder: (_) => [
-              for (final (icon, label, action) in _menuItems())
-                PopupMenuItem(
-                  value: action,
-                  child: Row(children: [Icon(icon, color: Warna.teksRedup), const SizedBox(width: 12), Text(label)]),
-                ),
-            ],
-          ),
-        ],
-      ),
+    final layar = Scaffold(
+      appBar: _mencari ? _headerCari() : _header(),
       body: Column(children: [
-        SyncStatusBar(state),
-        Padding(
-          padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
-          child: TextField(
-            decoration: const InputDecoration(prefixIcon: Icon(Icons.search), hintText: 'Cari menu', isDense: true),
-            onChanged: (v) => setState(() => _search = v),
+        // Header sedang dipakai kolom cari, jadi status sync turun ke sini (PRD K-27: selalu terlihat).
+        _mencari ? Padding(padding: const EdgeInsets.fromLTRB(16, 4, 16, 8), child: BarisSync(state)) : PeringatanSync(state),
+        if (!_mencari)
+          SizedBox(
+            height: 52,
+            child: ListView(scrollDirection: Axis.horizontal, padding: const EdgeInsets.symmetric(horizontal: 8), children: [
+              for (final (id, name) in [(null, 'Semua'), for (final c in snap.categories) (c.id, c.name)])
+                Padding(
+                  padding: const EdgeInsets.all(4),
+                  child: ChoiceChip(label: Text(name), selected: _category == id, onSelected: (_) => setState(() => _category = id)),
+                ),
+            ]),
           ),
-        ),
-        SizedBox(
-          height: 52,
-          child: ListView(scrollDirection: Axis.horizontal, padding: const EdgeInsets.symmetric(horizontal: 8), children: [
-            for (final (id, name) in [(null, 'Semua'), for (final c in snap.categories) (c.id, c.name)])
-              Padding(
-                padding: const EdgeInsets.all(4),
-                child: ChoiceChip(label: Text(name), selected: _category == id, onSelected: (_) => setState(() => _category = id)),
-              ),
-          ]),
-        ),
         Expanded(
           child: ListenableBuilder(
             listenable: state.cart,
             builder: (context, _) {
               if (state.mustCloseShift) return _closeShiftNotice();
+              if (products.isEmpty) return const Center(child: Text('Menu tidak ditemukan'));
               final inCart = <String, int>{};
               for (final l in state.cart.lines) {
                 inCart[l.product.id] = (inCart[l.product.id] ?? 0) + l.qty;
@@ -137,8 +123,58 @@
         ListenableBuilder(listenable: state.cart, builder: (context, _) => _cartBar(context)),
       ]),
     );
+    // Tombol kembali menutup pencarian dulu, bukan keluar dari app.
+    return PopScope(
+      canPop: !_mencari,
+      onPopInvokedWithResult: (keluar, _) {
+        if (!keluar) _cari(false);
+      },
+      child: layar,
+    );
   }
 
+  /// Dua baris: nama staf dan status sync. Ketuk untuk sync sekarang (PRD K-26).
+  AppBar _header() => AppBar(
+        toolbarHeight: _tinggiHeader,
+        titleSpacing: 0,
+        title: InkWell(
+          onTap: state.syncNow,
+          child: Container(
+            height: _tinggiHeader,
+            padding: const EdgeInsets.only(left: 16),
+            child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
+              Text(state.staff!.name, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.titleMedium),
+              BarisSync(state),
+            ]),
+          ),
+        ),
+        actions: [
+          IconButton(tooltip: 'Cari menu', onPressed: () => _cari(true), icon: const Icon(Icons.search)),
+          PopupMenuButton<VoidCallback>(
+            onSelected: (action) => action(),
+            itemBuilder: (_) => [
+              for (final (icon, label, action) in _menuItems())
+                PopupMenuItem(
+                  value: action,
+                  child: Row(children: [Icon(icon, color: Warna.teksRedup), const SizedBox(width: 12), Text(label)]),
+                ),
+            ],
+          ),
+        ],
+      );
+
+  /// Kolom cari di tempat header. Mencari di semua kategori, jadi baris kategori disembunyikan.
+  AppBar _headerCari() => AppBar(
+        toolbarHeight: _tinggiHeader,
+        titleSpacing: 12,
+        title: TextField(
+          autofocus: true,
+          decoration: const InputDecoration(hintText: 'Cari menu', isDense: true),
+          onChanged: (v) => setState(() => _search = v),
+        ),
+        actions: [IconButton(tooltip: 'Tutup pencarian', onPressed: () => _cari(false), icon: const Icon(Icons.close))],
+      );
+
   Widget _closeShiftNotice() => Center(
         child: SingleChildScrollView(
           child: Column(children: [
```

**`mobile/test/sync_status_test.dart`**: teks status baru, ditambah test warna bar.

```diff
--- a/mobile/test/sync_status_test.dart
+++ b/mobile/test/sync_status_test.dart
@@ -2,12 +2,13 @@
 import 'package:kasir/app/app_state.dart';
 import 'package:kasir/sync/api.dart';
 import 'package:kasir/ui/sync_status.dart';
+import 'package:kasir/ui/theme.dart';
 import 'package:material_ui/material_ui.dart';
 
 import 'fixtures.dart';
 
 void main() {
-  testWidgets('bar status: offline, jumlah antre, peringatan; lalu online dengan jam sync', (tester) async {
+  testWidgets('bar status: offline, jumlah antre, peringatan; lalu online dengan jam sync tanpa bar peringatan', (tester) async {
     final store = (await tester.runAsync(memoryStore))!;
     final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false, clock: () => DateTime.utc(2026, 11, 19, 3))
       ..pending = 3
@@ -15,10 +16,9 @@
       ..clockSkewMs = 6 * 60 * 1000
       ..rejectedCount = 2;
     await tester.pumpWidget(MaterialApp(home: Scaffold(body: SyncStatusBar(state))));
-    expect(find.text('Offline'), findsOneWidget);
-    expect(find.text('Menunggu 3'), findsOneWidget);
-    expect(find.text('Belum pernah sync'), findsOneWidget);
+    expect(find.text('Offline · menunggu 3 · belum sync'), findsOneWidget);
     expect(find.textContaining('dicabut'), findsOneWidget);
+    expect(find.textContaining('data dikirim nanti'), findsNothing); // device dicabut: tidak akan terkirim
     expect(find.textContaining('Jam HP'), findsOneWidget);
     expect(find.textContaining('2 data ditolak'), findsOneWidget);
 
@@ -29,9 +29,24 @@
       ..rejectedCount = 0
       ..lastSyncAt = DateTime.utc(2026, 11, 19, 3, 5);
     await tester.pumpWidget(MaterialApp(home: Scaffold(body: SyncStatusBar(state))));
-    expect(find.text('Online'), findsOneWidget);
-    expect(find.text('Sync 10:05'), findsOneWidget);
-    expect(find.textContaining('dicabut'), findsNothing);
+    expect(find.text('Online · menunggu 3 · sync 10:05'), findsOneWidget);
+    expect(find.descendant(of: find.byType(PeringatanSync), matching: find.byType(Text)), findsNothing);
+  });
+
+  testWidgets('bar peringatan kuning saat offline, merah kalau ada data yang ditolak', (tester) async {
+    final store = (await tester.runAsync(memoryStore))!;
+    final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false);
+    Color? warna() => tester
+        .widget<Material>(find.descendant(of: find.byType(PeringatanSync), matching: find.byType(Material)))
+        .color;
+    await tester.pumpWidget(MaterialApp(home: Scaffold(body: PeringatanSync(state))));
+    expect(find.text('Offline. Jualan tetap jalan, data dikirim nanti.'), findsOneWidget);
+    expect(warna(), Warna.peringatan);
+
+    state.rejectedCount = 1;
+    await tester.pumpWidget(MaterialApp(home: Scaffold(body: PeringatanSync(state))));
+    expect(find.text('1 data ditolak server. Lihat menu Masalah sync.'), findsOneWidget);
+    expect(warna(), Warna.bahaya);
   });
 
   testWidgets('bar status sebagai bottomNavigationBar setinggi isinya, tidak memenuhi layar', (tester) async {
```

**`mobile/test/pages_test.dart`**: test baru untuk ketukan, status, dan pencarian.

```diff
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -63,6 +63,88 @@
     expect(find.widgetWithText(Badge, '2'), findsOneWidget);
   });
 
+  testWidgets('ketukan beruntun tanpa jeda terhitung semua', (tester) async {
+    final state = await _state(tester);
+    await tester.pumpWidget(_app(PosPage(state)));
+    for (var i = 0; i < 5; i++) {
+      await tester.tap(find.text('Americano'));
+    }
+    expect(state.cart.itemCount, 5);
+  });
+
+  testWidgets('penjualan tunai satu produk cukup 6 ketukan', (tester) async {
+    final state = await _state(tester);
+    await tester.runAsync(() async {
+      await state.store.saveSnapshot(1, snapshotJson());
+      await state.openShift(0);
+    });
+    await tester.pumpWidget(_app(PosPage(state)));
+    await tester.tap(find.text('Americano'));
+    await tester.pumpAndSettle();
+    await tester.tap(find.text('1 item'));
+    await tester.pumpAndSettle();
+    await tester.tap(find.text('Bayar Rp15.000'));
+    await tester.pumpAndSettle();
+    await tester.tap(find.text('Uang pas'));
+    await tester.pumpAndSettle();
+    await tester.tap(find.text('Selesai'));
+    await _waitFor(tester, find.text('Transaksi baru'));
+    await tester.pumpAndSettle();
+    await tester.tap(find.text('Transaksi baru'));
+    await tester.pumpAndSettle();
+    expect(find.byType(PosPage), findsOneWidget);
+    expect(state.cart.isEmpty, isTrue);
+  });
+
+  testWidgets('status sync terlihat di layar jualan: online, offline, dan saat mencari', (tester) async {
+    final state = await _state(tester);
+    state.pending = 2;
+    await tester.pumpWidget(_app(PosPage(state)));
+    expect(find.text('Offline · menunggu 2 · belum sync').hitTestable(), findsOneWidget);
+    expect(find.text('Offline. Jualan tetap jalan, data dikirim nanti.').hitTestable(), findsOneWidget);
+
+    state
+      ..online = true
+      ..pending = 0
+      ..lastSyncAt = DateTime.utc(2026, 11, 19, 3, 5);
+    await tester.pumpWidget(_app(PosPage(state, key: const ValueKey('online'))));
+    expect(find.text('Andi'), findsOneWidget);
+    expect(find.text('Online · menunggu 0 · sync 10:05').hitTestable(), findsOneWidget);
+    expect(find.textContaining('Offline'), findsNothing);
+
+    await tester.tap(find.byTooltip('Cari menu'));
+    await tester.pump();
+    expect(find.text('Online · menunggu 0 · sync 10:05').hitTestable(), findsOneWidget);
+  });
+
+  testWidgets('cari menu: kolom di header, mencari di semua kategori, tombol kembali menutupnya', (tester) async {
+    final state = await _state(tester);
+    final json = snapshotJson();
+    (json['categories'] as List).add({'id': 'c2', 'name': 'Teh', 'sort': 2});
+    state.snapshot = Snapshot(2, json);
+    await tester.pumpWidget(_app(PosPage(state)));
+    await tester.tap(find.text('Teh'));
+    await tester.pump();
+    expect(find.text('Menu tidak ditemukan'), findsOneWidget); // kategori Teh masih kosong
+
+    await tester.tap(find.byTooltip('Cari menu'));
+    await tester.pump();
+    await tester.enterText(find.byType(TextField), 'ameri');
+    await tester.pump();
+    expect(find.text('Americano'), findsOneWidget);
+    expect(find.text('Es Kopi Susu'), findsNothing);
+    await tester.enterText(find.byType(TextField), 'xyz');
+    await tester.pump();
+    expect(find.text('Menu tidak ditemukan'), findsOneWidget);
+
+    await tester.binding.handlePopRoute();
+    await tester.pumpAndSettle();
+    expect(find.byType(TextField), findsNothing);
+    await tester.tap(find.text('Semua'));
+    await tester.pump();
+    expect(find.text('Es Kopi Susu'), findsOneWidget); // kata cari ikut terhapus
+  });
+
   testWidgets('diskon persen dari dialog ikut turun saat qty dikurangi', (tester) async {
     final state = await _state(tester);
     state.staff = state.snapshot!.staff[1]; // manager: tidak perlu PIN persetujuan
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Online, 0 menunggu, sync terakhir 10:05 | Header: `Andi`, lalu `Online · menunggu 0 · sync 10:05`. Tidak ada bar kuning atau merah |
| Offline, 2 menunggu, belum pernah sync | `Offline · menunggu 2 · belum sync` dan bar kuning `Offline. Jualan tetap jalan, data dikirim nanti.` |
| 1 data ditolak server | Bar merah memuat `1 data ditolak server. Lihat menu Masalah sync.` |
| Kategori `Teh` aktif, cari `ameri` | `Americano` tampil walau kategorinya `Kopi` |
| Cari `xyz` (salah) | `Menu tidak ditemukan` |
| Tombol kembali HP saat mencari | Pencarian tertutup, app tidak keluar |

## Kriteria selesai

- [ ] Test `status sync terlihat di layar jualan`, `cari menu`, `ketukan beruntun`, dan `penjualan tunai satu produk cukup 6 ketukan` lulus.
- [ ] `SyncStatusBar` masih dipakai di `start_pages.dart` dan file itu tidak berubah.
- [ ] Test yang diubah di `sync_status_test.dart` hanya menyangkut susunan teks status.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/sync_status_test.dart test/pages_test.dart test/tampilan_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+30: All tests passed!`, lalu `No issues found!`, lalu hanya empat file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test `penjualan tunai satu produk cukup 6 ketukan` gagal. Laporkan di ketukan mana.
