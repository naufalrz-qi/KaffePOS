import 'dart:async';
import 'dart:io';

import 'package:http/http.dart' show ClientException;
import 'package:sentry_flutter/sentry_flutter.dart';
import 'package:sqflite/sqflite.dart' show DatabaseException;

import 'sync/api.dart';

/// Laporan crash & error ke Sentry (PRD K-31). DSN diisi saat build (rilis.json); tanpa DSN, seperti di dev dan test,
/// tidak ada yang dikirim. Pelapor yang gagal start tidak boleh menghalangi kasir berjualan.
Future<void> startCrashReports() async {
  try {
    await SentryFlutter.init((o) => withoutSalesData(o)..dsn = const String.fromEnvironment('SENTRY_DSN'));
  } catch (_) {}
}

/// PRD K-31: tanpa nama, no HP, atau isi transaksi. Pesan error bisa memuat ketiganya: SQLite menulis argumen INSERT,
/// FormatException menulis JSON dari server, rincian error Flutter menulis teks di layar. Jadi yang dikirim hanya jenis
/// error, lokasinya di kode, model HP, dan versi app, plus pesan yang pasti tanpa data ([_safeText]).
T withoutSalesData<T extends SentryOptions>(T options) => options
  ..maxBreadcrumbs = 0
  ..beforeSend = (event, _) {
    for (final e in event.exceptions ?? const <SentryException>[]) {
      e.value = _safeText(e.throwable);
    }
    event.contexts.remove('flutter_error_details');
    return event..message = null;
  };

String? _safeText(Object? error) => switch (error) {
      DatabaseException() => 'SQLite ${error.getResultCode()}', // arti kodenya: sqlite.org/rescode.html
      TypeError() => '$error', // hanya nama tipe
      ApiError() => '${error.status} ${error.code}',
      _ => null,
    };

/// Laporkan error yang sudah ditangani di layar. Internet putus dan halaman error proxy bukan error: app ini offline-first.
void reportError(Object error, StackTrace stack) {
  if (error is IOException || error is TimeoutException || error is ClientException || error is FormatException) return;
  unawaited(Sentry.captureException(error, stackTrace: stack));
}
