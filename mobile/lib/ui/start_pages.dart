import 'package:material_ui/material_ui.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../app/app_state.dart';
import '../config.dart';
import '../crash.dart';
import '../data/snapshot.dart';
import '../sync/api.dart';
import 'sync_status.dart';
import 'theme.dart';
import 'widgets.dart';

/// Aktivasi HP dengan kode dari dashboard (PRD K-01). Butuh internet satu kali.
class ActivationPage extends StatefulWidget {
  const ActivationPage(this.state, {super.key});

  final AppState state;

  @override
  State<ActivationPage> createState() => _ActivationPageState();
}

class _ActivationPageState extends State<ActivationPage> {
  final _code = TextEditingController();
  var _busy = false;
  String? _error;

  Future<void> _scan() async {
    final code = await Navigator.of(context).push(MaterialPageRoute<String>(
        builder: (_) => const ScanCodePage(
            title: 'Scan QR aktivasi',
            hint: 'Arahkan kamera ke QR di halaman device pada dashboard.',
            wrong: 'Itu bukan QR aktivasi $appName.',
            parse: activationCodeFrom)));
    if (code == null || !mounted) return;
    _code.text = code;
    await _submit();
  }

  Future<void> _submit() async {
    FocusScope.of(context).unfocus(); // keyboard menutupi pesan error di bawah kolom
    setState(() {
      _busy = true;
      _error = null;
    });
    String? error;
    try {
      await widget.state.activate(_code.text);
    } on ApiError catch (e) {
      error = e.message;
    } catch (e, st) {
      reportError(e, st);
      error = 'Tidak bisa terhubung ke server. Periksa internet lalu coba lagi.';
    }
    if (mounted) {
      setState(() {
        _busy = false;
        _error = error;
      });
    }
  }

  @override
  Widget build(BuildContext context) => LayarTugas(
        konteks: appName,
        judul: 'Aktifkan HP kasir',
        penjelasan: 'Minta kode atau QR ke owner, di menu Device pada dashboard. Berlaku 15 menit, sekali pakai, dan butuh internet.',
        isi: [
          TextField(
            controller: _code,
            maxLength: 8,
            textCapitalization: TextCapitalization.characters,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.headlineSmall?.copyWith(letterSpacing: 6),
            decoration: InputDecoration(labelText: 'Kode aktivasi', errorText: _error, errorMaxLines: 4),
          ),
          const SizedBox(height: 8),
          OutlinedButton.icon(
            onPressed: _busy ? null : _scan,
            icon: const Icon(Icons.qr_code_scanner),
            label: const Text('Scan QR'),
          ),
        ],
        bawah: [
          TombolUtama(
            icon: Icons.link,
            label: _busy ? 'Menghubungi server…' : 'Aktifkan',
            onPressed: _busy ? null : _submit,
          ),
        ],
      );
}

/// Isi QR di halaman device dashboard = kode 8 karakter apa adanya (Crockford base32, tanpa I, L, O, U).
String? activationCodeFrom(String? qr) {
  final code = qr?.trim().toUpperCase() ?? '';
  return RegExp(r'^[0-9A-HJKMNP-TV-Z]{8}$').hasMatch(code) ? code : null;
}

/// Kamera untuk QR aktivasi (PRD K-01) & kartu member (K-21). Hasil [parse] dikembalikan lewat Navigator.pop.
class ScanCodePage extends StatefulWidget {
  const ScanCodePage({super.key, required this.title, required this.hint, required this.wrong, required this.parse});

  final String title, hint, wrong;
  final String? Function(String? qr) parse; // null = QR lain

  @override
  State<ScanCodePage> createState() => _ScanCodePageState();
}

class _ScanCodePageState extends State<ScanCodePage> {
  late var _hint = widget.hint;
  var _done = false; // kamera bisa melapor lagi sebelum halaman ini tertutup

  void _onDetect(BarcodeCapture capture) {
    if (_done) return;
    final code = capture.barcodes.map((b) => widget.parse(b.rawValue)).nonNulls.firstOrNull;
    if (code == null) return setState(() => _hint = widget.wrong);
    _done = true;
    Navigator.pop(context, code);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: Column(children: [
          Expanded(
            child: MobileScanner(
              onDetect: _onDetect,
              errorBuilder: (_, error) => EmptyState(
                  Icons.no_photography_outlined,
                  error.errorCode == MobileScannerErrorCode.permissionDenied
                      ? 'Kamera belum diizinkan. Izinkan di pengaturan HP, atau kembali dan ketik saja.'
                      : 'Kamera tidak bisa dipakai. Kembali dan ketik saja.'),
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Text(_hint, textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodyLarge),
          ),
        ]),
      );
}

/// Sudah diaktivasi tetapi data menu belum terunduh, atau device sudah dicabut owner.
class DownloadPage extends StatelessWidget {
  const DownloadPage(this.state, {super.key});

  final AppState state;

  @override
  Widget build(BuildContext context) => LayarTugas(
        konteks: appName,
        judul: state.revoked ? 'Device ini sudah dicabut owner' : 'Data menu belum terunduh',
        penjelasan: state.revoked ? 'Untuk memakainya lagi, minta kode aktivasi baru ke owner.' : 'Pastikan ada internet, lalu coba lagi.',
        bawah: [
          if (state.revoked)
            TombolUtama(icon: Icons.restart_alt, label: 'Reset & aktivasi ulang', onPressed: state.resetDevice)
          else
            TombolUtama(icon: Icons.refresh, label: 'Coba lagi', onPressed: state.syncNow),
        ],
      );
}

const _roleLabels = {'OWNER': 'Owner', 'MANAGER': 'Manager', 'CASHIER': 'Kasir'};

/// Kartu staf di layar login: inisial, nama, dan peran.
class _StaffCard extends StatelessWidget {
  const _StaffCard(this.staff, {required this.onTap});

  final Staff staff;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(8),
            child: Column(mainAxisAlignment: MainAxisAlignment.center, children: [
              CircleAvatar(
                radius: 24,
                backgroundColor: Warna.aksenLembut,
                foregroundColor: Warna.diAksenLembut,
                child: Text(staff.name.isEmpty ? '?' : staff.name[0].toUpperCase(),
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(color: Warna.diAksenLembut)),
              ),
              const SizedBox(height: 8),
              Text(staff.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.titleMedium),
              Text(_roleLabels[staff.role] ?? staff.role, style: const TextStyle(color: Warna.teksRedup)),
            ]),
          ),
        ),
      );
}

/// Pilih nama staf lalu masukkan PIN (PRD K-02). Bisa offline.
class LoginPage extends StatelessWidget {
  const LoginPage(this.state, {super.key});

  final AppState state;

  Future<void> _login(BuildContext context, Staff staff) async {
    final pin = await askPin(context, 'PIN ${staff.name}');
    if (pin == null) return;
    final error = await state.login(staff, pin);
    if (error != null && context.mounted) snack(context, error);
  }

  @override
  Widget build(BuildContext context) {
    final snap = state.snapshot!;
    return LayarTugas(
      konteks: snap.outlet.name,
      judul: 'Siapa yang jaga?',
      penjelasan: 'Pilih namamu, lalu masukkan PIN.',
      isi: [
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          childAspectRatio: 1.1,
          children: [for (final s in snap.staff) _StaffCard(s, onTap: () => _login(context, s))],
        ),
      ],
    );
  }
}

/// Buka shift dengan modal awal (PRD K-03). Reset device juga ada di sini, karena hanya boleh tanpa shift terbuka.
class OpenShiftPage extends StatefulWidget {
  const OpenShiftPage(this.state, {super.key});

  final AppState state;

  @override
  State<OpenShiftPage> createState() => _OpenShiftPageState();
}

class _OpenShiftPageState extends State<OpenShiftPage> {
  final _cash = TextEditingController();
  var _busy = false;

  Future<void> _open() async {
    setState(() => _busy = true);
    try {
      await widget.state.openShift(parseMoney(_cash.text)); // app.dart lalu menampilkan layar jualan
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _reset() async {
    final state = widget.state;
    if (state.pending > 0 && !state.revoked) {
      snack(context, 'Masih ada ${state.pending} data belum terkirim. Sync dulu sebelum reset.');
      return;
    }
    final ok = await confirm(
        context,
        'Reset device?',
        state.revoked
            ? 'Device sudah dicabut. ${state.pending} data yang belum terkirim akan hilang.'
            : 'Semua data di HP ini dihapus dan HP harus diaktivasi ulang dengan kode baru.');
    if (ok) await state.resetDevice();
  }

  @override
  Widget build(BuildContext context) {
    final state = widget.state;
    return Scaffold(
      appBar: AppBar(title: Text('Halo, ${state.staff!.name}'), actions: [
        TextButton.icon(
          onPressed: state.logout,
          icon: const Icon(Icons.switch_account),
          label: const Text('Ganti staf'),
        ),
        PopupMenuButton<String>(
          onSelected: (_) => _reset(),
          itemBuilder: (_) => const [
            PopupMenuItem(
              value: 'reset',
              child: Row(children: [Icon(Icons.phonelink_erase, color: Warna.teksRedup), SizedBox(width: 12), Text('Reset device')]),
            ),
          ],
        ),
      ]),
      body: ListView(padding: const EdgeInsets.all(24), children: [
        if (state.needsUpdate) ...[
          const Card(
            child: ListTile(
              leading: Icon(Icons.system_update),
              title: Text('Versi aplikasi terlalu lama'),
              subtitle: Text('Update aplikasi dulu sebelum membuka shift baru.'),
            ),
          ),
          const SizedBox(height: 16),
        ],
        Card(
          child: ListTile(
            leading: const Icon(Icons.storefront),
            title: Text(state.snapshot!.outlet.name, style: const TextStyle(fontWeight: FontWeight.w600)),
            subtitle: const Text('Hitung uang modal di laci/kantong, lalu buka shift.'),
          ),
        ),
        const SizedBox(height: 16),
        // Tanpa autofocus: halaman ini juga dibangun di belakang rekap tutup shift, dan keyboard tidak boleh muncul di sana.
        MoneyField(controller: _cash, label: 'Modal awal'),
        const SizedBox(height: 16),
        TombolUtama(
          icon: Icons.play_arrow,
          label: 'Buka shift',
          onPressed: _busy || state.needsUpdate ? null : _open,
        ),
      ]),
      bottomNavigationBar: SafeArea(child: SyncStatusBar(state)),
    );
  }
}
