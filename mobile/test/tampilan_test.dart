import 'dart:io';

import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/core/member.dart';
import 'package:kasir/data/sales_store.dart';
import 'package:kasir/data/snapshot.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/app.dart';
import 'package:kasir/ui/bottles.dart';
import 'package:kasir/ui/cart_page.dart';
import 'package:kasir/ui/history_page.dart';
import 'package:kasir/ui/member_page.dart';
import 'package:kasir/ui/modifier_sheet.dart';
import 'package:kasir/ui/payment_page.dart';
import 'package:kasir/ui/pos_page.dart';
import 'package:kasir/ui/printer_page.dart';
import 'package:kasir/ui/rangka.dart';
import 'package:kasir/ui/shift_pages.dart';
import 'package:kasir/ui/start_pages.dart';
import 'package:kasir/ui/success_page.dart';
import 'package:kasir/ui/theme.dart';
import 'package:kasir/ui/widgets.dart';
import 'package:material_ui/material_ui.dart';

import 'fixtures.dart';

const _sale = {
  'receipt_no': 'GRB01-3-261225-0042',
  'total': 1250000,
  'payments': [
    {'method': 'CASH', 'tendered': 1300000, 'change': 50000},
  ],
  'local': {'member': 'budikopi', 'stamps': 10, 'card_url': 'https://card.uji/a/x'},
};

const _member = Member(code: 'K7F3X9QA', username: 'pelanggan-setia-budikopi-jakarta', balance: 12, rewards: 1);

void main() {
  late AppState state;

  setUpAll(muatHuruf);

  /// Nama menu panjang, keranjang terisi, offline, belum pernah sync: keadaan yang paling makan tempat.
  Future<void> siapkan(WidgetTester tester) async {
    final json = stampSnapshot();
    ((json['products'] as List).first as Map)['name'] = 'Es Kopi Susu Gula Aren Spesial';
    final snap = Snapshot(1, json);
    final store = (await tester.runAsync(memoryStore))!;
    state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false)
      ..snapshot = snap
      ..stock = {'p-eskopi': -128, 'p-americano': 1250}
      ..staff = snap.staff.first;
    state.cart
      ..add(snap.products[0], [snap.groupsOf(snap.products[0]).first.options[1]], qty: 3, note: 'kurang manis')
      ..add(snap.products[1], const [], qty: 12);
  }

  final halaman = <String, Widget Function()>{
    'aktivasi': () => ActivationPage(state),
    'unduh data': () => DownloadPage(state),
    'login': () => LoginPage(state),
    'buka shift': () => OpenShiftPage(state),
    'jualan': () => PosPage(state),
    'pesanan': () => CartPage(state),
    'pembayaran': () => PaymentPage(state),
    'pembayaran dengan member': () => PaymentPage(state..cart.setMember(_member)),
    'potong stamp': () => PaymentPage(state..cart.addReward(state.snapshot!.products[0], const [])),
    'pesanan dengan reward': () => CartPage(state),
    'pesanan kosong': () => CartPage(AppState(store: state.store, api: state.api, autoSync: false)..snapshot = state.snapshot),
    'berhasil': () => SuccessPage(state, _sale),
    'riwayat': () => HistoryPage(state),
    'member': () => MemberPage(state),
    'tutup shift': () => CloseShiftPage(state),
    'barang rusak': () => WastePage(state),
    'printer': () => PrinterPage(state),
    'QR kartu': () => CardQrPage(state, 'https://card.uji/a/x', 'budikopi'),
    'shift ditutup': () => ShiftClosedPage(state, List.filled(40, 'Kas seharusnya           100.000')),
    'device dicabut': () => DownloadPage(state..revoked = true), // terakhir, karena mengubah state
  };

  for (final ukuran in const [Size(360, 640), Size(360, 760), Size(800, 1280)]) {
    for (final skala in const [1.0, 1.3]) {
      testWidgets('semua layar muat di ${ukuran.width.toInt()}×${ukuran.height.toInt()}, huruf ×$skala', (tester) async {
        tester.view.physicalSize = ukuran * 2;
        tester.view.devicePixelRatio = 2;
        tester.platformDispatcher.textScaleFactorTestValue = skala;
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        await siapkan(tester);
        for (final MapEntry(key: nama, value: buat) in halaman.entries) {
          await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: buat()));
          await tester.pump();
          await tester.pump(const Duration(milliseconds: 300)); // gerak masuk selesai
          expect(tester.takeException(), isNull, reason: 'layar $nama');
        }
        state.revoked = false;
        await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: Rangka(state..rejectedCount = 128)));
        for (final tab in ['Jualan', 'Riwayat', 'Lainnya']) {
          await tester.tap(find.descendant(of: find.byType(NavigationBar), matching: find.text(tab)));
          await tester.pump();
          await tester.pump(const Duration(milliseconds: 600));
          for (var i = 0; i < 100 && find.byType(CircularProgressIndicator).evaluate().isNotEmpty; i++) {
            await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10))); // riwayat dari SQLite
            await tester.pump();
          }
          expect(tester.takeException(), isNull, reason: 'tab $tab');
          final bar = tester.getRect(find.byType(NavigationBar));
          expect(bar.height, 60);
          final label = tester.getRect(find.descendant(of: find.byType(NavigationBar), matching: find.text(tab)));
          expect(label.bottom, lessThanOrEqualTo(bar.bottom), reason: 'label $tab utuh');
        }
        for (final baris in find.descendant(of: find.byType(ListTile), matching: find.byType(Text)).evaluate()) {
          final teks = baris.renderObject! as RenderParagraph;
          expect(teks.didExceedMaxLines, isFalse, reason: 'tab Lainnya: ${teks.text.toPlainText()}');
        }
      });
    }
  }

  /// Layar dengan satu isian: tombol utama → layarnya.
  final isian = <String, Widget Function()>{
    'Aktifkan': () => ActivationPage(state),
    'Buka shift': () => OpenShiftPage(state),
    'Tutup shift': () => CloseShiftPage(state),
    'Scan kartu': () => MemberPage(state),
  };

  for (final skala in const [1.0, 1.3]) {
    testWidgets('isian dan tombol utama terlihat saat keyboard terbuka di 360×640, huruf ×$skala', (tester) async {
      tester.view.physicalSize = const Size(720, 1280);
      tester.view.devicePixelRatio = 2;
      tester.platformDispatcher.textScaleFactorTestValue = skala;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await siapkan(tester);
      for (final MapEntry(key: label, value: buat) in isian.entries) {
        tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
        tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
        tester.view.viewInsets = FakeViewPadding.zero;
        await tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), builder: keepAboveSystemBars, home: buat()));
        await tester.tap(find.byType(TextField).first);
        tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
        tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull, reason: label);
        final tombol = tester.getRect(find.widgetWithText(TombolUtama, label));
        final kolom = tester.getRect(find.byType(EditableText).first);
        expect(tombol.bottom, lessThanOrEqualTo(340), reason: '$label di atas keyboard');
        expect(kolom.bottom, lessThanOrEqualTo(tombol.top), reason: '$label tidak menutupi isian');
        expect(kolom.top, greaterThanOrEqualTo(tester.getRect(find.byType(AppBar)).bottom), reason: 'isian layar $label');
      }
    });
  }

  final lembar = <String, void Function(BuildContext)>{
    'kas masuk / keluar': (context) => askCashMove(context, state),
    'diskon': (context) => askDiscount(context, 1250000),
    'catatan': (context) => askText(context, 'Nama pelanggan / no. antrean'),
    'konfirmasi': (context) => confirm(context, 'Tutup shift?',
        'Uang fisik Rp1.250.000. Setelah ditutup, angka ini tidak bisa diubah dan shift tidak bisa dibuka lagi.'),
    'pilih opsi': (context) => showModalBottomSheet<void>(
          context: context,
          isScrollControlled: true,
          builder: (_) => ModifierSheet(product: state.snapshot!.products.first, groups: [
            for (final nama in ['Ukuran', 'Tingkat kemanisan'])
              ModGroup({'id': nama, 'name': nama, 'required': true, 'multi': false, 'options': <Map<String, dynamic>>[]}),
          ]),
        ),
  };

  for (final ukuran in const [Size(360, 640), Size(360, 760)]) {
    for (final skala in const [1.0, 1.3]) {
      testWidgets('dialog dan lembar opsi muat saat keyboard terbuka di ${ukuran.width.toInt()}×${ukuran.height.toInt()}, huruf ×$skala',
          (tester) async {
        tester.view.physicalSize = ukuran * 2;
        tester.view.devicePixelRatio = 2;
        tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
        tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
        tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
        tester.platformDispatcher.textScaleFactorTestValue = skala;
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        await siapkan(tester);
        for (final MapEntry(key: nama, value: buka) in lembar.entries) {
          await tester.pumpWidget(MaterialApp(
            key: ValueKey(nama), // dialog sebelumnya ikut tertutup
            theme: kasirTheme(),
            builder: keepAboveSystemBars,
            home: Scaffold(body: Builder(builder: (context) => TextButton(onPressed: () => buka(context), child: const Text('buka')))),
          ));
          await tester.tap(find.text('buka'));
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull, reason: nama);
          final tombol = switch (nama) { 'pilih opsi' => 'Pilih Ukuran, Tingkat kemanisan', 'konfirmasi' => 'Ya', _ => 'Simpan' };
          expect(find.widgetWithText(FilledButton, tombol).hitTestable(), findsOneWidget, reason: '$nama: tombol $tombol terlihat');
        }
      });
    }
  }

  for (final skala in const [1.0, 1.3]) {
    testWidgets('lembar PIN: 12 tombol besar terlihat semua di 360×640, huruf ×$skala', (tester) async {
      tester.view.physicalSize = const Size(720, 1280);
      tester.view.devicePixelRatio = 2;
      tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
      tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
      tester.platformDispatcher.textScaleFactorTestValue = skala;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await tester.pumpWidget(MaterialApp(
        theme: kasirTheme(),
        builder: keepAboveSystemBars,
        home: Builder(builder: (context) => TextButton(onPressed: () => askPin(context, 'PIN manager untuk diskon'), child: const Text('buka'))),
      ));
      await tester.tap(find.text('buka'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      final tombol = find.byType(FilledButton).hitTestable();
      expect(tombol, findsNWidgets(12));
      for (final t in tombol.evaluate()) {
        expect((t.size!.width >= 96, t.size!.height), (true, 64.0));
      }
      expect(find.text('PIN manager untuk diskon').hitTestable(), findsOneWidget);
    });
  }

  testWidgets('nama menu satu kata tidak terpenggal di ubin 360 dp, huruf ×1.3', (tester) async {
    tester.view.physicalSize = const Size(720, 1280);
    tester.view.devicePixelRatio = 2;
    tester.platformDispatcher.textScaleFactorTestValue = 1.3;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await siapkan(tester);
    final json = snapshotJson();
    (json['products'] as List).last['name'] = 'Cappuccino';
    state.snapshot = Snapshot(2, json);
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: PosPage(state)));
    expect(tester.getSize(find.text('Cappuccino')).height, lessThan(30)); // dua baris = 48
  });

  testWidgets('dialog tidak meluber di posisi mendatar dengan keyboard terbuka', (tester) async {
    tester.view.physicalSize = const Size(1280, 720);
    tester.view.devicePixelRatio = 2;
    tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
    tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
    tester.view.viewInsets = const FakeViewPadding(bottom: 400); // keyboard 200 dp
    addTearDown(tester.view.reset);
    await siapkan(tester);
    for (final nama in ['catatan', 'konfirmasi']) {
      await tester.pumpWidget(MaterialApp(
        key: ValueKey(nama),
        theme: kasirTheme(),
        builder: keepAboveSystemBars,
        home: Scaffold(body: Builder(builder: (context) => TextButton(onPressed: () => lembar[nama]!(context), child: const Text('buka')))),
      ));
      await tester.tap(find.text('buka'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull, reason: nama);
    }
  });

  testWidgets('mencari menu dengan keyboard terbuka: produk masih terlihat utuh di 360×640, huruf ×1.3', (tester) async {
    tester.view.physicalSize = const Size(720, 1280);
    tester.view.devicePixelRatio = 2;
    tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96);
    tester.view.padding = const FakeViewPadding(top: 48);
    tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
    tester.platformDispatcher.textScaleFactorTestValue = 1.3;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await siapkan(tester); // offline dan keranjang terisi
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), builder: keepAboveSystemBars, home: PosPage(state)));
    await tester.tap(find.byTooltip('Cari menu'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'ameri');
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    final tile = tester.getRect(find.ancestor(of: find.text('Americano'), matching: find.byType(Card)));
    expect(tile.bottom, lessThanOrEqualTo(tester.getRect(find.byType(GridView)).bottom));
    expect(find.text('Offline · menunggu 0 · belum sync').hitTestable(), findsOneWidget);
  });

  testWidgets('layar Bayar tunai muat tanpa menggulir di 360×640, huruf ×1, juga dengan member', (tester) async {
    tester.view.physicalSize = const Size(720, 1280);
    tester.view.devicePixelRatio = 2;
    tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
    tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
    addTearDown(tester.view.reset);
    await siapkan(tester);
    final [esKopi, americano] = state.snapshot!.products;
    state.cart
      ..clear()
      ..add(esKopi, const [], qty: 6)
      ..add(americano, const []) // Rp123.000: enam nominal cepat, jumlah terbanyak
      ..setMember(_member);
    await tester.pumpWidget(MaterialApp(theme: kasirTheme(), builder: keepAboveSystemBars, home: PaymentPage(state)));
    await tester.pumpAndSettle();
    final batas = tester.getRect(find.byType(ListView)).bottom;
    for (final isi in [find.byType(GridView), find.byType(TextField)]) {
      expect(tester.getRect(isi).bottom, lessThanOrEqualTo(batas));
    }
    for (final teks in ['Uang pas', '200.000', 'Kembalian', 'Selesai']) {
      expect(find.text(teks).hitTestable(), findsOneWidget, reason: teks);
    }
  });

  /// Kembalian harus utuh tanpa menggulir. Tidak meluber saja belum cukup: isinya bisa tergulir ke balik tombol.
  for (final skala in const [1.0, 1.3]) {
    testWidgets('kembalian dan tombol Selesai selalu terlihat di layar Pembayaran, huruf ×$skala', (tester) async {
      tester.view.devicePixelRatio = 2;
      tester.platformDispatcher.textScaleFactorTestValue = skala;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await siapkan(tester);
      final [esKopi, americano] = state.snapshot!.products;

      for (final (jumlah, kembalian) in const [(6, 'Rp77.000'), (694, 'Rp7.493.000')]) {
        state.cart
          ..clear()
          ..add(esKopi, const [], qty: jumlah)
          ..add(americano, const []); // Rp123.000: enam nominal cepat, jumlah terbanyak; dan Rp12.507.000
        for (final tinggi in const [640.0, 760.0]) {
          tester.view.physicalSize = Size(360, tinggi) * 2;
          tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
          tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
          tester.view.viewInsets = FakeViewPadding.zero;
          await tester.pumpWidget(
              MaterialApp(key: UniqueKey(), theme: kasirTheme(), builder: keepAboveSystemBars, home: PaymentPage(state)));
          expect(find.text('–').hitTestable(), findsOneWidget); // tempatnya sudah ada sebelum uang diisi
          final sebelum = [for (final t in [find.text('Uang pas'), find.text('Selesai')]) tester.getRect(t)];

          await tester.enterText(find.byType(TextField), jumlah == 6 ? '200000' : '20000000');
          await tester.pump();
          expect(tester.takeException(), isNull);
          expect([for (final t in [find.text('Uang pas'), find.text('Selesai')]) tester.getRect(t)], sebelum,
              reason: 'isi layar tidak bergeser');
          expect(find.text(kembalian).hitTestable(), findsOneWidget, reason: 'tinggi $tinggi');

          tester.view.padding = const FakeViewPadding(top: 48); // bar bawah tertutup keyboard
          tester.view.viewInsets = const FakeViewPadding(bottom: 600); // keyboard 300 dp
          await tester.pumpAndSettle();
          expect(tester.takeException(), isNull);
          for (final teks in [kembalian, 'Selesai']) {
            expect(tester.getRect(find.text(teks)).bottom, lessThanOrEqualTo(tinggi - 300), reason: '$teks di atas keyboard');
          }
        }
      }
    });

    testWidgets('cetak otomatis gagal: pesannya tidak menutupi Transaksi baru dan kembalian, huruf ×$skala', (tester) async {
      tester.view.devicePixelRatio = 2;
      tester.view.physicalSize = const Size(360, 640) * 2;
      tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
      tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
      tester.platformDispatcher.textScaleFactorTestValue = skala;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      const printer = MethodChannel('kaffepos/printer');
      final kanal = tester.binding.defaultBinaryMessenger;
      kanal.setMockMethodCallHandler(printer,
          (_) async => throw PlatformException(code: 'io', message: 'read failed, socket might closed or timeout, read ret: -1'));
      addTearDown(() => kanal.setMockMethodCallHandler(printer, null));
      await siapkan(tester);
      final sale = (await tester.runAsync(() async {
        await state.store.saveSnapshot(1, stampSnapshot());
        await state.openShift(0);
        return state.checkout({'method': 'CASH', 'tendered': 1000000, 'change': 50000, 'reference': null});
      }))!;
      state.printer.address = 'AA:BB'; // printer sudah dipilih, jadi struk dicetak otomatis

      await tester.pumpWidget(MaterialApp(
          theme: kasirTheme(), builder: keepAboveSystemBars, home: SuccessPage(state, {...sale, 'local': _sale['local']})));
      await tester.pumpAndSettle();
      expect(find.textContaining('Printer gagal (read failed'), findsOneWidget);
      expect(find.text('Transaksi baru').hitTestable(), findsOneWidget);
      expect(tester.getRect(find.byType(SnackBar)).overlaps(tester.getRect(find.text('Rp50.000'))), isFalse);
    });

    testWidgets('QR kartu dan keterangannya terlihat utuh tanpa menggulir di 360×640, huruf ×$skala', (tester) async {
      tester.view.physicalSize = const Size(720, 1280);
      tester.view.devicePixelRatio = 2;
      tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
      tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
      tester.platformDispatcher.textScaleFactorTestValue = skala;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await siapkan(tester);
      state.pending = 1; // keterangan terpanjang
      await tester.pumpWidget(MaterialApp(
          theme: kasirTheme(), builder: keepAboveSystemBars, home: CardQrPage(state, 'https://card.uji/a/${'x' * 43}', 'budikopi')));
      expect(tester.getRect(find.textContaining('Baru bisa dibuka')).bottom,
          lessThanOrEqualTo(tester.getRect(find.byType(ListView)).bottom));
      for (final label in ['Cetak QR', 'Selesai']) {
        expect(find.widgetWithText(StackedButton, label).hitTestable(), findsOneWidget);
      }
    });

    testWidgets('riwayat dikelompokkan per hari, void dicoret dan diberi label, huruf ×$skala', (tester) async {
      tester.view.physicalSize = const Size(720, 1520);
      tester.view.devicePixelRatio = 2;
      tester.platformDispatcher.textScaleFactorTestValue = skala;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await siapkan(tester);
      var waktu = DateTime.utc(2026, 12, 24, 3);
      final riwayat = AppState(store: state.store, api: Api('http://server/api/v1'), autoSync: false, clock: () => waktu)
        ..snapshot = state.snapshot
        ..staff = state.staff;
      await tester.runAsync(() async {
        await riwayat.store.saveSnapshot(1, stampSnapshot());
        await riwayat.openShift(0);
        // 16.59 UTC = 23.59 WIB, 17.01 UTC = 00.01 WIB hari berikutnya: dikelompokkan menurut jam outlet.
        for (final (jam, qty) in [
          (DateTime.utc(2026, 12, 24, 16, 59), 1),
          (DateTime.utc(2026, 12, 24, 17, 1), 2),
          (DateTime.utc(2026, 12, 26, 3), 900),
          (DateTime.utc(2026, 12, 27, 3), 4),
        ]) {
          waktu = jam;
          riwayat.cart.add(riwayat.snapshot!.products[1], const [], qty: qty);
          await riwayat.checkout({'method': 'QRIS', 'tendered': null, 'change': null, 'reference': null});
        }
        await riwayat.voidSale((await riwayat.history())[1], 'salah pesan');
      });
      await tester.pumpWidget(MaterialApp(theme: kasirTheme(), builder: keepAboveSystemBars, home: HistoryPage(riwayat)));
      for (var i = 0; i < 100 && find.byType(ListTile).evaluate().isEmpty; i++) {
        await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
        await tester.pump();
      }
      expect(tester.takeException(), isNull);

      final urutan = ['Hari ini', '60.000', 'Kemarin', '13.500.000', 'Jumat, 25 Des', '30.000', 'Kamis, 24 Des', '15.000'];
      final posisi = [for (final t in urutan) tester.getRect(find.text(t))];
      expect([for (final p in posisi) p.top], orderedEquals([for (final p in posisi) p.top]..sort()));
      expect({for (final i in [1, 3, 5, 7]) posisi[i].right.round()}, hasLength(1), reason: 'nominal rata kanan');
      TextDecoration? coret(String nominal) => tester.widget<Text>(find.text(nominal)).style?.decoration;
      expect((coret('13.500.000'), coret('60.000')), (TextDecoration.lineThrough, TextDecoration.none));
      expect(tester.getRect(find.text('VOID')).top, greaterThan(posisi[3].top)); // satu label, di baris yang dicoret
      expect(find.text('23:59 · shift ini'), findsOneWidget);

      await tester.tap(find.text('60.000'));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      final tombolVoid = find.widgetWithText(StackedButton, 'Void');
      expect(tombolVoid.hitTestable(), findsOneWidget);

      final [terbaru, sudahVoid, ...] = (await tester.runAsync(riwayat.history))!;
      Future<void> buka(SaleRow s) => tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), home: SaleDetailPage(riwayat, s)));
      await buka(sudahVoid);
      expect(tombolVoid, findsNothing);
      riwayat.shift = null; // shift-nya sudah ditutup
      await buka(terbaru);
      expect(tombolVoid, findsNothing);
    });

    testWidgets('angka kembalian terlihat tanpa menggulir, huruf ×$skala', (tester) async {
      tester.view.devicePixelRatio = 2;
      tester.view.viewPadding = const FakeViewPadding(top: 48, bottom: 96); // bar sistem 24 dan 48 dp
      tester.view.padding = const FakeViewPadding(top: 48, bottom: 96);
      tester.platformDispatcher.textScaleFactorTestValue = skala;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await siapkan(tester);

      Future<void> periksa(double tinggi, Widget halaman, String kembalian, Type area) async {
        tester.view.physicalSize = Size(360, tinggi) * 2;
        await tester.pumpWidget(MaterialApp(key: UniqueKey(), theme: kasirTheme(), builder: keepAboveSystemBars, home: halaman));
        await tester.pumpAndSettle();
        expect(tester.getRect(find.text(kembalian)).bottom, lessThanOrEqualTo(tester.getRect(find.byType(area)).bottom),
            reason: '$kembalian di tinggi $tinggi');
      }

      for (final tinggi in const [640.0, 760.0]) {
        await periksa(tinggi, SuccessPage(state, _sale), 'Rp50.000', SingleChildScrollView);
      }
    });
  }

  test('app dikunci tegak: di posisi mendatar tombol utama menutupi kolom isian saat keyboard terbuka', () {
    expect(File('android/app/src/main/AndroidManifest.xml').readAsStringSync(), contains('android:screenOrientation="portrait"'));
  });

  test('judul dialog 20 dan memakai jenis huruf tema', () {
    final tema = kasirTheme();
    final judul = tema.dialogTheme.titleTextStyle!;
    expect((judul.fontSize, judul.color), (20, Warna.teks));
    expect(judul.fontFamily, allOf(isNotNull, tema.textTheme.titleLarge!.fontFamily));
  });
}
