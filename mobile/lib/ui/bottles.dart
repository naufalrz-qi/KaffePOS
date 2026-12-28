import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../crash.dart';
import '../data/snapshot.dart';
import 'widgets.dart';

/// Satu isian angka per menu yang dihitung stoknya. [isi]: id menu → angka yang diketik; yang kosong tidak ada di dalamnya.
/// Satu grup fokus: tanpa itu, Berikutnya di keyboard melompat ke tombol utama yang menutupi isian di bawahnya.
class IsianBotol extends StatelessWidget {
  const IsianBotol(this.menu, this.isi, {super.key, required this.onChanged});

  final List<Product> menu;
  final Map<String, int> isi;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) => FocusTraversalGroup(
        child: Column(children: [
          for (final p in menu)
            Padding(
              key: ValueKey(p.id),
              padding: const EdgeInsets.only(bottom: 8),
              child: Row(children: [
                Expanded(
                  child: ExcludeSemantics(child: Text(p.name, maxLines: 2, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.bodyLarge)),
                ),
                const SizedBox(width: 12),
                SizedBox(
                  width: 104,
                  child: Semantics(
                    label: 'Jumlah ${p.name}',
                    child: TextField(
                      keyboardType: TextInputType.number,
                      textInputAction: p == menu.last ? TextInputAction.done : TextInputAction.next,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(4)],
                      textAlign: TextAlign.center,
                      style: Theme.of(context).textTheme.titleLarge,
                      decoration: const InputDecoration(isDense: true),
                      onChanged: (teks) {
                        final angka = int.tryParse(teks);
                        angka == null ? isi.remove(p.id) : isi[p.id] = angka;
                        onChanged();
                      },
                    ),
                  ),
                ),
              ]),
            ),
        ]),
      );
}

/// Catat botol yang tumpah, basi, atau pecah (PRD S-08). Tidak bisa dibatalkan di HP, jadi ditanyakan dulu.
class WastePage extends StatefulWidget {
  const WastePage(this.state, {super.key});

  final AppState state;

  @override
  State<WastePage> createState() => _WastePageState();
}

class _WastePageState extends State<WastePage> {
  final _alasan = TextEditingController();
  final _isi = <String, int>{};
  late final _menu = widget.state.stockedProducts; // sync bisa mengubahnya; daftar yang sedang diisi tidak boleh bergeser
  var _busy = false;

  List<Product> get _rusak => [for (final p in _menu) if ((_isi[p.id] ?? 0) > 0) p];

  @override
  Widget build(BuildContext context) => LayarTugas(
        konteks: 'Barang rusak',
        judul: 'Catat botol rusak',
        penjelasan: 'Botol yang tumpah, basi, atau pecah. Sisanya di menu ikut berkurang, dan catatan ini terlihat owner.',
        isi: [
          TextField(
            controller: _alasan,
            maxLength: 120,
            decoration: const InputDecoration(labelText: 'Alasan (mis. tumpah)'),
            onChanged: (_) => setState(() {}),
          ),
          const SizedBox(height: 8),
          IsianBotol(_menu, _isi, onChanged: () => setState(() {})),
        ],
        bawah: [
          TombolUtama(
            icon: Icons.check,
            label: 'Simpan',
            onPressed: _busy || _alasan.text.trim().isEmpty || _rusak.isEmpty ? null : _simpan,
          ),
        ],
      );

  Future<void> _simpan() async {
    final daftar = [for (final p in _rusak) '${_isi[p.id]} ${p.name}'].join('\n');
    final ok = await confirm(context, 'Catat barang rusak?', '$daftar\n\nKalau salah, yang bisa membatalkan hanya manager atau owner di dashboard.');
    if (!ok || !mounted) return;
    setState(() => _busy = true);
    try {
      await widget.state.wasteBottles({for (final p in _rusak) p.id: _isi[p.id]!}, _alasan.text.trim());
    } catch (e, st) {
      reportError(e, st);
      if (!mounted) return;
      setState(() => _busy = false);
      return snack(context, 'Barang rusak gagal disimpan: $e');
    }
    if (!mounted) return;
    snack(context, 'Barang rusak tercatat');
    Navigator.pop(context);
  }
}
