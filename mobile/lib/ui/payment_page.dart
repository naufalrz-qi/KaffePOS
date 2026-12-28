import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/cart.dart';
import '../core/format.dart';
import '../crash.dart';
import 'cart_page.dart';
import 'member_page.dart';
import 'success_page.dart';
import 'theme.dart';
import 'widgets.dart';

/// Bayar (PRD K-11): tunai dengan kembalian, QRIS statis, transfer/e-wallet dengan konfirmasi manual.
/// Pesanan, member, dan potong stamp juga dari sini, karena bar di layar jualan langsung membuka layar ini.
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

  /// Baris reward yang stamp-nya sudah dipotong di layar ini. Barisnya sendiri yang dicatat, bukan ya/tidak:
  /// reward yang diganti adalah baris lain, jadi otomatis harus dipotong lagi.
  CartLine? _rewardTerpotong;

  // Angka yang tampil. Tidak dibaca ulang selama menyimpan: checkout mengosongkan keranjang sebelum layar Berhasil
  // muncul, dan keyboard yang menutup saat itu menggambar ulang layar ini dengan total Rp0.
  late int _total;
  late Widget _ringkasan;

  AppState get state => widget.state;
  Cart get cart => state.cart;

  bool get _perluPotong => cart.reward != null && !identical(cart.reward, _rewardTerpotong);
  int _hitungTotal() => cart.totals(state.snapshot!.outlet).total;

  @override
  Widget build(BuildContext context) {
    final snap = state.snapshot!;
    if (!_busy) {
      _total = _hitungTotal();
      _ringkasan = _kartuPesanan();
    }
    final total = _total;
    final potong = _perluPotong;
    final tendered = parseMoney(_tendered.text);
    final cash = _method == 'CASH';
    return Scaffold(
      appBar: AppBar(title: const Text('Pembayaran'), toolbarHeight: 48), // rapat: semua isian tunai muat di 360×640
      body: ListView(padding: const EdgeInsets.fromLTRB(16, 0, 16, 8), children: [
        FittedBox(
          fit: BoxFit.scaleDown,
          alignment: Alignment.centerLeft,
          child: Text(rp(total),
              semanticsLabel: 'Total ${rp(total)}',
              style: Theme.of(context).textTheme.displaySmall?.copyWith(height: 1.1)),
        ),
        const SizedBox(height: 8),
        IgnorePointer(ignoring: _busy, child: _ringkasan),
        if (!potong) ...[
          const SizedBox(height: 8),
          _pilihanMetode(snap.paymentMethods),
          const SizedBox(height: 8),
          GerakMasuk(
            key: ValueKey(_method),
            durasi: Durations.short4,
            pudar: 0.2,
            child: cash ? _tunai(total, tendered) : _nonTunai(snap.outlet.qrisImage),
          ),
        ],
      ]),
      // Kembalian dan tombol utama selalu terlihat: di luar daftar yang bisa digulir, di atas keyboard (viewInsets),
      // dan di bottomNavigationBar karena hanya bagian itu yang dihindari snackbar.
      bottomNavigationBar: Padding(
        padding: EdgeInsets.fromLTRB(16, 4, 16, 12 + MediaQuery.viewInsetsOf(context).bottom),
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          if (potong)
            TombolUtama(icon: Icons.redeem, label: 'Potong stamp', onPressed: _potongStamp)
          else ...[
            if (cash) ...[_kembalian(total, tendered), const SizedBox(height: 8)],
            TombolUtama(
              icon: Icons.check,
              label: cash ? 'Selesai' : 'Sudah dibayar',
              onPressed: _busy || (cash && tendered < total) ? null : () => _pay(total, tendered),
            ),
          ],
        ]),
      ),
    );
  }

  Widget _kartuPesanan() {
    final member = cart.member, rule = state.stampRule;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: Column(children: [
        _baris('${cart.itemCount} item', [for (final l in cart.lines) '${l.qty} ${l.product.name}'].join(', '),
            const Text('Ubah'), () => _buka(CartPage(state))),
        if (rule != null) ...[
          const Divider(height: 1),
          if (member == null)
            _baris('Tambah member', null, const Icon(Icons.chevron_right), () => _buka(MemberPage(state)))
          else
            _baris(
                member.label,
                [
                  if (member.blocked) 'Kartu diblokir: tidak dapat stamp' else '+${cart.stampsFor(rule)} stamp',
                  if (member.rewards > 0 && cart.reward == null) 'bisa tukar reward',
                ].join(', '),
                const Icon(Icons.chevron_right),
                () => _buka(CartPage(state))),
        ],
      ]),
    );
  }

  Widget _baris(String judul, String? penjelasan, Widget kanan, VoidCallback onTap) {
    final huruf = Theme.of(context).textTheme;
    return ListTile(
      minTileHeight: 48,
      minVerticalPadding: 4,
      title: Text(judul, maxLines: 1, overflow: TextOverflow.ellipsis, style: huruf.titleMedium),
      subtitle: penjelasan == null
          ? null
          : Text(penjelasan,
              maxLines: 1, overflow: TextOverflow.ellipsis, style: huruf.bodyMedium?.copyWith(color: Warna.teksRedup)),
      trailing: kanan,
      leadingAndTrailingTextStyle: huruf.titleSmall?.copyWith(color: Warna.aksen),
      onTap: onTap,
    );
  }

  /// Buka Pesanan atau Member, lalu sesuaikan layar ini dengan isi keranjang yang baru.
  Future<void> _buka(Widget page) async {
    final sebelum = _total;
    await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));
    if (!mounted) return;
    if (cart.isEmpty) {
      // "Pilih menu" sudah menutup layar ini juga; pop sekali lagi akan menutup layar jualan.
      if (ModalRoute.of(context)!.isCurrent) Navigator.pop(context);
      return;
    }
    if (_hitungTotal() != sebelum) _tendered.clear(); // kembalian tidak boleh dihitung dari total lama
    setState(() {});
  }

  /// Stamp dipotong sebelum pelanggan membayar, supaya total yang dibayar tidak berubah lagi (PRD K-24).
  Future<void> _potongStamp() async {
    final reward = cart.reward;
    final error = await withProgress(context, state.redeemReward());
    if (!mounted) return;
    if (error != null) return snack(context, error);
    setState(() => _rewardTerpotong = reward);
  }

  Widget _pilihanMetode(List<String> metode) => Material(
        color: Warna.garis,
        borderRadius: BorderRadius.circular(12),
        clipBehavior: Clip.antiAlias,
        child: SizedBox(
          height: 48,
          child: Row(children: [
            for (final m in metode)
              Expanded(child: _Metode(paymentLabels[m] ?? m, aktif: m == _method, onTap: () => setState(() => _method = m))),
          ]),
        ),
      );

  Widget _tunai(int total, int tendered) {
    final tema = Theme.of(context);
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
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
      const SizedBox(height: 8),
      // Tanpa autofocus: keyboard akan menutupi nominal cepat, padahal kasir lebih sering memakainya.
      Theme(
        data: tema.copyWith(
            inputDecorationTheme: tema.inputDecorationTheme
                .copyWith(contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8))),
        child: MoneyField(controller: _tendered, label: 'Uang diterima', onChanged: (_) => setState(() {})),
      ),
    ]);
  }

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
    if (_busy || cart.isEmpty || _perluPotong) return; // ketukan kedua bisa datang sebelum tombolnya digambar mati
    setState(() => _busy = true);
    final cash = _method == 'CASH';
    final reference = _reference.text.trim();
    try {
      final sale = await state.checkout({
        'method': _method,
        'tendered': cash ? tendered : null,
        'change': cash ? tendered - total : null,
        'reference': cash || reference.isEmpty ? null : reference,
      });
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(
          MaterialPageRoute<void>(builder: (_) => SuccessPage(state, sale)), (route) => route.isFirst);
    } catch (e, st) {
      reportError(e, st);
      if (!mounted) return;
      setState(() => _busy = false);
      snack(context, 'Transaksi gagal disimpan: $e');
    }
  }
}

/// Satu metode bayar di pilihan mendatar. Sasaran ketuknya setinggi barisnya, bukan hanya kotak putihnya.
class _Metode extends StatelessWidget {
  const _Metode(this.label, {required this.aktif, required this.onTap});

  final String label;
  final bool aktif;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Semantics(
        button: true,
        selected: aktif,
        child: InkWell(
          onTap: onTap,
          child: Container(
            margin: const EdgeInsets.all(4),
            padding: const EdgeInsets.symmetric(horizontal: 4),
            alignment: Alignment.center,
            decoration: BoxDecoration(color: aktif ? Warna.permukaan : null, borderRadius: BorderRadius.circular(8)),
            child: FittedBox(fit: BoxFit.scaleDown, child: Text(label, style: Theme.of(context).textTheme.titleSmall)),
          ),
        ),
      );
}
