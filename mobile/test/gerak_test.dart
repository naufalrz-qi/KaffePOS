import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/data/snapshot.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/pos_page.dart';
import 'package:kasir/ui/theme.dart';
import 'package:kasir/ui/widgets.dart';
import 'package:material_ui/material_ui.dart';

import 'fixtures.dart';

void main() {
  Future<AppState> buka(WidgetTester tester) async {
    final store = (await tester.runAsync(memoryStore))!;
    final snap = Snapshot(1, snapshotJson());
    final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false)
      ..snapshot = snap
      ..staff = snap.staff.first;
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: PosPage(state)));
    await tester.pumpAndSettle();
    return state;
  }

  double tinggiBar(WidgetTester tester) =>
      tester.getSize(find.ancestor(of: find.text('1 item'), matching: find.byType(ClipRect)).first).height;

  testWidgets('bar keranjang naik dalam 200 ms, dan ketukan tidak menunggunya', (tester) async {
    final state = await buka(tester);
    await tester.tap(find.text('Americano'));
    expect(state.cart.itemCount, 1); // data berubah sebelum satu frame pun digambar
    await tester.pump();
    expect(tinggiBar(tester), 0);
    await tester.pump(const Duration(milliseconds: 200));
    expect(tinggiBar(tester), greaterThanOrEqualTo(80));
    await tester.pumpAndSettle(); // tidak ada animasi tanpa henti
  });

  testWidgets('"hapus animasi" di HP mematikan semua gerak buatan sendiri', (tester) async {
    tester.platformDispatcher.accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(disableAnimations: true);
    addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
    await buka(tester);
    await tester.tap(find.text('Americano'));
    await tester.pump();
    expect(tinggiBar(tester), greaterThanOrEqualTo(80));
    final gerak = find.byType(GerakMasuk);
    expect(gerak, findsNWidgets(3)); // grid, lencana, total
    for (var i = 0; i < 3; i++) {
      final pudar = find.descendant(of: gerak.at(i), matching: find.byType(Opacity)).first;
      expect(tester.widget<Opacity>(pudar).opacity, 1);
    }
  });

  testWidgets('tiap produk yang masuk keranjang terasa getar pendek', (tester) async {
    final getar = <Object?>[];
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, (call) async {
      if (call.method == 'HapticFeedback.vibrate') getar.add(call.arguments);
      return null;
    });
    addTearDown(() => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(SystemChannels.platform, null));
    await buka(tester);
    await tester.tap(find.text('Americano'));
    await tester.tap(find.text('Americano'));
    expect(getar, ['HapticFeedbackType.selectionClick', 'HapticFeedbackType.selectionClick']);

    await tester.tap(find.text('Es Kopi Susu')); // membuka pilihan belum menambah item
    await tester.pumpAndSettle();
    expect(getar.length, 2);
    await tester.tap(find.text('Regular'));
    await tester.pump();
    await tester.tap(find.text('Tambah · Rp18.000'));
    await tester.pumpAndSettle();
    expect(getar.length, 3);
  });
}
