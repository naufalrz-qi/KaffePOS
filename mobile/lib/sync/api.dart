import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../config.dart';
import '../core/member.dart';

/// Error dari server berformat {"error": kode, "message": teks} (desain §5).
class ApiError implements Exception {
  ApiError(this.status, this.code, this.message);

  final int status;
  final String code, message;

  @override
  String toString() => '$code: $message';
}

/// Klien API mobile /api/v1. Halaman error non-JSON (mis. 502 dari proxy) muncul sebagai FormatException
/// dan diperlakukan seperti gangguan jaringan oleh SyncEngine.
class Api {
  Api(this.base, {http.Client? client, this.token}) : _client = client ?? http.Client();

  final String base;
  final http.Client _client;
  String? token;

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        'X-App-Version': appVersion,
        if (token != null) 'Authorization': 'Bearer $token',
      };

  Future<Map<String, dynamic>> _send(String path, {Object? body, int seconds = 30}) async {
    final uri = Uri.parse('$base$path');
    final res = await (body == null
            ? _client.get(uri, headers: _headers)
            : _client.post(uri, headers: _headers, body: jsonEncode(body)))
        .timeout(Duration(seconds: seconds));
    final data = jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
    if (res.statusCode >= 400) {
      throw ApiError(res.statusCode, '${data['error'] ?? 'http_${res.statusCode}'}', '${data['message'] ?? ''}');
    }
    return data;
  }

  /// POST /device/activate (tanpa token).
  Future<Map<String, dynamic>> activate(String code) => _send('/device/activate', body: {'code': code, 'app_version': appVersion});

  /// GET /sync/master?version=…
  Future<Map<String, dynamic>> master(int version) => _send('/sync/master?version=$version');

  /// GET /products/{id}/photo: byte JPEG.
  Future<Uint8List> photo(String productId) async {
    final res = await _client.get(Uri.parse('$base/products/$productId/photo'), headers: _headers).timeout(const Duration(seconds: 30));
    if (res.statusCode != 200) throw ApiError(res.statusCode, 'http_${res.statusCode}', 'Foto produk tidak bisa diunduh');
    return res.bodyBytes;
  }

  /// POST /sync/push, maksimal 100 event.
  Future<Map<String, dynamic>> push(List<Map<String, Object?>> events, int pendingAfter) =>
      _send('/sync/push', body: {'pending_after': pendingAfter, 'events': events});

  /// POST /members/lookup dengan kode kartu atau no HP. null = tidak terdaftar. Pelanggan sedang menunggu, jadi
  /// batas waktunya pendek; gagal = lanjut seperti offline.
  Future<Member?> lookup({String? code, String? phone}) async {
    final res = await _send('/members/lookup', body: {'code': code ?? '', 'phone': phone ?? ''}, seconds: 8);
    return res['found'] == true ? Member.found(res['member'] as Map<String, dynamic>, phone: phone) : null;
  }

  /// POST /loyalty/redeem; aman diulang untuk [saleId] yang sama. Hasilnya saldo stamp setelah dipotong.
  Future<int> redeem(String saleId, String memberCode, String productId) async =>
      (await _send('/loyalty/redeem',
          body: {'sale_id': saleId, 'member_code': memberCode, 'product_id': productId}, seconds: 15))['stamp_balance'] as int;
}
