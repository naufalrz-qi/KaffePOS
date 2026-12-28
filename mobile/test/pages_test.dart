import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/core/format.dart';
import 'package:kasir/data/sales_store.dart';
import 'package:kasir/data/snapshot.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/cart_page.dart';
import 'package:kasir/ui/payment_page.dart';
import 'package:kasir/ui/pos_page.dart';
import 'package:kasir/ui/rangka.dart';
import 'package:kasir/ui/shift_pages.dart';
import 'package:kasir/ui/start_pages.dart';
import 'package:kasir/ui/success_page.dart';
import 'package:kasir/ui/theme.dart';
import 'package:kasir/ui/widgets.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import 'fake_server.dart';
import 'fixtures.dart';

Future<AppState> _state(WidgetTester tester) async {
  final store = (await tester.runAsync(memoryStore))!;
  final snap = Snapshot(1, snapshotJson());
  return AppState(store: store, api: Api('http://server/api/v1'), autoSync: false)
    ..snapshot = snap
    ..staff = snap.staff.first;
}

Widget _app(Widget home) => MaterialApp(theme: kasirTheme(), home: home);

/// Tunggu operasi SQLite sungguhan (di luar waktu palsu widget test) sampai [finder] muncul.
Future<void> _waitFor(WidgetTester tester, Finder finder) async {
  for (var i = 0; i < 100 && finder.evaluate().isEmpty; i++) {
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
    await tester.pump(const Duration(milliseconds: 50));
  }
  expect(finder, findsOneWidget);
}

void main() {
  testWidgets('layar buka shift & bayar tidak membuka keyboard sendiri (tombol utama tidak tertutup)', (tester) async {
    final state = await _state(tester);
    state.cart.add(state.snapshot!.products[1], const []);

    await tester.pumpWidget(_app(OpenShiftPage(state)));
    await tester.pump();
    expect(tester.testTextInput.isVisible, isFalse);

    await tester.pumpWidget(_app(PaymentPage(state)));
    await tester.pump();
    expect(tester.testTextInput.isVisible, isFalse);
  });

  testWidgets('versi terlalu lama: buka shift mati, peringatannya satu dan tampil di atas', (tester) async {
    final state = await _state(tester);
    await tester.pumpWidget(_app(OpenShiftPage(state)));
    TombolUtama tombol() => tester.widget(find.byType(TombolUtama));
    expect(tombol().onPressed, isNotNull);
    expect(find.textContaining('Gerobak Sudirman'), findsOneWidget);

    state.minAppVersion = '9.0.0';
    await tester.pumpWidget(_app(OpenShiftPage(state)));
    expect(tombol().onPressed, isNull);
    final pesan = find.textContaining('Versi aplikasi terlalu lama');
    expect(pesan, findsOneWidget);
    expect(tester.getRect(pesan).bottom, lessThan(tester.getRect(find.text('Halo, Andi')).top));
  });

  testWidgets('tutup shift tidak bisa ditekan selama uang fisik belum diisi', (tester) async {
    final state = await _state(tester);
    await tester.pumpWidget(_app(CloseShiftPage(state)));
    VoidCallback? tekan() => tester.widget<TombolUtama>(find.byType(TombolUtama)).onPressed;
    expect(tekan(), isNull);
    await tester.enterText(find.byType(TextField), '0'); // laci kosong tetap hitungan yang sah
    await tester.pump();
    expect(tekan(), isNotNull);
  });

  testWidgets('kas masuk/keluar: keyboard di Jumlah punya tombol lanjut ke Catatan', (tester) async {
    final state = await _state(tester);
    await tester.pumpWidget(_app(Scaffold(
        body: Builder(builder: (context) => TextButton(onPressed: () => askCashMove(context, state), child: const Text('buka'))))));
    await tester.tap(find.text('buka'));
    await tester.pumpAndSettle();
    await tester.showKeyboard(find.byType(TextField).first);
    expect(tester.testTextInput.setClientArgs!['inputAction'], 'TextInputAction.next');
  });

  testWidgets('kas keluar menanyakan untuk apa; kas masuk dan server versi lama tidak', (tester) async {
    final state = await _state(tester);
    await tester.runAsync(() async {
      await state.store.saveSnapshot(1, snapshotJson());
      state.snapshot = await state.store.loadSnapshot();
      await state.openShift(0);
    });

    /// Isi dialognya, pilih [jenis] (null = tidak ditanya), lalu kembalikan data event-nya.
    Future<Map<String, dynamic>> catat(String? jenis, {bool lamaLaluMasuk = false}) async {
      await tester.pumpWidget(_app(Scaffold(
          key: UniqueKey(),
          body: Builder(builder: (context) => TextButton(onPressed: () => askCashMove(context, state), child: const Text('buka'))))));
      await tester.tap(find.text('buka'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).first, '15000');
      await tester.enterText(find.byType(TextField).last, 'es batu');
      await tester.pump();
      bool bisa() => tester.widget<FilledButton>(find.widgetWithText(FilledButton, 'Simpan')).onPressed != null;
      if (jenis == null) {
        expect(find.text('Untuk apa'), findsNothing);
      } else {
        expect(bisa(), isFalse); // belum dijawab
        await tester.tap(find.text('Untuk apa'));
        await tester.pumpAndSettle();
        await tester.tap(find.text(jenis).last);
        await tester.pumpAndSettle();
      }
      if (lamaLaluMasuk) {
        await tester.tap(find.text('Masuk'));
        await tester.pumpAndSettle();
        expect(find.text('Untuk apa'), findsNothing);
      }
      expect(bisa(), isTrue);
      final sebelum = state.pending;
      await tester.tap(find.text('Simpan'));
      for (var i = 0; i < 100 && state.pending == sebelum; i++) {
        await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
        await tester.pump(const Duration(milliseconds: 50));
      }
      return (await tester.runAsync(() => state.store.pendingBatch(100)))!.last.toEvent()['data'] as Map<String, dynamic>;
    }

    List<Object?> isi(Map<String, dynamic> d) => [d['direction'], d['amount'], d['purpose'], d['category_id']];
    expect(isi(await catat('Lain-lain')), ['OUT', 15000, 'EXPENSE', 'k-lain']);
    expect(isi(await catat('Beli bahan')), ['OUT', 15000, 'PURCHASE', null]);
    expect(isi(await catat('Setoran ke owner')), ['OUT', 15000, 'DEPOSIT', null]);
    expect(isi(await catat('Tidak tahu')), ['OUT', 15000, null, null]);
    expect(isi(await catat('Lain-lain', lamaLaluMasuk: true)), ['IN', 15000, null, null]);
    state.snapshot = Snapshot(2, snapshotJson()..remove('expense_categories'));
    expect(isi(await catat(null)), ['OUT', 15000, null, null]);
  });

  testWidgets('kas masuk/keluar gagal disimpan: pesannya tampil', (tester) async {
    final state = await _state(tester);
    await tester.runAsync(() async {
      await state.store.saveSnapshot(1, snapshotJson());
      await state.openShift(0);
      await state.store.db.execute('ALTER TABLE outbox RENAME TO rusak');
    });
    await tester.pumpWidget(_app(Scaffold(
        body: Builder(builder: (context) => TextButton(onPressed: () => askCashMove(context, state), child: const Text('buka'))))));
    await tester.tap(find.text('buka'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Masuk'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, '15000');
    await tester.enterText(find.byType(TextField).last, 'tambah modal');
    await tester.pump();
    await tester.tap(find.text('Simpan'));
    await _waitFor(tester, find.textContaining('Kas gagal disimpan: '));
    expect(find.textContaining('tercatat'), findsNothing);
  });

  testWidgets('aktivasi gagal: keyboard ditutup supaya pesan error di bawah kolom terlihat', (tester) async {
    final store = (await tester.runAsync(memoryStore))!;
    final state = AppState(store: store, api: Api('http://server/api/v1', client: FakeServer().client), autoSync: false);
    await tester.pumpWidget(_app(ActivationPage(state)));
    await tester.enterText(find.byType(TextField), 'SALAH123');
    expect(tester.testTextInput.isVisible, isTrue);
    await tester.tap(find.text('Aktifkan'));
    await _waitFor(tester, find.text('Kode aktivasi salah, kedaluwarsa, atau sudah dipakai'));
    expect(tester.testTextInput.isVisible, isFalse);
    expect(state.activated, isFalse);
  });

  testWidgets('tile produk menunjukkan jumlah yang sudah masuk keranjang', (tester) async {
    final state = await _state(tester);
    await tester.pumpWidget(_app(PosPage(state)));
    expect(find.byType(Badge), findsNothing);

    await tester.tap(find.text('Americano'));
    await tester.tap(find.text('Americano'));
    await tester.pump();
    expect(find.widgetWithText(Badge, '2'), findsOneWidget);
  });

  testWidgets('tile menunjukkan sisa botol, merah saat habis atau minus, dan tetap bisa dijual', (tester) async {
    final state = await _state(tester);
    state.stock = {'p-americano': 2};
    await tester.pumpWidget(_app(PosPage(state)));
    Color? warna(String teks) => tester.widget<Text>(find.text(teks)).style!.color;

    expect(find.text('18.000'), findsOneWidget); // Es Kopi Susu tidak dihitung stoknya
    expect(find.text('15.000'), findsOneWidget);
    expect(warna('Sisa 2'), Warna.teksRedup);
    for (final (teks, merah) in [('Sisa 1', false), ('Habis', true), ('Minus 1', true)]) {
      await tester.tap(find.text('Americano'));
      await tester.pump();
      expect(warna(teks), merah ? Warna.diBahaya : Warna.teksRedup, reason: teks); // isi keranjang langsung dihitung
    }
    expect(state.cart.itemCount, 3);
  });

  testWidgets('kategori setinggi 48 dp dan pembaca layar tahu yang sedang dipilih', (tester) async {
    final state = await _state(tester);
    await tester.pumpWidget(_app(PosPage(state)));
    final kopi = find.ancestor(of: find.text('Kopi'), matching: find.byType(InkWell));
    expect(tester.getSize(kopi).height, 48);
    expect(tester.getSemantics(find.text('Kopi')), isSemantics(label: 'Kopi', isButton: true, isSelected: false, hasTapAction: true));
    await tester.tap(find.text('Kopi'));
    await tester.pump();
    expect(tester.getSemantics(find.text('Kopi')), isSemantics(label: 'Kopi', isButton: true, isSelected: true, hasTapAction: true));
  });

  for (final lebar in const [360.0, 412.0]) {
    testWidgets('ubin menu 2 kolom di HP selebar ${lebar.toInt()} dp', (tester) async {
      tester.view.physicalSize = Size(lebar * 2, 1520);
      tester.view.devicePixelRatio = 2;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(_app(PosPage(await _state(tester))));
      final ubin = find.descendant(of: find.byType(GridView), matching: find.byType(Card));
      expect(tester.getSize(ubin.first).width, (lebar - 32) / 2); // tepi 12 + 12 dan jarak 8
    });
  }

  testWidgets('10 produk terlihat utuh di 360×760 saat bar keranjang tampil', (tester) async {
    tester.view.physicalSize = const Size(720, 1520);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    final state = await _state(tester);
    final json = snapshotJson();
    final contoh = (json['products'] as List).last as Map<String, dynamic>;
    json['products'] = [for (var i = 0; i < 20; i++) {...contoh, 'id': 'p$i', 'name': 'Menu $i'}];
    state
      ..snapshot = Snapshot(2, json)
      ..stock = {for (var i = 0; i < 20; i++) 'p$i': 12}
      ..online = true;
    state.cart.add(state.snapshot!.products.first, const []);
    await tester.pumpWidget(_app(Rangka(state)));
    await tester.pumpAndSettle();

    final batas = tester.getRect(find.ancestor(of: find.text('1 item'), matching: find.byType(InkWell))).top;
    final tile = find.descendant(of: find.byType(GridView), matching: find.byType(Card));
    final utuh = [
      for (var i = 0; i < tile.evaluate().length; i++)
        if (tester.getRect(tile.at(i)).bottom <= batas) i,
    ];
    expect(utuh.length, greaterThanOrEqualTo(10));
  });

  testWidgets('produk dengan opsi tidak wajib: ketuk langsung masuk, tombol kecil membuka pilihan', (tester) async {
    final state = await _state(tester);
    final json = snapshotJson();
    (json['products'] as List).last['modifier_group_ids'] = ['g-topping'];
    (json['modifier_groups'] as List).add({
      'id': 'g-topping', 'name': 'Topping', 'required': false, 'multi': true, 'sort': 2,
      'options': [{'id': 'm-boba', 'name': 'Boba', 'price_delta': 4000}],
    });
    state.snapshot = Snapshot(2, json);
    await tester.pumpWidget(_app(PosPage(state)));
    expect(find.byTooltip('Pilih opsi Es Kopi Susu'), findsNothing); // grup wajib: ketukan biasa sudah membukanya

    await tester.tap(find.text('Americano'));
    await tester.pumpAndSettle();
    expect((state.cart.itemCount, find.text('Boba +4.000').evaluate().length), (1, 0));

    await tester.tap(find.byTooltip('Pilih opsi Americano'));
    await tester.pumpAndSettle();
    expect(find.text('Boba +4.000'), findsOneWidget);
    expect(state.cart.itemCount, 1); // membuka pilihan belum menambah item
  });

  testWidgets('ketukan beruntun tanpa jeda terhitung semua', (tester) async {
    final state = await _state(tester);
    await tester.pumpWidget(_app(PosPage(state)));
    for (var i = 0; i < 5; i++) {
      await tester.tap(find.text('Americano'));
    }
    expect(state.cart.itemCount, 5);
  });

  testWidgets('penjualan tunai satu produk cukup 5 ketukan', (tester) async {
    final state = await _state(tester);
    await tester.runAsync(() async {
      await state.store.saveSnapshot(1, snapshotJson());
      await state.openShift(0);
    });
    await tester.pumpWidget(_app(PosPage(state)));
    await tester.tap(find.text('Americano'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bayar Rp15.000'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Uang pas'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Selesai'));
    await _waitFor(tester, find.text('Transaksi baru'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Transaksi baru'));
    await tester.pumpAndSettle();
    expect(find.byType(PosPage), findsOneWidget);
    expect(state.cart.isEmpty, isTrue);
  });

  testWidgets('status sync terlihat di layar jualan: online, offline, dan saat mencari', (tester) async {
    final state = await _state(tester);
    state.pending = 2;
    await tester.pumpWidget(_app(PosPage(state)));
    expect(find.text('Offline · menunggu 2 · belum sync').hitTestable(), findsOneWidget);
    expect(find.text('Offline. Jualan tetap jalan, data dikirim nanti.').hitTestable(), findsOneWidget);

    state
      ..online = true
      ..pending = 0
      ..lastSyncAt = DateTime.utc(2026, 11, 19, 3, 5);
    await tester.pumpWidget(_app(PosPage(state, key: const ValueKey('online'))));
    expect(find.text('Gerobak Sudirman'), findsOneWidget);
    expect(find.text('Online · menunggu 0 · sync 10:05').hitTestable(), findsOneWidget);
    expect(find.textContaining('Offline'), findsNothing);

    await tester.tap(find.byTooltip('Cari menu'));
    await tester.pump();
    expect(find.text('Online · menunggu 0 · sync 10:05').hitTestable(), findsOneWidget);
  });

  testWidgets('cari menu: kolom di header, mencari di semua kategori, tombol kembali menutupnya', (tester) async {
    final state = await _state(tester);
    final json = snapshotJson();
    (json['categories'] as List).add({'id': 'c2', 'name': 'Teh', 'sort': 2});
    state.snapshot = Snapshot(2, json);
    await tester.pumpWidget(_app(PosPage(state)));
    await tester.tap(find.text('Teh'));
    await tester.pump();
    expect(find.text('Menu tidak ditemukan'), findsOneWidget); // kategori Teh masih kosong

    await tester.tap(find.byTooltip('Cari menu'));
    await tester.pump();
    await tester.enterText(find.byType(TextField), 'ameri');
    await tester.pump();
    expect(find.text('Americano'), findsOneWidget);
    expect(find.text('Es Kopi Susu'), findsNothing);
    await tester.enterText(find.byType(TextField), 'xyz');
    await tester.pump();
    expect(find.text('Menu tidak ditemukan'), findsOneWidget);

    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.byType(TextField), findsNothing);
    await tester.tap(find.text('Semua'));
    await tester.pump();
    expect(find.text('Es Kopi Susu'), findsOneWidget); // kata cari ikut terhapus
  });

  testWidgets('diskon persen dari dialog ikut turun saat qty dikurangi', (tester) async {
    final state = await _state(tester);
    state.staff = state.snapshot!.staff[1]; // manager: tidak perlu PIN persetujuan
    state.cart.add(state.snapshot!.products[1], const [], qty: 2); // 30.000
    await tester.pumpWidget(_app(CartPage(state)));

    await tester.tap(find.text('Diskon transaksi'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Persen'));
    await tester.enterText(find.byType(TextField).first, '50');
    await tester.enterText(find.byType(TextField).last, 'promo');
    await tester.pump();
    await tester.tap(find.text('Simpan'));
    await tester.pumpAndSettle();
    expect(find.text('Bayar ${rp(15000)}'), findsOneWidget);

    await tester.tap(find.byIcon(Icons.remove));
    await tester.pump();
    expect(find.text('Bayar ${rp(7500)}'), findsOneWidget); // dulu jadi gratis
  });

  testWidgets('keranjang: rincian hanya tampil kalau ada diskon transaksi, pajak, atau pembulatan', (tester) async {
    Future<AppState> buka(Map<String, dynamic> outlet, {int diskon = 0}) async {
      final state = await _state(tester);
      final json = snapshotJson();
      (json['outlet'] as Map).addAll(outlet);
      state.snapshot = Snapshot(2, json);
      state.cart
        ..add(state.snapshot!.products[1], const []) // 15.000
        ..setOrderDiscount(diskon, 'promo');
      await tester.pumpWidget(_app(CartPage(state, key: UniqueKey())));
      return state;
    }

    final state = await buka({});
    expect(find.text('Subtotal'), findsNothing);
    expect(find.text('Total'), findsNothing);
    expect(find.text('Bayar Rp15.000'), findsOneWidget);

    state.cart.setLineDiscount(state.cart.lines.single, 2000, 'promo'); // sudah tertulis di baris itemnya
    await tester.pump();
    expect(find.text('Subtotal'), findsNothing);
    expect(find.text('Bayar Rp13.000'), findsOneWidget);

    await buka({}, diskon: 2000);
    expect((find.text('Diskon').evaluate().length, find.text('-2.000').evaluate().length), (1, 1));
    expect(find.text('Total'), findsOneWidget);

    await buka({'tax_enabled': true});
    expect((find.text('Pajak').evaluate().length, find.text('1.500').evaluate().length), (1, 1));

    await buka({'tax_enabled': true, 'tax_inclusive': true}); // total sama dengan subtotal, pajaknya tetap harus terlihat
    expect(find.text('Termasuk pajak'), findsOneWidget);

    await buka({'rounding_unit': 10000});
    expect((find.text('Pembulatan').evaluate().length, find.text('-5.000').evaluate().length), (1, 1));
    expect(find.text('Bayar Rp10.000'), findsOneWidget);
  });

  testWidgets('metode bayar dipilih lewat teksnya, setinggi 48 dp', (tester) async {
    final state = await _state(tester);
    state.cart.add(state.snapshot!.products[1], const []);
    await tester.pumpWidget(_app(PaymentPage(state)));
    expect(find.text('Uang diterima'), findsOneWidget);

    final qris = find.ancestor(of: find.text('QRIS'), matching: find.byType(InkWell));
    expect(tester.getSize(qris).height, 48);
    expect(tester.getSemantics(find.text('QRIS')), isSemantics(label: 'QRIS', isButton: true, isSelected: false, hasTapAction: true));
    await tester.tap(find.text('QRIS'));
    await tester.pump();
    expect(tester.getSemantics(find.text('QRIS')), isSemantics(label: 'QRIS', isButton: true, isSelected: true, hasTapAction: true));
    expect(find.text('Uang diterima'), findsNothing);
    expect(find.text('Sudah dibayar'), findsOneWidget);
  });

  testWidgets('pembayaran tunai: kembalian, kurang, dan nominal yang terpilih', (tester) async {
    final state = await _state(tester);
    state.cart.add(state.snapshot!.products[1], const []); // 15.000
    await tester.pumpWidget(_app(PaymentPage(state)));
    FilledButton selesai() => tester.widget(find.ancestor(of: find.text('Selesai'), matching: find.bySubtype<FilledButton>()));
    expect((find.text('Kembalian').evaluate().length, find.text('–').evaluate().length), (1, 1));
    expect(selesai().onPressed, isNull);

    await tester.enterText(find.byType(TextField), '10000');
    await tester.pump();
    expect((find.text('Kurang').evaluate().length, find.text('Rp5.000').evaluate().length), (1, 1));
    expect(selesai().onPressed, isNull);

    await tester.tap(find.text('50.000'));
    await tester.pump();
    expect((find.text('Kembalian').evaluate().length, find.text('Rp35.000').evaluate().length), (1, 1));
    expect(selesai().onPressed, isNotNull);
    for (final label in ['Uang pas', '20.000', '50.000', '100.000']) {
      expect(tester.getSize(find.widgetWithText(OutlinedButton, label)).height, 56, reason: label);
    }

    await tester.tap(find.text('QRIS'));
    await tester.pump();
    expect(find.text('Kembalian'), findsNothing); // selain tunai tidak ada kembalian
  });

  /// Layar jualan dengan shift terbuka dan 1 Americano (Rp15.000), lalu bar Bayar diketuk.
  Future<AppState> bukaBayar(WidgetTester tester) async {
    final state = await _state(tester);
    await tester.runAsync(() async {
      await state.store.saveSnapshot(1, snapshotJson());
      await state.openShift(0);
    });
    state.cart.add(state.snapshot!.products[1], const []);
    await tester.pumpWidget(_app(PosPage(state)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bayar Rp15.000'));
    await tester.pumpAndSettle();
    return state;
  }

  testWidgets('diskon dari Pesanan mengubah total dan mengosongkan uang diterima', (tester) async {
    final state = await bukaBayar(tester);
    state.staff = state.snapshot!.staff[1]; // manager: tidak perlu PIN persetujuan
    TextEditingController uang() => tester.widget<TextField>(find.byType(TextField)).controller!;
    expect((find.text('1 item').evaluate().length, find.text('1 Americano').evaluate().length), (1, 1));
    expect(find.text('Tambah member'), findsNothing); // program stamp belum dimulai
    await tester.tap(find.text('50.000'));
    await tester.pump();

    await tester.tap(find.text('Ubah'));
    await tester.pumpAndSettle();
    expect(find.widgetWithText(AppBar, 'Pesanan'), findsOneWidget);
    await tester.tap(find.text('Bayar Rp15.000')); // kembali tanpa mengubah apa pun: isiannya tetap
    await tester.pumpAndSettle();
    expect((find.byType(CartPage).evaluate().length, uang().text), (0, '50000'));

    await tester.tap(find.text('Ubah'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Diskon transaksi'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, '5000');
    await tester.enterText(find.byType(TextField).last, 'promo');
    await tester.pump();
    await tester.tap(find.text('Simpan'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bayar Rp10.000'));
    await tester.pumpAndSettle();
    expect((find.text('Rp10.000').evaluate().length, uang().text), (1, ''));
    expect(tester.widget<TombolUtama>(find.byType(TombolUtama)).onPressed, isNull);

    await tester.tap(find.text('Uang pas'));
    await tester.pump();
    await tester.tap(find.text('Selesai'));
    await _waitFor(tester, find.text('Transaksi baru'));
    final sale = (await tester.runAsync(state.history))!.single.payload;
    final bayar = (sale['payments'] as List).single as Map;
    expect([sale['total'], bayar['amount'], bayar['tendered'], bayar['change']], [10000, 10000, 10000, 0]);
  });

  for (final lewatTombol in const [true, false]) {
    testWidgets('pesanan dikosongkan: ${lewatTombol ? 'Pilih menu' : 'tombol kembali Android'} menuju Jualan, tidak ada transaksi',
        (tester) async {
      final state = await bukaBayar(tester);
      await tester.tap(find.text('Ubah'));
      await tester.pumpAndSettle();
      await tester.tap(find.byIcon(Icons.remove));
      await tester.pump();
      expect(find.text('Pesanan kosong'), findsOneWidget);
      expect(find.textContaining('Bayar'), findsNothing);

      lewatTombol ? await tester.tap(find.text('Pilih menu')) : await tester.binding.handlePopRoute();
      await tester.pumpAndSettle();
      expect(find.byType(PosPage), findsOneWidget);
      expect(find.byType(PaymentPage, skipOffstage: false), findsNothing);
      expect((await tester.runAsync(state.history))!, isEmpty);
    });
  }

  testWidgets('Selesai ditekan dua kali cepat: satu transaksi, dan totalnya tidak berkedip jadi Rp0', (tester) async {
    final state = await bukaBayar(tester);
    await tester.enterText(find.byType(TextField), '20000');
    tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard terbuka
    addTearDown(tester.view.reset);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Selesai'));
    await tester.tap(find.text('Selesai')); // sebelum layar sempat digambar ulang
    tester.view.viewInsets = FakeViewPadding.zero; // keyboard menutup: layar Bayar digambar ulang
    var kosong = false;
    for (var i = 0; i < 100 && find.text('Transaksi baru').evaluate().isEmpty; i++) {
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
      if (state.cart.isEmpty && find.byType(PaymentPage).evaluate().isNotEmpty) {
        kosong = true;
        tester.view.viewInsets = FakeViewPadding(bottom: i.isEven ? 2 : 0); // paksa gambar ulang sesudah keranjang kosong
      }
      await tester.pump(const Duration(milliseconds: 16));
      if (find.byType(PaymentPage).evaluate().isEmpty) continue;
      final layar = find.byType(PaymentPage);
      expect(find.descendant(of: layar, matching: find.text('Rp15.000')), findsOneWidget);
      expect(find.descendant(of: layar, matching: find.text('1 item')), findsOneWidget);
    }
    expect(kosong, isTrue);
    await tester.pumpAndSettle();
    expect(find.text('Rp5.000'), findsOneWidget); // kembalian
    expect((await tester.runAsync(state.history))!.length, 1);
  });

  testWidgets('transaksi gagal disimpan: pesannya tidak menutupi Selesai, dan bisa langsung dicoba lagi', (tester) async {
    tester.view.devicePixelRatio = 2;
    tester.view.physicalSize = const Size(360, 640) * 2;
    tester.platformDispatcher.textScaleFactorTestValue = 1.3;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    final state = await _state(tester);
    await tester.runAsync(() async {
      await state.store.saveSnapshot(1, snapshotJson());
      await state.openShift(0);
      await state.store.db.execute('PRAGMA query_only = 1'); // simpan gagal sungguhan, pesannya ratusan huruf
    });
    state.cart.add(state.snapshot!.products[1], const []); // 15.000
    await tester.pumpWidget(_app(PaymentPage(state)));
    await tester.enterText(find.byType(TextField), '50000');
    tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp: ruang untuk pesan paling sempit
    await tester.pumpAndSettle();

    final gagal = find.textContaining('Transaksi gagal disimpan');
    await tester.tap(find.text('Selesai'));
    await _waitFor(tester, gagal);
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(tester.getRect(gagal).top, greaterThanOrEqualTo(0), reason: 'awal pesan terbaca');
    expect(find.text('Rp35.000').hitTestable(), findsOneWidget);
    expect(find.text('Selesai').hitTestable(), findsOneWidget);

    await tester.runAsync(() => state.store.db.execute('PRAGMA query_only = 0'));
    await tester.tap(find.text('Selesai'));
    await _waitFor(tester, find.text('Transaksi baru'));
    await tester.pumpAndSettle();
    expect(gagal, findsNothing, reason: 'pesan gagal tidak ikut ke layar Berhasil');
    expect((await tester.runAsync(state.history))!.length, 1);
  });

  testWidgets('berhasil: tunai menonjolkan kembalian, selain tunai menonjolkan total', (tester) async {
    final state = await _state(tester);
    Future<void> buka(Map<String, Object?> bayar) => tester.pumpWidget(_app(SuccessPage(state, key: UniqueKey(), {
          'receipt_no': 'GRB01-3-261119-0042',
          'total': 52000,
          'payments': [bayar],
        })));
    double? ukuran(String teks) => tester.widget<Text>(find.text(teks)).style?.fontSize;

    await buka({'method': 'CASH', 'tendered': 100000, 'change': 48000});
    expect(find.text('Kembalian'), findsOneWidget);
    expect((ukuran('Rp48.000'), ukuran('Total Rp52.000 · diterima Rp100.000')), (40, 16));

    await buka({'method': 'CASH', 'tendered': 52000, 'change': 0}); // uang pas
    expect(ukuran('Rp0'), 40);

    await buka({'method': 'QRIS', 'tendered': null, 'change': null});
    expect(find.text('Kembalian'), findsNothing);
    expect(ukuran('Rp52.000'), 40);
  });

  testWidgets('tutup shift: kas seharusnya & selisih baru tampil setelah hitungan dikonfirmasi', (tester) async {
    final state = await _state(tester);
    await tester.runAsync(() async {
      await state.store.saveSnapshot(1, snapshotJson());
      await state.openShift(100000);
    });
    state.staff = state.snapshot!.staff[1]; // ditutup staf lain
    await tester.pumpWidget(_app(CloseShiftPage(state)));
    await tester.enterText(find.byType(TextField), '95000');
    await tester.pump();
    await tester.tap(find.text('Tutup shift').last);
    await tester.pumpAndSettle();
    expect(find.textContaining(rp(95000)), findsOneWidget); // dialog: hanya angka yang dihitung kasir
    expect(find.textContaining(rp(100000)), findsNothing);
    expect(find.textContaining(rp(-5000)), findsNothing);

    await tester.tap(find.text('Ya'));
    await _waitFor(tester, find.text('Shift ditutup'));
    final recap = tester.widget<ReceiptPaper>(find.byType(ReceiptPaper)).lines.join('\n');
    expect(recap, allOf(contains(RegExp(r'Kas seharusnya +100\.000')), contains(RegExp(r'Selisih +-5\.000'))));
    expect(recap, allOf(contains(RegExp(r'Kasir +Andi')), contains(RegExp(r'Ditutup oleh +Bu Sari'))));
  });

  testWidgets('shift > 24 jam: menu diganti ajakan tutup shift, kecuali keranjang masih terisi', (tester) async {
    final state = await _state(tester);
    Shift openedAgo(Duration d) => Shift(
        {'id': 's1', 'staff_id': 'u-kasir', 'opened_at': isoUtc(DateTime.now().subtract(d)), 'opening_cash': 0});
    state.shift = openedAgo(const Duration(hours: 23));
    await tester.pumpWidget(_app(PosPage(state)));
    expect(find.text('Americano'), findsOneWidget);

    // Batasnya terlewati saat menu sedang tampil: ketukan pertama tidak masuk keranjang.
    state.shift = openedAgo(const Duration(hours: 25));
    await tester.tap(find.text('Americano'));
    await tester.pump();
    expect(state.cart.isEmpty, isTrue);
    expect(find.text('Americano'), findsNothing);
    expect(find.widgetWithText(FilledButton, 'Tutup shift'), findsOneWidget);

    state.cart.add(state.snapshot!.products[1], const []);
    await tester.pump();
    expect(find.text('Americano'), findsOneWidget);
  });

  testWidgets('tile menu memakai foto kalau sudah terunduh', (tester) async {
    final state = await _state(tester);
    final json = snapshotJson();
    for (final p in json['products'] as List) {
      p['photo'] = 'hash-${p['id']}';
    }
    state.snapshot = Snapshot(2, json);
    state.photos['hash-p-americano'] = base64.decode(logoPng);
    await tester.pumpWidget(_app(PosPage(state)));
    expect(find.byType(Image), findsOneWidget); // es kopi belum terunduh: tetap teks
    expect(find.text('Es Kopi Susu'), findsOneWidget);
    expect(find.text(ribuan(15000)), findsOneWidget);
  });

  testWidgets('scan QR aktivasi: QR lain diabaikan, kode yang benar langsung dipakai', (tester) async {
    expect(activationCodeFrom(' k7f3x9qa '), 'K7F3X9QA');
    for (final wrong in [null, '', 'K7F3X9Q', 'K7F3X9QAB', 'K7F3X9QO', 'https://x.id']) {
      expect(activationCodeFrom(wrong), isNull);
    }

    // Kamera tidak ada di test; izin yang ditolak harus dijelaskan.
    const scanner = 'dev.steenbakker.mobile_scanner/scanner';
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
        const MethodChannel('$scanner/method'), (call) async => switch (call.method) { 'state' => 0, 'request' => false, _ => null });
    final state = await _state(tester);
    await tester.pumpWidget(_app(ActivationPage(state)));
    await tester.tap(find.text('Scan QR'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Kamera belum diizinkan'), findsOneWidget);

    void detect(String qr) =>
        tester.widget<MobileScanner>(find.byType(MobileScanner)).onDetect!(BarcodeCapture(barcodes: [Barcode(rawValue: qr)]));
    detect('https://x.id');
    await tester.pump();
    expect(find.textContaining('bukan QR aktivasi'), findsOneWidget);
    final onDetect = tester.widget<MobileScanner>(find.byType(MobileScanner)).onDetect!;
    for (var i = 0; i < 2; i++) {
      onDetect(const BarcodeCapture(barcodes: [Barcode(rawValue: 'K7F3X9QA')])); // kamera melapor dua kali
    }
    await tester.pumpAndSettle();
    expect(find.byType(ActivationPage), findsOneWidget);
    expect(find.widgetWithText(TextField, 'K7F3X9QA'), findsOneWidget);
  });

  testWidgets('struk di layar memakai logo usaha', (tester) async {
    final json = snapshotJson();
    (json['business'] as Map)['logo'] = logoPng;
    await tester.pumpWidget(_app(Scaffold(body: ReceiptPaper(const ['struk'], brand: Snapshot(1, json)))));
    expect(find.bySemanticsLabel('Logo Kopi Uji'), findsOneWidget);
    await tester.pumpWidget(_app(const Scaffold(body: ReceiptPaper(['rekap shift']))));
    expect(find.byType(Image), findsNothing);
  });

  testWidgets('baris tiga tombol berikon tetap muat di layar 360 dp', (tester) async {
    tester.view.physicalSize = const Size(720, 1600);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    final state = await _state(tester);
    await tester.pumpWidget(_app(ShiftClosedPage(state, const ['rekap'])));

    expect(find.byIcon(Icons.share), findsOneWidget);
    // Satu baris: dulu ikon di samping label membuat "Bagikan" turun ke baris kedua.
    expect(tester.getSize(find.text('Bagikan')).height, lessThan(30));
  });
}
