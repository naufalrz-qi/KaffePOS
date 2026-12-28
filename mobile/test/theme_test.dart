import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/ui/theme.dart';
import 'package:material_ui/material_ui.dart';

/// Rasio kontras WCAG antara dua warna.
double contrast(Color a, Color b) {
  final (x, y) = (a.computeLuminance(), b.computeLuminance());
  return (max(x, y) + 0.05) / (min(x, y) + 0.05);
}

void main() {
  test('warna biru langit tetap terbaca di bawah matahari (kontras WCAG AA, PRD §12)', () {
    final theme = kasirTheme();
    final s = theme.colorScheme;
    expect(contrast(s.onPrimary, s.primary), greaterThanOrEqualTo(4.5)); // tombol utama, bar keranjang
    expect(contrast(s.onSecondaryContainer, s.secondaryContainer), greaterThanOrEqualTo(4.5)); // pilihan aktif, tombol PIN
    expect(contrast(s.onSurface, theme.scaffoldBackgroundColor), greaterThanOrEqualTo(4.5));
    expect(contrast(s.error, theme.scaffoldBackgroundColor), greaterThanOrEqualTo(4.5)); // peringatan & VOID
    // Judul AppBar tebal 20sp termasuk teks besar, cukup 3:1.
    expect(contrast(theme.appBarTheme.foregroundColor!, theme.appBarTheme.backgroundColor!), greaterThanOrEqualTo(3));
  });

  const pasanganTeks = {
    'teks di latar': (Warna.teks, Warna.latar),
    'teks di permukaan': (Warna.teks, Warna.permukaan),
    'teks redup di latar': (Warna.teksRedup, Warna.latar),
    'teks redup di permukaan': (Warna.teksRedup, Warna.permukaan),
    'aksen di latar': (Warna.aksen, Warna.latar),
    'aksen di permukaan': (Warna.aksen, Warna.permukaan),
    'putih di aksen': (Colors.white, Warna.aksen),
    'aksen lembut': (Warna.diAksenLembut, Warna.aksenLembut),
    'peringatan': (Warna.diPeringatan, Warna.peringatan),
    'bahaya': (Warna.diBahaya, Warna.bahaya),
    'bahaya di latar': (Warna.diBahaya, Warna.latar),
    'bahaya di aksen lembut': (Warna.diBahaya, Warna.aksenLembut), // sisa botol di tile yang sudah dipilih
    'sukses': (Warna.diSukses, Warna.sukses),
  };
  for (final MapEntry(key: nama, value: (teks, latar)) in pasanganTeks.entries) {
    test('$nama terbaca di bawah matahari (kontras WCAG AA, PRD §12)', () {
      expect(contrast(teks, latar), greaterThanOrEqualTo(4.5));
    });
  }

  test('tepi kolom isian terlihat (kontras WCAG 1.4.11)', () {
    expect(contrast(Warna.garisIsian, Warna.permukaan), greaterThanOrEqualTo(3));
  });

  test('tema memakai warna dan lima ukuran huruf dari Warna', () {
    final tema = kasirTheme();
    final s = tema.colorScheme;
    expect((s.primary, s.onPrimary), (Warna.aksen, Colors.white));
    expect((s.secondaryContainer, s.onSecondaryContainer), (Warna.aksenLembut, Warna.diAksenLembut));
    expect((s.error, s.onSurface), (Warna.diBahaya, Warna.teks));
    expect(tema.scaffoldBackgroundColor, Warna.latar);
    expect((tema.appBarTheme.backgroundColor, tema.appBarTheme.foregroundColor), (Warna.latar, Warna.teks));
    final t = tema.textTheme;
    expect({
      for (final gaya in [
        t.displayLarge, t.displayMedium, t.displaySmall, t.headlineLarge, t.headlineMedium, t.headlineSmall, //
        t.titleLarge, t.titleMedium, t.titleSmall, t.bodyLarge, t.bodyMedium, t.bodySmall, //
        t.labelLarge, t.labelMedium, t.labelSmall,
      ])
        gaya!.fontSize,
    }, {14, 16, 20, 28, 40});
  });

  testWidgets('durasi gerak jadi nol saat animasi dimatikan di pengaturan HP', (tester) async {
    for (final (mati, hasil) in [(false, 150), (true, 0)]) {
      late Duration durasi;
      await tester.pumpWidget(MediaQuery(
        data: MediaQueryData(disableAnimations: mati),
        child: Builder(builder: (context) {
          durasi = durasiGerak(context, const Duration(milliseconds: 150));
          return const SizedBox();
        }),
      ));
      expect(durasi.inMilliseconds, hasil);
    }
  });
}
