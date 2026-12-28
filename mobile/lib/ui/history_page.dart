import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/format.dart';
import '../data/sales_store.dart';
import '../data/snapshot.dart';
import '../print/receipt.dart';
import 'sync_status.dart';
import 'theme.dart';
import 'widgets.dart';

/// Riwayat transaksi di HP: shift berjalan + 7 hari (PRD K-15).
class HistoryPage extends StatelessWidget {
  const HistoryPage(this.state, {super.key});

  final AppState state;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: headerTab(context, state, 'Riwayat'),
        body: Column(children: [
          PeringatanSync(state),
          Expanded(
            child: ListenableBuilder(
              listenable: state,
              builder: (context, _) => FutureBuilder<List<SaleRow>>(
                future: state.history(),
                builder: (context, result) {
                  final rows = result.data; // saat dimuat ulang tetap berisi data lama, jadi daftarnya tidak berkedip
                  if (rows == null) return const Center(child: CircularProgressIndicator());
                  if (rows.isEmpty) return const EmptyState(Icons.receipt_long, 'Belum ada transaksi');
                  final hariIni = _tanggal(state.now());
                  return ListView.builder(
                    itemCount: rows.length,
                    itemBuilder: (context, i) {
                      final hari = _tanggal(rows[i].createdAt);
                      final baris = _baris(context, rows[i]);
                      if (i > 0 && hari == _tanggal(rows[i - 1].createdAt)) return baris;
                      return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                        Padding(
                          padding: const EdgeInsets.fromLTRB(16, 16, 16, 4),
                          child: Semantics(
                            header: true,
                            child: Text(namaHari(hari, hariIni),
                                style: Theme.of(context).textTheme.titleSmall?.copyWith(color: Warna.teksRedup)),
                          ),
                        ),
                        baris,
                      ]);
                    },
                  );
                },
              ),
            ),
          ),
        ]),
      );

  /// Tanggal di outlet, tanpa jam.
  DateTime _tanggal(DateTime t) {
    final lokal = outletTime(t, state.snapshot!.outlet.timezone);
    return DateTime.utc(lokal.year, lokal.month, lokal.day);
  }

  Widget _baris(BuildContext context, SaleRow s) {
    final huruf = Theme.of(context).textTheme;
    final waktu = jam(outletTime(s.createdAt, state.snapshot!.outlet.timezone));
    return ListTile(
      leading: CircleAvatar(
        backgroundColor: s.voided ? Warna.bahaya : Warna.aksenLembut,
        foregroundColor: s.voided ? Warna.diBahaya : Warna.diAksenLembut,
        child: Icon(paymentIcons[((s.payload['payments'] as List).first as Map)['method']] ?? Icons.receipt_long),
      ),
      title: Row(children: [
        Expanded(child: FittedBox(fit: BoxFit.scaleDown, alignment: Alignment.centerLeft, child: Text(s.receiptNo))),
        const SizedBox(width: 8),
        Text(ribuan(s.total),
            style: s.voided
                ? huruf.titleMedium?.copyWith(color: Warna.teksRedup, decoration: TextDecoration.lineThrough)
                : huruf.titleMedium),
      ]),
      subtitle: Row(children: [
        Expanded(child: Text('$waktu${s.shiftId == state.shift?.id ? ' · shift ini' : ''}')),
        if (s.voided) Text('VOID', style: huruf.titleSmall?.copyWith(color: Warna.diBahaya)),
      ]),
      onTap: () => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => SaleDetailPage(state, s))),
    );
  }
}

const _hari = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'];
const _bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];

/// Judul kelompok di riwayat: "Hari ini", "Kemarin", atau "Kamis, 24 Des".
String namaHari(DateTime tanggal, DateTime hariIni) => switch (hariIni.difference(tanggal).inDays) {
      0 => 'Hari ini',
      1 => 'Kemarin',
      _ => '${_hari[tanggal.weekday - 1]}, ${tanggal.day} ${_bulan[tanggal.month - 1]}',
    };

/// Detail struk + void (PRD K-14). Void hanya untuk transaksi shift berjalan.
class SaleDetailPage extends StatelessWidget {
  const SaleDetailPage(this.state, this.sale, {super.key});

  final AppState state;
  final SaleRow sale;

  List<String> get lines => receiptLines(sale.payload, state.snapshot!, width: state.printer.width, voided: sale.voided);

  String? get _cardUrl => sale.voided ? null : receiptCardUrl(sale.payload);

  @override
  Widget build(BuildContext context) {
    final canVoid = !sale.voided && sale.shiftId == state.shift?.id;
    return Scaffold(
      appBar: AppBar(title: Text(sale.receiptNo)),
      body: ReceiptPaper(lines, brand: state.snapshot),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(children: [
            Expanded(child: StackedButton(icon: Icons.print_outlined, label: 'Cetak', onPressed: () => _print(context))),
            const SizedBox(width: 8),
            Expanded(child: StackedButton(icon: Icons.share, label: 'Bagikan', onPressed: () => shareLines(lines, url: _cardUrl))),
            if (canVoid) ...[
              const SizedBox(width: 8),
              Expanded(child: StackedButton(icon: Icons.block, label: 'Void', onPressed: () => _void(context))),
            ],
          ]),
        ),
      ),
    );
  }

  Future<void> _print(BuildContext context) async {
    final error = await state.printer.printLines(lines, logo: state.snapshot!.businessLogo, qr: _cardUrl);
    if (context.mounted) snack(context, error ?? 'Struk dicetak ulang');
  }

  /// Wajib alasan; PIN manager jika outlet mewajibkan dan staf bukan manager/owner.
  Future<void> _void(BuildContext context) async {
    Staff? approver;
    if (state.voidNeedsApproval) {
      final pin = await askPin(context, 'PIN manager untuk void');
      if (pin == null || !context.mounted) return;
      final (manager, error) = await state.approve(pin);
      if (!context.mounted) return;
      if (manager == null) {
        snack(context, error ?? 'PIN manager salah');
        return;
      }
      approver = manager;
    }
    final reason = await askText(context, 'Alasan void (wajib)');
    if (reason == null || reason.isEmpty) return;
    await state.voidSale(sale, reason, approvedBy: approver);
    if (!context.mounted) return;
    if (state.stock.isNotEmpty) snack(context, 'Botolnya kembali ke stok. Kalau sudah dibuka atau tumpah, catat di Barang rusak.');
    Navigator.pop(context);
  }
}
