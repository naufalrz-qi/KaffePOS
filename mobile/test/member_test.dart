import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/core/cart.dart';
import 'package:kasir/core/member.dart';
import 'package:kasir/data/sales_store.dart';
import 'package:kasir/data/snapshot.dart';
import 'package:kasir/print/escpos.dart';
import 'package:kasir/print/receipt.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/cart_page.dart';
import 'package:kasir/ui/member_page.dart';
import 'package:kasir/ui/payment_page.dart';
import 'package:kasir/ui/pos_page.dart';
import 'package:kasir/ui/success_page.dart';
import 'package:kasir/ui/theme.dart';
import 'package:kasir/ui/widgets.dart';
import 'package:material_ui/material_ui.dart';
import 'package:qr_flutter/qr_flutter.dart';

import 'fake_server.dart';
import 'fixtures.dart';

const phone = '+6281234567890';
const cash = {'method': 'CASH', 'tendered': 100000, 'change': 0, 'reference': null};

Future<(AppState, FakeServer)> open() async {
  final server = FakeServer()..snapshot = stampSnapshot();
  final store = await memoryStore();
  await store.saveSnapshot(server.masterVersion, server.snapshot);
  final state = AppState(
      store: store, api: Api('http://server/api/v1', client: server.client, token: 'token-uji'), autoSync: false);
  await state.load();
  state.staff = state.snapshot!.staff.first;
  await state.openShift(0);
  await state.syncNow();
  server.pushed.clear();
  return (state, server);
}

/// Semua event yang sampai di server setelah sync.
Future<List<Map<String, dynamic>>> sent(AppState state, FakeServer server) async {
  await pumpEventQueue();
  await state.syncNow();
  return server.pushed;
}

void main() {
  final snap = Snapshot(1, stampSnapshot());
  final [esKopi, americano] = snap.products;
  const member = Member(code: 'K7F3X9QA', username: 'budikopi', balance: 12, rewards: 1);

  test('no HP dinormalisasi sama seperti server', () {
    for (final [raw, expected] in (jsonDecode(File('../shared/phone_cases.json').readAsStringSync()) as List).cast<List>()) {
      expect(normalizePhone(raw as String), expected, reason: raw);
    }
  });

  test('QR kartu & token aktivasi', () {
    expect(memberCodeFrom(' kp1:k7f3x9qa '), 'K7F3X9QA');
    for (final wrong in [null, '', 'K7F3X9QA', 'KP1:K7F3X9Q', 'KP1:K7F3X9QO', 'https://x.id/a/KP1:K7F3X9QA']) {
      expect(memberCodeFrom(wrong), isNull);
    }
    expect(newActivationToken(), matches(r'^[\w-]{43}$'));
    expect(newActivationToken(), isNot(newActivationToken()));
  });

  test('keranjang: perkiraan stamp, reward Rp0 maksimal 1, modifier reward tetap dibayar', () {
    final large = snap.groupsOf(esKopi).single.options[1];
    final cart = Cart()..add(americano, const [], qty: 3);
    expect(cart.stampsFor(snap.stampRule), 0); // tanpa member
    cart
      ..setMember(member)
      ..addReward(americano, const [])
      ..addReward(esKopi, [large]);
    expect(cart.lines.where((l) => l.isReward), hasLength(1));
    expect((cart.subtotal, cart.stampsFor(snap.stampRule)), (3 * 15000 + 5000, 3));
    cart.add(esKopi, [large]); // yang dibeli tidak digabung ke baris reward
    expect(cart.lines, hasLength(3));
    cart.setQty(cart.reward!, 2);
    expect(cart.reward!.qty, 1);
    final items = cart.salePayload(snap: snap, shiftId: 's', staffId: 'u', now: DateTime(2026), payment: cash)['items'] as List;
    expect([for (final i in items) (i['is_reward'], i['earns_stamp'], i['unit_price'])],
        [(false, true, 15000), (true, false, 0), (false, true, 18000)]);
    cart.setQty(cart.lines.first, 30);
    expect(cart.stampsFor(snap.stampRule), 10); // batas harian
  });

  test('ganti member atau keranjang kosong = transaksi lain, reward ikut lepas', () {
    final cart = Cart()
      ..add(americano, const [])
      ..setMember(member)
      ..addReward(americano, const []);
    final first = cart.saleId;
    cart.setMember(const Member(code: 'ABCDEFGH'));
    expect((cart.reward, cart.saleId == first), (null, false));
    cart.setQty(cart.lines.single, 0);
    expect(cart.member, isNull);
    cart.setMember(member); // dipasang dari menu sebelum ada item
    cart.add(americano, const []);
    expect(cart.member, member);
  });

  test('daftar offline: pendaftaran terkirim sebelum penjualannya, QR kartu ada di struk tapi tidak ikut dikirim', () async {
    final (state, server) = await open();
    server.offline = true;
    state.cart.add(state.snapshot!.products[1], const [], qty: 2);
    final unknown = await state.findMember(phone: phone);
    expect((unknown!.phone, unknown.code), (phone, null));
    final registered = await state.registerMember(phone, 'budikopi');
    final sale = await state.checkout(cash);

    server.offline = false;
    final events = await sent(state, server);
    expect([for (final e in events) e['type']], ['member.registered', 'sale.completed']);
    final data = events.first['data'] as Map;
    expect((data['phone'], data['username'], data['consent_version']), (phone, 'budikopi', 'v1'));
    expect(registered.cardUrl, 'https://card.uji/a/${data['activation_token']}');
    expect(events.last['data'], allOf(containsPair('member', {'phone': phone}), isNot(contains('local'))));

    expect(receiptCardUrl(sale), registered.cardUrl);
    final lines = receiptLines(sale, state.snapshot!).join('\n');
    expect(lines, allOf(contains(RegExp(r'Member +budikopi')), contains(RegExp(r'Stamp +\+2')), contains('Sekali pakai')));
    expect(lines, isNot(contains(phone.substring(3))));
    expect(receiptLines(sale, state.snapshot!, voided: true).join('\n'), isNot(contains('Sekali pakai')));
    expect(utf8.decode(escposText(const ['x'], qr: registered.cardUrl), allowMalformed: true), contains(registered.cardUrl!));
    expect((await state.history()).single.payload['local'], isNotNull); // cetak ulang tetap punya QR
  });

  test('no HP di struk disamarkan', () {
    expect(const Member(phone: phone).label, '***7890');
  });

  test('tukar reward: stamp dipotong untuk ID transaksi yang sama, dan tidak dikembalikan kalau transaksinya jadi', () async {
    final (state, server) = await open();
    server.members[phone] = {'code': 'K7F3X9QA', 'username': 'budikopi', 'stamp_balance': 12, 'rewards_available': 1, 'blocked': false};
    state.cart
      ..setMember(await state.findMember(phone: phone))
      ..add(state.snapshot!.products[1], const [])
      ..addReward(state.snapshot!.products[1], const []);
    expect(await state.redeemReward(), isNull);
    expect(await state.redeemReward(), isNull); // kembali lalu bayar lagi
    expect(state.cart.member!.balance, 2);
    final sale = await state.checkout(cash);
    expect(sale['total'], 15000);
    final events = await sent(state, server);
    expect([for (final e in events) e['type']], ['sale.completed']);
    expect(server.redeemed, [sale['sale_id'], sale['sale_id']]);
    expect(await state.store.meta('redeem_open'), isNull);
  });

  test('tukar reward lalu transaksinya tidak jadi: stamp diminta kembali', () async {
    final (state, server) = await open();
    void withReward() => state.cart
      ..setMember(member)
      ..addReward(state.snapshot!.products[1], const []);

    withReward();
    final dropped = state.cart.saleId;
    await state.redeemReward();
    state.cart.clear();
    expect([for (final e in await sent(state, server)) (e['type'], e['data']['sale_id'])], [('redeem.cancelled', dropped)]);

    // Jawaban server hilang di jalan, lalu app mati: saat dibuka lagi tetap diminta kembali.
    server
      ..pushed.clear()
      ..offline = true;
    withReward();
    final lost = state.cart.saleId;
    expect(await state.redeemReward(), contains('butuh internet'));
    server.offline = false;
    await state.store.releaseRedeem(DateTime.now()); // dipanggil init()
    expect([for (final e in await sent(state, server)) e['data']['sale_id']], [lost]);
  });

  test('server menolak tukar reward: pesannya diteruskan ke kasir', () async {
    final (state, server) = await open();
    server.redeemError = 'Stamp belum cukup: 3 dari 10.';
    state.cart
      ..setMember(member)
      ..addReward(state.snapshot!.products[1], const []);
    expect(await state.redeemReward(), 'Stamp belum cukup: 3 dari 10.');
  });

  test('kartu baru untuk member lama', () async {
    final (state, server) = await open();
    state.cart.setMember(member);
    final updated = await state.reissueCard(member);
    final [event] = await sent(state, server);
    expect(event['type'], 'card.issued');
    expect(event['data'], allOf(containsPair('member_code', 'K7F3X9QA'), containsPair('staff_id', 'u-kasir')));
    expect(updated.cardUrl, endsWith(event['data']['activation_token'] as String));
    expect(state.cart.member!.cardUrl, updated.cardUrl);
  });

  Widget app(Widget home) => MaterialApp(theme: kasirTheme(), home: home);

  /// SQLite & server palsu jalan di luar waktu palsu widget test.
  Future<void> waitFor(WidgetTester tester, Finder finder) async {
    for (var i = 0; i < 100 && finder.evaluate().isEmpty; i++) {
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 10)));
      await tester.pump(const Duration(milliseconds: 50));
    }
    expect(finder, findsOneWidget);
  }

  testWidgets('daftar member: tidak bisa disimpan sebelum pelanggan setuju', (tester) async {
    final (state, server) = (await tester.runAsync(open))!;
    await tester.pumpWidget(app(MemberPage(state)));
    await tester.enterText(find.byType(TextField).first, '0812');
    await tester.tap(find.byTooltip('Cari'));
    await tester.pump();
    expect(find.textContaining('tidak lengkap'), findsOneWidget);

    await tester.enterText(find.byType(TextField).first, '0812 3456 7890');
    await tester.tap(find.byTooltip('Cari'));
    await waitFor(tester, find.textContaining('belum terdaftar'));
    await tester.pumpAndSettle();
    expect(find.text('Ringkasan uji'), findsOneWidget);
    await tester.enterText(find.byType(TextField).last, 'budikopi');
    await tester.pump();
    final save = find.widgetWithText(FilledButton, 'Daftarkan');
    expect(tester.widget<FilledButton>(save).onPressed, isNull);
    await tester.ensureVisible(find.text('Pelanggan setuju'));
    await tester.tap(find.text('Pelanggan setuju'));
    await tester.pump();
    await tester.ensureVisible(save);
    await tester.tap(save);
    await waitFor(tester, find.byType(QrImageView));
    expect(state.cart.member!.username, 'budikopi');
    expect(server.requests.where((r) => r.url.path.endsWith('/members/lookup')).single.url.query, isEmpty);
  });

  testWidgets('member terdaftar: cocokkan username, lalu dipasang ke transaksi', (tester) async {
    final (state, server) = (await tester.runAsync(open))!;
    server.members[phone] = {'code': 'K7F3X9QA', 'username': 'budikopi', 'stamp_balance': 12, 'rewards_available': 1, 'blocked': false};
    await tester.pumpWidget(app(Builder(
        builder: (context) => TextButton(
            onPressed: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => MemberPage(state))),
            child: const Text('buka')))));
    await tester.tap(find.text('buka'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, '081234567890');
    await tester.tap(find.byTooltip('Cari'));
    await waitFor(tester, find.textContaining('1 reward siap ditukar'));
    await tester.pumpAndSettle();
    expect(state.cart.member, isNull); // baru dipasang setelah kasir mencocokkan username
    await tester.tap(find.text('Pakai untuk transaksi ini'));
    await tester.pumpAndSettle();
    expect((state.cart.member!.code, find.byType(MemberPage).evaluate().length), ('K7F3X9QA', 0));
  });

  testWidgets('layar member: satu tombol utama di bawah, mengikuti hasil pencarian', (tester) async {
    final (state, server) = (await tester.runAsync(open))!;
    server.members[phone] = {'code': 'K7F3X9QA', 'username': 'budikopi', 'stamp_balance': 12, 'rewards_available': 1, 'blocked': false};
    await tester.pumpWidget(app(MemberPage(state)));
    String tombol() => tester.widget<TombolUtama>(find.byType(TombolUtama)).label;
    Future<void> cari(String noHp, Finder hasil) async {
      await tester.enterText(find.byType(TextField).first, noHp);
      await tester.tap(find.byTooltip('Cari'));
      await waitFor(tester, hasil);
      await tester.pumpAndSettle();
    }

    expect((tombol(), find.byTooltip('Scan kartu').evaluate().length), ('Scan kartu', 0));
    await cari('081234567890', find.text('budikopi'));
    expect((tombol(), find.byTooltip('Scan kartu').evaluate().length), ('Pakai untuk transaksi ini', 1));
    await cari('081299999999', find.textContaining('belum terdaftar'));
    expect((tombol(), find.byTooltip('Scan kartu').evaluate().length), ('Daftarkan', 1));
    server.offline = true;
    await cari('081288888888', find.textContaining('Tidak ada internet'));
    expect(tombol(), 'Daftarkan');
    expect(find.widgetWithText(OutlinedButton, 'Sudah member, pakai nomor ini'), findsOneWidget);
  });

  testWidgets('pesanan: tukar reward mati saat offline', (tester) async {
    final (state, server) = (await tester.runAsync(open))!;
    state.cart
      ..add(state.snapshot!.products[1], const [])
      ..setMember(member);
    state.online = false;
    await tester.pumpWidget(app(CartPage(state)));
    ListTile tile() => tester.widget<ListTile>(find.widgetWithText(ListTile, 'Tukar 1 reward'));
    expect((tile().enabled, find.text('Butuh internet').evaluate().length), (false, 1));

    await tester.runAsync(state.syncNow);
    await tester.pump();
    expect(tile().enabled, isTrue);
    await tester.tap(find.text('Tukar 1 reward'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Americano').last);
    await tester.pumpAndSettle();
    expect(find.text('Americano (reward)'), findsOneWidget);
  });

  /// Layar Bayar dengan 1 Americano (Rp15.000), member, dan 1 Americano reward.
  Future<(AppState, FakeServer)> bayarReward(WidgetTester tester) async {
    final (state, server) = (await tester.runAsync(open))!;
    state.cart
      ..add(state.snapshot!.products[1], const [])
      ..setMember(member)
      ..addReward(state.snapshot!.products[1], const []);
    await tester.pumpWidget(app(PosPage(state)));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bayar Rp15.000'));
    await tester.pumpAndSettle();
    return (state, server);
  }

  /// Selama stamp belum dipotong, tidak ada jalan untuk membayar.
  void belumBisaBayar() {
    expect(find.widgetWithText(TombolUtama, 'Potong stamp'), findsOneWidget);
    for (final teks in ['Tunai', 'QRIS', 'Uang pas', 'Uang diterima', 'Kembalian', 'Selesai', 'Sudah dibayar']) {
      expect(find.text(teks), findsNothing, reason: teks);
    }
  }

  Future<void> selesaikan(WidgetTester tester) async {
    await tester.tap(find.text('Uang pas'));
    await tester.pump();
    await tester.tap(find.text('Selesai'));
    await waitFor(tester, find.text('Transaksi baru'));
    await tester.pumpAndSettle();
  }

  testWidgets('stamp gagal dipotong: tidak bisa membayar, pesannya tampil, dan reward bisa dihapus lalu dibayar biasa', (tester) async {
    final (state, server) = await bayarReward(tester);
    server.redeemError = 'Stamp belum cukup: 3 dari 10.';
    belumBisaBayar();
    await tester.tap(find.text('Potong stamp'));
    await waitFor(tester, find.text('Stamp belum cukup: 3 dari 10.'));
    await tester.pumpAndSettle();
    belumBisaBayar();

    await tester.tap(find.text('Ubah'));
    await tester.pumpAndSettle();
    await tester.tap(find.descendant(of: find.widgetWithText(ListTile, 'Americano (reward)'), matching: find.byIcon(Icons.remove)));
    await tester.pump();
    await tester.tap(find.text('Bayar Rp15.000'));
    await tester.pumpAndSettle();
    expect(find.text('Potong stamp'), findsNothing);
    await selesaikan(tester);
    final sale = (await tester.runAsync(state.history))!.single.payload;
    expect([for (final i in sale['items'] as List) i['is_reward']], [false]);
    expect(server.redeemed, isEmpty);
  });

  testWidgets('stamp berhasil dipotong: tepat satu kali, untuk transaksi yang tersimpan', (tester) async {
    final (state, server) = await bayarReward(tester);
    await tester.tap(find.text('Potong stamp'));
    await tester.tap(find.text('Potong stamp'), warnIfMissed: false); // ketukan kedua sebelum layar digambar ulang
    await waitFor(tester, find.text('Uang pas'));
    await tester.pumpAndSettle();
    await selesaikan(tester);
    final sale = (await tester.runAsync(state.history))!.single.payload;
    expect(sale['total'], 15000);
    expect([for (final i in sale['items'] as List) i['is_reward']], [false, true]);
    expect(server.redeemed, [sale['sale_id']]);
  });

  testWidgets('reward diganti sesudah stamp dipotong: harus dipotong lagi', (tester) async {
    final (state, _) = await bayarReward(tester);
    await tester.tap(find.text('Potong stamp'));
    await waitFor(tester, find.text('Uang pas'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Ubah'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bayar Rp15.000')); // reward yang sama: tidak perlu dipotong lagi
    await tester.pumpAndSettle();
    expect(find.text('Potong stamp'), findsNothing);

    await tester.tap(find.text('Ubah'));
    await tester.pumpAndSettle();
    state.cart.addReward(state.snapshot!.products[1], const []); // menu yang sama, tapi pilihan baru
    await tester.pump();
    await tester.tap(find.text('Bayar Rp15.000'));
    await tester.pumpAndSettle();
    belumBisaBayar();
    expect((await tester.runAsync(state.history))!, isEmpty);
  });

  testWidgets('layar Bayar: tambah member lewat pencarian, lalu stamp dan reward-nya tertulis', (tester) async {
    final (state, server) = (await tester.runAsync(open))!;
    server.members[phone] = {'code': 'K7F3X9QA', 'username': 'budikopi', 'stamp_balance': 12, 'rewards_available': 1, 'blocked': false};
    state.cart.add(state.snapshot!.products[1], const [], qty: 2);
    await tester.pumpWidget(app(PaymentPage(state)));
    await tester.tap(find.text('Tambah member'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, '081234567890');
    await tester.tap(find.byTooltip('Cari'));
    await waitFor(tester, find.text('budikopi'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Pakai untuk transaksi ini'));
    await tester.pumpAndSettle();
    expect((find.text('budikopi').evaluate().length, find.text('+2 stamp, bisa tukar reward').evaluate().length), (1, 1));
    await tester.tap(find.text('budikopi'));
    await tester.pumpAndSettle();
    expect(find.byType(CartPage), findsOneWidget);

    state.cart.setMember(const Member(code: 'ABCDEFGH', username: 'sari', blocked: true));
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('Kartu diblokir: tidak dapat stamp'), findsOneWidget);
  });

  testWidgets('layar member, QR kartu, dan "Berhasil" muat di HP kecil (360 x 640)', (tester) async {
    tester.view.physicalSize = const Size(720, 1280);
    tester.view.devicePixelRatio = 2;
    addTearDown(tester.view.reset);
    final (state, _) = (await tester.runAsync(open))!;
    state.cart
      ..add(state.snapshot!.products[1], const [])
      ..setMember(member.withCard('https://card.uji/a/${'x' * 43}'))
      ..addReward(state.snapshot!.products[1], const []);
    await tester.pumpWidget(app(CartPage(state)));
    await tester.pumpWidget(app(CardQrPage(state, state.cart.member!.cardUrl!, 'budikopi')));
    final sale = {
      ...state.cart.salePayload(snap: state.snapshot!, shiftId: 's', staffId: 'u-kasir', now: DateTime(2026),
          payment: {'method': 'CASH', 'tendered': 100000, 'change': 85000, 'reference': null}),
      'receipt_no': 'GRB01-3-261119-0042',
    };
    await tester.pumpWidget(app(SuccessPage(state, sale)));
    expect(find.text('budikopi · +1 stamp'), findsOneWidget);
    expect(tester.takeException(), isNull);
    await tester.tap(find.text('QR kartu member'));
    await tester.pumpAndSettle();
    expect(find.byType(QrImageView), findsOneWidget);
  });

  testWidgets('program stamp belum dimulai: tidak ada menu member', (tester) async {
    final (state, _) = (await tester.runAsync(open))!;
    state.snapshot = Snapshot(9, snapshotJson());
    state.cart.add(state.snapshot!.products[1], const []);
    await tester.pumpWidget(app(CartPage(state)));
    expect(find.text('Member'), findsNothing);
  });
}
