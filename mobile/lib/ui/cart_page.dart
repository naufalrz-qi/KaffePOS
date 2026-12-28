import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/cart.dart';
import '../core/format.dart';
import '../data/snapshot.dart';
import 'member_page.dart';
import 'modifier_sheet.dart';
import 'theme.dart';
import 'widgets.dart';

/// Pesanan, dibuka dari layar Bayar: ubah qty, catatan, diskon item/transaksi, nama pelanggan (PRD K-07..K-10).
class CartPage extends StatelessWidget {
  const CartPage(this.state, {super.key});

  final AppState state;

  Cart get cart => state.cart;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
        listenable: Listenable.merge([cart, state]),
        builder: (context, _) {
          if (cart.isEmpty) return _kosong(context);
          final outlet = state.snapshot!.outlet;
          final t = cart.totals(outlet);
          // Tanpa ketiganya subtotal sama dengan total, dan total sudah tertulis di tombol Bayar.
          final adaRincian = cart.orderDiscount > 0 || outlet.taxEnabled || t.rounding != 0;
          return Scaffold(
            appBar: AppBar(title: const Text('Pesanan')),
            body: ListView(children: [
              for (final l in cart.lines)
                ListTile(
                  title: Text(l.isReward ? '${l.product.name} (reward)' : l.product.name),
                  subtitle: Text([
                    if (l.options.isNotEmpty) l.options.map((o) => o.name).join(', '),
                    if (l.note.isNotEmpty) 'Catatan: ${l.note}',
                    if (l.discount > 0) 'Diskon ${ribuan(l.discount)}',
                    '${ribuan(l.unitPrice)} × ${l.qty} = ${ribuan(l.total)}',
                  ].join('\n')),
                  trailing: DecoratedBox(
                    decoration: const BoxDecoration(color: Warna.aksenLembut, borderRadius: BorderRadius.all(Radius.circular(999))),
                    child: Row(mainAxisSize: MainAxisSize.min, children: [
                      IconButton(onPressed: () => cart.setQty(l, l.qty - 1), icon: const Icon(Icons.remove)),
                      Text('${l.qty}', style: Theme.of(context).textTheme.titleLarge),
                      IconButton(onPressed: l.isReward ? null : () => cart.setQty(l, l.qty + 1), icon: const Icon(Icons.add)),
                    ]),
                  ),
                  onTap: () => _lineActions(context, l),
                ),
              Padding(
                padding: const EdgeInsets.all(12),
                child: Card(
                  clipBehavior: Clip.antiAlias,
                  child: Column(children: [
                    if (state.stampRule != null) ..._member(context),
                    ListTile(
                      leading: const Icon(Icons.person_outline),
                      title: Text(cart.customerLabel.isEmpty ? 'Nama pelanggan / no. antrean' : cart.customerLabel),
                      onTap: () async {
                        final label = await askText(context, 'Nama pelanggan / no. antrean', initial: cart.customerLabel, maxLength: 40);
                        if (label != null) cart.setCustomer(label);
                      },
                    ),
                    ListTile(
                      leading: const Icon(Icons.percent),
                      title: Text(cart.orderDiscount > 0 ? 'Diskon transaksi ${ribuan(cart.orderDiscount)}' : 'Diskon transaksi'),
                      onTap: () => _discount(context, null),
                    ),
                  ]),
                ),
              ),
              if (adaRincian) ...[
                _amount(context, 'Subtotal', t.subtotal),
                if (cart.orderDiscount > 0) _amount(context, 'Diskon', -cart.orderDiscount),
                if (outlet.taxEnabled) _amount(context, outlet.taxInclusive ? 'Termasuk pajak' : 'Pajak', t.taxTotal),
                if (t.rounding != 0) _amount(context, 'Pembulatan', t.rounding),
                _amount(context, 'Total', t.total, bold: true),
                const SizedBox(height: 12),
              ],
            ]),
            bottomNavigationBar: SafeArea(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: TombolUtama(
                  icon: Icons.payments_outlined,
                  label: 'Bayar ${rp(t.total)}',
                  onPressed: () => Navigator.pop(context), // kembali ke layar Bayar
                ),
              ),
            ),
          );
        },
      );

  Widget _kosong(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Pesanan')),
        body: const EmptyState(Icons.shopping_bag_outlined, 'Pesanan kosong'),
        bottomNavigationBar: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: TombolUtama(
              icon: Icons.storefront_outlined,
              label: 'Pilih menu',
              onPressed: () => Navigator.popUntil(context, (route) => route.isFirst),
            ),
          ),
        ),
      );

  /// Member, perkiraan stamp, dan tukar reward (PRD K-21, K-23, K-24).
  List<Widget> _member(BuildContext context) {
    final member = cart.member, rule = state.stampRule!;
    if (member == null) {
      return [
        ListTile(
          leading: const Icon(Icons.loyalty_outlined),
          title: const Text('Member'),
          subtitle: const Text('Scan kartu, cari no HP, atau daftar baru'),
          onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => MemberPage(state))),
        ),
      ];
    }
    final stamps = cart.stampsFor(rule);
    return [
      ListTile(
        leading: const Icon(Icons.loyalty),
        title: Text(member.label),
        subtitle: Text([
          if (member.blocked) 'Kartu diblokir: tidak dapat stamp' else '+$stamps stamp',
          if (member.balance != null) 'saldo ${member.balance}' else 'saldo dihitung setelah online',
        ].join(' · ')),
        trailing: IconButton(tooltip: 'Lepas member', onPressed: () => cart.setMember(null), icon: const Icon(Icons.close)),
      ),
      if (member.rewards > 0 && cart.reward == null)
        ListTile(
          leading: const Icon(Icons.redeem),
          title: const Text('Tukar 1 reward'),
          subtitle: Text(state.online ? 'Potong ${rule.perReward} stamp, 1 menu gratis' : 'Butuh internet'),
          enabled: state.online,
          onTap: () => _pickReward(context),
        ),
    ];
  }

  Future<void> _pickReward(BuildContext context) async {
    final snap = state.snapshot!;
    final product = await showModalBottomSheet<Product>(
      context: context,
      builder: (ctx) => SafeArea(
        child: ListView(shrinkWrap: true, children: [
          for (final p in state.rewardProducts) ListTile(title: Text(p.name), onTap: () => Navigator.pop(ctx, p)),
          if (state.rewardProducts.isEmpty) const ListTile(title: Text('Tidak ada menu reward yang dijual di outlet ini.')),
        ]),
      ),
    );
    if (product == null || !context.mounted) return;
    final groups = snap.groupsOf(product);
    if (groups.isEmpty) return cart.addReward(product, const []);
    final line = await showModalBottomSheet<CartLine>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true, // pilihan yang panjang tidak naik ke balik status bar
      builder: (_) => ModifierSheet(product: product, groups: groups, isReward: true),
    );
    if (line != null) cart.addReward(line.product, line.options, note: line.note);
  }

  Widget _amount(BuildContext context, String label, int value, {bool bold = false}) {
    final huruf = Theme.of(context).textTheme;
    final style = bold ? huruf.titleLarge : huruf.bodyLarge;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 4),
      child: Row(children: [Text(label, style: style), const Spacer(), Text(ribuan(value), style: style)]),
    );
  }

  Future<void> _lineActions(BuildContext context, CartLine line) async {
    final action = await showModalBottomSheet<String>(
      context: context,
      builder: (ctx) => SafeArea(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          ListTile(leading: const Icon(Icons.edit_note), title: const Text('Catatan'), onTap: () => Navigator.pop(ctx, 'note')),
          ListTile(leading: const Icon(Icons.percent), title: const Text('Diskon item'), onTap: () => Navigator.pop(ctx, 'discount')),
          ListTile(leading: const Icon(Icons.delete_outline), title: const Text('Hapus item'), onTap: () => Navigator.pop(ctx, 'delete')),
        ]),
      ),
    );
    if (!context.mounted) return;
    switch (action) {
      case 'note':
        final note = await askText(context, 'Catatan item', initial: line.note);
        if (note != null) cart.setNote(line, note);
      case 'discount':
        await _discount(context, line);
      case 'delete':
        cart.setQty(line, 0);
    }
  }

  /// Diskon item ([line]) atau transaksi (null). Staf tanpa izin diskon butuh PIN manager (PRD K-09).
  Future<void> _discount(BuildContext context, CartLine? line) async {
    String? approvedBy;
    if (state.discountNeedsApproval) {
      final pin = await askPin(context, 'PIN manager untuk diskon');
      if (pin == null || !context.mounted) return;
      final (manager, error) = await state.approve(pin);
      if (!context.mounted) return;
      if (manager == null) {
        snack(context, error ?? 'PIN manager salah');
        return;
      }
      approvedBy = manager.id;
    }
    final result = await askDiscount(context, line?.gross ?? cart.subtotal);
    if (result == null) return;
    final (amount, bp, reason) = result;
    if (line == null) {
      cart.setOrderDiscount(amount, reason, bp: bp, approvedBy: approvedBy);
    } else {
      cart.setLineDiscount(line, amount, reason, bp: bp, approvedBy: approvedBy);
    }
  }
}

/// Dialog diskon nominal atau persen dari [basis], wajib alasan. Mengembalikan (nominal, basis poin jika persen, alasan).
Future<(int, int?, String)?> askDiscount(BuildContext context, int basis) =>
    showDialog<(int, int?, String)>(context: context, builder: (_) => _DiscountDialog(basis));

class _DiscountDialog extends StatefulWidget {
  const _DiscountDialog(this.basis);

  final int basis;

  @override
  State<_DiscountDialog> createState() => _DiscountDialogState();
}

class _DiscountDialogState extends State<_DiscountDialog> {
  final _value = TextEditingController();
  final _reason = TextEditingController();
  var _percent = false;

  int? get _bp => _percent ? parseMoney(_value.text) * 100 : null;

  int get _amount {
    final bp = _bp;
    final amount = bp == null ? parseMoney(_value.text) : percentOf(widget.basis, bp);
    return amount > widget.basis ? widget.basis : amount;
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
        scrollable: true, // isian tetap terjangkau saat keyboard terbuka
        title: Text('Diskon dari ${rp(widget.basis)}'),
        content: SizedBox(
          width: 320,
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            SegmentedButton<bool>(
              segments: const [ButtonSegment(value: false, label: Text('Rupiah')), ButtonSegment(value: true, label: Text('Persen'))],
              selected: {_percent},
              onSelectionChanged: (s) => setState(() => _percent = s.first),
            ),
            TextField(
              controller: _value,
              autofocus: true,
              keyboardType: TextInputType.number,
              inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(9)],
              decoration: InputDecoration(labelText: _percent ? 'Persen (%)' : 'Nominal (Rp)'),
              onChanged: (_) => setState(() {}),
            ),
            TextField(
              controller: _reason,
              maxLength: 120,
              decoration: const InputDecoration(labelText: 'Alasan (wajib)'),
              onChanged: (_) => setState(() {}),
            ),
            Text('Potongan ${rp(_amount)}', style: Theme.of(context).textTheme.bodyLarge),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Batal')),
          FilledButton(
            onPressed: _reason.text.trim().isEmpty ? null : () => Navigator.pop(context, (_amount, _bp, _reason.text.trim())),
            child: const Text('Simpan'),
          ),
        ],
      );
}
