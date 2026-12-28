import 'dart:async';
import 'dart:typed_data';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../config.dart';
import '../core/cart.dart';
import '../core/format.dart';
import '../core/member.dart';
import '../core/pin.dart';
import '../data/db.dart';
import '../data/sales_store.dart';
import '../data/snapshot.dart';
import '../data/store.dart';
import '../print/printer.dart';
import '../sync/api.dart';
import '../sync/sync_engine.dart';

/// Token device di penyimpanan aman HP (desain §9). Test memakai pengganti di memori.
class TokenStore {
  const TokenStore();

  static final _storage = FlutterSecureStorage();

  Future<String?> read() => _storage.read(key: 'device_token');

  Future<void> write(String? token) =>
      token == null ? _storage.delete(key: 'device_token') : _storage.write(key: 'device_token', value: token);
}

/// -1 jika a < b, 0 jika sama, 1 jika a > b (versi x.y.z).
int compareVersions(String a, String b) {
  List<int> parts(String v) => [for (final p in v.split('.')) int.tryParse(p) ?? 0];
  final pa = parts(a), pb = parts(b);
  for (var i = 0; i < 3; i++) {
    final x = i < pa.length ? pa[i] : 0, y = i < pb.length ? pb[i] : 0;
    if (x != y) return x < y ? -1 : 1;
  }
  return 0;
}

/// Pusat state app kasir. UI membaca field-nya lewat ListenableBuilder dan memanggil method-nya.
class AppState extends ChangeNotifier {
  AppState({
    required this.store,
    required this.api,
    this.tokens = const TokenStore(),
    DateTime Function()? clock,
    this.autoSync = true,
  })  : _clock = clock ?? DateTime.now,
        engine = SyncEngine(store, api, clock: clock);

  /// Buka database HP, bersihkan data lama, dan muat status. Dipanggil sekali di main().
  static Future<AppState> open() async {
    final store = Store(await openDb(await dbPath()));
    await store.cleanup(DateTime.now());
    final state = AppState(store: store, api: Api(apiBase));
    await state.init();
    await state.printer.load();
    return state;
  }

  final Store store;
  final Api api;
  final TokenStore tokens;
  final SyncEngine engine;
  final bool autoSync;
  final DateTime Function() _clock;
  late final cart = Cart(_clock)..addListener(_releaseIfDropped);
  late final printer = PrinterSettings(store);

  bool activated = false;
  Snapshot? snapshot;
  Staff? staff;
  Shift? shift;
  Map<String, Uint8List> photos = {}; // foto menu: hash → JPEG
  Map<String, int> stock = {}; // sisa botol per id menu, boleh minus; menu yang tidak ada di sini tidak dihitung

  bool online = false;
  bool revoked = false;
  int pending = 0;
  int rejectedCount = 0;
  DateTime? lastSyncAt;
  DateTime? oldestPending;
  int clockSkewMs = 0;
  String minAppVersion = '0.0.0';

  DateTime now() => _clock().toUtc();

  Future<void> init() async {
    api.token = await tokens.read();
    activated = api.token != null;
    photos = await store.photos();
    await store.releaseRedeem(now()); // app mati setelah stamp dipotong, sebelum transaksinya tersimpan
    await load();
  }

  /// Muat ulang snapshot (jika versinya berubah, mis. oleh sync background), shift aktif, dan status sync.
  Future<void> load() async {
    if (snapshot?.version != await store.snapshotVersion()) snapshot = await store.loadSnapshot();
    shift = await store.openShift();
    stock = await store.stock();
    pending = await store.pendingCount();
    rejectedCount = (await store.rejected()).length;
    oldestPending = DateTime.tryParse(await store.oldestPendingAt() ?? '');
    lastSyncAt = DateTime.tryParse(await store.meta('last_sync_at') ?? '');
    clockSkewMs = int.tryParse(await store.meta('clock_skew_ms') ?? '') ?? 0;
    minAppVersion = await store.meta('min_app_version') ?? '0.0.0';
    revoked = await store.meta('revoked') != null;
    notifyListeners();
  }

  // ---- Peringatan (PRD K-27..K-29) & izin
  bool get clockWarning => clockSkewMs.abs() > const Duration(minutes: 5).inMilliseconds;
  bool get stalePending => oldestPending != null && now().difference(oldestPending!) > const Duration(hours: 24);
  bool get needsUpdate => compareVersions(appVersion, minAppVersion) < 0;
  /// Shift > 24 jam wajib ditutup sebelum transaksi baru (PRD K-05); keranjang yang sudah terisi boleh diselesaikan.
  bool get mustCloseShift =>
      cart.isEmpty && shift != null && now().difference(shift!.openedAt) > const Duration(hours: 24);
  bool get discountNeedsApproval => !staff!.canDiscount && !staff!.isManager;
  bool get voidNeedsApproval => snapshot!.outlet.voidNeedsManager && !staff!.isManager;

  // ---- Aktivasi (PRD K-01)
  /// Melempar [ApiError] (mis. `invalid_code`) atau error jaringan; UI menampilkan pesannya.
  Future<void> activate(String code) async {
    final res = await api.activate(code.trim().toUpperCase());
    api.token = res['token'] as String;
    await tokens.write(api.token);
    await store.setMeta('revoked', null);
    activated = true;
    await syncNow();
  }

  // ---- PIN (PRD K-02): salah 5× → kunci 5 menit. Status kunci di database supaya tetap berlaku setelah app ditutup.
  Future<String?> _checkWithLock(Future<bool> Function() check) async {
    final lockedUntil = DateTime.tryParse(await store.meta('pin_locked_until') ?? '');
    if (lockedUntil != null && lockedUntil.isAfter(now())) {
      final minutes = (lockedUntil.difference(now()).inSeconds + 59) ~/ 60;
      return 'Terlalu banyak PIN salah. Coba lagi $minutes menit lagi.';
    }
    if (await check()) {
      await store.setMeta('pin_fails', null);
      return null;
    }
    final fails = int.parse(await store.meta('pin_fails') ?? '0') + 1;
    if (fails >= 5) {
      await store.setMeta('pin_fails', null);
      await store.setMeta('pin_locked_until', isoUtc(now().add(const Duration(minutes: 5))));
      return 'PIN salah 5 kali. Login dikunci 5 menit.';
    }
    await store.setMeta('pin_fails', '$fails');
    return 'PIN salah. Sisa ${5 - fails} kesempatan.';
  }

  /// Login staf. Mengembalikan null jika berhasil, atau pesan kesalahan.
  Future<String?> login(Staff s, String pin) async {
    final error = await _checkWithLock(() => checkPin(pin, s.pinHash));
    if (error == null) {
      staff = s;
      notifyListeners();
    }
    return error;
  }

  /// Persetujuan manager/owner lewat PIN untuk diskon & void (PRD K-09, K-14).
  Future<(Staff?, String?)> approve(String pin) async {
    Staff? approver;
    final error = await _checkWithLock(() async {
      for (final m in snapshot!.staff.where((s) => s.isManager)) {
        if (await checkPin(pin, m.pinHash)) {
          approver = m;
          return true;
        }
      }
      return false;
    });
    return (approver, error);
  }

  void logout() {
    staff = null;
    cart.clear();
    notifyListeners();
  }

  // ---- Shift & kas (PRD K-03..K-05)
  Future<void> openShift(int openingCash) async {
    if (needsUpdate) throw StateError('Versi aplikasi terlalu lama; update dulu sebelum buka shift.');
    await store.startShift(staffId: staff!.id, openingCash: openingCash, now: now());
    await _afterWrite();
  }

  Future<void> moveCash(String direction, int amount, String note, [Map<String, String> jenis = const {}]) async {
    await store.moveCash(shiftId: shift!.id, staffId: staff!.id, direction: direction, amount: amount, note: note, jenis: jenis, now: now());
    await _afterWrite();
  }

  /// Menu yang dihitung stoknya, urut seperti di layar jualan. Kosong = layar barang rusak dan hitung botol tidak ditampilkan.
  List<Product> get stockedProducts => [for (final p in snapshot!.products) if (stock.containsKey(p.id)) p];

  Future<void> wasteBottles(Map<String, int> bottles, String note) async {
    await store.addBottles('stock.wasted', bottles, shiftId: shift!.id, staffId: staff!.id, note: note, now: now());
    await _afterWrite();
  }

  Future<ShiftRecap> recap() => store.recap(shift!);

  Future<void> closeShift(int countedCash, [Map<String, int> bottles = const {}]) async {
    await store.closeShift(shift: shift!, staffId: staff!.id, countedCash: countedCash, bottles: bottles, now: now());
    await _afterWrite();
  }

  // ---- Transaksi (PRD K-10..K-15)
  /// Simpan penjualan ke SQLite (commit) SEBELUM layar "Berhasil" dan struk (PRD K-11).
  Future<Map<String, dynamic>> checkout(Map<String, Object?> payment) async {
    final snap = snapshot!;
    final sale = {
      ...cart.salePayload(snap: snap, shiftId: shift!.id, staffId: staff!.id, now: now(), payment: payment),
      'online': online, // data ukur pilot (PRD K-30)
    };
    final saved = await store.saveSale(sale,
        outletCode: snap.outlet.code, deviceNo: snap.deviceNo, timezone: snap.outlet.timezone, now: now());
    cart.clear();
    await _afterWrite();
    return saved;
  }

  Future<void> voidSale(SaleRow sale, String reason, {Staff? approvedBy}) async {
    await store.voidSale(saleId: sale.id, staffId: staff!.id, approvedById: approvedBy?.id, reason: reason, now: now());
    await _afterWrite();
  }

  Future<List<SaleRow>> history() => store.history();

  // ---- Member & stamp (PRD K-21..K-25)
  StampRule? get stampRule => snapshot?.stampRule;

  /// Produk yang bisa ditukar dan memang dijual di outlet ini.
  List<Product> get rewardProducts =>
      [for (final p in snapshot!.products) if (stampRule?.rewardIds.contains(p.id) ?? false) p];

  /// Cari member; null = tidak terdaftar. Tanpa internet hasilnya hanya kode/no HP itu sendiri, yang dicocokkan
  /// server saat sync.
  Future<Member?> findMember({String? code, String? phone}) async {
    try {
      final found = await api.lookup(code: code, phone: phone);
      online = true;
      return found;
    } catch (e) {
      debugPrint('cari member gagal: ${e.runtimeType}');
      return Member(code: code, phone: phone);
    }
  }

  /// Simpan pendaftaran (juga offline) dan pasang membernya. Dipanggil hanya setelah kasir mencentang persetujuan.
  Future<Member> registerMember(String phone, String username) async {
    final token = newActivationToken();
    await store.addMemberEvent('member.registered', {
      'phone': phone, 'username': username, 'registered_at': isoUtc(now()),
      'consent_version': stampRule!.termsVersion, 'activation_token': token,
    }, now());
    final member = Member(phone: phone, username: username, cardUrl: _cardUrl(token));
    cart.setMember(member);
    await _afterWrite();
    return member;
  }

  /// QR kartu baru untuk pelanggan yang ganti HP (PRD K-25). Kartu lamanya mati begitu event ini sampai di server.
  Future<Member> reissueCard(Member member) async {
    final token = newActivationToken();
    await store.addMemberEvent('card.issued', {
      'member_code': member.code, 'staff_id': staff!.id, 'issued_at': isoUtc(now()), 'activation_token': token,
    }, now());
    final updated = member.withCard(_cardUrl(token));
    if (cart.member?.code == member.code) cart.refreshMember(updated);
    await _afterWrite();
    return updated;
  }

  String _cardUrl(String token) => '${snapshot!.cardBaseUrl}/a/$token';

  /// Potong stamp untuk item reward di keranjang, SEBELUM pelanggan membayar (PRD K-24). Aman diulang.
  /// Mengembalikan pesan kesalahan, atau null jika boleh lanjut ke pembayaran.
  Future<String?> redeemReward() async {
    final reward = cart.reward, member = cart.member;
    if (reward == null) return null;
    final saleId = _redeemOpen = cart.saleId;
    await store.setMeta('redeem_open', saleId); // dicatat dulu: jawaban server bisa hilang di jalan
    try {
      final balance = await api.redeem(saleId, member!.code!, reward.product.id);
      cart.refreshMember(Member(code: member.code, phone: member.phone, username: member.username, balance: balance,
          cardUrl: member.cardUrl));
      return null;
    } on ApiError catch (e) {
      return e.status == 409 ? e.message : 'Server sedang bermasalah. Coba lagi, atau hapus reward-nya.';
    } catch (_) {
      return 'Tukar reward butuh internet. Coba lagi, atau hapus reward-nya.';
    }
  }

  String? _redeemOpen;

  /// Keranjang berganti transaksi (tersimpan, dikosongkan, ganti member) padahal stamp-nya sudah dipotong.
  void _releaseIfDropped() {
    if (_redeemOpen == null || _redeemOpen == cart.saleId) return;
    _redeemOpen = null;
    unawaited(store.releaseRedeem(now()).then((_) => _afterWrite()));
  }

  // ---- Sync (PRD K-26)
  Future<void> _afterWrite() async {
    await load();
    if (autoSync) unawaited(syncNow()); // offline → gagal diam-diam, data tetap di outbox
  }

  Future<SyncOutcome> syncNow() async {
    if (api.token == null) return SyncOutcome.offline;
    final outcome = await engine.sync();
    if (outcome != SyncOutcome.busy) online = outcome == SyncOutcome.ok;
    await load();
    if (outcome == SyncOutcome.ok) unawaited(refreshPhotos());
    return outcome;
  }

  Future<void>? _photoJob;

  /// Samakan foto menu di HP dengan snapshot (PRD M-03). Di luar sync() supaya internet lambat tidak menahan
  /// pengiriman transaksi; yang gagal dicoba lagi setelah sync berikutnya.
  Future<void> refreshPhotos() => _photoJob ??= _refreshPhotos().whenComplete(() => _photoJob = null);

  Future<void> _refreshPhotos() async {
    final wanted = {for (final p in snapshot?.products ?? const <Product>[]) if (p.photo != null) p.photo!: p.id};
    try {
      for (final hash in photos.keys.toSet().difference(wanted.keys.toSet())) {
        await store.deletePhoto(hash);
        photos.remove(hash);
      }
      for (final MapEntry(key: hash, value: productId) in wanted.entries) {
        if (photos.containsKey(hash)) continue;
        try {
          final bytes = await api.photo(productId);
          await store.savePhoto(hash, bytes);
          photos[hash] = bytes;
          notifyListeners();
        } on ApiError catch (e) {
          if (e.status != 404) rethrow; // 404: fotonya baru dihapus owner; snapshot berikutnya sudah tanpa foto
        }
      }
    } catch (e) {
      debugPrint('foto menu gagal: $e');
    }
  }

  /// Pemicu sync selama app terbuka (PRD K-26): tiap 5 menit, saat jaringan kembali, saat app dibuka lagi.
  /// Sync background ±15 menit ditangani workmanager (lib/sync/background.dart).
  void startAutoSync() {
    Timer.periodic(const Duration(minutes: 5), (_) => syncNow());
    Connectivity().onConnectivityChanged.listen((result) {
      if (result.contains(ConnectivityResult.none)) {
        online = false;
        notifyListeners();
      } else {
        syncNow();
      }
    });
    AppLifecycleListener(onResume: syncNow);
    syncNow();
  }

  // ---- Reset device (PRD K-28)
  /// Hapus aktivasi & data lokal. Ditolak selama shift terbuka atau masih ada data belum terkirim,
  /// kecuali device sudah dicabut (datanya memang tidak bisa dikirim lagi).
  Future<bool> resetDevice() async {
    if (!revoked && (pending > 0 || shift != null)) return false;
    await tokens.write(null);
    api.token = null;
    await store.wipe();
    activated = false;
    snapshot = null;
    photos = {};
    staff = null;
    online = false;
    cart.clear();
    await load();
    return true;
  }
}
