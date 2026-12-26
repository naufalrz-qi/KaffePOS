import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/cart.dart';
import '../core/format.dart';
import '../crash.dart';
import 'success_page.dart';
import 'theme.dart';
import 'widgets.dart';

/// Bayar (PRD K-11): tunai dengan kembalian, QRIS statis, transfer/e-wallet dengan konfirmasi manual.
class PaymentPage extends StatefulWidget {
  const PaymentPage(this.state, {super.key});

  final AppState state;

  @override
  State<PaymentPage> createState() => _PaymentPageState();
}

class _PaymentPageState extends State<PaymentPage> {
  late var _method = widget.state.snapshot!.paymentMethods.first;
  final _tendered = TextEditingController();
  final _reference = TextEditingController();
  var _busy = false;

  @override
  Widget build(BuildContext context) {
    final snap = widget.state.snapshot!;
    final cart = widget.state.cart;
    final total = cart.totals(snap.outlet).total;
    final tendered = parseMoney(_tendered.text);
    final cash = _method == 'CASH';
    final qris = snap.outlet.qrisImage;
    final huruf = Theme.of(context).textTheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Pembayaran')),
      // Kembalian dan tombol utama di luar daftar yang bisa digulir, dan di atas keyboard: keduanya selalu terlihat.
      body: Column(children: [
        Expanded(
          child: ListView(padding: const EdgeInsets.all(16), children: [
            Text('Total · ${cart.itemCount} item',
                textAlign: TextAlign.center, style: huruf.bodyMedium?.copyWith(color: Warna.teksRedup)),
            FittedBox(fit: BoxFit.scaleDown, child: Text(rp(total), style: huruf.displaySmall)),
            const SizedBox(height: 12),
            Row(children: [
              for (final m in snap.paymentMethods)
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 3),
                    child: _MethodTile(m, selected: m == _method, onTap: () => setState(() => _method = m)),
                  ),
                ),
            ]),
            const SizedBox(height: 16),
            GerakMasuk(
              key: ValueKey(_method),
              durasi: Durations.short4,
              pudar: 0.2,
              child: cash ? _tunai(total, tendered) : _nonTunai(qris),
            ),
          ]),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
          child: Column(children: [
            if (cash) ...[_kembalian(total, tendered), const SizedBox(height: 8)],
            TombolUtama(
              icon: Icons.check,
              label: cash ? 'Selesai' : 'Sudah dibayar',
              onPressed: _busy || (cash && tendered < total) ? null : () => _pay(total, tendered),
            ),
          ]),
        ),
      ]),
    );
  }

  Widget _tunai(int total, int tendered) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        // Tanpa autofocus: keyboard akan menutupi nominal cepat, padahal kasir lebih sering memakainya.
        MoneyField(controller: _tendered, label: 'Uang diterima', onChanged: (_) => setState(() {})),
        const SizedBox(height: 8),
        GridView(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          padding: EdgeInsets.zero,
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 3, mainAxisSpacing: 8, crossAxisSpacing: 8, mainAxisExtent: 56),
          children: [
            for (final v in quickAmounts(total)) _nominal(v, v == total ? 'Uang pas' : ribuan(v), dipilih: v == tendered),
          ],
        ),
      ]);

  Widget _nonTunai(Uint8List? qris) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        if (_method == 'QRIS' && qris != null)
          Card(child: Padding(padding: const EdgeInsets.all(12), child: Image.memory(qris, height: 300))),
        if (_method == 'QRIS' && qris == null)
          const Card(
            child: ListTile(
              leading: Icon(Icons.info_outline),
              title: Text('Gambar QRIS belum diunggah di dashboard. Minta pelanggan scan stiker QRIS.'),
            ),
          ),
        const SizedBox(height: 12),
        TextField(controller: _reference, maxLength: 60, decoration: const InputDecoration(labelText: 'No. referensi (opsional)')),
        const ListTile(
          contentPadding: EdgeInsets.zero,
          leading: Icon(Icons.verified_outlined),
          title: Text('Pastikan dana sudah masuk sebelum menekan tombol di bawah.'),
        ),
      ]);

  Widget _nominal(int nilai, String label, {required bool dipilih}) => OutlinedButton(
        style: OutlinedButton.styleFrom(
          side: BorderSide.none,
          padding: const EdgeInsets.symmetric(horizontal: 8),
          backgroundColor: dipilih ? Warna.aksenLembut : Warna.permukaan,
          foregroundColor: dipilih ? Warna.diAksenLembut : Warna.teks,
        ),
        onPressed: () => setState(() => _tendered.text = '$nilai'),
        child: FittedBox(fit: BoxFit.scaleDown, child: Text(label)),
      );

  /// Selalu ada walau uangnya belum diisi, supaya isi layar tidak bergeser saat nominal diketuk.
  Widget _kembalian(int total, int tendered) {
    final huruf = Theme.of(context).textTheme;
    final kosong = _tendered.text.isEmpty;
    final kurang = !kosong && tendered < total;
    final warna = kurang ? Warna.diBahaya : Warna.teks;
    return Row(children: [
      Text(kurang ? 'Kurang' : 'Kembalian', style: huruf.bodyLarge?.copyWith(color: warna)),
      const SizedBox(width: 16),
      // Mengecil, bukan turun baris: angkanya harus terbaca utuh.
      Expanded(
        child: FittedBox(
          fit: BoxFit.scaleDown,
          alignment: Alignment.centerRight,
          child: GerakMasuk(
            key: ValueKey(tendered),
            durasi: Durations.short3,
            pudar: 0.2,
            child: Text(kosong ? '–' : rp((tendered - total).abs()), style: huruf.headlineMedium?.copyWith(color: warna)),
          ),
        ),
      ),
    ]);
  }

  /// Transaksi disimpan (commit SQLite) dulu, baru layar "Berhasil" muncul (PRD K-11).
  Future<void> _pay(int total, int tendered) async {
    setState(() => _busy = true);
    final cash = _method == 'CASH';
    final reference = _reference.text.trim();
    try {
      final sale = await widget.state.checkout({
        'method': _method,
        'tendered': cash ? tendered : null,
        'change': cash ? tendered - total : null,
        'reference': cash || reference.isEmpty ? null : reference,
      });
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(
          MaterialPageRoute<void>(builder: (_) => SuccessPage(widget.state, sale)), (route) => route.isFirst);
    } catch (e, st) {
      reportError(e, st);
      if (!mounted) return;
      setState(() => _busy = false);
      snack(context, 'Transaksi gagal disimpan: $e');
    }
  }
}

/// Kotak metode bayar: ikon di atas label, supaya empat metode muat di layar 360 dp
/// (SegmentedButton berikon terlalu lebar).
class _MethodTile extends StatelessWidget {
  const _MethodTile(this.method, {required this.selected, required this.onTap});

  final String method;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final fg = selected ? Warna.permukaan : Warna.teks;
    return Semantics(
      button: true,
      selected: selected,
      child: Material(
        color: selected ? Warna.aksen : Warna.permukaan,
        clipBehavior: Clip.antiAlias,
        borderRadius: BorderRadius.circular(12),
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 4),
            child: Column(children: [
              Icon(paymentIcons[method] ?? Icons.payments_outlined, color: fg, size: 28),
              const SizedBox(height: 4),
              FittedBox(
                fit: BoxFit.scaleDown,
                child: Text(paymentLabels[method] ?? method, style: TextStyle(color: fg, fontWeight: FontWeight.w600)),
              ),
            ]),
          ),
        ),
      ),
    );
  }
}
