# T11: Lembar opsi menunjukkan harga dan punya tombol selebar layar

- Kotak: B
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T10

## Tujuan

Saat memilih opsi, kasir melihat harga akhirnya langsung di tombol, misalnya `Tambah · Rp23.000`. Tombol itu selebar layar dan selalu terlihat, dan setiap pilihan cukup besar untuk jempol.

## Wajib dibaca

- `mobile/lib/ui/modifier_sheet.dart`: seluruh file
- `mobile/lib/ui/widgets.dart`: class `TombolUtama`
- `mobile/lib/core/cart.dart`: class `CartLine` (`basePrice`, `unitPrice`, `total`)
- `mobile/test/modifier_sheet_test.dart`: seluruh file

## Boleh diubah

- `mobile/lib/ui/modifier_sheet.dart` (ubah)
- `mobile/lib/ui/widgets.dart` (ubah)
- `mobile/lib/ui/pos_page.dart` (ubah)
- `mobile/lib/ui/cart_page.dart` (ubah)
- `mobile/test/modifier_sheet_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Label tombol: `Tambah · <harga>` kalau semua grup wajib sudah dipilih, selain itu `Pilih <nama grup>` dan tombolnya mati. Harga diambil dari `CartLine.total`, jadi sudah termasuk tambahan opsi dan jumlah.
- Untuk reward, harga menu dihitung 0, jadi yang tampil hanya tambahan opsinya. Baris `Jumlah` tidak ada, karena reward selalu satu item.
- Pilihan setinggi minimal 48 dp. Yang terpilih ditandai warna dan garis 2 dp, bukan centang, supaya lebarnya tidak berubah.
- Tidak ada opsi yang terpilih sendiri saat lembar dibuka.
- Method `_toggle` tidak berubah.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, dan `backend/`: hitungan uang, sync, PIN, dan hak akses tidak tersentuh.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T11-lembar-opsi.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/modifier_sheet.dart`**: isi yang bisa digulir dan tombol yang menempel di bawah.

```diff
--- a/mobile/lib/ui/modifier_sheet.dart
+++ b/mobile/lib/ui/modifier_sheet.dart
@@ -3,6 +3,8 @@
 import '../core/cart.dart';
 import '../core/format.dart';
 import '../data/snapshot.dart';
+import 'theme.dart';
+import 'widgets.dart';
 
 /// Pilih opsi modifier sesuai aturan grup, qty, dan catatan (PRD K-07). Pop dengan [CartLine].
 class ModifierSheet extends StatefulWidget {
@@ -31,57 +33,70 @@
         }
       });
 
-  void _done() => Navigator.pop(
-        context,
-        CartLine(
-          widget.product,
-          [
-            for (final g in widget.groups)
-              for (final o in g.options)
-                if (_chosen[g.id]?.contains(o.id) ?? false) o,
-          ],
-          qty: _qty,
-          note: _note.text.trim(),
-        ),
+  /// Isi lembar ini sebagai baris keranjang; harganya juga dipakai di tombol.
+  CartLine get _baris => CartLine(
+        widget.product,
+        [
+          for (final g in widget.groups)
+            for (final o in g.options)
+              if (_chosen[g.id]?.contains(o.id) ?? false) o,
+        ],
+        qty: _qty,
+        note: _note.text.trim(),
+        isReward: widget.isReward,
       );
 
   @override
   Widget build(BuildContext context) {
+    final huruf = Theme.of(context).textTheme;
     final missing = missingRequired(widget.groups, _chosen);
     return Padding(
       padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
-      child: ListView(shrinkWrap: true, padding: const EdgeInsets.all(16), children: [
-        Text(widget.product.name, style: Theme.of(context).textTheme.titleLarge),
-        for (final g in widget.groups) ...[
-          const SizedBox(height: 12),
-          Text('${g.name}${g.required ? ' (wajib)' : ''}${g.multi ? ' · boleh lebih dari satu' : ''}'),
-          Wrap(spacing: 8, children: [
-            for (final o in g.options)
-              FilterChip(
-                label: Text(o.priceDelta > 0 ? '${o.name} +${ribuan(o.priceDelta)}' : o.name),
-                selected: _chosen[g.id]?.contains(o.id) ?? false,
-                onSelected: (_) => _toggle(g, o),
-              ),
+      child: Column(mainAxisSize: MainAxisSize.min, children: [
+        Flexible(
+          child: ListView(shrinkWrap: true, padding: const EdgeInsets.fromLTRB(16, 20, 16, 8), children: [
+            Text(widget.product.name, style: huruf.titleLarge),
+            for (final g in widget.groups) ...[
+              const SizedBox(height: 16),
+              Text('${g.name}${g.required ? ' (wajib)' : ''}${g.multi ? ' · boleh lebih dari satu' : ''}'),
+              const SizedBox(height: 8),
+              Wrap(spacing: 8, runSpacing: 8, children: [for (final o in g.options) _pilihan(g, o)]),
+            ],
+            const SizedBox(height: 16),
+            TextField(controller: _note, maxLength: 120, decoration: const InputDecoration(labelText: 'Catatan (opsional)')),
+            if (!widget.isReward)
+              Row(children: [
+                Expanded(child: Text('Jumlah', style: huruf.bodyLarge)),
+                IconButton.filledTonal(onPressed: _qty > 1 ? () => setState(() => _qty--) : null, icon: const Icon(Icons.remove)),
+                Padding(padding: const EdgeInsets.symmetric(horizontal: 16), child: Text('$_qty', style: huruf.titleLarge)),
+                IconButton.filledTonal(onPressed: () => setState(() => _qty++), icon: const Icon(Icons.add)),
+              ]),
           ]),
-        ],
-        TextField(controller: _note, maxLength: 120, decoration: const InputDecoration(labelText: 'Catatan (opsional)')),
-        Row(children: [
-          if (!widget.isReward) ...[
-            IconButton.filledTonal(onPressed: _qty > 1 ? () => setState(() => _qty--) : null, icon: const Icon(Icons.remove)),
-            Padding(padding: const EdgeInsets.symmetric(horizontal: 16), child: Text('$_qty', style: const TextStyle(fontSize: 24))),
-            IconButton.filledTonal(onPressed: () => setState(() => _qty++), icon: const Icon(Icons.add)),
-            const SizedBox(width: 12),
-          ],
-          // Selebar sisa baris: nama grup yang panjang turun baris, tidak keluar layar.
-          Expanded(
-            child: FilledButton(
-              style: FilledButton.styleFrom(padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8)),
-              onPressed: missing.isEmpty ? _done : null,
-              child: Text(missing.isEmpty ? 'Tambah' : 'Pilih ${missing.join(', ')}', textAlign: TextAlign.center),
-            ),
+        ),
+        Padding(
+          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
+          child: TombolUtama(
+            icon: Icons.shopping_bag_outlined,
+            label: missing.isEmpty ? 'Tambah · ${rp(_baris.total)}' : 'Pilih ${missing.join(', ')}',
+            onPressed: missing.isEmpty ? () => Navigator.pop(context, _baris) : null,
           ),
-        ]),
+        ),
       ]),
     );
   }
+
+  /// Pilihan setinggi minimal 48 dp. Yang terpilih ditandai garis tebal, bukan centang, supaya lebarnya tetap.
+  Widget _pilihan(ModGroup grup, ModOption opsi) {
+    final terpilih = _chosen[grup.id]?.contains(opsi.id) ?? false;
+    return FilterChip(
+      label: Text(opsi.priceDelta > 0 ? '${opsi.name} +${ribuan(opsi.priceDelta)}' : opsi.name),
+      selected: terpilih,
+      onSelected: (_) => _toggle(grup, opsi),
+      showCheckmark: false,
+      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 12),
+      color: WidgetStatePropertyAll(terpilih ? Warna.aksenLembut : Warna.latar),
+      side: BorderSide(width: 2, color: terpilih ? Warna.aksen : Warna.latar),
+      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
+    );
+  }
 }
```

**`mobile/lib/ui/widgets.dart`**: label tombol utama rata tengah, karena `Pilih …` bisa dua baris.

```diff
--- a/mobile/lib/ui/widgets.dart
+++ b/mobile/lib/ui/widgets.dart
@@ -54,7 +54,7 @@
         ),
         onPressed: onPressed,
         icon: Icon(icon),
-        label: Text(label),
+        label: Text(label, textAlign: TextAlign.center),
       );
 }
 
```

**`mobile/lib/ui/pos_page.dart`**: lembar yang panjang berhenti di bawah status bar.

```diff
--- a/mobile/lib/ui/pos_page.dart
+++ b/mobile/lib/ui/pos_page.dart
@@ -53,6 +53,7 @@
     final line = await showModalBottomSheet<CartLine>(
       context: context,
       isScrollControlled: true,
+      useSafeArea: true, // pilihan yang panjang tidak naik ke balik status bar
       builder: (_) => ModifierSheet(product: product, groups: groups),
     );
     if (line != null) state.cart.add(line.product, line.options, qty: line.qty, note: line.note);
```

**`mobile/lib/ui/cart_page.dart`**: perubahan yang sama untuk pilihan reward.

```diff
--- a/mobile/lib/ui/cart_page.dart
+++ b/mobile/lib/ui/cart_page.dart
@@ -144,6 +144,7 @@
     final line = await showModalBottomSheet<CartLine>(
       context: context,
       isScrollControlled: true,
+      useSafeArea: true, // pilihan yang panjang tidak naik ke balik status bar
       builder: (_) => ModifierSheet(product: product, groups: groups, isReward: true),
     );
     if (line != null) cart.addReward(line.product, line.options, note: line.note);
```

**`mobile/test/modifier_sheet_test.dart`**: label baru, ditambah dua test.

```diff
--- a/mobile/test/modifier_sheet_test.dart
+++ b/mobile/test/modifier_sheet_test.dart
@@ -3,6 +3,7 @@
 import 'package:kasir/data/snapshot.dart';
 import 'package:kasir/ui/app.dart';
 import 'package:kasir/ui/modifier_sheet.dart';
+import 'package:kasir/ui/theme.dart';
 import 'package:material_ui/material_ui.dart';
 
 import 'fixtures.dart';
@@ -29,15 +30,46 @@
 
     await tester.tap(find.text('Large +5.000'));
     await tester.pump();
+    expect(find.text('Tambah · Rp23.000'), findsOneWidget);
     await tester.tap(find.byIcon(Icons.add));
     await tester.pump();
-    await tester.tap(find.text('Tambah'));
+    await tester.tap(find.text('Tambah · Rp46.000')); // (18.000 + 5.000) × 2
     await tester.pumpAndSettle();
 
     expect(result!.qty, 2);
     expect(result!.options.single.name, 'Large');
   });
 
+  testWidgets('tidak ada opsi yang terpilih sendiri, dan tiap pilihan minimal 48 dp', (tester) async {
+    final snap = Snapshot(1, snapshotJson());
+    final esKopi = snap.products.first;
+    await tester.pumpWidget(MaterialApp(
+      theme: kasirTheme(),
+      home: Scaffold(body: ModifierSheet(product: esKopi, groups: snap.groupsOf(esKopi))),
+    ));
+    final pilihan = find.byType(FilterChip);
+    expect(pilihan, findsNWidgets(2));
+    for (var i = 0; i < 2; i++) {
+      expect(tester.widget<FilterChip>(pilihan.at(i)).selected, isFalse);
+      expect(tester.getSize(pilihan.at(i)).height, greaterThanOrEqualTo(48));
+    }
+  });
+
+  testWidgets('menu reward gratis: harga di tombol hanya tambahan opsinya', (tester) async {
+    final snap = Snapshot(1, snapshotJson());
+    final esKopi = snap.products.first;
+    await tester.pumpWidget(MaterialApp(
+      home: Scaffold(body: ModifierSheet(product: esKopi, groups: snap.groupsOf(esKopi), isReward: true)),
+    ));
+    await tester.tap(find.text('Regular'));
+    await tester.pump();
+    expect(find.text('Tambah · Rp0'), findsOneWidget);
+    await tester.tap(find.text('Large +5.000'));
+    await tester.pump();
+    expect(find.text('Tambah · Rp5.000'), findsOneWidget);
+    expect(find.text('Jumlah'), findsNothing); // reward selalu satu item
+  });
+
   testWidgets('sheet tidak tertutup tombol navigasi sistem (edge-to-edge Android 15)', (tester) async {
     tester.view.padding = const FakeViewPadding(bottom: 144); // 48 dp pada devicePixelRatio 3
     tester.view.viewPadding = const FakeViewPadding(bottom: 144);
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Es Kopi Susu 18.000, pilih `Large +5.000` | `Tambah · Rp23.000` |
| Lalu jumlah menjadi 2 | `Tambah · Rp46.000` |
| Reward, pilih `Regular` | `Tambah · Rp0` |
| Reward, pilih `Large +5.000` | `Tambah · Rp5.000` |
| Grup wajib `Ukuran` belum dipilih (salah) | `Pilih Ukuran`, tombol mati |

## Kriteria selesai

- [ ] Test `tidak ada opsi yang terpilih sendiri` dan `menu reward gratis` lulus.
- [ ] Test lama `sheet tidak tertutup tombol navigasi sistem` tetap lulus tanpa diubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/modifier_sheet_test.dart test/member_test.dart test/pages_test.dart test/tampilan_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+49: All tests passed!`, lalu `No issues found!`, lalu hanya lima file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Harga di tombol berbeda dari harga yang masuk ke keranjang.
