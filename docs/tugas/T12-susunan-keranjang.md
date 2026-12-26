# T12: Keranjang mengelompokkan member, nama, dan diskon

- Kotak: A
- Fitur: Alur jualan (Paket 2)
- Bergantung pada: T11

## Tujuan

Kasir melihat item dulu, lalu satu kelompok berisi member, nama pelanggan, dan diskon. Rincian subtotal hanya tampil kalau ada yang perlu dijelaskan, karena total sudah tertulis di tombol Bayar.

## Wajib dibaca

- `mobile/lib/ui/cart_page.dart`: method `build` dan `_amount` di class `CartPage`
- `mobile/test/pages_test.dart`: test `diskon persen dari dialog ikut turun`

## Boleh diubah

- `mobile/lib/ui/cart_page.dart` (ubah)
- `mobile/test/pages_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Rincian (`Subtotal` sampai `Total`) tampil kalau `cart.orderDiscount > 0`, pajak outlet aktif, atau ada pembulatan.
- Diskon per item saja tidak memunculkan rincian. Diskonnya sudah tertulis di baris item itu, dan subtotal sudah dikurangi, jadi sama dengan total.
- Pajak yang sudah termasuk harga tetap memunculkan rincian dengan label `Termasuk pajak`, karena PRD K-10 mewajibkan pajak terlihat.
- Isi dan syarat setiap baris rincian tidak berubah. Method `_pay`, `_discount`, `_pickReward`, dan `_member` tidak disentuh.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, dan `backend/`: hitungan uang, sync, PIN, dan hak akses tidak tersentuh.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T12-susunan-keranjang.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/lib/ui/cart_page.dart`**: kelompok dalam satu `Card`, dan rincian bersyarat.

```diff
--- a/mobile/lib/ui/cart_page.dart
+++ b/mobile/lib/ui/cart_page.dart
@@ -25,6 +25,8 @@
         builder: (context, _) {
           final outlet = state.snapshot!.outlet;
           final t = cart.totals(outlet);
+          // Tanpa ketiganya subtotal sama dengan total, dan total sudah tertulis di tombol Bayar.
+          final adaRincian = cart.orderDiscount > 0 || outlet.taxEnabled || t.rounding != 0;
           return Scaffold(
             appBar: AppBar(title: const Text('Keranjang')),
             body: ListView(children: [
@@ -41,42 +43,42 @@
                     decoration: const BoxDecoration(color: Warna.aksenLembut, borderRadius: BorderRadius.all(Radius.circular(999))),
                     child: Row(mainAxisSize: MainAxisSize.min, children: [
                       IconButton(onPressed: () => cart.setQty(l, l.qty - 1), icon: const Icon(Icons.remove)),
-                      Text('${l.qty}', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
+                      Text('${l.qty}', style: Theme.of(context).textTheme.titleLarge),
                       IconButton(onPressed: l.isReward ? null : () => cart.setQty(l, l.qty + 1), icon: const Icon(Icons.add)),
                     ]),
                   ),
                   onTap: () => _lineActions(context, l),
                 ),
-              const Divider(),
-              if (state.stampRule != null) ..._member(context),
-              ListTile(
-                leading: const Icon(Icons.person_outline),
-                title: Text(cart.customerLabel.isEmpty ? 'Nama pelanggan / no. antrean' : cart.customerLabel),
-                onTap: () async {
-                  final label = await askText(context, 'Nama pelanggan / no. antrean', initial: cart.customerLabel, maxLength: 40);
-                  if (label != null) cart.setCustomer(label);
-                },
-              ),
-              ListTile(
-                leading: const Icon(Icons.percent),
-                title: Text(cart.orderDiscount > 0 ? 'Diskon transaksi ${ribuan(cart.orderDiscount)}' : 'Diskon transaksi'),
-                onTap: () => _discount(context, null),
-              ),
               Padding(
-                padding: const EdgeInsets.all(16),
+                padding: const EdgeInsets.all(12),
                 child: Card(
-                  child: Padding(
-                    padding: const EdgeInsets.symmetric(vertical: 8),
-                    child: Column(children: [
-                      _amount('Subtotal', t.subtotal),
-                      if (cart.orderDiscount > 0) _amount('Diskon', -cart.orderDiscount),
-                      if (outlet.taxEnabled) _amount(outlet.taxInclusive ? 'Termasuk pajak' : 'Pajak', t.taxTotal),
-                      if (t.rounding != 0) _amount('Pembulatan', t.rounding),
-                      _amount('Total', t.total, bold: true),
-                    ]),
-                  ),
+                  clipBehavior: Clip.antiAlias,
+                  child: Column(children: [
+                    if (state.stampRule != null) ..._member(context),
+                    ListTile(
+                      leading: const Icon(Icons.person_outline),
+                      title: Text(cart.customerLabel.isEmpty ? 'Nama pelanggan / no. antrean' : cart.customerLabel),
+                      onTap: () async {
+                        final label = await askText(context, 'Nama pelanggan / no. antrean', initial: cart.customerLabel, maxLength: 40);
+                        if (label != null) cart.setCustomer(label);
+                      },
+                    ),
+                    ListTile(
+                      leading: const Icon(Icons.percent),
+                      title: Text(cart.orderDiscount > 0 ? 'Diskon transaksi ${ribuan(cart.orderDiscount)}' : 'Diskon transaksi'),
+                      onTap: () => _discount(context, null),
+                    ),
+                  ]),
                 ),
               ),
+              if (adaRincian) ...[
+                _amount(context, 'Subtotal', t.subtotal),
+                if (cart.orderDiscount > 0) _amount(context, 'Diskon', -cart.orderDiscount),
+                if (outlet.taxEnabled) _amount(context, outlet.taxInclusive ? 'Termasuk pajak' : 'Pajak', t.taxTotal),
+                if (t.rounding != 0) _amount(context, 'Pembulatan', t.rounding),
+                _amount(context, 'Total', t.total, bold: true),
+                const SizedBox(height: 12),
+              ],
             ]),
             bottomNavigationBar: SafeArea(
               child: Padding(
@@ -160,10 +162,11 @@
     await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => PaymentPage(state)));
   }
 
-  Widget _amount(String label, int value, {bool bold = false}) {
-    final style = TextStyle(fontSize: bold ? 22 : 16, fontWeight: bold ? FontWeight.bold : null);
+  Widget _amount(BuildContext context, String label, int value, {bool bold = false}) {
+    final huruf = Theme.of(context).textTheme;
+    final style = bold ? huruf.titleLarge : huruf.bodyLarge;
     return Padding(
-      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
+      padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 4),
       child: Row(children: [Text(label, style: style), const Spacer(), Text(ribuan(value), style: style)]),
     );
   }
@@ -268,7 +271,7 @@
               decoration: const InputDecoration(labelText: 'Alasan (wajib)'),
               onChanged: (_) => setState(() {}),
             ),
-            Text('Potongan ${rp(_amount)}', style: const TextStyle(fontSize: 18)),
+            Text('Potongan ${rp(_amount)}', style: Theme.of(context).textTheme.bodyLarge),
           ]),
         ),
         actions: [
```

**`mobile/test/pages_test.dart`**: test kapan rincian tampil.

```diff
--- a/mobile/test/pages_test.dart
+++ b/mobile/test/pages_test.dart
@@ -212,6 +212,44 @@
     expect(find.text('Bayar ${rp(7500)}'), findsOneWidget); // dulu jadi gratis
   });
 
+  testWidgets('keranjang: rincian hanya tampil kalau ada diskon transaksi, pajak, atau pembulatan', (tester) async {
+    Future<AppState> buka(Map<String, dynamic> outlet, {int diskon = 0}) async {
+      final state = await _state(tester);
+      final json = snapshotJson();
+      (json['outlet'] as Map).addAll(outlet);
+      state.snapshot = Snapshot(2, json);
+      state.cart
+        ..add(state.snapshot!.products[1], const []) // 15.000
+        ..setOrderDiscount(diskon, 'promo');
+      await tester.pumpWidget(_app(CartPage(state, key: UniqueKey())));
+      return state;
+    }
+
+    final state = await buka({});
+    expect(find.text('Subtotal'), findsNothing);
+    expect(find.text('Total'), findsNothing);
+    expect(find.text('Bayar Rp15.000'), findsOneWidget);
+
+    state.cart.setLineDiscount(state.cart.lines.single, 2000, 'promo'); // sudah tertulis di baris itemnya
+    await tester.pump();
+    expect(find.text('Subtotal'), findsNothing);
+    expect(find.text('Bayar Rp13.000'), findsOneWidget);
+
+    await buka({}, diskon: 2000);
+    expect((find.text('Diskon').evaluate().length, find.text('-2.000').evaluate().length), (1, 1));
+    expect(find.text('Total'), findsOneWidget);
+
+    await buka({'tax_enabled': true});
+    expect((find.text('Pajak').evaluate().length, find.text('1.500').evaluate().length), (1, 1));
+
+    await buka({'tax_enabled': true, 'tax_inclusive': true}); // total sama dengan subtotal, pajaknya tetap harus terlihat
+    expect(find.text('Termasuk pajak'), findsOneWidget);
+
+    await buka({'rounding_unit': 10000});
+    expect((find.text('Pembulatan').evaluate().length, find.text('-5.000').evaluate().length), (1, 1));
+    expect(find.text('Bayar Rp10.000'), findsOneWidget);
+  });
+
   testWidgets('metode bayar dipilih lewat kotak berikon', (tester) async {
     final state = await _state(tester);
     state.cart.add(state.snapshot!.products[1], const []);
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Americano 15.000, tanpa diskon dan pajak | Tidak ada `Subtotal` dan `Total`; tombol `Bayar Rp15.000` |
| Diskon item 2.000 | Tidak ada rincian; tombol `Bayar Rp13.000` |
| Diskon transaksi 2.000 | Rincian memuat `Diskon` `-2.000` dan `Total` |
| Pajak 10% di luar harga | Rincian memuat `Pajak` `1.500` |
| Pembulatan ke 10.000 | Rincian memuat `Pembulatan` `-5.000`; tombol `Bayar Rp10.000` |
| Keranjang kosong (salah) | Tombol Bayar mati, sama seperti sekarang |

## Kriteria selesai

- [ ] Test `keranjang: rincian hanya tampil kalau ada diskon transaksi, pajak, atau pembulatan` lulus.
- [ ] Test `keranjang: tukar reward mati saat offline` di `member_test.dart` tetap lulus tanpa diubah.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/member_test.dart test/pages_test.dart test/tampilan_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+46: All tests passed!`, lalu `No issues found!`, lalu hanya dua file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
- Angka di rincian berbeda dari angka di tombol Bayar.
