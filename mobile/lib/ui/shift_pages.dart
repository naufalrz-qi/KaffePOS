import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/format.dart';
import '../print/receipt.dart';
import 'widgets.dart';

/// Kas masuk/keluar selama shift, mis. beli es batu (PRD K-04).
Future<void> askCashMove(BuildContext context, AppState state) async {
  final result = await showDialog<(String, int, String)>(context: context, builder: (_) => const _CashMoveDialog());
  if (result == null) return;
  final (direction, amount, note) = result;
  await state.moveCash(direction, amount, note);
  if (context.mounted) snack(context, '${direction == 'IN' ? 'Kas masuk' : 'Kas keluar'} ${rp(amount)} tercatat');
}

class _CashMoveDialog extends StatefulWidget {
  const _CashMoveDialog();

  @override
  State<_CashMoveDialog> createState() => _CashMoveDialogState();
}

class _CashMoveDialogState extends State<_CashMoveDialog> {
  final _amount = TextEditingController();
  final _note = TextEditingController();
  var _direction = 'OUT';

  @override
  Widget build(BuildContext context) {
    final amount = parseMoney(_amount.text);
    final note = _note.text.trim();
    return AlertDialog(
      title: const Text('Kas masuk / keluar'),
      content: SizedBox(
        width: 320,
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          SegmentedButton<String>(
            segments: const [ButtonSegment(value: 'OUT', label: Text('Keluar')), ButtonSegment(value: 'IN', label: Text('Masuk'))],
            selected: {_direction},
            onSelectionChanged: (s) => setState(() => _direction = s.first),
          ),
          MoneyField(controller: _amount, label: 'Jumlah', autofocus: true, onChanged: (_) => setState(() {})),
          TextField(
            controller: _note,
            maxLength: 120,
            decoration: const InputDecoration(labelText: 'Catatan (mis. beli es batu)'),
            onChanged: (_) => setState(() {}),
          ),
        ]),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: const Text('Batal')),
        FilledButton(
          onPressed: amount > 0 && note.isNotEmpty ? () => Navigator.pop(context, (_direction, amount, note)) : null,
          child: const Text('Simpan'),
        ),
      ],
    );
  }
}

/// Tutup shift (PRD K-05): kasir hanya memasukkan uang fisik. Kas seharusnya & selisih baru tampil di rekap,
/// setelah hitungannya tidak bisa diubah lagi. Bisa saat offline.
class CloseShiftPage extends StatefulWidget {
  const CloseShiftPage(this.state, {super.key});

  final AppState state;

  @override
  State<CloseShiftPage> createState() => _CloseShiftPageState();
}

class _CloseShiftPageState extends State<CloseShiftPage> {
  final _counted = TextEditingController();
  var _busy = false;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Tutup shift')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          const Text('Hitung semua uang tunai di laci, termasuk modal awal. Kas seharusnya dan selisihnya tampil '
              'setelah shift ditutup.', style: TextStyle(fontSize: 16)),
          const SizedBox(height: 16),
          MoneyField(controller: _counted, label: 'Uang fisik dihitung', onChanged: (_) => setState(() {})),
        ]),
        bottomNavigationBar: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: FilledButton.icon(
              style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56)),
              onPressed: _busy || _counted.text.isEmpty ? null : _close,
              icon: const Icon(Icons.lock_clock),
              label: const Text('Tutup shift', style: TextStyle(fontSize: 20)),
            ),
          ),
        ),
      );

  Future<void> _close() async {
    final counted = parseMoney(_counted.text);
    final ok = await confirm(context, 'Tutup shift?',
        'Uang fisik ${rp(counted)}. Setelah ditutup, angka ini tidak bisa diubah dan shift tidak bisa dibuka lagi.');
    if (!ok || !mounted) return;
    setState(() => _busy = true);
    final state = widget.state;
    final lines = shiftRecapLines(await state.recap(), state.snapshot!,
        shift: state.shift!, closedBy: state.staff!.name, closedAt: state.now(), counted: counted, width: state.printer.width);
    await state.closeShift(counted);
    if (!mounted) return;
    Navigator.of(context).pushReplacement(MaterialPageRoute<void>(builder: (_) => ShiftClosedPage(state, lines)));
  }
}

/// Rekap setelah shift ditutup. Halaman di belakangnya sudah kembali ke layar buka shift.
class ShiftClosedPage extends StatelessWidget {
  const ShiftClosedPage(this.state, this.lines, {super.key});

  final AppState state;
  final List<String> lines;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Shift ditutup'), automaticallyImplyLeading: false),
        body: ReceiptPaper(lines),
        bottomNavigationBar: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Row(children: [
              Expanded(
                child: StackedButton(
                  icon: Icons.print_outlined,
                  label: 'Cetak',
                  onPressed: () async {
                    final error = await state.printer.printLines(lines);
                    if (context.mounted) snack(context, error ?? 'Rekap dicetak');
                  },
                ),
              ),
              const SizedBox(width: 8),
              Expanded(child: StackedButton(icon: Icons.share, label: 'Bagikan', onPressed: () => shareLines(lines))),
              const SizedBox(width: 8),
              Expanded(
                child: StackedButton(
                  icon: Icons.check,
                  label: 'Selesai',
                  filled: true,
                  onPressed: () => Navigator.of(context).popUntil((route) => route.isFirst),
                ),
              ),
            ]),
          ),
        ),
      );
}
