import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/sync_status.dart';
import 'package:kasir/ui/theme.dart';
import 'package:material_ui/material_ui.dart';

import 'fixtures.dart';

void main() {
  testWidgets('bar status: offline, jumlah antre, peringatan; lalu online dengan jam sync tanpa bar peringatan', (tester) async {
    final store = (await tester.runAsync(memoryStore))!;
    final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false, clock: () => DateTime.utc(2026, 11, 19, 3))
      ..pending = 3
      ..revoked = true
      ..clockSkewMs = 6 * 60 * 1000
      ..rejectedCount = 2;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SyncStatusBar(state))));
    expect(find.text('Offline · menunggu 3 · belum sync'), findsOneWidget);
    expect(find.textContaining('dicabut'), findsOneWidget);
    expect(find.textContaining('data dikirim nanti'), findsNothing); // device dicabut: tidak akan terkirim
    expect(find.textContaining('Jam HP'), findsOneWidget);
    expect(find.textContaining('2 data ditolak'), findsOneWidget);

    state
      ..online = true
      ..revoked = false
      ..clockSkewMs = 0
      ..rejectedCount = 0
      ..lastSyncAt = DateTime.utc(2026, 11, 19, 3, 5);
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: SyncStatusBar(state))));
    expect(find.text('Online · menunggu 3 · sync 10:05'), findsOneWidget);
    expect(find.descendant(of: find.byType(PeringatanSync), matching: find.byType(Text)), findsNothing);
  });

  testWidgets('bar peringatan kuning saat offline, merah kalau ada data yang ditolak', (tester) async {
    final store = (await tester.runAsync(memoryStore))!;
    final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false);
    Color? warna() => tester
        .widget<Material>(find.descendant(of: find.byType(PeringatanSync), matching: find.byType(Material)))
        .color;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: PeringatanSync(state))));
    expect(find.text('Offline. Jualan tetap jalan, data dikirim nanti.'), findsOneWidget);
    expect(warna(), Warna.peringatan);

    state.rejectedCount = 1;
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: PeringatanSync(state))));
    expect(find.text('1 data ditolak server. Lihat menu Masalah sync.'), findsOneWidget);
    expect(warna(), Warna.bahaya);
  });

  testWidgets('bar status sebagai bottomNavigationBar setinggi isinya, tidak memenuhi layar', (tester) async {
    final store = (await tester.runAsync(memoryStore))!;
    final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false);
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(body: const Text('isi halaman'), bottomNavigationBar: SyncStatusBar(state)),
    ));
    expect(tester.getSize(find.byType(SyncStatusBar)).height, lessThan(100));
  });
}
