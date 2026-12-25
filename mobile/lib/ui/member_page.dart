import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../app/app_state.dart';
import '../core/member.dart';
import '../print/receipt.dart';
import 'start_pages.dart';
import 'theme.dart';
import 'widgets.dart';

/// Pasang member ke transaksi: scan kartu, cari no HP, daftar baru, atau terbitkan ulang kartu (PRD K-21, K-22, K-25).
class MemberPage extends StatefulWidget {
  const MemberPage(this.state, {super.key});

  final AppState state;

  @override
  State<MemberPage> createState() => _MemberPageState();
}

class _MemberPageState extends State<MemberPage> {
  final _phone = TextEditingController();
  final _username = TextEditingController();
  String? _error;
  String? _newPhone; // no HP yang siap didaftarkan
  Member? _found;
  var _agreed = false;

  AppState get state => widget.state;

  Future<void> _scan() async {
    final code = await Navigator.of(context).push(MaterialPageRoute<String>(
        builder: (_) => const ScanCodePage(
            title: 'Scan kartu member',
            hint: 'Arahkan kamera ke QR di kartu member pelanggan.',
            wrong: 'Itu bukan kartu member.',
            parse: memberCodeFrom)));
    if (code == null || !mounted) return;
    final member = await withProgress(context, state.findMember(code: code));
    if (!mounted) return;
    if (member != null) return _use(member);
    setState(() => _error = 'Kartu ini tidak dikenal. Cari lewat no HP.');
  }

  void _use(Member member) {
    state.cart.setMember(member);
    Navigator.pop(context);
  }

  Future<void> _search() async {
    final phone = normalizePhone(_phone.text);
    if (phone == null) return setState(() => _error = 'No HP tidak lengkap. Contoh: 0812 3456 7890');
    FocusScope.of(context).unfocus();
    final found = await withProgress(context, state.findMember(phone: phone));
    if (!mounted) return;
    setState(() {
      _error = null;
      _found = found;
      _newPhone = found?.code == null ? phone : null; // belum terdaftar, atau offline sehingga belum diketahui
    });
  }

  Future<void> _register() async {
    final member = await state.registerMember(_newPhone!, _username.text.trim());
    if (mounted) await _showCard(member);
  }

  Future<void> _reissue(Member member) async {
    final ok = await confirm(context, 'QR kartu baru untuk ${member.username}?',
        'Tanyakan dulu username-nya ke pelanggan dan pastikan sama. Kartu di HP lamanya tidak akan berlaku lagi.');
    if (!ok) return;
    final updated = await state.reissueCard(member);
    if (mounted) await _showCard(updated);
  }

  Future<void> _showCard(Member member) => Navigator.of(context).pushReplacement(
      MaterialPageRoute<void>(builder: (_) => CardQrPage(state, member.cardUrl!, member.label)));

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Member')),
        body: ListView(padding: const EdgeInsets.all(16), children: [
          FilledButton.icon(
            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56)),
            onPressed: _scan,
            icon: const Icon(Icons.qr_code_scanner),
            label: const Text('Scan kartu', style: TextStyle(fontSize: 20)),
          ),
          const SizedBox(height: 20),
          TextField(
            controller: _phone,
            keyboardType: TextInputType.phone,
            textInputAction: TextInputAction.search,
            inputFormatters: [LengthLimitingTextInputFormatter(24)],
            style: const TextStyle(fontSize: 22),
            decoration: InputDecoration(
              labelText: 'No HP pelanggan',
              errorText: _error,
              suffixIcon: IconButton(tooltip: 'Cari', onPressed: _search, icon: const Icon(Icons.search)),
            ),
            onSubmitted: (_) => _search(),
          ),
          const SizedBox(height: 16),
          if (_found?.code != null) ..._foundView(_found!),
          if (_newPhone != null) ..._registerView(),
        ]),
      );

  List<Widget> _foundView(Member m) => [
        Card(
          child: ListTile(
            leading: const Icon(Icons.loyalty, color: Sky.c700),
            title: Text(m.username!, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            subtitle: Text(m.blocked
                ? 'Kartu diblokir: tidak dapat stamp'
                : '${m.balance} stamp${m.rewards > 0 ? ' · ${m.rewards} reward siap ditukar' : ''}'),
          ),
        ),
        const SizedBox(height: 8),
        FilledButton(onPressed: () => _use(m), child: const Text('Pakai untuk transaksi ini')),
        const SizedBox(height: 8),
        OutlinedButton.icon(
            onPressed: () => _reissue(m), icon: const Icon(Icons.qr_code_2), label: const Text('Buat QR kartu baru (ganti HP)')),
      ];

  List<Widget> _registerView() => [
        if (_found != null) ...[
          const Text('Tidak ada internet, jadi belum ketahuan nomor ini sudah terdaftar atau belum.'),
          const SizedBox(height: 8),
          FilledButton(onPressed: () => _use(_found!), child: const Text('Sudah member, pakai nomor ini')),
          const SizedBox(height: 24),
        ],
        Text(_found == null ? 'Nomor ini belum terdaftar. Daftarkan?' : 'Atau daftarkan sebagai member baru:',
            style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
        const SizedBox(height: 8),
        TextField(
          controller: _username,
          maxLength: 30,
          decoration: const InputDecoration(labelText: 'Username', helperText: 'Bebas, tidak harus nama asli'),
          onChanged: (_) => setState(() {}),
        ),
        const SizedBox(height: 8),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const Text('Bacakan ke pelanggan:', style: TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 4),
              Text(state.stampRule!.termsSummary),
            ]),
          ),
        ),
        CheckboxListTile(
          value: _agreed,
          onChanged: (v) => setState(() => _agreed = v!),
          controlAffinity: ListTileControlAffinity.leading,
          title: const Text('Pelanggan setuju'),
        ),
        FilledButton(
          onPressed: _agreed && _username.text.trim().isNotEmpty ? _register : null,
          child: const Text('Daftarkan'),
        ),
      ];
}

/// QR aktivasi kartu untuk di-scan pelanggan (PRD K-22, K-25). Juga tercetak di struk transaksi yang sedang berjalan.
class CardQrPage extends StatelessWidget {
  const CardQrPage(this.state, this.url, this.name, {super.key});

  final AppState state;
  final String url, name;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text('Kartu $name')),
        body: ListView(padding: const EdgeInsets.all(24), children: [
          const Text('Minta pelanggan scan QR ini pakai kamera HP-nya.',
              textAlign: TextAlign.center, style: TextStyle(fontSize: 18)),
          const SizedBox(height: 16),
          Center(
            child: QrImageView(
                data: url, size: 260, backgroundColor: Colors.white, padding: const EdgeInsets.all(16), semanticsLabel: 'QR kartu member'),
          ),
          const SizedBox(height: 16),
          ListenableBuilder(
            listenable: state,
            builder: (_, _) => Text(
              state.pending == 0
                  ? 'Sudah bisa dibuka. Berlaku 7 hari, sekali pakai.'
                  : 'Baru bisa dibuka setelah HP ini terhubung ke internet. Berlaku 7 hari, sekali pakai.',
              textAlign: TextAlign.center,
            ),
          ),
          const SizedBox(height: 24),
          OutlinedButton.icon(
            onPressed: () async {
              final error = await state.printer.printLines(cardLines(name, state.printer.width), qr: url);
              if (error != null && context.mounted) snack(context, error);
            },
            icon: const Icon(Icons.print_outlined),
            label: const Text('Cetak QR'),
          ),
          const SizedBox(height: 8),
          FilledButton(onPressed: () => Navigator.pop(context), child: const Text('Selesai')),
        ]),
      );
}
