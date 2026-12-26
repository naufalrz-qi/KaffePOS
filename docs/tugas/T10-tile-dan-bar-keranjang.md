# T10: Sepuluh produk terlihat sekaligus di layar jualan

- Kotak: B
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T09

## Tujuan

Di HP 360×760 dp kasir melihat 10 produk utuh saat bar keranjang tampil (sekarang 6). Produk yang opsinya tidak wajib mendapat tombol kecil untuk membuka pilihan, jadi kasir tidak perlu menebak bahwa tile bisa ditekan lama.

## Wajib dibaca

- `mobile/lib/ui/pos_page.dart`: method `_add`, `build`, `_cartBar`, dan class `_ProductTile`
- `mobile/test/tampilan_test.dart`: fungsi `siapkan` dan test `semua layar muat`
- `mobile/test/pages_test.dart`: test `tile produk menunjukkan jumlah` dan `tile menu memakai foto`

## Boleh diubah

- `mobile/lib/ui/pos_page.dart` (ubah)
- `mobile/test/pages_test.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Tile: nama di kiri atas (paling banyak dua baris), harga di kiri bawah, tanpa garis tepi. Tinggi tanpa foto `28 + 68 × skala huruf`, yaitu 96 dp di huruf normal.
- Kalau ada produk berfoto di daftar yang sedang tampil, semua tile bertambah 72 dp supaya barisnya rata; fotonya di atas teks.
- Tombol `Pilih opsi <nama produk>` hanya muncul pada produk yang punya grup opsi dan tidak ada yang wajib. Tekan lama tetap berfungsi seperti sekarang.
- Ketukan biasa pada produk tanpa grup wajib tetap langsung masuk keranjang (PRD K-06). Isi method `_add` tidak berubah, hanya komentarnya.
- Bar keranjang berjarak 12 dp dari tepi layar dengan sudut 16. Bar tetap di dalam `Column`, bukan menumpuk di atas grid, supaya selalu di atas keyboard dan tidak menutupi tile terakhir.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, dan `backend/`: hitungan uang, sync, PIN, dan hak akses tidak tersentuh.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T10-tile-dan-bar-keranjang.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/pos_page.dart`**: baris kategori, grid, bar keranjang, dan tile.

```diff
--- a/mobile/lib/ui/pos_page.dart
+++ b/mobile/lib/ui/pos_page.dart
@@ -42,7 +42,7 @@
 
   void _open(Widget page) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));
 
-  /// Produk tanpa grup wajib masuk keranjang dengan 1 ketukan; tekan lama untuk memilih opsi.
+  /// Produk tanpa grup wajib masuk keranjang dengan 1 ketukan; tombol opsi atau tekan lama untuk memilih opsi.
   Future<void> _add(Product product, {bool chooseOptions = false}) async {
     if (state.mustCloseShift) return setState(() {}); // batas 24 jam terlewati saat menu masih tampil
     final groups = state.snapshot!.groupsOf(product);
@@ -88,7 +88,14 @@
               for (final (id, name) in [(null, 'Semua'), for (final c in snap.categories) (c.id, c.name)])
                 Padding(
                   padding: const EdgeInsets.all(4),
-                  child: ChoiceChip(label: Text(name), selected: _category == id, onSelected: (_) => setState(() => _category = id)),
+                  child: ChoiceChip(
+                    label: Text(name),
+                    selected: _category == id,
+                    onSelected: (_) => setState(() => _category = id),
+                    showCheckmark: false, // centang mengubah lebar, jadi kategori lain bergeser
+                    side: BorderSide.none,
+                    shape: const StadiumBorder(),
+                  ),
                 ),
             ]),
           ),
@@ -102,19 +109,23 @@
               for (final l in state.cart.lines) {
                 inCart[l.product.id] = (inCart[l.product.id] ?? 0) + l.qty;
               }
-              return GridView.extent(
-                maxCrossAxisExtent: 180,
-                padding: const EdgeInsets.all(12),
-                mainAxisSpacing: 10,
-                crossAxisSpacing: 10,
-                childAspectRatio: 1.3,
+              final adaFoto = products.any((p) => state.photos[p.photo] != null);
+              return GridView(
+                padding: const EdgeInsets.fromLTRB(12, 4, 12, 4),
+                gridDelegate: SliverGridDelegateWithMaxCrossAxisExtent(
+                  maxCrossAxisExtent: 180,
+                  mainAxisSpacing: 8,
+                  crossAxisSpacing: 8,
+                  mainAxisExtent: _ProductTile.tinggiTeks(context) + (adaFoto ? 72 : 0),
+                ),
                 children: [
                   for (final p in products)
                     _ProductTile(p,
                         photo: state.photos[p.photo],
                         qty: inCart[p.id] ?? 0,
+                        opsional: snap.groupsOf(p).isNotEmpty && !snap.groupsOf(p).any((g) => g.required),
                         onTap: () => _add(p),
-                        onLongPress: () => _add(p, chooseOptions: true)),
+                        onOpsi: () => _add(p, chooseOptions: true)),
                 ],
               );
             },
@@ -187,25 +198,34 @@
   Widget _cartBar(BuildContext context) {
     final cart = state.cart;
     if (cart.isEmpty) return const SizedBox.shrink();
-    final scheme = Theme.of(context).colorScheme;
-    final on = scheme.onPrimary;
-    return Material(
-      color: scheme.primary,
-      child: SafeArea(
-        top: false,
+    final huruf = Theme.of(context).textTheme;
+    const on = Warna.permukaan;
+    return Padding(
+      padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
+      child: Material(
+        color: Warna.aksen,
+        borderRadius: BorderRadius.circular(16),
+        clipBehavior: Clip.antiAlias,
         child: InkWell(
           onTap: () => _open(CartPage(state)),
-          child: Padding(
-            padding: const EdgeInsets.all(16),
+          child: Container(
+            constraints: const BoxConstraints(minHeight: 60),
+            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
             child: Row(children: [
-              Icon(Icons.shopping_bag_outlined, color: on),
+              const Icon(Icons.shopping_bag_outlined, color: on),
+              const SizedBox(width: 8),
+              Text('${cart.itemCount} item', style: huruf.bodyLarge?.copyWith(color: on)),
+              if (cart.member != null) ...[const SizedBox(width: 8), const Icon(Icons.loyalty, color: on, semanticLabel: 'Ada member')],
               const SizedBox(width: 8),
-              Text('${cart.itemCount} item', style: TextStyle(fontSize: 18, color: on)),
-              if (cart.member != null) ...[const SizedBox(width: 8), Icon(Icons.loyalty, color: on, semanticLabel: 'Ada member')],
-              const Spacer(),
-              Text(rp(cart.totals(state.snapshot!.outlet).total),
-                  style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: on)),
-              Icon(Icons.chevron_right, color: on),
+              Expanded(
+                child: FittedBox(
+                  fit: BoxFit.scaleDown,
+                  alignment: Alignment.centerRight,
+                  child: Text(rp(cart.totals(state.snapshot!.outlet).total),
+                      style: huruf.titleLarge?.copyWith(color: on, fontWeight: FontWeight.w700)),
+                ),
+              ),
+              const Icon(Icons.chevron_right, color: on),
             ]),
           ),
         ),
@@ -216,55 +236,66 @@
 
 /// Tile menu. Lencana jumlah menandai produk yang sudah di keranjang, jadi kasir langsung tahu ketukannya tercatat.
 class _ProductTile extends StatelessWidget {
-  const _ProductTile(this.product, {this.photo, required this.qty, required this.onTap, required this.onLongPress});
+  const _ProductTile(this.product,
+      {this.photo, required this.qty, required this.opsional, required this.onTap, required this.onOpsi});
 
   final Product product;
   final Uint8List? photo;
   final int qty;
-  final VoidCallback onTap, onLongPress;
+  final bool opsional; // punya opsi yang tidak wajib: beri tombol, karena ketukan biasa langsung masuk keranjang
+  final VoidCallback onTap, onOpsi;
+
+  /// Tinggi bagian teks: dua baris nama dan satu baris harga. Ikut membesar kalau huruf HP diperbesar.
+  static double tinggiTeks(BuildContext context) => 28 + 68 * MediaQuery.textScalerOf(context).scale(14) / 14;
 
   @override
   Widget build(BuildContext context) {
     final picked = qty > 0;
+    final huruf = Theme.of(context).textTheme;
+    final teks = Padding(
+      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
+      child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
+        Padding(
+          padding: const EdgeInsets.only(right: 26), // tempat lencana, supaya nama tidak turun baris saat diketuk
+          child: Text(product.name,
+              maxLines: 2, overflow: TextOverflow.ellipsis, style: huruf.titleMedium?.copyWith(height: 1.25)),
+        ),
+        Text(rp(product.price), style: huruf.bodyMedium?.copyWith(color: picked ? Warna.diAksenLembut : Warna.teksRedup)),
+      ]),
+    );
     return Card(
       color: picked ? Warna.aksenLembut : Warna.permukaan,
       clipBehavior: Clip.antiAlias,
-      shape: RoundedRectangleBorder(
-        borderRadius: BorderRadius.circular(16),
-        side: BorderSide(color: picked ? Warna.aksen : Warna.garis, width: picked ? 2 : 1),
-      ),
       child: InkWell(
         onTap: onTap,
-        onLongPress: onLongPress,
+        onLongPress: onOpsi,
         child: Stack(children: [
-          Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.stretch, children: [
-            if (photo != null)
+          Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
+            if (photo != null) ...[
               Expanded(child: Image.memory(photo!, fit: BoxFit.cover, cacheWidth: 480, excludeFromSemantics: true)),
-            Padding(
-              padding: EdgeInsets.all(photo == null ? 8 : 4),
-              child: Column(children: [
-                Text(product.name,
-                    textAlign: TextAlign.center,
-                    maxLines: 2,
-                    overflow: TextOverflow.ellipsis,
-                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
-                if (photo == null) const SizedBox(height: 4),
-                Text(rp(product.price), style: TextStyle(color: picked ? Warna.diAksenLembut : Warna.teksRedup, fontWeight: FontWeight.w600)),
-              ]),
-            ),
+              SizedBox(height: tinggiTeks(context), child: teks),
+            ] else
+              Expanded(child: teks),
           ]),
           if (picked)
             Positioned(
-              top: 6,
-              right: 6,
+              top: 8,
+              right: 8,
               child: Badge(
                 label: Text('$qty'),
                 backgroundColor: Warna.aksen,
-                textColor: Colors.white,
-                largeSize: 22,
-                textStyle: const TextStyle(fontSize: 13, fontWeight: FontWeight.bold),
+                textColor: Warna.permukaan,
+                largeSize: 24,
+                padding: const EdgeInsets.symmetric(horizontal: 8),
+                textStyle: huruf.titleSmall,
               ),
             ),
+          if (opsional)
+            Positioned(
+              right: 0,
+              bottom: 0,
+              child: IconButton(tooltip: 'Pilih opsi ${product.name}', onPressed: onOpsi, icon: const Icon(Icons.tune, size: 20)),
+            ),
         ]),
       ),
     );
```

**`mobile/test/pages_test.dart`**: test jumlah produk yang terlihat dan tombol opsi.

```diff
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -63,6 +63,52 @@
     expect(find.widgetWithText(Badge, '2'), findsOneWidget);
   });
 
+  testWidgets('10 produk terlihat utuh di 360×760 saat bar keranjang tampil', (tester) async {
+    tester.view.physicalSize = const Size(720, 1520);
+    tester.view.devicePixelRatio = 2;
+    addTearDown(tester.view.reset);
+    final state = await _state(tester);
+    final json = snapshotJson();
+    final contoh = (json['products'] as List).last as Map<String, dynamic>;
+    json['products'] = [for (var i = 0; i < 20; i++) {...contoh, 'id': 'p$i', 'name': 'Menu $i'}];
+    state
+      ..snapshot = Snapshot(2, json)
+      ..online = true;
+    state.cart.add(state.snapshot!.products.first, const []);
+    await tester.pumpWidget(_app(PosPage(state)));
+    await tester.pumpAndSettle();
+
+    final batas = tester.getRect(find.ancestor(of: find.text('1 item'), matching: find.byType(InkWell))).top;
+    final tile = find.descendant(of: find.byType(GridView), matching: find.byType(Card));
+    final utuh = [
+      for (var i = 0; i < tile.evaluate().length; i++)
+        if (tester.getRect(tile.at(i)).bottom <= batas) i,
+    ];
+    expect(utuh.length, greaterThanOrEqualTo(10));
+  });
+
+  testWidgets('produk dengan opsi tidak wajib: ketuk langsung masuk, tombol kecil membuka pilihan', (tester) async {
+    final state = await _state(tester);
+    final json = snapshotJson();
+    (json['products'] as List).last['modifier_group_ids'] = ['g-topping'];
+    (json['modifier_groups'] as List).add({
+      'id': 'g-topping', 'name': 'Topping', 'required': false, 'multi': true, 'sort': 2,
+      'options': [{'id': 'm-boba', 'name': 'Boba', 'price_delta': 4000}],
+    });
+    state.snapshot = Snapshot(2, json);
+    await tester.pumpWidget(_app(PosPage(state)));
+    expect(find.byTooltip('Pilih opsi Es Kopi Susu'), findsNothing); // grup wajib: ketukan biasa sudah membukanya
+
+    await tester.tap(find.text('Americano'));
+    await tester.pumpAndSettle();
+    expect((state.cart.itemCount, find.text('Boba +4.000').evaluate().length), (1, 0));
+
+    await tester.tap(find.byTooltip('Pilih opsi Americano'));
+    await tester.pumpAndSettle();
+    expect(find.text('Boba +4.000'), findsOneWidget);
+    expect(state.cart.itemCount, 1); // membuka pilihan belum menambah item
+  });
+
   testWidgets('ketukan beruntun tanpa jeda terhitung semua', (tester) async {
     final state = await _state(tester);
     await tester.pumpWidget(_app(PosPage(state)));
```

**`mobile/test/tampilan_test.dart`**: test pencarian dengan keyboard terbuka, dan jeda 300 ms yang dibutuhkan T15.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -84,6 +84,7 @@
         for (final MapEntry(key: nama, value: buat) in halaman.entries) {
           await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: buat()));
           await tester.pump();
+          await tester.pump(const Duration(milliseconds: 300)); // gerak masuk selesai
           expect(tester.takeException(), isNull, reason: 'layar $nama');
         }
       });
@@ -133,6 +134,27 @@
     }
   }
 
+  testWidgets('mencari menu dengan keyboard terbuka: produk masih terlihat utuh di 360×640, huruf ×1.3', (tester) async {
+    tester.view.physicalSize = const Size(720, 1280);
+    tester.view.devicePixelRatio = 2;
+    tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96);
+    tester.view.padding = const FakeViewPadding(top: 48);
+    tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
+    tester.platformDispatcher.textScaleFactorTestValue = 1.3;
+    addTearDown(tester.view.reset);
+    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
+    await siapkan(tester); // offline dan keranjang terisi
+    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), builder: keepAboveSystemBars, home: PosPage(state)));
+    await tester.tap(find.byTooltip('Cari menu'));
+    await tester.pumpAndSettle();
+    await tester.enterText(find.byType(TextField), 'ameri');
+    await tester.pumpAndSettle();
+    expect(tester.takeException(), isNull);
+    final tile = tester.getRect(find.ancestor(of: find.text('Americano'), matching: find.byType(Card)));
+    expect(tile.bottom, lessThanOrEqualTo(tester.getRect(find.byType(GridView)).bottom));
+    expect(find.text('Offline · menunggu 0 · belum sync').hitTestable(), findsOneWidget);
+  });
+
   /// Kembalian harus utuh tanpa menggulir. Tidak meluber saja belum cukup: isinya bisa tergulir ke balik tombol.
   for (final skala in const [1.0, 1.3]) {
     testWidgets('angka kembalian terlihat tanpa menggulir, huruf ×$skala', (tester) async {
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| 360×760 dp tanpa bar sistem, online, 1 item di keranjang | Minimal 10 tile utuh di atas bar keranjang |
| Ketuk `Americano` yang punya grup opsi tidak wajib | Langsung masuk keranjang, pilihan tidak terbuka |
| Ketuk tombol `Pilih opsi Americano` | Lembar opsi terbuka, keranjang belum bertambah |
| Produk dengan grup wajib | Tidak ada tombol `Pilih opsi …`, karena ketukan biasa sudah membuka pilihan |
| 360×640 dp, huruf 1,3×, keyboard 300 dp, cari `ameri` | Tile `Americano` utuh di atas bar keranjang |
| Shift lebih dari 24 jam, ketuk produk (salah) | Tidak masuk keranjang, muncul ajakan `Tutup shift`, sama seperti sekarang |

## Kriteria selesai

- [ ] Test `10 produk terlihat utuh di 360×760 saat bar keranjang tampil` lulus.
- [ ] Test `produk dengan opsi tidak wajib` dan `mencari menu dengan keyboard terbuka` lulus.
- [ ] Tidak ada `childAspectRatio` di `pos_page.dart`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/pages_test.dart test/tampilan_test.dart)
grep -c "childAspectRatio" mobile/lib/ui/pos_page.dart
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+30: All tests passed!`, lalu `0`, lalu `No issues found!`, lalu hanya tiga file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Test 10 produk gagal. Laporkan jumlah yang terlihat.
