import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/data/store.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/sync/sync_engine.dart';

import 'fake_server.dart';
import 'fixtures.dart';

class MemoryTokenStore implements TokenStore {
  String? value;

  @override
  Future<String?> read() async => value;

  @override
  Future<void> write(String? token) async => value = token;
}

void main() {
  late FakeServer server;
  late Store store;
  late MemoryTokenStore tokens;
  late AppState state;
  var clock = DateTime.utc(2026, 11, 19, 3); // 10:00 WIB

  setUp(() async {
    clock = DateTime.utc(2026, 11, 19, 3);
    server = FakeServer();
    store = await memoryStore();
    tokens = MemoryTokenStore();
    state = AppState(store: store, api: Api('http://server/api/v1', client: server.client), tokens: tokens,
        clock: () => clock, autoSync: false);
    await state.init();
  });

  Future<void> activateAndLogin() async {
    await state.activate('K7F3X9QA');
    expect(await state.login(state.snapshot!.staffById('u-kasir')!, '111111'), isNull);
  }

  test('aktivasi: kode salah ditolak, kode benar menyimpan token dan mengunduh snapshot', () async {
    await expectLater(state.activate('SALAH123'), throwsA(isA<ApiError>()));
    expect(state.activated, isFalse);
    await state.activate(' k7f3x9qa ');
    expect(tokens.value, 'token-uji');
    expect(state.activated && state.online, isTrue);
    expect(state.snapshot!.outlet.code, 'GRB01');
  });

  test('PIN salah 5 kali mengunci login 5 menit', () async {
    await state.activate('K7F3X9QA');
    final andi = state.snapshot!.staffById('u-kasir')!;
    for (var sisa = 4; sisa >= 1; sisa--) {
      expect(await state.login(andi, '000000'), 'PIN salah. Sisa $sisa kesempatan.');
    }
    expect(await state.login(andi, '000000'), contains('dikunci 5 menit'));
    expect(await state.login(andi, '111111'), contains('Coba lagi 5 menit'));
    clock = clock.add(const Duration(minutes: 5, seconds: 1));
    expect(await state.login(andi, '111111'), isNull);
    expect(state.staff, andi);
  });

  test('alur shift lengkap menghasilkan event berurutan lalu terkirim', () async {
    await activateAndLogin();
    await state.openShift(100000);
    state.cart.add(state.snapshot!.products[1], const []); // Americano 15.000
    clock = clock.add(const Duration(seconds: 25));
    final sale = await state.checkout({'method': 'CASH', 'tendered': 20000, 'change': 5000, 'reference': null});
    expect(sale['receipt_no'], 'GRB01-3-261119-0001');
    expect(state.cart.isEmpty, isTrue);
    await state.moveCash('OUT', 2000, 'es batu');
    await state.voidSale((await state.history()).single, 'salah input');
    expect((await state.recap()).expected, 98000);
    await state.closeShift(98000);
    expect(state.shift, isNull);
    expect([for (final e in await store.pendingBatch(100)) e.type],
        ['shift.opened', 'sale.completed', 'cash.moved', 'sale.voided', 'shift.closed']);
    expect(state.pending, 5);

    expect(await state.syncNow(), SyncOutcome.ok);
    expect(state.pending, 0);
    expect(server.pushed.last['type'], 'shift.closed');
    expect(server.pushed[1]['data'], allOf(containsPair('duration_s', 25), containsPair('online', true)));
    expect(server.pushed.last['data'], allOf(containsPair('sales_count', 0), containsPair('sales_total', 0)));
  });

  test('sisa botol: ikut turun saat offline, lalu mengikuti server', () async {
    server.stock = {'p-americano': 5};
    await activateAndLogin();
    await state.openShift(0);
    expect(state.stock, {'p-americano': 5});

    server.offline = true;
    state.cart.add(state.snapshot!.products[1], const [], qty: 6);
    await state.checkout({'method': 'CASH', 'amount': 90000});
    await state.syncNow();
    expect(state.stock, {'p-americano': -1});

    server
      ..offline = false
      ..stock = {'p-americano': 2}; // HP lain juga menjual, lalu ada kiriman
    await state.syncNow();
    expect([state.pending, state.stock], [0, {'p-americano': 2}]);

    server.stock = null; // server versi lama
    await state.syncNow();
    expect(state.stock, isEmpty);
  });

  test('shift > 24 jam: transaksi baru ditahan, keranjang yang sudah terisi boleh diselesaikan', () async {
    await activateAndLogin();
    expect(state.mustCloseShift, isFalse); // belum ada shift
    await state.openShift(0);
    clock = clock.add(const Duration(hours: 24));
    expect(state.mustCloseShift, isFalse);
    clock = clock.add(const Duration(seconds: 1));
    expect(state.mustCloseShift, isTrue);
    state.cart.add(state.snapshot!.products[1], const []);
    expect(state.mustCloseShift, isFalse);
    state.cart.clear();
    await state.closeShift(0);
    expect(state.mustCloseShift, isFalse);
  });

  test('foto menu: diunduh sekali per isi, yang hilang dilewati, yang lama dibuang', () async {
    int downloads() => server.requests.where((r) => r.url.path.endsWith('/photo')).length;
    void menu(Map<String, String?> hashes) {
      server.snapshot = snapshotJson();
      for (final p in server.snapshot['products'] as List) {
        p['photo'] = hashes[p['id']];
      }
      server.masterVersion++;
    }

    menu({'p-eskopi': 'hash-hilang', 'p-americano': 'hash-a'});
    server.photos = {'p-americano': [1, 2, 3]};
    await activateAndLogin();
    await state.refreshPhotos();
    expect(state.photos, {'hash-a': [1, 2, 3]}); // 404 untuk es kopi tidak menggagalkan foto lain

    final before = downloads();
    server.photos['p-eskopi'] = [4];
    await state.syncNow();
    await state.refreshPhotos();
    expect(downloads() - before, 1); // hanya yang belum ada

    menu({'p-americano': 'hash-b'});
    server.photos['p-americano'] = [5];
    await state.syncNow();
    await state.refreshPhotos();
    expect(state.photos, {'hash-b': [5]});
    expect(await store.photos(), {'hash-b': [5]}); // tersimpan di HP: tetap tampil saat offline

    menu({'p-americano': 'hash-c'});
    await state.syncNow();
    server.offline = true;
    await state.refreshPhotos(); // jaringan putus: tidak melempar error
    expect(await state.resetDevice(), isTrue);
    expect([state.photos, await store.photos()], [isEmpty, isEmpty]);
  });

  test('persetujuan manager untuk void & diskon', () async {
    server.snapshot = snapshotJson(voidNeedsManager: true);
    await activateAndLogin();
    expect(state.voidNeedsApproval && state.discountNeedsApproval, isTrue);
    final (manager, error) = await state.approve('222222');
    expect(manager!.name, 'Bu Sari');
    expect(error, isNull);
    expect((await state.approve('111111')).$1, isNull); // PIN kasir bukan PIN manager
  });

  test('versi app terlalu lama: buka shift ditolak, walau data master tidak berubah', () async {
    await activateAndLogin();
    expect(state.needsUpdate, isFalse);
    server.minAppVersion = '9.0.0';
    await state.syncNow();
    expect(state.needsUpdate, isTrue);
    await expectLater(state.openShift(0), throwsStateError);
    server.minAppVersion = '1.0.0'; // salah setting di server dikoreksi
    await state.syncNow();
    expect(state.needsUpdate, isFalse);
    expect(server.snapshotsSent, 1);
    expect(compareVersions('1.0.0', '1.0.1'), -1);
    expect(compareVersions('1.10.0', '1.9.9'), 1);
    expect(compareVersions('1.0', '1.0.0'), 0);
  });

  test('reset device ditolak selama shift terbuka atau ada data belum terkirim', () async {
    await activateAndLogin();
    await state.openShift(0);
    expect(await state.resetDevice(), isFalse);
    await state.closeShift(0);
    expect(await state.resetDevice(), isFalse); // dua event belum terkirim
    await state.syncNow();
    expect(await state.resetDevice(), isTrue);
    expect([state.activated, tokens.value, await store.loadSnapshot()], [false, null, null]);
  });

  test('device dicabut: status revoked dan reset tetap boleh', () async {
    await activateAndLogin();
    await state.openShift(0);
    server.failStatus = 401;
    expect(await state.syncNow(), SyncOutcome.revoked);
    expect(state.revoked && !state.online, isTrue);
    expect(await state.resetDevice(), isTrue);
  });

  test('peringatan jam HP dan data tertunda > 24 jam', () async {
    state.clockSkewMs = -4 * 60 * 1000;
    expect(state.clockWarning, isFalse);
    state.clockSkewMs = 6 * 60 * 1000;
    expect(state.clockWarning, isTrue);
    state.oldestPending = clock.subtract(const Duration(hours: 23));
    expect(state.stalePending, isFalse);
    clock = clock.add(const Duration(hours: 2));
    expect(state.stalePending, isTrue);
  });
}
