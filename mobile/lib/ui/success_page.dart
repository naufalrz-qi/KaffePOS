import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/format.dart';
import '../print/receipt.dart';
import 'member_page.dart';
import 'theme.dart';
import 'widgets.dart';

/// Layar berhasil. Transaksi sudah tersimpan di HP sebelum layar ini muncul; struk dicetak otomatis jika diaktifkan.
class SuccessPage extends StatefulWidget {
  const SuccessPage(this.state, this.sale, {super.key});

  final AppState state;
  final Map<String, dynamic> sale;

  @override
  State<SuccessPage> createState() => _SuccessPageState();
}

class _SuccessPageState extends State<SuccessPage> {
  List<String> get _lines => receiptLines(widget.sale, widget.state.snapshot!, width: widget.state.printer.width);

  @override
  void initState() {
    super.initState();
    // Pesan "Transaksi gagal disimpan" dari percobaan sebelumnya tidak boleh ikut tampil di layar Berhasil.
    WidgetsBinding.instance.addPostFrameCallback((_) => ScaffoldMessenger.of(context).clearSnackBars());
    final printer = widget.state.printer;
    if (printer.autoPrint && printer.address != null) _print();
  }

  Future<void> _print() async {
    final error = await widget.state.printer.printLines(_lines, logo: widget.state.snapshot!.businessLogo, qr: receiptCardUrl(widget.sale));
    if (error != null && mounted) snack(context, error);
  }

  @override
  Widget build(BuildContext context) {
    final sale = widget.sale;
    final pay = (sale['payments'] as List).first as Map<String, dynamic>;
    final kembalian = pay['change'] as int?; // null kalau bukan tunai
    final member = sale['local'] as Map?;
    final cardUrl = receiptCardUrl(sale);
    final text = Theme.of(context).textTheme;
    // Tanpa AppBar, ikon status bar tetap gelap: mengikuti header terang di layar sebelumnya.
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 24, 24, 12),
          child: Column(children: [
            Expanded(
              child: Center(
                child: SingleChildScrollView(
                  child: Column(children: [
                    const GerakMasuk(
                      durasi: Durations.medium1,
                      skala: 0.7,
                      child: CircleAvatar(
                        radius: 36,
                        backgroundColor: Warna.sukses,
                        foregroundColor: Warna.diSukses,
                        child: Icon(Icons.check_rounded, size: 40),
                      ),
                    ),
                    const SizedBox(height: 12),
                    Text('Berhasil', style: text.titleLarge),
                    Text(sale['receipt_no'] as String, style: text.bodyMedium?.copyWith(color: Warna.teksRedup)),
                    const SizedBox(height: 24),
                    // Angka terbesar adalah yang dibutuhkan kasir sekarang: kembalian kalau tunai, selain itu total.
                    Text(kembalian == null ? 'Total' : 'Kembalian', style: text.bodyLarge?.copyWith(color: Warna.teksRedup)),
                    // Mengecil, bukan turun baris: angkanya harus terlihat tanpa menggulir.
                    FittedBox(fit: BoxFit.scaleDown, child: Text(rp(kembalian ?? sale['total'] as int), style: text.displaySmall)),
                    if (kembalian != null)
                      Text('Total ${rp(sale['total'] as int)} · diterima ${rp(pay['tendered'] as int)}',
                          textAlign: TextAlign.center, style: text.bodyLarge?.copyWith(color: Warna.teksRedup)),
                    if (member != null) ...[
                      const SizedBox(height: 12),
                      Text((member['stamps'] as int) > 0 ? '${member['member']} · +${member['stamps']} stamp' : '${member['member']}',
                          style: text.titleMedium?.copyWith(color: Warna.teksRedup)),
                    ],
                  ]),
                ),
              ),
            ),
            const SizedBox(height: 12),
            if (cardUrl != null) ...[
              OutlinedButton.icon(
                onPressed: () => Navigator.of(context)
                    .push(MaterialPageRoute<void>(builder: (_) => CardQrPage(widget.state, cardUrl, '${member!['member']}'))),
                icon: const Icon(Icons.qr_code_2),
                label: const Text('QR kartu member'),
              ),
              const SizedBox(height: 12),
            ],
            Row(children: [
              Expanded(
                  child: OutlinedButton.icon(onPressed: _print, icon: const Icon(Icons.print_outlined), label: const Text('Cetak'))),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton.icon(
                    onPressed: () => shareLines(_lines, url: receiptCardUrl(widget.sale)), icon: const Icon(Icons.share), label: const Text('Bagikan')),
              ),
            ]),
          ]),
        ),
      ),
      // Di bottomNavigationBar, karena hanya bagian itu yang dihindari snackbar (misalnya saat cetak otomatis gagal).
      bottomNavigationBar: Padding(
        padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
        child: TombolUtama(
          icon: Icons.add,
          label: 'Transaksi baru',
          onPressed: () => Navigator.pop(context),
        ),
      ),
    );
  }
}
