import 'dart:convert';

import 'package:sqflite/sqflite.dart';

import '../core/format.dart';
import '../core/ids.dart';
import 'store.dart';

class Shift {
  Shift(Map<String, Object?> r)
      : id = r['id'] as String,
        staffId = r['staff_id'] as String,
        openedAt = DateTime.parse(r['opened_at'] as String),
        openingCash = r['opening_cash'] as int;

  final String id, staffId;
  final DateTime openedAt;
  final int openingCash;
}

/// Rekap kas shift (desain §7.5): kas seharusnya = modal + tunai + kas masuk − kas keluar.
class ShiftRecap {
  const ShiftRecap({
    required this.openingCash,
    required this.cashSales,
    required this.cashIn,
    required this.cashOut,
    required this.salesCount,
    required this.salesTotal,
  });

  final int openingCash, cashSales, cashIn, cashOut, salesCount, salesTotal;

  int get expected => openingCash + cashSales + cashIn - cashOut;
}

class SaleRow {
  SaleRow(Map<String, Object?> r)
      : id = r['id'] as String,
        shiftId = r['shift_id'] as String,
        receiptNo = r['receipt_no'] as String,
        createdAt = DateTime.parse(r['created_at'] as String),
        total = r['total'] as int,
        voided = r['status'] == 'VOIDED',
        _json = r['payload'] as String;

  final String id, shiftId, receiptNo;
  final DateTime createdAt;
  final int total;
  final bool voided;
  final String _json;

  /// Dibaca saat dipakai saja: riwayat 7 hari bisa ribuan baris, yang tampil di layar cuma belasan.
  late final payload = jsonDecode(_json) as Map<String, dynamic>;
}

/// Operasi transaksi. Setiap perubahan + event outbox-nya ditulis dalam SATU transaksi SQLite (desain §6.2).
extension SalesStore on Store {
  Future<Shift?> openShift() async {
    final rows = await db.query('shifts', where: 'closed_at IS NULL', limit: 1);
    return rows.isEmpty ? null : Shift(rows.first);
  }

  Future<Shift> startShift({required String staffId, required int openingCash, required DateTime now}) async {
    final row = {'id': newId(), 'staff_id': staffId, 'opened_at': isoUtc(now), 'opening_cash': openingCash};
    await db.transaction((tx) async {
      await tx.insert('shifts', row);
      await addEvent(tx, 'shift.opened',
          {'shift_id': row['id'], 'staff_id': staffId, 'opened_at': row['opened_at'], 'opening_cash': openingCash}, now);
    });
    return Shift(row);
  }

  /// [jenis] kas keluar (`purpose` dan `category_id`, desain §5) hanya dikirim ke server; rekap di HP tidak memakainya.
  Future<void> moveCash({
    required String shiftId,
    required String staffId,
    required String direction,
    required int amount,
    required String note,
    Map<String, String> jenis = const {},
    required DateTime now,
  }) =>
      db.transaction((tx) async {
        final row = {'id': newId(), 'shift_id': shiftId, 'at': isoUtc(now), 'direction': direction, 'amount': amount, 'note': note};
        await tx.insert('cash_movements', row);
        await addEvent(tx, 'cash.moved', {...row, 'staff_id': staffId, ...jenis}, now);
      });

  /// Simpan penjualan (desain §6.2, §7.2): nomor struk dari `receipt_seq[tanggal lokal]`, baris `sales`,
  /// dan event `sale.completed` dalam satu transaksi. [sale] = payload tanpa `receipt_no`.
  Future<Map<String, dynamic>> saveSale(Map<String, dynamic> sale,
          {required String outletCode, required int deviceNo, required String timezone, required DateTime now}) =>
      db.transaction((tx) async {
        final date = yymmdd(outletTime(now, timezone));
        final last = Sqflite.firstIntValue(await tx.rawQuery('SELECT last FROM receipt_seq WHERE date = ?', [date])) ?? 0;
        await tx.insert('receipt_seq', {'date': date, 'last': last + 1}, conflictAlgorithm: ConflictAlgorithm.replace);
        final seq = (last + 1).toString().padLeft(4, '0');
        final full = {...sale, 'receipt_no': '$outletCode-$deviceNo-$date-$seq'};
        await tx.insert('sales', {
          'id': full['sale_id'],
          'shift_id': full['shift_id'],
          'receipt_no': full['receipt_no'],
          'created_at': full['created_at'],
          'total': full['total'],
          'status': 'COMPLETED',
          'payload': jsonEncode(full),
        });
        await addEvent(tx, 'sale.completed', {...full}..remove('local'), now);
        return full;
      });

  /// Pendaftaran member (PRD K-22) & terbit ulang kartu (PRD K-25): hanya lewat outbox, tidak ada daftar member di HP.
  Future<void> addMemberEvent(String type, Map<String, Object?> data, DateTime now) => addEvent(db, type, data, now);

  /// Stamp yang sudah (atau mungkin sudah) dipotong server untuk transaksi yang tidak jadi disimpan: minta dikembalikan.
  Future<void> releaseRedeem(DateTime now) => db.transaction((tx) async {
        final open = await tx.query('meta', where: "key = 'redeem_open'");
        if (open.isEmpty) return;
        final saleId = open.single['value'];
        final sold = await tx.query('sales', columns: ['id'], where: 'id = ?', whereArgs: [saleId]);
        if (sold.isEmpty) await addEvent(tx, 'redeem.cancelled', {'sale_id': saleId}, now);
        await tx.delete('meta', where: "key = 'redeem_open'");
      });

  Future<void> voidSale({
    required String saleId,
    required String staffId,
    String? approvedById,
    required String reason,
    required DateTime now,
  }) =>
      db.transaction((tx) async {
        await tx.update('sales', {'status': 'VOIDED'}, where: 'id = ?', whereArgs: [saleId]);
        await addEvent(tx, 'sale.voided',
            {'sale_id': saleId, 'staff_id': staffId, 'approved_by_id': approvedById, 'voided_at': isoUtc(now), 'reason': reason}, now);
      });

  /// Botol rusak (`stock.wasted`) dan hasil hitung (`stock.counted`): hanya lewat outbox, dan [stock] membacanya dari sana.
  /// [bottles]: id menu → jumlah.
  Future<void> addBottles(String type, Map<String, int> bottles,
          {required String shiftId, required String staffId, required String note, required DateTime now, DatabaseExecutor? tx}) =>
      addEvent(tx ?? db, type, {
        'id': newId(), 'shift_id': shiftId, 'staff_id': staffId, 'at': isoUtc(now), 'note': note,
        'lines': [for (final MapEntry(key: id, value: qty) in bottles.entries) {'product_id': id, 'qty': qty}],
      }, now);

  /// Sisa botol per id menu: angka terakhir dari server, lalu semua kejadian di HP ini yang belum sampai ke sana (desain §6.3).
  /// Hanya menu yang dikirim server; kosong = stok belum dipakai di outlet ini.
  Future<Map<String, int>> stock() async {
    final left = <String, int>{};
    void change(Object? lines, int Function(int left, int qty) result) {
      for (final l in (lines as List).cast<Map<String, dynamic>>()) {
        final id = l['product_id'] as String;
        if (left.containsKey(id)) left[id] = result(left[id]!, l['qty'] as int);
      }
    }

    // Satu query, supaya angka server dan antreannya selalu dari saat yang sama walaupun sync background sedang menulis.
    final rows = await db.rawQuery("SELECT 0 AS seq, 'stock' AS type, value AS payload FROM meta WHERE key = 'stock' "
        "UNION ALL SELECT seq, type, payload FROM outbox WHERE status = 'PENDING' ORDER BY seq");
    for (final row in rows) {
      final data = jsonDecode(row['payload'] as String) as Map<String, dynamic>;
      switch (row['type']) {
        case 'stock':
          left.addAll(data.cast<String, int>());
        case 'sale.completed':
          change(data['items'], (left, qty) => left - qty);
        case 'sale.voided':
          for (final sale in await db.query('sales', columns: ['payload'], where: 'id = ?', whereArgs: [data['sale_id']])) {
            change((jsonDecode(sale['payload'] as String) as Map)['items'], (left, qty) => left + qty);
          }
        case 'stock.wasted':
          change(data['lines'], (left, qty) => left - qty);
        case 'stock.counted':
          change(data['lines'], (_, qty) => qty);
      }
      if (left.isEmpty) break;
    }
    return left;
  }

  Future<ShiftRecap> recap(Shift shift) async {
    var cashSales = 0, salesTotal = 0, cashIn = 0, cashOut = 0;
    final sales = await db.query('sales', where: "shift_id = ? AND status = 'COMPLETED'", whereArgs: [shift.id]);
    for (final row in sales) {
      final payload = jsonDecode(row['payload'] as String) as Map<String, dynamic>;
      salesTotal += payload['total'] as int;
      for (final p in (payload['payments'] as List).cast<Map<String, dynamic>>()) {
        if (p['method'] == 'CASH') cashSales += p['amount'] as int;
      }
    }
    for (final m in await db.query('cash_movements', where: 'shift_id = ?', whereArgs: [shift.id])) {
      if (m['direction'] == 'IN') {
        cashIn += m['amount'] as int;
      } else {
        cashOut += m['amount'] as int;
      }
    }
    return ShiftRecap(
        openingCash: shift.openingCash, cashSales: cashSales, cashIn: cashIn, cashOut: cashOut,
        salesCount: sales.length, salesTotal: salesTotal);
  }

  /// Jumlah & total penjualan versi HP ikut dikirim supaya server bisa mencocokkannya (PRD K-30).
  /// [bottles]: hasil hitung botol per id menu; kosong = tidak dihitung.
  Future<void> closeShift(
          {required Shift shift, required String staffId, required int countedCash, Map<String, int> bottles = const {}, required DateTime now}) =>
      db.transaction((tx) async {
        if (bottles.isNotEmpty) {
          await addBottles('stock.counted', bottles, shiftId: shift.id, staffId: staffId, note: 'Tutup shift', now: now, tx: tx);
        }
        final sold = (await tx.rawQuery(
                "SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS total FROM sales WHERE shift_id = ? AND status = 'COMPLETED'",
                [shift.id]))
            .single;
        await tx.update('shifts', {'closed_at': isoUtc(now), 'counted_cash': countedCash}, where: 'id = ?', whereArgs: [shift.id]);
        await addEvent(tx, 'shift.closed', {
          'shift_id': shift.id, 'staff_id': staffId, 'closed_at': isoUtc(now), 'counted_cash': countedCash,
          'sales_count': sold['n'], 'sales_total': sold['total'],
        }, now);
      });

  /// Riwayat di HP (PRD K-15): seluruh isi tabel `sales` = shift berjalan + 7 hari terakhir (lihat [cleanup]).
  Future<List<SaleRow>> history() async => [for (final r in await db.query('sales', orderBy: 'created_at DESC')) SaleRow(r)];

  /// Hapus data terkirim yang lebih tua dari 7 hari (desain §6.2). Penjualan shift yang masih terbuka
  /// dan event yang belum terkirim tidak pernah dihapus.
  Future<void> cleanup(DateTime now) async {
    final cutoff = isoUtc(now.subtract(const Duration(days: 7)));
    await db.delete('outbox', where: "status = 'SENT' AND created_at < ?", whereArgs: [cutoff]);
    await db.delete('sales',
        where: 'created_at < ? AND shift_id NOT IN (SELECT id FROM shifts WHERE closed_at IS NULL)', whereArgs: [cutoff]);
    await db.delete('cash_movements', where: 'shift_id IN (SELECT id FROM shifts WHERE closed_at < ?)', whereArgs: [cutoff]);
    await db.delete('shifts', where: 'closed_at < ?', whereArgs: [cutoff]);
  }
}
