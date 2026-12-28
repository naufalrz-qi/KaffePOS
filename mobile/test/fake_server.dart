import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'fixtures.dart';

const serverTime = '2026-11-19T03:00:00.000Z';

http.Response _json(Object body, int status) =>
    http.Response(jsonEncode(body), status, headers: {'content-type': 'application/json; charset=utf-8'});

/// Server palsu untuk /device/activate, /sync/push, /sync/master, dan /products/{id}/photo (kontrak desain §5).
class FakeServer {
  int masterVersion = 5;
  String minAppVersion = '1.0.0';
  Map<String, dynamic> snapshot = snapshotJson();
  Map<String, List<int>> photos = {}; // id produk → isi foto
  Map<String, int>? stock = {}; // id produk → sisa botol; null = server versi lama
  String Function(Map<String, dynamic> event) statusFor = (_) => 'ok';
  int? failStatus;
  bool offline = false;
  int snapshotsSent = 0;
  Map<String, Map<String, dynamic>> members = {}; // no HP → jawaban lookup
  String? redeemError;
  final redeemed = <String>[];
  final pushed = <Map<String, dynamic>>[];
  final pushBatchSizes = <int>[];
  final pendingAfter = <int>[];
  final requests = <http.Request>[];

  late final client = MockClient((request) async {
    requests.add(request);
    if (offline) throw http.ClientException('jaringan putus');
    if (failStatus != null) {
      return _json({'error': failStatus == 401 ? 'device_revoked' : 'server_error', 'message': 'gagal'}, failStatus!);
    }
    final path = request.url.path;
    if (path.endsWith('/device/activate')) {
      return (jsonDecode(request.body) as Map)['code'] == 'K7F3X9QA'
          ? _json({
              'token': 'token-uji',
              'device': {'id': 'd1', 'number': 3},
              'outlet': {'id': 'o1', 'code': 'GRB01', 'name': 'Gerobak Sudirman'},
            }, 200)
          : _json({'error': 'invalid_code', 'message': 'Kode aktivasi salah, kedaluwarsa, atau sudah dipakai'}, 400);
    }
    if (path.endsWith('/sync/push')) {
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      final events = (body['events'] as List).cast<Map<String, dynamic>>();
      pushed.addAll(events);
      pushBatchSizes.add(events.length);
      pendingAfter.add(body['pending_after'] as int);
      return _json({
        'results': [
          for (final e in events)
            {
              'id': e['id'],
              'status': statusFor(e),
              if (statusFor(e) == 'rejected' || statusFor(e) == 'retry') 'reason': 'uji: ${statusFor(e)}',
            },
        ],
        'server_time': serverTime,
        'master_version': masterVersion,
        'stock': ?stock,
      }, 200);
    }
    if (path.endsWith('/members/lookup')) {
      final member = members[(jsonDecode(request.body) as Map)['phone']];
      return _json({'found': member != null, 'member': member}, 200);
    }
    if (path.endsWith('/loyalty/redeem')) {
      if (redeemError != null) return _json({'error': 'insufficient_stamps', 'message': redeemError}, 409);
      redeemed.add((jsonDecode(request.body) as Map)['sale_id'] as String);
      return _json({'ok': true, 'stamps_used': 10, 'stamp_balance': 2}, 200);
    }
    if (path.endsWith('/photo')) {
      final bytes = photos[request.url.pathSegments.reversed.elementAt(1)];
      return bytes == null
          ? _json({'error': 'not_found', 'message': 'Foto produk tidak ada'}, 404)
          : http.Response.bytes(bytes, 200, headers: {'content-type': 'image/jpeg'});
    }
    final version = int.parse(request.url.queryParameters['version']!);
    final body = {'version': masterVersion, 'server_time': serverTime, 'min_app_version': minAppVersion, 'stock': ?stock};
    if (version == masterVersion) return _json({...body, 'changed': false}, 200);
    snapshotsSent++;
    return _json({...body, 'changed': true, 'snapshot': snapshot}, 200);
  });
}
