import 'package:material_ui/material_ui.dart';

/// Palet biru langit (skala "sky" Tailwind). Teks putih hanya di atas [c600] ke atas;
/// biru yang lebih muda kontrasnya terlalu rendah untuk dibaca di bawah matahari (PRD §12).
abstract final class Sky {
  static const c50 = Color(0xFFF0F9FF);
  static const c100 = Color(0xFFE0F2FE);
  static const c200 = Color(0xFFBAE6FD);
  static const c500 = Color(0xFF0EA5E9);
  static const c600 = Color(0xFF0284C7);
  static const c700 = Color(0xFF0369A1);
  static const c800 = Color(0xFF075985);
  static const c900 = Color(0xFF0C4A6E);
  static const c950 = Color(0xFF082F49);
}

/// Warna app kasir, dinamai menurut fungsinya (docs/RENCANA-UI.md bagian 2).
/// Kontras tiap pasangan latar dan teks diperiksa di test/theme_test.dart.
abstract final class Warna {
  static const latar = Color(0xFFF1F5F9);
  static const permukaan = Color(0xFFFFFFFF);
  static const garis = Color(0xFFCBD5E1); // hiasan saja, terlalu pucat untuk teks
  static const garisIsian = Color(0xFF64748B);
  static const teks = Color(0xFF0F172A);
  static const teksRedup = Color(0xFF475569);
  static const aksen = Color(0xFF0369A1);
  static const aksenLembut = Color(0xFFE0F2FE);
  static const diAksenLembut = Color(0xFF075985);
  static const peringatan = Color(0xFFFEF3C7);
  static const diPeringatan = Color(0xFF78350F);
  static const bahaya = Color(0xFFFEE2E2);
  static const diBahaya = Color(0xFF991B1B);
  static const sukses = Color(0xFFDCFCE7);
  static const diSukses = Color(0xFF166534);
}

/// Durasi gerak buatan sendiri. Nol kalau "hapus animasi" aktif di pengaturan HP.
Duration durasiGerak(BuildContext context, Duration normal) =>
    MediaQuery.disableAnimationsOf(context) ? Duration.zero : normal;

/// Tema app kasir. Ukuran tombol besar tetap diatur di halaman masing-masing.
ThemeData kasirTheme() {
  const rounded = RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(14)));
  return ThemeData(
    colorScheme: ColorScheme.fromSeed(
      seedColor: Sky.c500,
      primary: Sky.c700,
      onPrimary: Colors.white,
      primaryContainer: Sky.c100,
      onPrimaryContainer: Sky.c900,
      secondaryContainer: Sky.c200,
      onSecondaryContainer: Sky.c900,
      onSurface: Sky.c950,
    ),
    scaffoldBackgroundColor: Sky.c50,
    appBarTheme: const AppBarThemeData(
      backgroundColor: Sky.c600,
      foregroundColor: Colors.white,
      surfaceTintColor: Colors.transparent, // warna header tidak berubah saat konten digulir
      titleTextStyle: TextStyle(fontSize: 20, fontWeight: FontWeight.w600, color: Colors.white),
    ),
    cardTheme: const CardThemeData(
      color: Colors.white,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(16)),
        side: BorderSide(color: Sky.c200),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(shape: rounded)),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(shape: rounded, side: const BorderSide(color: Sky.c700)),
    ),
    inputDecorationTheme: const InputDecorationThemeData(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
    ),
    dialogTheme: const DialogThemeData(backgroundColor: Colors.white),
    listTileTheme: const ListTileThemeData(iconColor: Sky.c700),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating, backgroundColor: Sky.c900),
  );
}
