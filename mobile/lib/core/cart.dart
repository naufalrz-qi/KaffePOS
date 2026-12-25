import 'dart:math' as math;

import 'package:flutter/foundation.dart';

import '../data/snapshot.dart';
import 'format.dart';
import 'ids.dart';
import 'member.dart';
import 'totals.dart';

/// Satu baris keranjang: produk + opsi modifier yang dipilih.
class CartLine {
  CartLine(this.product, this.options, {this.qty = 1, this.note = '', this.isReward = false});

  final Product product;
  final List<ModOption> options;
  final bool isReward; // 1 item gratis dari tukar stamp; modifier berbayar tetap dibayar (PRD K-24)
  int qty;
  int discount = 0;
  int? discountBp; // terisi jika diskonnya persen (basis poin)
  String note;

  int get basePrice => isReward ? 0 : product.price;
  int get unitPrice => basePrice + options.fold(0, (sum, o) => sum + o.priceDelta);
  int get gross => unitPrice * qty;
  int get total => gross - discount;

  bool _sameAs(Product p, List<ModOption> opts) =>
      note.isEmpty &&
      discount == 0 &&
      !isReward &&
      product.id == p.id &&
      options.map((o) => o.id).join(',') == opts.map((o) => o.id).join(',');
}

/// Nominal diskon dari persen dalam basis poin (desain §7.1): basis × bp // 10000.
int percentOf(int basis, int bp) => basis * bp ~/ 10000;

/// Nama grup wajib yang belum dipilih (PRD M-04).
List<String> missingRequired(List<ModGroup> groups, Map<String, Set<String>> chosen) =>
    [for (final g in groups) if (g.required && (chosen[g.id]?.isEmpty ?? true)) g.name];

/// Tombol nominal cepat bayar tunai: uang pas, lalu dibulatkan ke atas ke pecahan umum (PRD K-11).
List<int> quickAmounts(int total) =>
    {total, for (final unit in [5000, 10000, 20000, 50000, 100000]) (total + unit - 1) ~/ unit * unit}.toList()..sort();

class Cart extends ChangeNotifier {
  Cart([DateTime Function()? clock]) : _clock = clock ?? DateTime.now;

  final DateTime Function() _clock;
  final lines = <CartLine>[];
  String saleId = newId(); // dibuat di awal: stamp reward dipotong untuk ID ini sebelum pembayaran
  Member? member;
  DateTime? startedAt; // item pertama masuk keranjang = awal durasi transaksi (PRD K-30)
  int orderDiscount = 0;
  int? orderDiscountBp;
  String discountReason = '';
  String? discountApprovedById;
  String customerLabel = '';

  bool get isEmpty => lines.isEmpty;
  int get itemCount => lines.fold(0, (sum, l) => sum + l.qty);
  int get subtotal => lines.fold(0, (sum, l) => sum + l.total);
  CartLine? get reward => lines.where((l) => l.isReward).firstOrNull;

  /// Perkiraan stamp dari transaksi ini (PRD K-23). Stamp lain yang didapat hari ini hanya diketahui server.
  int stampsFor(StampRule? rule) => rule == null || member == null || member!.blocked
      ? 0
      : math.min(rule.dailyCap, lines.fold(0, (sum, l) => sum + (l.product.earnsStamp && !l.isReward ? l.qty : 0)));

  void add(Product product, List<ModOption> options, {int qty = 1, String note = ''}) {
    startedAt ??= _clock();
    final same = note.isEmpty ? lines.where((l) => l._sameAs(product, options)).toList() : <CartLine>[];
    if (same.isEmpty) {
      lines.add(CartLine(product, options, qty: qty, note: note));
    } else {
      same.first.qty += qty;
    }
    _changed();
  }

  /// Maksimal 1 reward per transaksi, menggantikan pilihan reward sebelumnya.
  void addReward(Product product, List<ModOption> options, {String note = ''}) {
    startedAt ??= _clock();
    lines
      ..removeWhere((l) => l.isReward)
      ..add(CartLine(product, options, note: note, isReward: true));
    _changed();
  }

  /// Ganti member = transaksi baru di mata server: reward milik member sebelumnya ikut lepas.
  void setMember(Member? m) {
    if (member != null && (m == null || m.code != member!.code || m.phone != member!.phone)) {
      lines.removeWhere((l) => l.isReward);
      saleId = newId();
    }
    member = m;
    _changed(keepMember: true);
  }

  /// Isi ulang data member yang sama (saldo terbaru dari server).
  void refreshMember(Member m) {
    member = m;
    notifyListeners();
  }

  void setQty(CartLine line, int qty) {
    if (qty <= 0) {
      lines.remove(line);
    } else if (!line.isReward) {
      line.qty = qty;
    }
    _changed();
  }

  void setNote(CartLine line, String note) {
    line.note = note;
    _changed();
  }

  /// Diskon item. Untuk diskon persen isi [bp]; nominalnya dihitung dari situ setiap keranjang berubah.
  void setLineDiscount(CartLine line, int amount, String reason, {int? bp, String? approvedBy}) {
    line.discount = amount;
    line.discountBp = bp;
    discountReason = reason;
    discountApprovedById = approvedBy ?? discountApprovedById;
    _changed();
  }

  /// Diskon transaksi; [bp] seperti di [setLineDiscount].
  void setOrderDiscount(int amount, String reason, {int? bp, String? approvedBy}) {
    orderDiscount = amount;
    orderDiscountBp = bp;
    discountReason = reason;
    discountApprovedById = approvedBy ?? discountApprovedById;
    _changed();
  }

  void setCustomer(String label) {
    customerLabel = label;
    notifyListeners();
  }

  void clear() {
    lines.clear();
    saleId = newId();
    member = null;
    startedAt = null;
    orderDiscount = 0;
    orderDiscountBp = null;
    discountReason = '';
    discountApprovedById = null;
    customerLabel = '';
    notifyListeners();
  }

  /// Diskon persen dihitung ulang dari isi keranjang sekarang (PRD K-09). Tidak ada diskon yang melebihi basisnya,
  /// supaya total tidak negatif.
  void _changed({bool keepMember = false}) {
    int discountOf(int basis, int amount, int? bp) => math.min(bp == null ? amount : percentOf(basis, bp), basis);
    for (final l in lines) {
      l.discount = discountOf(l.gross, l.discount, l.discountBp);
    }
    if (isEmpty) {
      orderDiscountBp = startedAt = null; // dikosongkan = transaksi baru; persetujuan diskon lama tidak ikut
      saleId = newId();
      if (!keepMember) member = null;
    }
    orderDiscount = discountOf(subtotal, orderDiscount, orderDiscountBp);
    notifyListeners();
  }

  Totals totals(Outlet outlet) => _compute([for (final l in lines) _priced(l)], outlet);

  Totals _compute(List<Map<String, dynamic>> items, Outlet o) => computeTotals(items, orderDiscount,
      taxEnabled: o.taxEnabled, taxRateBp: o.taxRateBp, taxInclusive: o.taxInclusive, roundingUnit: o.roundingUnit);

  Map<String, dynamic> _priced(CartLine l) => {
        'unit_price': l.basePrice,
        'qty': l.qty,
        'discount': l.discount,
        'modifiers': [
          for (final o in l.options) {'option_id': o.id, 'group_name': o.groupName, 'name': o.name, 'price_delta': o.priceDelta},
        ],
      };

  /// Payload event `sale.completed` (desain §5) tanpa `receipt_no`; nomor struk diisi saat disimpan.
  /// [payment] berisi method, tendered, change, reference; amount = total.
  Map<String, dynamic> salePayload({
    required Snapshot snap,
    required String shiftId,
    required String staffId,
    required DateTime now,
    required Map<String, Object?> payment,
  }) {
    final items = <Map<String, dynamic>>[
      for (final l in lines)
        {
          'id': newId(),
          'product_id': l.product.id,
          'name': l.product.name,
          'category_name': snap.categoryName(l.product.categoryId),
          'earns_stamp': l.product.earnsStamp && !l.isReward,
          'is_reward': l.isReward,
          'note': l.note,
          ..._priced(l),
        },
    ];
    final t = _compute(items, snap.outlet);
    final discounted = orderDiscount > 0 || lines.any((l) => l.discount > 0);
    return {
      'sale_id': saleId,
      'shift_id': shiftId,
      'staff_id': staffId,
      'created_at': isoUtc(now),
      'duration_s': now.difference(startedAt ?? now).inSeconds,
      'customer_label': customerLabel,
      'member': member?.toRef(),
      'pricing': snap.outlet.pricing,
      'items': items,
      'order_discount': orderDiscount,
      'discount_reason': discounted && discountReason.isNotEmpty ? discountReason : null,
      'discount_approved_by_id': discounted ? discountApprovedById : null,
      ...t.toJson(),
      'payments': [
        {'id': newId(), ...payment, 'amount': t.total},
      ],
      // Hanya untuk layar & struk di HP ini; tidak ikut dikirim (saveSale).
      if (member != null)
        'local': {'member': member!.label, 'stamps': stampsFor(snap.stampRule), 'card_url': member!.cardUrl},
    };
  }
}
