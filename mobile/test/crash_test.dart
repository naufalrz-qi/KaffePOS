import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/crash.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/sync/sync_engine.dart';
import 'package:sentry_flutter/sentry_flutter.dart';

import 'fake_server.dart';
import 'fixtures.dart';

/// Menampung isi paket yang akan dikirim ke Sentry.
class _Outgoing implements Transport {
  _Outgoing(this.options);

  final SentryOptions options;
  final sent = <String>[];

  @override
  Future<SentryId?> send(SentryEnvelope envelope) async {
    sent.add(utf8.decode(await envelope.envelopeStream(options).expand((b) => b).toList()));
    return envelope.header.eventId;
  }
}

void main() {
  late _Outgoing outgoing;

  setUp(() => Sentry.init((o) {
        withoutSalesData(o).dsn = 'https://uji@localhost/1';
        o.transport = outgoing = _Outgoing(o);
      }));
  tearDown(Sentry.close);

  Future<String?> report(Object error) async {
    outgoing.sent.clear();
    reportError(error, StackTrace.current);
    await pumpEventQueue();
    return outgoing.sent.firstOrNull;
  }

  test('laporan memuat jenis & lokasi error, tanpa isi transaksi (PRD K-31)', () async {
    final store = await memoryStore();
    Object? error;
    try {
      await store.db.insert('outbox', {'type': 'sale.completed', 'payload': 'Budi 0812345', 'created_at': 'x'});
    } catch (e) {
      error = e;
    }
    expect('$error', contains('Budi 0812345')); // error aslinya memang memuat data pelanggan
    final sent = (await report(error!))!;
    expect(sent, allOf(contains('SQLite 1299'), contains('crash_test.dart'))); // 1299 = NOT NULL
    expect(sent, isNot(contains('0812345')));

    expect(await report(StateError('Budi 0812345')), allOf(contains('StateError'), isNot(contains('0812345'))));
    expect(await report(ApiError(400, 'invalid_request', 'Budi 0812345')),
        allOf(contains('400 invalid_request'), isNot(contains('0812345'))));
  });

  test('teks di layar yang ikut rincian error Flutter dibuang', () async {
    final event = SentryEvent(contexts: Contexts()..['flutter_error_details'] = {'information': 'Text("Budi 0812345")'});
    await Sentry.captureEvent(event);
    expect(outgoing.sent.single, isNot(contains('0812345')));
  });

  test('gangguan internet tidak dilaporkan', () async {
    expect(await report(const SocketException('putus')), isNull);
    expect(await report(const FormatException('<html>502</html>')), isNull);
  });

  test('sync yang gagal terus dilaporkan sekali saja', () async {
    final server = FakeServer()..offline = true;
    final engine = SyncEngine(await memoryStore(), Api('http://server', client: server.client));
    await engine.sync();
    server.offline = false;
    server.failStatus = 400; // server menganggap kiriman app salah = bug app
    await engine.sync();
    await engine.sync();
    await pumpEventQueue();
    expect(outgoing.sent.single, contains('400 server_error'));
  });
}
