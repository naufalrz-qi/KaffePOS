import 'package:material_ui/material_ui.dart';

import '../app/app_state.dart';
import '../core/format.dart';
import '../data/store.dart';
import 'theme.dart';
import 'widgets.dart';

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
      if (state.rejectedCount > 0) '${state.rejectedCount} data ditolak server. Lihat menu Masalah sync.',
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

/// Gabungan peringatan dan baris status, untuk layar yang headernya tidak memuat status. Ketuk untuk sync sekarang.
class SyncStatusBar extends StatelessWidget {
  const SyncStatusBar(this.state, {super.key});

  final AppState state;

  @override
  Widget build(BuildContext context) => Column(mainAxisSize: MainAxisSize.min, children: [
        PeringatanSync(state),
        InkWell(
          onTap: state.syncNow,
          child: Padding(padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14), child: BarisSync(state)),
        ),
      ]);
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
