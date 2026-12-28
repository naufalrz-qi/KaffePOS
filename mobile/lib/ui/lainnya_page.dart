import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import 'bottles.dart';
import 'member_page.dart';
import 'printer_page.dart';
import 'shift_pages.dart';
import 'sync_status.dart';
import 'theme.dart';
import 'widgets.dart';

/// Tab Lainnya: semua yang bukan jualan dan riwayat, dikelompokkan.
class LainnyaPage extends StatelessWidget {
  const LainnyaPage(this.state, {super.key});

  final AppState state;

  @override
  Widget build(BuildContext context) {
    void buka(Widget page) => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => page));
    final berstok = state.stockedProducts.isNotEmpty;
    final ditolak = state.rejectedCount;
    return Scaffold(
      appBar: headerTab(context, state, 'Lainnya'),
      body: Column(children: [
        PeringatanSync(state),
        Expanded(
          child: ListView(padding: const EdgeInsets.fromLTRB(12, 0, 12, 12), children: [
            _Kelompok('Uang dan shift', [
              _Baris(Icons.swap_vert, 'Kas masuk / keluar', 'Ambil atau tambah uang di laci', () => askCashMove(context, state)),
              _Baris(Icons.lock_clock, 'Tutup shift', berstok ? 'Hitung uang dan botol' : 'Hitung uang di laci',
                  () => buka(CloseShiftPage(state))),
            ]),
            if (berstok || state.stampRule != null)
              _Kelompok('Barang dan pelanggan', [
                if (berstok)
                  _Baris(Icons.delete_outline, 'Barang rusak', 'Tumpah, basi, atau pecah', () => buka(WastePage(state))),
                if (state.stampRule != null)
                  _Baris(Icons.loyalty_outlined, 'Member', 'Cari, daftar, dan QR kartu', () => buka(MemberPage(state))),
              ]),
            _Kelompok('HP ini', [
              ListenableBuilder(
                listenable: state.printer, // nama printer berubah tanpa mengubah AppState
                builder: (_, _) => _Baris(
                    Icons.print_outlined, 'Printer', state.printer.name ?? 'Belum dipilih', () => buka(PrinterPage(state))),
              ),
              _Baris(Icons.sync_problem, 'Masalah sync', ditolak > 0 ? '$ditolak data ditolak server' : 'Tidak ada masalah',
                  () => buka(SyncProblemsPage(state)),
                  gawat: ditolak > 0),
              _Baris(Icons.switch_account, 'Ganti staf', 'Keluar dari akun ${state.staff!.name}', () => _gantiStaf(context)),
            ]),
          ]),
        ),
      ]),
    );
  }

  /// Keluar ikut menghapus keranjang, jadi ditanyakan dulu kalau masih ada isinya.
  Future<void> _gantiStaf(BuildContext context) async {
    if (state.cart.isEmpty || await confirm(context, 'Ganti staf?', 'Pesanan yang belum dibayar akan dihapus.')) {
      state.logout();
    }
  }
}

class _Kelompok extends StatelessWidget {
  const _Kelompok(this.judul, this.baris);

  final String judul;
  final List<Widget> baris;

  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(4, 12, 4, 4),
          child: Semantics(
            header: true,
            child: Text(judul, style: Theme.of(context).textTheme.titleSmall?.copyWith(color: Warna.teksRedup)),
          ),
        ),
        Card(clipBehavior: Clip.antiAlias, child: Column(children: baris)),
      ]);
}

class _Baris extends StatelessWidget {
  const _Baris(this.icon, this.judul, this.penjelasan, this.onTap, {this.gawat = false});

  final IconData icon;
  final String judul, penjelasan;
  final VoidCallback onTap;
  final bool gawat;

  @override
  Widget build(BuildContext context) {
    final huruf = Theme.of(context).textTheme;
    return ListTile(
      minTileHeight: 60,
      leading: Icon(icon),
      title: Text(judul, style: huruf.titleMedium),
      subtitle: Text(penjelasan,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: huruf.bodyMedium?.copyWith(color: gawat ? Warna.diBahaya : Warna.teksRedup)),
      onTap: onTap,
    );
  }
}
