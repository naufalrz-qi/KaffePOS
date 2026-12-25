import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/data/snapshot.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/cart_page.dart';
import 'package:kasir/ui/history_page.dart';
import 'package:kasir/ui/member_page.dart';
import 'package:kasir/ui/payment_page.dart';
import 'package:kasir/ui/pos_page.dart';
import 'package:kasir/ui/shift_pages.dart';
import 'package:kasir/ui/start_pages.dart';
import 'package:kasir/ui/success_page.dart';
import 'package:kasir/ui/theme.dart';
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

/// Font bawaan test selebar kotak, jadi hampir semua baris terlihat meluber. Pakai Roboto dari Flutter SDK, seperti di HP.
Future<void> _muatRoboto() async {
  final folder = '${Platform.environment['FLUTTER_ROOT']}/bin/cache/artifacts/material_fonts';
  final roboto = FontLoader('Roboto');
  for (final berkas in ['roboto-regular.ttf', 'roboto-medium.ttf', 'roboto-bold.ttf']) {
    roboto.addFont(File('$folder/$berkas').readAsBytes().then(ByteData.sublistView));
  }
  await roboto.load();
}

void main() {
  late AppState state;

  setUpAll(_muatRoboto);

  /// Nama menu panjang, keranjang terisi, offline, belum pernah sync: keadaan yang paling makan tempat.
  Future<void> siapkan(WidgetTester tester) async {
    final json = stampSnapshot();
    ((json['products'] as List).first as Map)['name'] = 'Es Kopi Susu Gula Aren Spesial';
    final snap = Snapshot(1, json);
    final store = (await tester.runAsync(memoryStore))!;
    state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false)
      ..snapshot = snap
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
    'keranjang': () => CartPage(state),
    'pembayaran': () => PaymentPage(state),
    'berhasil': () => SuccessPage(state, _sale),
    'riwayat': () => HistoryPage(state),
    'member': () => MemberPage(state),
    'tutup shift': () => CloseShiftPage(state),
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
          expect(tester.takeException(), isNull, reason: 'layar $nama');
        }
      });
    }
  }
}
