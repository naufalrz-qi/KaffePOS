import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/format.dart';
import '../crash.dart';
import '../print/receipt.dart';
import 'bottles.dart';
import 'theme.dart';
import 'widgets.dart';

/// Kas masuk/keluar selama shift, mis. beli es batu (PRD K-04).
Future<void> askCashMove(BuildContext context, AppState state) async {
  final result = await showDialog<(String, int, String, Map<String, String>)>(
      context: context, builder: (_) => _CashMoveDialog(state.snapshot!.expenseCategories));
  if (result == null) return;
  final (direction, amount, note, jenis) = result;
  try {
    await state.moveCash(direction, amount, note, jenis);
  } catch (e, st) {
    reportError(e, st);
    if (context.mounted) snack(context, 'Kas gagal disimpan: $e');
    return;
  }
  if (context.mounted) snack(context, '${direction == 'IN' ? 'Kas masuk' : 'Kas keluar'} ${rp(amount)} tercatat');
}

class _CashMoveDialog extends StatefulWidget {
  const _CashMoveDialog(this.kategori);

  final List<(String id, String nama)> kategori;

  @override
  State<_CashMoveDialog> createState() => _CashMoveDialogState();
}

class _CashMoveDialogState extends State<_CashMoveDialog> {
  final _amount = TextEditingController();
  final _note = TextEditingController();
  var _direction = 'OUT';
  Map<String, String>? _jenis; // null = belum dijawab; kosong = kasir tidak tahu

  /// Sekali saja: dropdown mencocokkan pilihan dengan objek yang sama.
  late final _pilihan = [
    for (final (nama, jenis) in [
      for (final (id, nama) in widget.kategori) (nama, {'purpose': 'EXPENSE', 'category_id': id}),
      ('Beli bahan', {'purpose': 'PURCHASE'}),
      ('Setoran ke owner', {'purpose': 'DEPOSIT'}),
      ('Tidak tahu', <String, String>{}),
    ])
      DropdownMenuItem(value: jenis, child: Text(nama, overflow: TextOverflow.ellipsis)),
  ];

  @override
  Widget build(BuildContext context) {
    final amount = parseMoney(_amount.text);
    final note = _note.text.trim();
    final tanyaJenis = _direction == 'OUT' && widget.kategori.isNotEmpty;
    return AlertDialog(
      scrollable: true, // isian tetap terjangkau saat keyboard terbuka
      title: const Text('Kas masuk / keluar'),
      content: SizedBox(
        width: 320,
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          SegmentedButton<String>(
            segments: const [ButtonSegment(value: 'OUT', label: Text('Keluar')), ButtonSegment(value: 'IN', label: Text('Masuk'))],
            selected: {_direction},
            onSelectionChanged: (s) => setState(() => _direction = s.first),
          ),
          const SizedBox(height: 8),
          if (tanyaJenis) ...[
            DropdownButtonFormField<Map<String, String>>(
              initialValue: _jenis,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Untuk apa'),
              items: _pilihan,
              onChanged: (jenis) => setState(() => _jenis = jenis),
            ),
            const SizedBox(height: 8),
          ],
          // Pertanyaan pertama dijawab tanpa keyboard, supaya tidak tertutup.
          MoneyField(controller: _amount, label: 'Jumlah', autofocus: !tanyaJenis, aksiKeyboard: TextInputAction.next, onChanged: (_) => setState(() {})),
          const SizedBox(height: 8),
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
          onPressed: amount > 0 && note.isNotEmpty && !(tanyaJenis && _jenis == null)
              ? () => Navigator.pop(context, (_direction, amount, note, tanyaJenis ? _jenis! : const <String, String>{}))
              : null,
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
  final _botol = <String, int>{};
  late final _menu = widget.state.stockedProducts; // sync bisa mengubahnya; daftar yang sedang diisi tidak boleh bergeser
  var _busy = false;

  @override
  Widget build(BuildContext context) => LayarTugas(
        konteks: 'Tutup shift',
        judul: 'Hitung uang tunai',
        penjelasan: 'Semua uang di laci atau kantong, termasuk modal awal. Kas seharusnya dan selisihnya tampil setelah shift ditutup.',
        isi: [
          FocusTraversalGroup( // Berikutnya di uang pindah ke botol pertama, bukan ke tombol utama
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              MoneyField(
                controller: _counted,
                label: 'Uang fisik dihitung',
                aksiKeyboard: _menu.isEmpty ? null : TextInputAction.next,
                onChanged: (_) => setState(() {}),
              ),
              if (_menu.isNotEmpty) ...[
                const SizedBox(height: 32),
                Text('Hitung botol', style: Theme.of(context).textTheme.titleLarge),
                const SizedBox(height: 4),
                Text('Botol yang benar-benar ada sekarang. Semua menu wajib diisi, isi 0 kalau habis.',
                    style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: Warna.teksRedup)),
                const SizedBox(height: 12),
                IsianBotol(_menu, _botol, onChanged: () => setState(() {})),
              ],
            ]),
          ),
        ],
        bawah: [
          TombolUtama(
            icon: Icons.lock_clock,
            label: 'Tutup shift',
            onPressed: _busy || _counted.text.isEmpty ? null : _close,
          ),
        ],
      );

  Future<void> _close() async {
    final belum = [for (final p in _menu) if (!_botol.containsKey(p.id)) p.name];
    if (belum.isNotEmpty) return snack(context, 'Belum dihitung: ${belum.length} menu, mis. ${belum.first}. Isi 0 kalau habis.');
    final counted = parseMoney(_counted.text);
    final botol = _menu.isEmpty ? '' : 'Botol dihitung: ${_menu.length} menu. ';
    final ok = await confirm(context, 'Tutup shift?',
        'Uang fisik ${rp(counted)}. ${botol}Setelah ditutup, angka ini tidak bisa diubah dan shift tidak bisa dibuka lagi.');
    if (!ok || !mounted) return;
    setState(() => _busy = true);
    final state = widget.state;
    final List<String> lines;
    try {
      lines = shiftRecapLines(await state.recap(), state.snapshot!,
          shift: state.shift!, closedBy: state.staff!.name, closedAt: state.now(), counted: counted, bottles: _botol, width: state.printer.width);
      await state.closeShift(counted, _botol);
    } catch (e, st) {
      reportError(e, st);
      if (!mounted) return;
      setState(() => _busy = false);
      return snack(context, 'Shift gagal ditutup: $e');
    }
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
