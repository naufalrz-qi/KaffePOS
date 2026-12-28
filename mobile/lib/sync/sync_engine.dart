import 'dart:math' as math;

import 'package:flutter/foundation.dart';

import '../core/format.dart';
import '../crash.dart';
import '../data/store.dart';
import 'api.dart';

enum SyncOutcome { ok, offline, revoked, busy }

/// Satu siklus sync (desain §6.3): kirim outbox dulu (per 100 event), lalu cek versi master.
/// Aman dijalankan bersamaan dari foreground & background karena server idempotent.
class SyncEngine {
  SyncEngine(this.store, this.api, {DateTime Function()? clock}) : _clock = clock ?? DateTime.now;

  final Store store;
  final Api api;
  final DateTime Function() _clock;
  bool _running = false;
  String? _reported;

  Future<SyncOutcome> sync() async {
    if (_running) return SyncOutcome.busy;
    _running = true;
    try {
      while (true) {
        final batch = await store.pendingBatch(100);
        if (batch.isEmpty) break;
        final pending = await store.pendingCount();
        final res = await api.push([for (final e in batch) e.toEvent()], math.max(0, pending - batch.length));
        final results = res['results'] as List;
        await store.applyResults(results, stock: res['stock']);
        if (results.every((r) => r['status'] == 'retry')) break; // tidak ada kemajuan; coba lagi siklus berikutnya
      }
      final master = await api.master(await store.snapshotVersion());
      if (master['changed'] == true) {
        await store.saveSnapshot(master['version'] as int, master['snapshot'] as Map<String, dynamic>);
      }
      await store.saveStock(master['stock']);
      await store.setMeta('min_app_version', master['min_app_version'] as String?);
      final now = _clock().toUtc();
      await store.setMeta('last_sync_at', isoUtc(now));
      await store.setMeta('clock_skew_ms', '${DateTime.parse(master['server_time'] as String).difference(now).inMilliseconds}');
      await store.setMeta('revoked', null);
      await store.setMeta('last_error', null);
      return SyncOutcome.ok;
    } on ApiError catch (e, st) {
      if (e.status == 401) {
        await store.setMeta('revoked', e.code);
        return SyncOutcome.revoked;
      }
      return _failed(e, st);
    } catch (e, st) {
      return _failed(e, st);
    } finally {
      _running = false;
    }
  }

  /// Jaringan putus, timeout, atau server mati: diam, coba lagi di pemicu berikutnya (desain §6.3).
  /// Error lain dilaporkan (PRD K-31) sekali per gangguan, bukan tiap 5 menit, supaya kuota gratisnya tidak habis.
  Future<SyncOutcome> _failed(Object e, StackTrace st) async {
    debugPrint('sync gagal: $e');
    if (_reported != '$e') reportError(e, st);
    _reported = '$e';
    await store.setMeta('last_error', '$e');
    return SyncOutcome.offline;
  }
}
