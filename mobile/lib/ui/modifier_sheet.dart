import 'package:material_ui/material_ui.dart';

import '../core/cart.dart';
import '../core/format.dart';
import '../data/snapshot.dart';
import 'theme.dart';
import 'widgets.dart';

/// Pilih opsi modifier sesuai aturan grup, qty, dan catatan (PRD K-07). Pop dengan [CartLine].
class ModifierSheet extends StatefulWidget {
  const ModifierSheet({super.key, required this.product, required this.groups, this.isReward = false});

  final Product product;
  final List<ModGroup> groups;
  final bool isReward; // selalu 1 item

  @override
  State<ModifierSheet> createState() => _ModifierSheetState();
}

class _ModifierSheetState extends State<ModifierSheet> {
  final _chosen = <String, Set<String>>{}; // id grup → id opsi
  final _note = TextEditingController();
  var _qty = 1;

  void _toggle(ModGroup group, ModOption option) => setState(() {
        final set = _chosen.putIfAbsent(group.id, () => <String>{});
        if (set.contains(option.id)) {
          set.remove(option.id);
        } else {
          if (!group.multi) set.clear();
          set.add(option.id);
        }
      });

  /// Isi lembar ini sebagai baris keranjang; harganya juga dipakai di tombol.
  CartLine get _baris => CartLine(
        widget.product,
        [
          for (final g in widget.groups)
            for (final o in g.options)
              if (_chosen[g.id]?.contains(o.id) ?? false) o,
        ],
        qty: _qty,
        note: _note.text.trim(),
        isReward: widget.isReward,
      );

  @override
  Widget build(BuildContext context) {
    final huruf = Theme.of(context).textTheme;
    final missing = missingRequired(widget.groups, _chosen);
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Flexible(
          child: ListView(shrinkWrap: true, padding: const EdgeInsets.fromLTRB(16, 20, 16, 8), children: [
            Text(widget.product.name, style: huruf.titleLarge),
            for (final g in widget.groups) ...[
              const SizedBox(height: 16),
              Text('${g.name}${g.required ? ' (wajib)' : ''}${g.multi ? ' · boleh lebih dari satu' : ''}'),
              const SizedBox(height: 8),
              Wrap(spacing: 8, runSpacing: 8, children: [for (final o in g.options) _pilihan(g, o)]),
            ],
            const SizedBox(height: 16),
            TextField(controller: _note, maxLength: 120, decoration: const InputDecoration(labelText: 'Catatan (opsional)')),
            if (!widget.isReward)
              Row(children: [
                Expanded(child: Text('Jumlah', style: huruf.bodyLarge)),
                IconButton.filledTonal(onPressed: _qty > 1 ? () => setState(() => _qty--) : null, icon: const Icon(Icons.remove)),
                Padding(padding: const EdgeInsets.symmetric(horizontal: 16), child: Text('$_qty', style: huruf.titleLarge)),
                IconButton.filledTonal(onPressed: () => setState(() => _qty++), icon: const Icon(Icons.add)),
              ]),
          ]),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: TombolUtama(
            icon: Icons.shopping_bag_outlined,
            label: missing.isEmpty ? 'Tambah · ${rp(_baris.total)}' : 'Pilih ${missing.join(', ')}',
            onPressed: missing.isEmpty ? () => Navigator.pop(context, _baris) : null,
          ),
        ),
      ]),
    );
  }

  /// Pilihan setinggi minimal 48 dp. Yang terpilih ditandai garis tebal, bukan centang, supaya lebarnya tetap.
  Widget _pilihan(ModGroup grup, ModOption opsi) {
    final terpilih = _chosen[grup.id]?.contains(opsi.id) ?? false;
    return FilterChip(
      label: Text(opsi.priceDelta > 0 ? '${opsi.name} +${ribuan(opsi.priceDelta)}' : opsi.name),
      selected: terpilih,
      onSelected: (_) => _toggle(grup, opsi),
      showCheckmark: false,
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 12),
      color: WidgetStatePropertyAll(terpilih ? Warna.aksenLembut : Warna.latar),
      side: BorderSide(width: 2, color: terpilih ? Warna.aksen : Warna.latar),
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
    );
  }
}
