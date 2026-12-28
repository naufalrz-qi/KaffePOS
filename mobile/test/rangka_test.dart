import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/data/snapshot.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/app.dart';
import 'package:kasir/ui/history_page.dart';
import 'package:kasir/ui/lainnya_page.dart';
import 'package:kasir/ui/pos_page.dart';
import 'package:kasir/ui/rangka.dart';
import 'package:kasir/ui/start_pages.dart';
import 'package:kasir/ui/theme.dart';
import 'package:material_ui/material_ui.dart';

import 'fixtures.dart';

/// Kasir dengan shift terbuka, dan satu kategori tambahan yang kosong.
Future<AppState> kasir(WidgetTester tester) async {
  final store = (await tester.runAsync(memoryStore))!;
  final state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false);
  final json = snapshotJson();
  (json['categories'] as List).add({'id': 'c2', 'name': 'Teh', 'sort': 2});
  await tester.runAsync(() async {
    await store.saveSnapshot(1, json);
    await state.load();
    state.staff = state.snapshot!.staff.first;
    await state.openShift(0);
  });
  return state;
}

Future<void> tampil(WidgetTester tester, AppState state) =>
    tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), home: Rangka(state)));

Future<void> bukaTab(WidgetTester tester, String nama) async {
  await tester.tap(find.descendant(of: find.byType(NavigationBar), matching: find.text(nama)));
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 600));
  // Riwayat dibaca dari SQLite sungguhan, di luar waktu palsu widget test.
  for (var i = 0; i < 100 && find.byType(CircularProgressIndicator).evaluate().isNotEmpty; i++) {
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
    await tester.pump();
  }
}

final _daftar = find.descendant(of: find.byType(LainnyaPage), matching: find.byType(Scrollable));

void main() {
  setUpAll(muatHuruf);

  testWidgets('tiga tab membuka halaman yang benar, dan status sync terlihat di ketiganya', (tester) async {
    final state = await kasir(tester);
    await tampil(tester, state);
    for (final (tab, halaman, judul) in [
      ('Jualan', PosPage, 'Gerobak Sudirman'),
      ('Riwayat', HistoryPage, 'Riwayat'),
      ('Lainnya', LainnyaPage, 'Lainnya'),
    ]) {
      await bukaTab(tester, tab);
      expect(find.byType(halaman).hitTestable(), findsOneWidget, reason: tab);
      expect(find.widgetWithText(AppBar, judul), findsOneWidget);
      expect(find.text('Offline · menunggu ${state.pending} · belum sync').hitTestable(), findsOneWidget, reason: tab);
      expect(find.text('Offline. Jualan tetap jalan, data dikirim nanti.').hitTestable(), findsOneWidget, reason: tab);
    }
    expect(find.byType(HistoryPage, skipOffstage: false), findsNothing); // tidak dibaca ulang selama tidak terlihat
  });

  testWidgets('keranjang, kategori, dan pencarian tetap sesudah bolak-balik tab; tombol kembali menuju Jualan', (tester) async {
    final state = await kasir(tester);
    await tampil(tester, state);
    await tester.tap(find.text('Americano'));
    await tester.tap(find.text('Teh'));
    await tester.pump();
    for (final tab in ['Riwayat', 'Lainnya']) {
      await bukaTab(tester, tab);
      expect(find.byType(PosPage), findsNothing);
      await tester.binding.handlePopRoute();
      await tester.pump();
      expect(find.byType(PosPage), findsOneWidget, reason: 'kembali dari $tab');
      expect(find.text('Menu tidak ditemukan'), findsOneWidget); // masih di kategori Teh yang kosong
      expect(find.text('1 item'), findsOneWidget);
    }

    await tester.tap(find.byTooltip('Cari menu'));
    await tester.pump();
    await tester.enterText(find.byType(TextField), 'ameri');
    await bukaTab(tester, 'Riwayat');
    expect(tester.testTextInput.isVisible, isFalse);
    await tester.binding.handlePopRoute();
    await tester.pump();
    expect(find.widgetWithText(TextField, 'ameri'), findsOneWidget);
    expect((find.text('Americano').evaluate().length, find.text('Es Kopi Susu').evaluate().length), (1, 0));

    await tester.binding.handlePopRoute(); // di Jualan, tombol kembali tetap menutup pencarian
    await tester.pump();
    expect(find.byType(TextField), findsNothing);
  });

  testWidgets('data ditolak server: lencana di tab Lainnya dan keterangan merah di Masalah sync', (tester) async {
    final state = await kasir(tester);
    final lencana = find.descendant(of: find.byType(NavigationBar), matching: find.text('2'));
    await tampil(tester, state);
    expect(find.descendant(of: find.byType(Badge), matching: find.byType(Text)), findsNothing);
    await bukaTab(tester, 'Lainnya');
    expect(find.text('Tidak ada masalah'), findsOneWidget);

    state.rejectedCount = 2;
    await tampil(tester, state);
    expect(lencana, findsOneWidget);
    await bukaTab(tester, 'Lainnya');
    expect(tester.widget<Text>(find.text('2 data ditolak server')).style!.color, Warna.diBahaya);
  });

  testWidgets('ganti staf dengan keranjang berisi bertanya dulu, dan Batal tidak menghapus apa pun', (tester) async {
    final state = await kasir(tester);
    state.cart.add(state.snapshot!.products[1], const []);
    await tester.pumpWidget(KasirApp(state..activated = true));
    await bukaTab(tester, 'Lainnya');
    final ganti = find.text('Keluar dari akun Andi');
    await tester.scrollUntilVisible(ganti, 100, scrollable: _daftar);

    await tester.tap(ganti);
    await tester.pumpAndSettle();
    expect(find.text('Ganti staf?'), findsOneWidget);
    expect(find.text('Pesanan yang belum dibayar akan dihapus.'), findsOneWidget);
    await tester.tap(find.text('Batal'));
    await tester.pumpAndSettle();
    expect((state.cart.itemCount, state.staff?.name), (1, 'Andi'));

    await tester.tap(ganti);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ya'));
    await tester.pumpAndSettle();
    expect((state.cart.isEmpty, state.staff), (true, null));
    expect(find.byType(LoginPage), findsOneWidget);
  });

  testWidgets('ganti staf dengan keranjang kosong langsung keluar', (tester) async {
    final state = await kasir(tester);
    await tester.pumpWidget(KasirApp(state..activated = true));
    await bukaTab(tester, 'Lainnya');
    await tester.scrollUntilVisible(find.text('Ganti staf'), 100, scrollable: _daftar);
    await tester.tap(find.text('Ganti staf'));
    await tester.pumpAndSettle();
    expect(find.byType(LoginPage), findsOneWidget);
  });

  testWidgets('Barang rusak dan Member hanya ada kalau syaratnya terpenuhi', (tester) async {
    final state = await kasir(tester);
    const kelompok = 'Barang dan pelanggan';
    for (final (stok, stamp) in [(false, false), (true, false), (false, true), (true, true)]) {
      state
        ..stock = stok ? {'p-americano': 5} : {}
        ..snapshot = Snapshot(2, stamp ? stampSnapshot() : snapshotJson());
      await tampil(tester, state);
      await bukaTab(tester, 'Lainnya');
      int jumlah(String teks) => find.text(teks, skipOffstage: false).evaluate().length;
      expect((jumlah('Barang rusak'), jumlah('Member'), jumlah(kelompok)), (stok ? 1 : 0, stamp ? 1 : 0, stok || stamp ? 1 : 0));
      expect(jumlah(stok ? 'Hitung uang dan botol' : 'Hitung uang di laci'), 1);
    }
  });
}
