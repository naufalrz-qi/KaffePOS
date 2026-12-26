# T15: Gerak singkat dan getar di alur jualan

- Kotak: B
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T14

## Tujuan

Kasir merasakan setiap ketukan yang tercatat dan melihat perubahan dengan halus, tanpa pernah menunggu animasi. Kalau "hapus animasi" aktif di pengaturan HP, semua gerak buatan sendiri mati.

## Wajib dibaca

- `mobile/lib/ui/theme.dart`: fungsi `durasiGerak`
- `mobile/lib/ui/pos_page.dart`: method `_add`, `build`, `_cartBar`, dan class `_ProductTile`
- `mobile/lib/ui/payment_page.dart`: method `build` dan `_kembalian`
- `mobile/lib/ui/success_page.dart`: `CircleAvatar` berisi centang

## Boleh diubah

- `mobile/lib/ui/widgets.dart` (ubah)
- `mobile/lib/ui/pos_page.dart` (ubah)
- `mobile/lib/ui/payment_page.dart` (ubah)
- `mobile/lib/ui/success_page.dart` (ubah)
- `mobile/test/gerak_test.dart` (baru)

File lain tidak boleh diubah.

## Kontrak

- `GerakMasuk({key, durasi, pudar = 1, skala = 1, child})`: `pudar` dan `skala` adalah nilai awal, keduanya berakhir di 1. Terulang kalau `key` berubah. Durasinya selalu lewat `durasiGerak`.
- Data berubah dulu, gerak menyusul. `HapticFeedback.selectionClick()` dipanggil setelah `state.cart.add`, satu kali per produk yang masuk keranjang.

| Kejadian | Gerak | Durasi |
|---|---|---|
| Produk masuk keranjang | Lencana mengecil dari 1,3 ke 1, getar pendek | `Durations.short3` (150 ms) |
| Keranjang mulai terisi | Bar naik dari bawah | `Durations.short4` (200 ms) |
| Total di bar atau kembalian berubah | Memudar masuk dari 0,2 | `Durations.short3` |
| Ganti kategori | Grid memudar masuk dan mulai dari atas | `Durations.short3` |
| Ganti metode bayar | Isi memudar masuk | `Durations.short4` |
| Berhasil | Centang membesar dari 0,7 | `Durations.medium1` (250 ms) |

- Tidak ada animasi berulang tanpa henti.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, dan `backend/`: hitungan uang, sync, PIN, dan hak akses tidak tersentuh.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T15-gerak-dan-getar.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/widgets.dart`**: widget `GerakMasuk`.

```diff
--- a/mobile/lib/ui/widgets.dart
+++ b/mobile/lib/ui/widgets.dart
@@ -38,6 +38,27 @@
       );
 }
 
+/// Gerak singkat sekali jalan saat [child] pertama tampil: memudar masuk, berubah ukuran, atau keduanya.
+/// Beri `key` dari nilainya supaya terulang setiap nilai itu berubah. Datanya sudah berubah duluan, jadi kasir
+/// tidak pernah menunggu gerak ini.
+class GerakMasuk extends StatelessWidget {
+  const GerakMasuk({super.key, required this.durasi, this.pudar = 1, this.skala = 1, required this.child});
+
+  final Duration durasi;
+  final double pudar, skala; // nilai awal; keduanya berakhir di 1
+  final Widget child;
+
+  @override
+  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
+        tween: Tween(begin: 0, end: 1),
+        duration: durasiGerak(context, durasi),
+        curve: Easing.emphasizedDecelerate,
+        builder: (_, t, child) =>
+            Opacity(opacity: pudar + (1 - pudar) * t, child: Transform.scale(scale: skala + (1 - skala) * t, child: child)),
+        child: child,
+      );
+}
+
 /// Tombol aksi utama setinggi 56 dp dan selebar tempatnya. Cukup satu per layar.
 class TombolUtama extends StatelessWidget {
   const TombolUtama({super.key, required this.icon, required this.label, required this.onPressed});
```

**`mobile/lib/ui/pos_page.dart`**: getar, lencana, grid, total, dan bar keranjang.

```diff
--- a/mobile/lib/ui/pos_page.dart
+++ b/mobile/lib/ui/pos_page.dart
@@ -1,5 +1,4 @@
-import 'dart:typed_data';
-
+import 'package:flutter/services.dart';
 import 'package:material_ui/material_ui.dart';
 
 import '../app/app_state.dart';
@@ -48,6 +47,7 @@
     final groups = state.snapshot!.groupsOf(product);
     if (!chooseOptions && !groups.any((g) => g.required)) {
       state.cart.add(product, const []);
+      HapticFeedback.selectionClick();
       return;
     }
     final line = await showModalBottomSheet<CartLine>(
@@ -56,7 +56,9 @@
       useSafeArea: true, // pilihan yang panjang tidak naik ke balik status bar
       builder: (_) => ModifierSheet(product: product, groups: groups),
     );
-    if (line != null) state.cart.add(line.product, line.options, qty: line.qty, note: line.note);
+    if (line == null) return;
+    state.cart.add(line.product, line.options, qty: line.qty, note: line.note);
+    HapticFeedback.selectionClick();
   }
 
   List<(IconData, String, VoidCallback)> _menuItems() => [
@@ -111,23 +113,28 @@
                 inCart[l.product.id] = (inCart[l.product.id] ?? 0) + l.qty;
               }
               final adaFoto = products.any((p) => state.photos[p.photo] != null);
-              return GridView(
-                padding: const EdgeInsets.fromLTRB(12, 4, 12, 4),
-                gridDelegate: SliverGridDelegateWithMaxCrossAxisExtent(
-                  maxCrossAxisExtent: 180,
-                  mainAxisSpacing: 8,
-                  crossAxisSpacing: 8,
-                  mainAxisExtent: _ProductTile.tinggiTeks(context) + (adaFoto ? 72 : 0),
+              return GerakMasuk(
+                key: ValueKey(_category), // ganti kategori: grid memudar masuk dan mulai dari atas lagi
+                durasi: Durations.short3,
+                pudar: 0.2,
+                child: GridView(
+                  padding: const EdgeInsets.fromLTRB(12, 4, 12, 4),
+                  gridDelegate: SliverGridDelegateWithMaxCrossAxisExtent(
+                    maxCrossAxisExtent: 180,
+                    mainAxisSpacing: 8,
+                    crossAxisSpacing: 8,
+                    mainAxisExtent: _ProductTile.tinggiTeks(context) + (adaFoto ? 72 : 0),
+                  ),
+                  children: [
+                    for (final p in products)
+                      _ProductTile(p,
+                          photo: state.photos[p.photo],
+                          qty: inCart[p.id] ?? 0,
+                          opsional: snap.groupsOf(p).isNotEmpty && !snap.groupsOf(p).any((g) => g.required),
+                          onTap: () => _add(p),
+                          onOpsi: () => _add(p, chooseOptions: true)),
+                  ],
                 ),
-                children: [
-                  for (final p in products)
-                    _ProductTile(p,
-                        photo: state.photos[p.photo],
-                        qty: inCart[p.id] ?? 0,
-                        opsional: snap.groupsOf(p).isNotEmpty && !snap.groupsOf(p).any((g) => g.required),
-                        onTap: () => _add(p),
-                        onOpsi: () => _add(p, chooseOptions: true)),
-                ],
               );
             },
           ),
@@ -200,8 +207,9 @@
     final cart = state.cart;
     if (cart.isEmpty) return const SizedBox.shrink();
     final huruf = Theme.of(context).textTheme;
+    final total = cart.totals(state.snapshot!.outlet).total;
     const on = Warna.permukaan;
-    return Padding(
+    final bar = Padding(
       padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
       child: Material(
         color: Warna.aksen,
@@ -222,8 +230,12 @@
                 child: FittedBox(
                   fit: BoxFit.scaleDown,
                   alignment: Alignment.centerRight,
-                  child: Text(rp(cart.totals(state.snapshot!.outlet).total),
-                      style: huruf.titleLarge?.copyWith(color: on, fontWeight: FontWeight.w700)),
+                  child: GerakMasuk(
+                    key: ValueKey(total),
+                    durasi: Durations.short3,
+                    pudar: 0.2,
+                    child: Text(rp(total), style: huruf.titleLarge?.copyWith(color: on, fontWeight: FontWeight.w700)),
+                  ),
                 ),
               ),
               const Icon(Icons.chevron_right, color: on),
@@ -232,6 +244,14 @@
         ),
       ),
     );
+    // Naik dari bawah sekali saat keranjang mulai terisi.
+    return TweenAnimationBuilder<double>(
+      tween: Tween(begin: 0, end: 1),
+      duration: durasiGerak(context, Durations.short4),
+      curve: Easing.emphasizedDecelerate,
+      builder: (_, t, child) => ClipRect(child: Align(alignment: Alignment.topCenter, heightFactor: t, child: child)),
+      child: bar,
+    );
   }
 }
 
@@ -282,13 +302,18 @@
             Positioned(
               top: 8,
               right: 8,
-              child: Badge(
-                label: Text('$qty'),
-                backgroundColor: Warna.aksen,
-                textColor: Warna.permukaan,
-                largeSize: 24,
-                padding: const EdgeInsets.symmetric(horizontal: 8),
-                textStyle: huruf.titleSmall,
+              child: GerakMasuk(
+                key: ValueKey(qty),
+                durasi: Durations.short3,
+                skala: 1.3,
+                child: Badge(
+                  label: Text('$qty'),
+                  backgroundColor: Warna.aksen,
+                  textColor: Warna.permukaan,
+                  largeSize: 24,
+                  padding: const EdgeInsets.symmetric(horizontal: 8),
+                  textStyle: huruf.titleSmall,
+                ),
               ),
             ),
           if (opsional)
```

**`mobile/lib/ui/payment_page.dart`**: ganti metode bayar dan angka kembalian.

```diff
--- a/mobile/lib/ui/payment_page.dart
+++ b/mobile/lib/ui/payment_page.dart
@@ -55,7 +55,12 @@
                 ),
             ]),
             const SizedBox(height: 16),
-            cash ? _tunai(total, tendered) : _nonTunai(qris),
+            GerakMasuk(
+              key: ValueKey(_method),
+              durasi: Durations.short4,
+              pudar: 0.2,
+              child: cash ? _tunai(total, tendered) : _nonTunai(qris),
+            ),
           ]),
         ),
         Padding(
@@ -133,7 +138,12 @@
         child: FittedBox(
           fit: BoxFit.scaleDown,
           alignment: Alignment.centerRight,
-          child: Text(kosong ? '–' : rp((tendered - total).abs()), style: huruf.headlineMedium?.copyWith(color: warna)),
+          child: GerakMasuk(
+            key: ValueKey(tendered),
+            durasi: Durations.short3,
+            pudar: 0.2,
+            child: Text(kosong ? '–' : rp((tendered - total).abs()), style: huruf.headlineMedium?.copyWith(color: warna)),
+          ),
         ),
       ),
     ]);
```

**`mobile/lib/ui/success_page.dart`**: centang membesar sekali.

```diff
--- a/mobile/lib/ui/success_page.dart
+++ b/mobile/lib/ui/success_page.dart
@@ -51,11 +51,15 @@
               child: Center(
                 child: SingleChildScrollView(
                   child: Column(children: [
-                    const CircleAvatar(
-                      radius: 36,
-                      backgroundColor: Warna.sukses,
-                      foregroundColor: Warna.diSukses,
-                      child: Icon(Icons.check_rounded, size: 40),
+                    const GerakMasuk(
+                      durasi: Durations.medium1,
+                      skala: 0.7,
+                      child: CircleAvatar(
+                        radius: 36,
+                        backgroundColor: Warna.sukses,
+                        foregroundColor: Warna.diSukses,
+                        child: Icon(Icons.check_rounded, size: 40),
+                      ),
                     ),
                     const SizedBox(height: 12),
                     Text('Berhasil', style: text.titleLarge),
```

**`mobile/test/gerak_test.dart`**: file baru.

```diff
--- /dev/null
+++ b/mobile/test/gerak_test.dart
@@ -0,0 +1,75 @@
+import 'package:flutter/services.dart';
+import 'package:flutter_test/flutter_test.dart';
+import 'package:kasir/app/app_state.dart';
+import 'package:kasir/data/snapshot.dart';
+import 'package:kasir/sync/api.dart';
+import 'package:kasir/ui/pos_page.dart';
+import 'package:kasir/ui/theme.dart';
+import 'package:kasir/ui/widgets.dart';
+import 'package:material_ui/material_ui.dart';
+
+import 'fixtures.dart';
+
+void main() {
+  Future<AppState> buka(WidgetTester tester) async {
+    final store = (await tester.runAsync(memoryStore))!;
+    final snap = Snapshot(1, snapshotJson());
+    final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false)
+      ..snapshot = snap
+      ..staff = snap.staff.first;
+    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: PosPage(state)));
+    await tester.pumpAndSettle();
+    return state;
+  }
+
+  double tinggiBar(WidgetTester tester) =>
+      tester.getSize(find.ancestor(of: find.text('1 item'), matching: find.byType(ClipRect)).first).height;
+
+  testWidgets('bar keranjang naik dalam 200 ms, dan ketukan tidak menunggunya', (tester) async {
+    final state = await buka(tester);
+    await tester.tap(find.text('Americano'));
+    expect(state.cart.itemCount, 1); // data berubah sebelum satu frame pun digambar
+    await tester.pump();
+    expect(tinggiBar(tester), 0);
+    await tester.pump(const Duration(milliseconds: 200));
+    expect(tinggiBar(tester), greaterThanOrEqualTo(80));
+    await tester.pumpAndSettle(); // tidak ada animasi tanpa henti
+  });
+
+  testWidgets('"hapus animasi" di HP mematikan semua gerak buatan sendiri', (tester) async {
+    tester.platformDispatcher.accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(disableAnimations: true);
+    addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
+    await buka(tester);
+    await tester.tap(find.text('Americano'));
+    await tester.pump();
+    expect(tinggiBar(tester), greaterThanOrEqualTo(80));
+    final gerak = find.byType(GerakMasuk);
+    expect(gerak, findsNWidgets(3)); // grid, lencana, total
+    for (var i = 0; i < 3; i++) {
+      final pudar = find.descendant(of: gerak.at(i), matching: find.byType(Opacity)).first;
+      expect(tester.widget<Opacity>(pudar).opacity, 1);
+    }
+  });
+
+  testWidgets('tiap produk yang masuk keranjang terasa getar pendek', (tester) async {
+    final getar = <Object?>[];
+    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (call) async {
+      if (call.method == 'HapticFeedback.vibrate') getar.add(call.arguments);
+      return null;
+    });
+    addTearDown(() => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, null));
+    await buka(tester);
+    await tester.tap(find.text('Americano'));
+    await tester.tap(find.text('Americano'));
+    expect(getar, ['HapticFeedbackType.selectionClick', 'HapticFeedbackType.selectionClick']);
+
+    await tester.tap(find.text('Es Kopi Susu')); // membuka pilihan belum menambah item
+    await tester.pumpAndSettle();
+    expect(getar.length, 2);
+    await tester.tap(find.text('Regular'));
+    await tester.pump();
+    await tester.tap(find.text('Tambah · Rp18.000'));
+    await tester.pumpAndSettle();
+    expect(getar.length, 3);
+  });
+}
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Ketuk `Americano`, belum ada frame baru | `state.cart.itemCount` sudah 1 |
| 200 ms kemudian | Bar keranjang tampil penuh |
| "Hapus animasi" aktif, ketuk `Americano` | Bar tampil penuh di frame pertama, semua `Opacity` bernilai 1 |
| Ketuk `Americano` dua kali | Dua kali getar |
| Ketuk `Es Kopi Susu` yang wajib pilih ukuran, belum memilih (salah) | Tidak ada getar, karena belum masuk keranjang |

## Kriteria selesai

- [ ] Tiga test di `gerak_test.dart` lulus.
- [ ] Test `ketukan beruntun tanpa jeda terhitung semua` dan `penjualan tunai satu produk cukup 6 ketukan` tetap lulus tanpa diubah.
- [ ] Setiap durasi di `lib/ui` lewat `durasiGerak`, langsung atau lewat `GerakMasuk`.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/gerak_test.dart test/pages_test.dart test/tampilan_test.dart)
grep -rn "Durations\." mobile/lib/ui | grep -v "durasi: \|durasiGerak("
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+38: All tests passed!`, lalu kosong (tidak ada durasi yang melewati `durasiGerak`), lalu `No issues found!`, lalu hanya lima file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- `pumpAndSettle` di test kehabisan waktu, karena berarti ada animasi yang tidak berhenti.
