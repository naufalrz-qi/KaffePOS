import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/format.dart';
import '../data/store.dart';
import 'theme.dart';
import 'widgets.dart';

const tinggiHeader = 60.0;

/// Header ketiga tab, dua baris: [judul] dan status sync. Ketuk untuk sync sekarang (PRD K-26).
AppBar headerTab(BuildContext context, AppState state, String judul, {List<Widget> actions = const []}) => AppBar(
      toolbarHeight: tinggiHeader,
      titleSpacing: 0,
      title: InkWell(
        onTap: state.syncNow,
        child: Container(
          height: tinggiHeader,
          padding: const EdgeInsets.only(left: 16),
          child: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(judul, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.titleMedium),
            BarisSync(state),
          ]),
        ),
      ),
      actions: actions,
    );

/// Status sync satu baris: Online/Offline, jumlah menunggu, dan sync terakhir (PRD K-27).
class BarisSync extends StatelessWidget {
  const BarisSync(this.state, {super.key});

  final AppState state;

  @override
  Widget build(BuildContext context) {
    final last = state.lastSyncAt;
    final tz = state.snapshot?.outlet.timezone ?? 'Asia/Jakarta';
    final sync = last == null ? 'belum sync' : 'sync ${jam(outletTime(last, tz))}';
    return Row(children: [
      Icon(Icons.circle, size: 8, color: state.online ? Warna.diSukses : Warna.diPeringatan),
      const SizedBox(width: 6),
      // Mengecil, bukan terpotong: ketiga keterangannya harus selalu terbaca.
      Flexible(
        child: FittedBox(
          fit: BoxFit.scaleDown,
          child: Text('${state.online ? 'Online' : 'Offline'} · menunggu ${state.pending} · $sync',
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: Warna.teksRedup)),
        ),
      ),
    ]);
  }
}

/// Bar yang hanya muncul saat offline (kuning) atau ada peringatan (PRD K-27..K-29). Merah kalau ada data
/// yang tidak akan terkirim. Ketuk untuk sync sekarang.
class PeringatanSync extends StatelessWidget {
  const PeringatanSync(this.state, {super.key});

  final AppState state;

  @override
  Widget build(BuildContext context) {
    final gawat = [
      if (state.revoked) 'Device ini dicabut owner. Data baru tidak bisa dikirim.',
      if (state.rejectedCount > 0) '${state.rejectedCount} data ditolak server. ${state.shift == null ? 'Buka shift, lalu lihat' : 'Lihat'} Masalah sync di tab Lainnya.',
    ];
    final pesan = [
      ...gawat,
      if (!state.online && !state.revoked) 'Offline. Jualan tetap jalan, data dikirim nanti.',
      if (state.stalePending) 'Ada data belum terkirim lebih dari 24 jam. Cari sinyal lalu ketuk bar ini.',
      if (state.clockWarning) 'Jam HP selisih lebih dari 5 menit dari server. Perbaiki jam HP.',
      if (state.needsUpdate) 'Versi aplikasi terlalu lama. Update sebelum buka shift berikutnya.',
    ];
    if (pesan.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.fromLTRB(12, 0, 12, 4),
      child: Material(
        color: gawat.isEmpty ? Warna.peringatan : Warna.bahaya,
        borderRadius: BorderRadius.circular(12),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: state.syncNow,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              for (final p in pesan) Text(p, style: TextStyle(color: gawat.isEmpty ? Warna.diPeringatan : Warna.diBahaya)),
            ]),
          ),
        ),
      ),
    );
  }
}

/// Data yang ditolak server (status REJECTED) beserta alasannya (PRD K-27).
class SyncProblemsPage extends StatelessWidget {
  const SyncProblemsPage(this.state, {super.key});

  final AppState state;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Masalah sync')),
        body: FutureBuilder<List<OutboxRow>>(
          future: state.store.rejected(),
          builder: (context, result) {
            final rows = result.data ?? const <OutboxRow>[];
            if (rows.isEmpty) return const EmptyState(Icons.check_circle_outline, 'Tidak ada data yang ditolak server.');
            return ListView(children: [
              const ListTile(
                title: Text('Data di bawah ditolak server dan tidak dikirim ulang. Foto layar ini dan laporkan ke owner.'),
              ),
              for (final r in rows) ListTile(title: Text('${r.type} · ${r.createdAt}'), subtitle: Text(r.lastError ?? '-')),
            ]);
          },
        ),
      );
}
