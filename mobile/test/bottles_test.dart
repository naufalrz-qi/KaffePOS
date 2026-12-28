import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/data/sales_store.dart';
import 'package:kasir/data/snapshot.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/bottles.dart';
import 'package:kasir/ui/history_page.dart';
import 'package:kasir/ui/pos_page.dart';
import 'package:kasir/ui/shift_pages.dart';
import 'package:kasir/ui/theme.dart';
import 'package:kasir/ui/widgets.dart';
import 'package:material_ui/material_ui.dart';

import 'fixtures.dart';

/// Kasir dengan shift terbuka. Server mencatat 5 Americano; Es Kopi Susu tidak dihitung stoknya.
Future<AppState> kasir(WidgetTester tester, {Map<String, int> stock = const {'p-americano': 5}}) async {
  final store = (await tester.runAsync(memoryStore))!;
  final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false, clock: () => DateTime.utc(2026, 11, 19, 3));
  await tester.runAsync(() async {
    await store.saveSnapshot(1, snapshotJson());
    await store.saveStock(stock);
    await state.load();
    state.staff = state.snapshot!.staff.first;
    await state.openShift(100000);
  });
  return state;
}

/// Tunggu SQLite sungguhan sampai [selesai].
Future<void> tunggu(WidgetTester tester, bool Function() selesai) async {
  for (var i = 0; i < 100 && !selesai(); i++) {
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
    await tester.pump(const Duration(milliseconds: 50));
  }
  expect(selesai(), isTrue);
}

Future<Map<String, Object?>> eventTerakhir(WidgetTester tester, AppState state) async =>
    (await tester.runAsync(() => state.store.pendingBatch(100)))!.last.toEvent();

VoidCallback? tombol(WidgetTester tester) => tester.widget<TombolUtama>(find.byType(TombolUtama)).onPressed;

void main() {
  setUpAll(muatRoboto);

  testWidgets('barang rusak: dari menu sampai tercatat, dan sisanya langsung berkurang', (tester) async {
    final state = await kasir(tester);
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: PosPage(state)));
    await tester.tap(find.byType(PopupMenuButton<VoidCallback>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Barang rusak'));
    await tester.pumpAndSettle();
    expect(find.text('Es Kopi Susu'), findsNothing);

    final jumlah = find.bySemanticsLabel('Jumlah Americano');
    await tester.enterText(jumlah, '2');
    await tester.pump();
    expect(tombol(tester), isNull); // alasan wajib
    await tester.enterText(find.byType(TextField).first, ' Tumpah ');
    await tester.enterText(jumlah, '0');
    await tester.pump();
    expect(tombol(tester), isNull); // nol bukan barang rusak
    await tester.enterText(jumlah, '2');
    await tester.pump();
    await tester.tap(find.text('Simpan'));
    await tester.pumpAndSettle();
    expect(find.textContaining('2 Americano'), findsOneWidget);
    await tester.tap(find.text('Batal'));
    await tester.pumpAndSettle();
    expect((await eventTerakhir(tester, state))['type'], 'shift.opened'); // Batal tidak mencatat apa pun
    await tester.tap(find.text('Simpan'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ya'));
    await tunggu(tester, () => find.byType(WastePage).evaluate().isEmpty);

    expect(state.stock, {'p-americano': 3});
    final event = await eventTerakhir(tester, state);
    expect(event['type'], 'stock.wasted');
    expect(event['data'], {
      'id': isA<String>(), 'shift_id': state.shift!.id, 'staff_id': 'u-kasir', 'at': '2026-11-19T03:00:00.000Z', 'note': 'Tumpah',
      'lines': [{'product_id': 'p-americano', 'qty': 2}],
    });
  });

  testWidgets('barang rusak gagal disimpan: pesannya tampil dan bisa dicoba lagi', (tester) async {
    final state = await kasir(tester);
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: WastePage(state)));
    await tester.enterText(find.byType(TextField).first, 'Pecah');
    await tester.enterText(find.bySemanticsLabel('Jumlah Americano'), '1');
    await tester.pump();
    await tester.runAsync(() => state.store.db.execute('ALTER TABLE outbox RENAME TO rusak'));
    await tester.tap(find.text('Simpan'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ya'));
    await tunggu(tester, () => find.textContaining('Barang rusak gagal disimpan').evaluate().isNotEmpty);
    expect(tombol(tester), isNotNull);
  });

  testWidgets('barang rusak: menu baru dari sync tidak menggeser angka yang sudah diketik', (tester) async {
    final state = await kasir(tester);
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: WastePage(state)));
    await tester.enterText(find.bySemanticsLabel('Jumlah Americano'), '2');
    state.stock = {'p-eskopi': 9, 'p-americano': 5};
    await tester.enterText(find.byType(TextField).first, 'Tumpah'); // membangun ulang layarnya
    await tester.pump();
    expect(find.descendant(of: find.bySemanticsLabel('Jumlah Americano'), matching: find.text('2')), findsOneWidget);
    expect(find.text('Es Kopi Susu'), findsNothing);
  });

  for (final (nama, mulai) in [('barang rusak', 1), ('tutup shift', 0)]) {
    testWidgets('$nama: Berikutnya di keyboard berpindah botol demi botol, juga ke yang di luar layar', (tester) async {
      tester.view.physicalSize = const Size(720, 1520);
      tester.view.devicePixelRatio = 2;
      tester.view.viewInsets = const FakeViewPadding(bottom: 560); // keyboard terbuka
      addTearDown(tester.view.reset);
      final state = await kasir(tester);
      final json = snapshotJson();
      final contoh = (json['products'] as List<Map<String, Object?>>).last;
      json['products'] = [for (var i = 0; i < 12; i++) {...contoh, 'id': 'p$i', 'name': 'Menu $i'}];
      state
        ..snapshot = Snapshot(2, json)
        ..stock = {for (var i = 0; i < 12; i++) 'p$i': 5};
      await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: mulai == 1 ? WastePage(state) : CloseShiftPage(state)));
      final isian = find.byType(TextField); // isian 0 = alasan atau uang fisik
      expect(isian, findsNWidgets(13));
      await tester.enterText(isian.at(0), '1');
      await tester.enterText(isian.at(1), '1');
      await tester.pump();
      expect(tombol(tester), isNotNull); // tombol yang aktif ikut dalam urutan fokus
      await tester.showKeyboard(isian.at(mulai));
      for (var i = mulai; i < 12; i++) {
        expect(tester.testTextInput.setClientArgs!['inputAction'], 'TextInputAction.next');
        await tester.testTextInput.receiveAction(TextInputAction.next);
        await tester.pumpAndSettle();
        final fokus = [for (final e in tester.widgetList<EditableText>(find.byType(EditableText))) e.focusNode.hasFocus];
        expect(fokus.indexOf(true), i + 1, reason: 'Berikutnya dari isian $i');
        expect(tester.getRect(isian.at(i + 1)).bottom, lessThanOrEqualTo(tester.getRect(find.byType(TombolUtama)).top));
      }
      expect(tester.testTextInput.setClientArgs!['inputAction'], 'TextInputAction.done');
    });
  }

  testWidgets('void mengingatkan botol yang sudah terbuka, hanya kalau stoknya dihitung', (tester) async {
    for (final (stock, pesan) in [(const {'p-americano': 5}, 1), (const <String, int>{}, 0)]) {
      final state = await kasir(tester, stock: stock);
      state.cart.add(state.snapshot!.products[1], const []);
      final sale = (await tester.runAsync(() async {
        await state.checkout({'method': 'CASH', 'amount': 15000, 'tendered': 15000, 'change': 0});
        return (await state.history()).single;
      }))!;
      await tester.pumpWidget(MaterialApp(
        key: UniqueKey(),
        theme: kasirTheme(),
        home: Scaffold(
          body: Builder(
            builder: (context) => TextButton(
                onPressed: () => Navigator.push(context, MaterialPageRoute<void>(builder: (_) => SaleDetailPage(state, sale))),
                child: const Text('buka')),
          ),
        ),
      ));
      await tester.tap(find.text('buka'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Void'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField), 'salah input');
      await tester.tap(find.text('Simpan'));
      await tunggu(tester, () => find.byType(SaleDetailPage).evaluate().isEmpty);
      expect(find.textContaining('catat di Barang rusak').evaluate().length, pesan);
      expect(state.stock, stock);
    }
  });

  testWidgets('tutup shift: semua menu wajib dihitung, tercatat sebelum shift ditutup', (tester) async {
    final state = await kasir(tester, stock: const {'p-eskopi': 9, 'p-americano': 5});
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: CloseShiftPage(state)));
    await tester.enterText(find.byType(TextField).first, '100000');
    await tester.enterText(find.bySemanticsLabel('Jumlah Es Kopi Susu'), '4');
    await tester.enterText(find.bySemanticsLabel('Jumlah Es Kopi Susu'), ''); // batal diisi
    await tester.enterText(find.bySemanticsLabel('Jumlah Americano'), '0');
    await tester.pump();
    state.stock = {}; // sync menghapus sisanya saat kasir sedang mengetik: isiannya tetap ada
    await tester.tap(find.byType(TombolUtama));
    await tester.pumpAndSettle();
    expect(find.textContaining('Belum dihitung: 1 menu, mis. Es Kopi Susu'), findsOneWidget);
    expect(find.byType(AlertDialog), findsNothing);
    expect((await eventTerakhir(tester, state))['type'], 'shift.opened');

    await tester.enterText(find.bySemanticsLabel('Jumlah Es Kopi Susu'), '3');
    await tester.pump();
    await tester.tap(find.byType(TombolUtama));
    await tester.pumpAndSettle();
    expect(find.textContaining('Botol dihitung: 2 menu.'), findsOneWidget);
    await tester.tap(find.text('Ya'));
    await tunggu(tester, () => find.byType(ShiftClosedPage).evaluate().isNotEmpty);

    final events = (await tester.runAsync(() => state.store.pendingBatch(100)))!.map((e) => e.toEvent()).toList();
    expect([for (final e in events) e['type']], ['shift.opened', 'stock.counted', 'shift.closed']);
    expect((events[1]['data'] as Map)['lines'],
        unorderedEquals([{'product_id': 'p-eskopi', 'qty': 3}, {'product_id': 'p-americano', 'qty': 0}]));
    expect((events[1]['data'] as Map)['note'], 'Tutup shift');
    expect(state.stock, {'p-eskopi': 3, 'p-americano': 0});
  });

  testWidgets('tutup shift tanpa menu yang dihitung stoknya: tidak ada hitung botol, langsung bisa ditutup', (tester) async {
    final state = await kasir(tester, stock: const {});
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: CloseShiftPage(state)));
    expect(find.text('Hitung botol'), findsNothing);
    await tester.enterText(find.byType(TextField).first, '100000');
    await tester.pump();
    await tester.tap(find.byType(TombolUtama));
    await tester.pumpAndSettle();
    expect(find.textContaining('Botol dihitung'), findsNothing);
    await tester.tap(find.text('Ya'));
    await tunggu(tester, () => find.byType(ShiftClosedPage).evaluate().isNotEmpty);
    final events = (await tester.runAsync(() => state.store.pendingBatch(100)))!;
    expect([for (final e in events) e.type], ['shift.opened', 'shift.closed']);
  });

  testWidgets('tutup shift gagal disimpan: hitungannya ikut batal, dan bisa dicoba lagi', (tester) async {
    final state = await kasir(tester);
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: CloseShiftPage(state)));
    await tester.enterText(find.byType(TextField).first, '100000');
    await tester.enterText(find.bySemanticsLabel('Jumlah Americano'), '4');
    await tester.pump();
    await tester.runAsync(() => state.store.db.execute(
        "CREATE TRIGGER gagal BEFORE INSERT ON outbox WHEN NEW.type = 'shift.closed' BEGIN SELECT RAISE(ABORT, 'penuh'); END"));
    await tester.tap(find.byType(TombolUtama));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ya'));
    await tunggu(tester, () => find.textContaining('Shift gagal ditutup').evaluate().isNotEmpty);
    expect(tombol(tester), isNotNull);
    expect((await eventTerakhir(tester, state))['type'], 'shift.opened');
    expect(await tester.runAsync(() => state.store.openShift()), isNotNull);
  });

  testWidgets('tanpa menu yang dihitung stoknya, Barang rusak tidak ada di menu', (tester) async {
    final state = await kasir(tester, stock: const {'p-lain': 3}); // tidak dijual di outlet ini
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: PosPage(state)));
    await tester.tap(find.byType(PopupMenuButton<VoidCallback>));
    await tester.pumpAndSettle();
    expect([find.text('Tutup shift').evaluate().length, find.text('Barang rusak').evaluate().length], [1, 0]);
  });
}
