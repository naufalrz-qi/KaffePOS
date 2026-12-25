# T05: App kasir memakai tema baru, dan semua layar terbukti muat

- Kotak: A
- Fitur: Fondasi gaya app kasir (Paket 1)
- Bergantung pada: T02, T03, T04

## Tujuan

Seluruh app kasir berganti ke gaya baru: header datar sewarna latar, abu netral, satu warna aksen, lima ukuran huruf. Test baru membuka 11 layar di 3 ukuran layar dan 2 skala huruf untuk memastikan tidak ada yang meluber.

## Wajib dibaca

- `mobile/lib/ui/theme.dart`: file yang akan diganti
- `mobile/test/theme_test.dart`: tempat menambah satu test
- `mobile/test/fixtures.dart`: `memoryStore` dan `stampSnapshot` yang dipakai test baru

## Boleh diubah

- `mobile/lib/ui/theme.dart` (ubah)
- `mobile/test/theme_test.dart` (ubah, hanya menambah)
- `mobile/test/tampilan_test.dart` (baru)

File lain tidak boleh diubah.

## Kontrak

- Class `Sky` dihapus.
- `Warna` dan `durasiGerak` tidak berubah dari T01.
- `kasirTheme()` tetap `ThemeData kasirTheme()` tanpa parameter.
- Ukuran huruf hanya 14, 16, 20, 28, dan 40.
- Test lama di `theme_test.dart` tidak diubah.
- `tampilan_test.dart` memuat font Roboto dari Flutter SDK. Font bawaan test selebar kotak, sehingga tanpa Roboto hampir semua layar terlihat meluber padahal tidak.

Aturan proyek yang berlaku:

- Tidak menambah paket di `pubspec.yaml` dan tidak menambah file font ke proyek.
- Nama dan komentar kode memakai Bahasa Indonesia, seperti di kode di bawah.

## Langkah

1. Pastikan `Sky` sudah tidak dipakai di luar `theme.dart`:

```bash
grep -rn "Sky\." mobile/lib mobile/test | grep -v "lib/ui/theme.dart"
```

   Hasilnya harus kosong. Kalau tidak kosong, berhenti dan lapor.

2. Ganti seluruh isi `mobile/lib/ui/theme.dart` dengan:

```dart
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
  return ThemeData(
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
      surfaceContainer: Warna.permukaan, // menu titik tiga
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
    dialogTheme: const DialogThemeData(backgroundColor: Warna.permukaan),
    listTileTheme: const ListTileThemeData(iconColor: Warna.teksRedup),
    snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating, backgroundColor: Warna.teks),
  );
}
```

3. `mobile/test/theme_test.dart`: tambahkan satu test. Baris berawalan `+` ditambahkan (tanda `+` tidak ikut ditulis), baris lain hanya penanda posisi.

```diff
@@ -47,4 +47,23 @@
   });
 
+  test('tema memakai warna dan lima ukuran huruf dari Warna', () {
+    final tema = kasirTheme();
+    final s = tema.colorScheme;
+    expect((s.primary, s.onPrimary), (Warna.aksen, Colors.white));
+    expect((s.secondaryContainer, s.onSecondaryContainer), (Warna.aksenLembut, Warna.diAksenLembut));
+    expect((s.error, s.onSurface), (Warna.diBahaya, Warna.teks));
+    expect(tema.scaffoldBackgroundColor, Warna.latar);
+    expect((tema.appBarTheme.backgroundColor, tema.appBarTheme.foregroundColor), (Warna.latar, Warna.teks));
+    final t = tema.textTheme;
+    expect({
+      for (final gaya in [
+        t.displayLarge, t.displayMedium, t.displaySmall, t.headlineLarge, t.headlineMedium, t.headlineSmall, //
+        t.titleLarge, t.titleMedium, t.titleSmall, t.bodyLarge, t.bodyMedium, t.bodySmall, //
+        t.labelLarge, t.labelMedium, t.labelSmall,
+      ])
+        gaya!.fontSize,
+    }, {14, 16, 20, 28, 40});
+  });
+
   testWidgets('durasi gerak jadi nol saat animasi dimatikan di pengaturan HP', (tester) async {
     for (final (mati, hasil) in [(false, 150), (true, 0)]) {
```

4. Buat `mobile/test/tampilan_test.dart` dengan isi:

```dart
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/app/app_state.dart';
import 'package:kasir/data/snapshot.dart';
import 'package:kasir/sync/api.dart';
import 'package:kasir/ui/cart_page.dart';
import 'package:kasir/ui/history_page.dart';
import 'package:kasir/ui/member_page.dart';
import 'package:kasir/ui/payment_page.dart';
import 'package:kasir/ui/pos_page.dart';
import 'package:kasir/ui/shift_pages.dart';
import 'package:kasir/ui/start_pages.dart';
import 'package:kasir/ui/success_page.dart';
import 'package:kasir/ui/theme.dart';
import 'package:material_ui/material_ui.dart';

import 'fixtures.dart';

const _sale = {
  'receipt_no': 'GRB01-3-261225-0042',
  'total': 1250000,
  'payments': [
    {'method': 'CASH', 'tendered': 1300000, 'change': 50000},
  ],
  'local': {'member': 'budikopi', 'stamps': 10, 'card_url': 'https://card.uji/a/x'},
};

/// Font bawaan test selebar kotak, jadi hampir semua baris terlihat meluber. Pakai Roboto dari Flutter SDK, seperti di HP.
Future<void> _muatRoboto() async {
  final folder = '${Platform.environment['FLUTTER_ROOT']}/bin/cache/artifacts/material_fonts';
  final roboto = FontLoader('Roboto');
  for (final berkas in ['roboto-regular.ttf', 'roboto-medium.ttf', 'roboto-bold.ttf']) {
    roboto.addFont(File('$folder/$berkas').readAsBytes().then(ByteData.sublistView));
  }
  await roboto.load();
}

void main() {
  late AppState state;

  setUpAll(_muatRoboto);

  /// Nama menu panjang, keranjang terisi, offline, belum pernah sync: keadaan yang paling makan tempat.
  Future<void> siapkan(WidgetTester tester) async {
    final json = stampSnapshot();
    ((json['products'] as List).first as Map)['name'] = 'Es Kopi Susu Gula Aren Spesial';
    final snap = Snapshot(1, json);
    final store = (await tester.runAsync(memoryStore))!;
    state = AppState(store: store, api: Api('http://server/api/v1'), autoSync: false)
      ..snapshot = snap
      ..staff = snap.staff.first;
    state.cart
      ..add(snap.products[0], [snap.groupsOf(snap.products[0]).first.options[1]], qty: 3, note: 'kurang manis')
      ..add(snap.products[1], const [], qty: 12);
  }

  final halaman = <String, Widget Function()>{
    'aktivasi': () => ActivationPage(state),
    'unduh data': () => DownloadPage(state),
    'login': () => LoginPage(state),
    'buka shift': () => OpenShiftPage(state),
    'jualan': () => PosPage(state),
    'keranjang': () => CartPage(state),
    'pembayaran': () => PaymentPage(state),
    'berhasil': () => SuccessPage(state, _sale),
    'riwayat': () => HistoryPage(state),
    'member': () => MemberPage(state),
    'tutup shift': () => CloseShiftPage(state),
  };

  for (final ukuran in const [Size(360, 640), Size(360, 760), Size(800, 1280)]) {
    for (final skala in const [1.0, 1.3]) {
      testWidgets('semua layar muat di ${ukuran.width.toInt()}×${ukuran.height.toInt()}, huruf ×$skala', (tester) async {
        tester.view.physicalSize = ukuran * 2;
        tester.view.devicePixelRatio = 2;
        tester.platformDispatcher.textScaleFactorTestValue = skala;
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        await siapkan(tester);
        for (final MapEntry(key: nama, value: buat) in halaman.entries) {
          await tester.pumpWidget(MaterialApp(theme: kasirTheme(), home: buat()));
          await tester.pump();
          expect(tester.takeException(), isNull, reason: 'layar $nama');
        }
      });
    }
  }
}
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| 11 layar di 360×640, huruf 1,0× | Tidak ada yang meluber |
| 11 layar di 360×640, huruf 1,3× (paling sempit) | Tidak ada yang meluber |
| 11 layar di 800×1280, huruf 1,3× | Tidak ada yang meluber |
| Ada layar yang meluber (salah) | Test gagal dan menulis nama layarnya, misalnya `layar jualan` |

## Kriteria selesai

- [ ] Tidak ada lagi `Sky` di `mobile/lib` dan `mobile/test`.
- [ ] Enam test `semua layar muat di ...` lulus.
- [ ] Test `tema memakai warna dan lima ukuran huruf dari Warna` lulus.
- [ ] Hanya tiga file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek.

```bash
(cd mobile && flutter test -r failures-only test/theme_test.dart test/tampilan_test.dart test/member_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
grep -rnw "Sky" mobile/lib mobile/test
```

Hasil yang diharapkan: `+37: All tests passed!`, lalu `No issues found!`, lalu `grep` tidak menampilkan apa pun. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- Perintah di langkah 1 masih menemukan `Sky.` di luar `theme.dart`.
- Test menulis bahwa file `roboto-regular.ttf` tidak ditemukan. Jangan menambah font ke proyek.
- Ada layar yang meluber. Perbaikannya ada di file halaman, jadi butuh kartu lain. Tulis nama layar, ukuran, dan jumlah pikselnya di laporan.
