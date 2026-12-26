import 'dart:async';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:share_plus/share_plus.dart';

import '../data/snapshot.dart';
import 'theme.dart';

/// Angka uang dari kolom input (kosong = 0).
int parseMoney(String text) => int.tryParse(text) ?? 0;

/// Ikon per metode bayar, pasangan `paymentLabels`.
const paymentIcons = {
  'CASH': Icons.payments_outlined,
  'QRIS': Icons.qr_code_2,
  'TRANSFER': Icons.account_balance_outlined,
  'EWALLET': Icons.account_balance_wallet_outlined,
};

/// Pengganti daftar kosong: ikon besar dan keterangan.
class EmptyState extends StatelessWidget {
  const EmptyState(this.icon, this.message, {super.key});

  final IconData icon;
  final String message;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Icon(icon, size: 64, color: Warna.garisIsian),
            const SizedBox(height: 12),
            Text(message, textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyLarge?.copyWith(color: Warna.teksRedup)),
          ]),
        ),
      );
}

/// Gerak singkat sekali jalan saat [child] pertama tampil: memudar masuk, berubah ukuran, atau keduanya.
/// Beri `key` dari nilainya supaya terulang setiap nilai itu berubah. Datanya sudah berubah duluan, jadi kasir
/// tidak pernah menunggu gerak ini.
class GerakMasuk extends StatelessWidget {
  const GerakMasuk({super.key, required this.durasi, this.pudar = 1, this.skala = 1, required this.child});

  final Duration durasi;
  final double pudar, skala; // nilai awal; keduanya berakhir di 1
  final Widget child;

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: 1),
        duration: durasiGerak(context, durasi),
        curve: Easing.emphasizedDecelerate,
        builder: (_, t, child) =>
            Opacity(opacity: pudar + (1 - pudar) * t, child: Transform.scale(scale: skala + (1 - skala) * t, child: child)),
        child: child,
      );
}

/// Tombol aksi utama setinggi 56 dp dan selebar tempatnya. Cukup satu per layar.
class TombolUtama extends StatelessWidget {
  const TombolUtama({super.key, required this.icon, required this.label, required this.onPressed});

  final IconData icon;
  final String label;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) => FilledButton.icon(
        style: FilledButton.styleFrom(
          minimumSize: const Size.fromHeight(56),
          textStyle: Theme.of(context).textTheme.titleLarge,
        ),
        onPressed: onPressed,
        icon: Icon(icon),
        label: Text(label, textAlign: TextAlign.center),
      );
}

/// Kerangka layar dengan satu tugas: judul besar, penjelasan, isian, dan tombol utama di bawah.
class LayarTugas extends StatelessWidget {
  const LayarTugas({
    super.key,
    required this.konteks,
    this.aksi,
    this.peringatan,
    required this.judul,
    required this.penjelasan,
    this.isi = const [],
    this.bawah = const [],
  });

  final String konteks, judul, penjelasan; // konteks = tulisan kecil di header, mis. nama outlet
  final List<Widget>? aksi;
  final Widget? peringatan; // selebar layar, di atas judul
  final List<Widget> isi, bawah;

  @override
  Widget build(BuildContext context) {
    final huruf = Theme.of(context).textTheme;
    return Scaffold(
      appBar: AppBar(title: Text(konteks), titleTextStyle: huruf.titleMedium?.copyWith(color: Warna.teksRedup), actions: aksi),
      body: ListView(children: [
        ?peringatan,
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text(judul, style: huruf.headlineSmall),
            const SizedBox(height: 8),
            Text(penjelasan, style: huruf.bodyLarge?.copyWith(color: Warna.teksRedup)),
            const SizedBox(height: 24),
            ...isi,
          ]),
        ),
      ]),
      // Di atas keyboard (viewInsets), dan di bottomNavigationBar karena hanya bagian itu yang dihindari snackbar.
      bottomNavigationBar: bawah.isEmpty
          ? null
          : Padding(
              padding: EdgeInsets.fromLTRB(16, 4, 16, 12 + MediaQuery.viewInsetsOf(context).bottom),
              child: Column(mainAxisSize: MainAxisSize.min, children: bawah),
            ),
    );
  }
}

/// Tombol ikon di atas label untuk baris tiga tombol. Ikon di samping label membuat
/// "Bagikan" turun ke baris kedua di layar 360 dp.
class StackedButton extends StatelessWidget {
  const StackedButton({super.key, required this.icon, required this.label, required this.onPressed, this.filled = false});

  final IconData icon;
  final String label;
  final VoidCallback onPressed;
  final bool filled;

  @override
  Widget build(BuildContext context) {
    const style = ButtonStyle(
      padding: WidgetStatePropertyAll(EdgeInsets.symmetric(vertical: 10, horizontal: 4)),
      iconSize: WidgetStatePropertyAll(24),
    );
    final child = Column(mainAxisSize: MainAxisSize.min, children: [
      Icon(icon),
      const SizedBox(height: 4),
      FittedBox(fit: BoxFit.scaleDown, child: Text(label)),
    ]);
    return filled
        ? FilledButton(style: style, onPressed: onPressed, child: child)
        : OutlinedButton(style: style, onPressed: onPressed, child: child);
  }
}

/// Struk atau rekap dengan huruf monospace di atas "kertas" putih. [brand] menambah warna & logo usaha (PRD A-01).
class ReceiptPaper extends StatelessWidget {
  const ReceiptPaper(this.lines, {super.key, this.brand});

  final List<String> lines;
  final Snapshot? brand;

  @override
  Widget build(BuildContext context) => SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Center(
          child: Card(
            clipBehavior: Clip.antiAlias,
            child: IntrinsicWidth(
              child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                if (brand != null) Container(height: 8, color: Color(brand!.businessColor)),
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(children: [
                    if (brand?.businessLogo != null) ...[
                      Image.memory(brand!.businessLogo!, height: 72, semanticLabel: 'Logo ${brand!.businessName}'),
                      const SizedBox(height: 8),
                    ],
                    Text(lines.join('\n'), style: const TextStyle(fontFamily: 'monospace', fontSize: 13)),
                  ]),
                ),
              ]),
            ),
          ),
        ),
      );
}

/// Pesan singkat di bawah layar. Pesan terbaru menggantikan yang lama, tidak mengantre di belakangnya.
/// Paling banyak 5 baris: pesan error database bisa ratusan huruf dan menutupi layar.
void snack(BuildContext context, String message) => ScaffoldMessenger.of(context)
  ..clearSnackBars()
  ..showSnackBar(SnackBar(content: Text(message, maxLines: 5, overflow: TextOverflow.ellipsis)));

/// Kolom nominal Rupiah: hanya angka, huruf besar.
class MoneyField extends StatelessWidget {
  const MoneyField({super.key, required this.controller, required this.label, this.onChanged, this.autofocus = false, this.aksiKeyboard});

  final TextEditingController controller;
  final String label;
  final ValueChanged<String>? onChanged;
  final bool autofocus;
  final TextInputAction? aksiKeyboard; // `next` kalau masih ada isian lain di bawahnya

  @override
  Widget build(BuildContext context) => TextField(
        controller: controller,
        autofocus: autofocus,
        keyboardType: TextInputType.number,
        textInputAction: aksiKeyboard,
        inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(9)],
        style: Theme.of(context).textTheme.headlineSmall,
        decoration: InputDecoration(labelText: label, prefixText: 'Rp '),
        onChanged: onChanged,
      );
}

/// Tunggu server sambil menutup layar, supaya tombol tidak ditekan dua kali.
Future<T> withProgress<T>(BuildContext context, Future<T> work) async {
  final navigator = Navigator.of(context, rootNavigator: true);
  final dialog = DialogRoute<void>(
    context: context,
    barrierDismissible: false,
    builder: (_) => const PopScope(canPop: false, child: Center(child: CircularProgressIndicator())),
  );
  unawaited(navigator.push(dialog));
  try {
    return await work;
  } finally {
    navigator.removeRoute(dialog);
  }
}

/// Dialog ya/tidak.
Future<bool> confirm(BuildContext context, String title, String message) async {
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      scrollable: true, // di tempat sempit teksnya bisa digulir, tidak terpotong diam-diam
      title: Text(title),
      content: Text(message),
      actions: [
        TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Batal')),
        FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Ya')),
      ],
    ),
  );
  return ok ?? false;
}

/// Dialog isian teks satu baris. Mengembalikan teks yang sudah di-trim, atau null jika batal.
Future<String?> askText(BuildContext context, String title, {String initial = '', int maxLength = 120}) {
  final controller = TextEditingController(text: initial);
  return showDialog<String>(
    context: context,
    builder: (ctx) => AlertDialog(
      scrollable: true, // isian tetap terjangkau saat keyboard terbuka
      title: Text(title),
      content: SizedBox(width: 320, child: TextField(controller: controller, autofocus: true, maxLength: maxLength)),
      actions: [
        TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Batal')),
        FilledButton(onPressed: () => Navigator.pop(ctx, controller.text.trim()), child: const Text('Simpan')),
      ],
    ),
  );
}

/// Lembar PIN 6 digit dengan tombol angka besar (PRD K-02). Mengembalikan PIN, atau null jika batal.
Future<String?> askPin(BuildContext context, String title) => showModalBottomSheet<String>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      isDismissible: false, // sentuhan yang meleset saat mengetik tidak menutup lembar
      enableDrag: false,
      builder: (_) => _LembarPin(title),
    );

class _LembarPin extends StatefulWidget {
  const _LembarPin(this.title);

  final String title;

  @override
  State<_LembarPin> createState() => _LembarPinState();
}

class _LembarPinState extends State<_LembarPin> {
  var _pin = '';

  void _tap(String key) {
    if (key == 'batal') {
      Navigator.pop(context);
    } else if (key == 'hapus') {
      if (_pin.isNotEmpty) setState(() => _pin = _pin.substring(0, _pin.length - 1));
    } else if (_pin.length < 6) {
      setState(() => _pin += key);
      if (_pin.length == 6) Navigator.pop(context, _pin);
    }
  }

  @override
  Widget build(BuildContext context) {
    final huruf = Theme.of(context).textTheme;
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(16, 24, 16, 16),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Text(widget.title, textAlign: TextAlign.center, style: huruf.titleLarge),
        const SizedBox(height: 16),
        Semantics(
          label: 'PIN terisi ${_pin.length} dari 6 angka',
          child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [for (var i = 0; i < 6; i++) _titik(i < _pin.length)]),
        ),
        const SizedBox(height: 16),
        for (final row in const [
          ['1', '2', '3'],
          ['4', '5', '6'],
          ['7', '8', '9'],
          ['batal', '0', 'hapus'],
        ])
          Row(children: [for (final key in row) Expanded(child: Padding(padding: const EdgeInsets.all(4), child: _tombol(key, huruf)))]),
      ]),
    );
  }

  Widget _titik(bool terisi) => Container(
        width: 16,
        height: 16,
        margin: const EdgeInsets.symmetric(horizontal: 8),
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          color: terisi ? Warna.aksen : null,
          border: Border.all(color: terisi ? Warna.aksen : Warna.garisIsian, width: 2),
        ),
      );

  Widget _tombol(String key, TextTheme huruf) => FilledButton(
        style: FilledButton.styleFrom(
          fixedSize: const Size.fromHeight(64),
          padding: EdgeInsets.zero, // padding bawaan 24 dp membuat "Batal" pecah jadi dua baris di HP 360 dp
          backgroundColor: Warna.latar,
          foregroundColor: key.length == 1 ? Warna.teks : Warna.teksRedup,
        ),
        onPressed: () => _tap(key),
        child: key == 'hapus'
            ? const Icon(Icons.backspace_outlined, semanticLabel: 'Hapus')
            : FittedBox(fit: BoxFit.scaleDown, child: Text(key == 'batal' ? 'Batal' : key, style: huruf.headlineSmall)),
      );
}

const _mono = '```'; // tiga backtick: WhatsApp menampilkan teks di antaranya dengan huruf monospace

/// Bagikan teks struk lewat menu share HP, mis. ke WhatsApp (PRD K-13).
Future<void> shareLines(List<String> lines, {String? url}) =>
    SharePlus.instance.share(ShareParams(text: '$_mono\n${lines.join('\n')}\n$_mono${url == null ? '' : '\n$url'}'));
