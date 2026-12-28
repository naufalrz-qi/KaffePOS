import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/config.dart';
import 'package:kasir/data/sales_store.dart';
import 'package:kasir/data/store.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/sync/sync_engine.dart';

import 'fake_server.dart';
import 'fixtures.dart';

void main() {
  late Store store;
  late FakeServer server;
  late SyncEngine engine;
  final now = DateTime.utc(2026, 11, 19, 3, 0, 10); // 10 detik di depan jam server

  setUp(() async {
    store = await memoryStore();
    server = FakeServer();
    engine = SyncEngine(store, Api('http://server/api/v1', client: server.client, token: 'token-uji'), clock: () => now);
  });

  Future<void> addEvents(int n) => store.db.transaction((tx) async {
        for (var i = 0; i < n; i++) {
          await store.addEvent(tx, 'cash.moved', {'n': i}, now);
        }
      });

  test('push per 100 event berurutan, lalu ambil snapshot master', () async {
    await addEvents(250);
    expect(await engine.sync(), SyncOutcome.ok);
    expect([for (final e in server.pushed) (e['data'] as Map)['n']], List.generate(250, (i) => i));
    expect(server.pushBatchSizes, [100, 100, 50]);
    expect(server.pendingAfter, [150, 50, 0]);
    expect(await store.pendingCount(), 0);
    expect((await store.loadSnapshot())!.version, 5);
    expect(await store.meta('last_sync_at'), '2026-11-19T03:00:10.000Z');
    expect(await store.meta('clock_skew_ms'), '-10000');
    expect(server.requests.first.headers['Authorization'], 'Bearer token-uji');
    expect(server.requests.first.headers['X-App-Version'], appVersion);
  });

  test('jaringan putus tepat sesudah kirim: sisa botol dari jawabannya sudah tersimpan', () async {
    server
      ..stock = {'p-americano': 4}
      ..statusFor = (_) {
        server.offline = true;
        return 'ok';
      };
    await addEvents(1);
    expect(await engine.sync(), SyncOutcome.offline);
    expect([await store.pendingCount(), await store.stock()], [0, {'p-americano': 4}]);
  });

  test('semua hasil retry: berhenti tanpa mengulang, data tetap antre', () async {
    server.statusFor = (_) => 'retry';
    await addEvents(150);
    expect(await engine.sync(), SyncOutcome.ok);
    expect(server.pushBatchSizes, [100]);
    expect(await store.pendingCount(), 150);
  });

  test('event ditolak ditandai dan tidak dikirim ulang', () async {
    server.statusFor = (e) => (e['data'] as Map)['n'] == 1 ? 'rejected' : 'ok';
    await addEvents(3);
    await engine.sync();
    await engine.sync();
    expect(server.pushed, hasLength(3));
    expect((await store.rejected()).single.lastError, 'uji: rejected');
  });

  test('void untuk penjualan yang ditolak server tidak antre selamanya', () async {
    // Seperti server asli: penjualan yang ditolak tidak tersimpan, jadi void-nya selalu dibalas retry.
    server.statusFor = (e) => e['type'] == 'sale.completed' ? 'rejected' : 'retry';
    Future<void> add(String type, String saleId) =>
        store.db.transaction((tx) => store.addEvent(tx, type, {'sale_id': saleId}, now));
    await add('sale.completed', 's1');
    await add('sale.voided', 's1'); // di-void sebelum sync
    await add('sale.completed', 's2');
    await add('sale.voided', 's3'); // penjualannya tidak ditolak: tetap antre
    await engine.sync();
    expect([for (final e in await store.pendingBatch(9)) e.payload], ['{"sale_id":"s3"}']);
    await add('sale.voided', 's2'); // di-void setelah penolakan diketahui
    await engine.sync();
    expect(await store.pendingCount(), 1);
    expect([for (final e in await store.rejected()) e.type],
        ['sale.voided', 'sale.completed', 'sale.voided', 'sale.completed']);
  });

  test('server dipulihkan dari backup: event yang sudah terkirim dikirim ulang sekali saja', () async {
    await addEvents(2);
    await engine.sync();
    server.snapshot['resend_requested_at'] = '2026-11-19T05:00:00+00:00';
    server.masterVersion = 1005;
    await engine.sync(); // tahu ada permintaan
    expect(await store.pendingCount(), 2);
    await engine.sync(); // kirim ulang
    expect([for (final e in server.pushed) (e['data'] as Map)['n']], [0, 1, 0, 1]);
    server.masterVersion++; // menu berubah lagi: permintaan yang sama tidak diulang
    await engine.sync();
    expect(await store.pendingCount(), 0);
    server.snapshot['resend_requested_at'] = '2026-11-20T05:00:00+00:00';
    server.masterVersion++;
    await engine.sync();
    expect(await store.pendingCount(), 2);
  });

  test('snapshot tidak diunduh ulang jika versinya sama', () async {
    await engine.sync();
    await engine.sync();
    expect(server.snapshotsSent, 1);
  });

  test('device dicabut (401) ditandai', () async {
    server.failStatus = 401;
    expect(await engine.sync(), SyncOutcome.revoked);
    expect(await store.meta('revoked'), 'device_revoked');
  });

  test('jaringan putus: diam, data tetap antre', () async {
    server.offline = true;
    await addEvents(2);
    expect(await engine.sync(), SyncOutcome.offline);
    expect(await store.pendingCount(), 2);
  });

  test('aktivasi: kode salah jadi ApiError, kode benar memberi token', () async {
    final api = Api('http://server/api/v1', client: server.client);
    await expectLater(api.activate('SALAH123'), throwsA(isA<ApiError>().having((e) => e.code, 'code', 'invalid_code')));
    expect((await api.activate('K7F3X9QA'))['token'], 'token-uji');
  });
}
