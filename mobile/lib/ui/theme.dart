import 'package:material_ui/material_ui.dart';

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

/// Angka selebar sama, supaya nominal tidak bergoyang saat berubah.
TextStyle _huruf(double ukuran, [FontWeight? tebal]) =>
    TextStyle(fontSize: ukuran, fontWeight: tebal, fontFeatures: const [FontFeature.tabularFigures()]);

/// Tema app kasir. Lima ukuran huruf: 14 keterangan, 16 isi, 20 judul, 28 angka penting, 40 angka terbesar.
ThemeData kasirTheme() {
  const bentuk = RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(12)));
  const tinggiTombol = Size(64, 48);
  final huruf = TextTheme(
    displayLarge: _huruf(40, FontWeight.w700),
    displayMedium: _huruf(40, FontWeight.w700),
    displaySmall: _huruf(40, FontWeight.w700),
    headlineLarge: _huruf(28, FontWeight.w700),
    headlineMedium: _huruf(28, FontWeight.w700),
    headlineSmall: _huruf(28, FontWeight.w700),
    titleLarge: _huruf(20, FontWeight.w600),
    titleMedium: _huruf(16, FontWeight.w600),
    titleSmall: _huruf(14, FontWeight.w600),
    bodyLarge: _huruf(16),
    bodyMedium: _huruf(14),
    bodySmall: _huruf(14),
    labelLarge: _huruf(16, FontWeight.w600),
    labelMedium: _huruf(14),
    labelSmall: _huruf(14),
  );
  final tema = ThemeData(
    fontFamily: 'PlusJakartaSans',
    colorScheme: ColorScheme.fromSeed(
      seedColor: Warna.aksen,
      primary: Warna.aksen,
      onPrimary: Colors.white,
      primaryContainer: Warna.aksenLembut,
      onPrimaryContainer: Warna.diAksenLembut,
      secondaryContainer: Warna.aksenLembut,
      onSecondaryContainer: Warna.diAksenLembut,
      error: Warna.diBahaya,
      onError: Colors.white,
      errorContainer: Warna.bahaya,
      onErrorContainer: Warna.diBahaya,
      surface: Warna.permukaan,
      onSurface: Warna.teks,
      onSurfaceVariant: Warna.teksRedup,
      surfaceContainerLow: Warna.permukaan, // sheet dan chip
      surfaceContainer: Warna.permukaan, // menu pilihan
      surfaceContainerHigh: Warna.permukaan, // dialog
      outline: Warna.garisIsian,
      outlineVariant: Warna.garis,
      surfaceTint: Colors.transparent,
    ),
    textTheme: huruf,
    scaffoldBackgroundColor: Warna.latar,
    appBarTheme: const AppBarThemeData(
      backgroundColor: Warna.latar,
      foregroundColor: Warna.teks,
      elevation: 0,
      scrolledUnderElevation: 0, // header tetap datar saat konten digulir
    ),
    cardTheme: const CardThemeData(
      color: Warna.permukaan,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(16))),
    ),
    filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(shape: bentuk, minimumSize: tinggiTombol)),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        shape: bentuk,
        minimumSize: tinggiTombol,
        backgroundColor: Warna.permukaan,
        side: const BorderSide(color: Warna.garis),
      ),
    ),
    inputDecorationTheme: const InputDecorationThemeData(
      filled: true,
      fillColor: Warna.permukaan,
      border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
    ),
    navigationBarTheme: NavigationBarThemeData(
      height: 60,
      backgroundColor: Warna.permukaan,
      indicatorColor: Warna.aksenLembut,
      elevation: 0,
      // Baris dirapatkan supaya label tetap utuh di tinggi 60 saat huruf HP diperbesar.
      labelTextStyle: WidgetStateProperty.resolveWith((s) => _huruf(14, FontWeight.w600)
          .copyWith(height: 1.2, color: s.contains(WidgetState.selected) ? Warna.aksen : Warna.teksRedup)),
      iconTheme: WidgetStateProperty.resolveWith(
          (s) => IconThemeData(color: s.contains(WidgetState.selected) ? Warna.aksen : Warna.teksRedup)),
    ),
    listTileTheme: const ListTileThemeData(iconColor: Warna.teksRedup),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating, backgroundColor: Warna.teks),
  );
  // Judul dialog bawaan memakai headlineSmall (28), terlalu besar untuk judul. titleLarge diambil dari tema jadi,
  // karena `huruf` belum memuat jenis huruf dan warnanya.
  return tema.copyWith(
    dialogTheme: DialogThemeData(backgroundColor: Warna.permukaan, titleTextStyle: tema.textTheme.titleLarge),
  );
}
