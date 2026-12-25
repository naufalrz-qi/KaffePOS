import 'dart:convert';
import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui';

import '../config.dart';

const _init = [0x1B, 0x40]; // ESC @: reset printer
const _feedAndCut = [0x0A, 0x0A, 0x0A, 0x1D, 0x56, 0x42, 0x00]; // 3 baris kosong + GS V 66 0 (diabaikan printer tanpa pisau)

/// [qr] dicetak di bawah teks, mis. QR aktivasi kartu member (PRD K-22).
List<int> escposText(List<String> lines, {String? qr}) =>
    [..._init, ..._lines(lines), if (qr != null) ...escposQr(qr), ..._feedAndCut];

/// Karakter di luar ASCII cetak diganti '?' supaya aman di semua code page.
List<int> _lines(List<String> lines) => [
      for (final line in lines) ...[
        for (final c in line.codeUnits) c >= 0x20 && c < 0x7F ? c : 0x3F,
        0x0A,
      ],
    ];

/// Lembar uji: satu lembar untuk mengisi satu baris tabel docs/printer.md.
List<int> escposTestPage(int width, {List<int> logo = const []}) => [
      ..._init,
      ...logo,
      ..._lines(['$appName - cetak tes', '-' * width, '1. Angka pas satu baris:', ('1234567890' * 5).substring(0, width)]),
      ..._lines(['2. Gambar A, kotak utuh:']),
      ..._testImage(200),
      ..._lines(['3. Gambar B, kotak utuh:']),
      ..._testImage(24),
      ..._lines(['4. QR bisa di-scan HP:']),
      ...escposQr('KP1:K7F3X9QA'),
      ..._lines(['5. Kertas terpotong sendiri', '   (kalau printernya berpisau)']),
      ..._feedAndCut,
    ];

/// Kotak bersilang seukuran logo terbesar (384 x 200 titik = 9,6 KB), dikirim per [band] baris. A sekaligus seperti
/// logo di struk, B sedikit-sedikit: kalau hanya B yang utuh, buffer printernya kecil (lihat catatan di escposRaster).
List<int> _testImage(int band) {
  const w = 384, h = 200;
  final rgba = Uint8List(w * h * 4)..fillRange(0, w * h * 4, 255);
  for (var y = 0; y < h; y++) {
    for (var x = 0; x < w; x++) {
      final border = x < 3 || y < 3 || x >= w - 3 || y >= h - 3;
      final cross = (x * h - y * w).abs() < 2 * w || (x * h - (h - y) * w).abs() < 2 * w;
      if (border || cross) rgba.fillRange((y * w + x) * 4, (y * w + x) * 4 + 3, 0);
    }
  }
  return [
    0x1B, 0x61, 0x01,
    for (var y = 0; y < h; y += band)
      ...escposRaster(Uint8List.sublistView(rgba, y * w * 4, math.min(y + band, h) * w * 4), w, math.min(band, h - y)),
    0x1B, 0x61, 0x00,
  ];
}

/// Logo PNG → gambar hitam-putih di tengah kertas (PRD A-01). Server sudah mengecilkannya ke maks 384 px,
/// yaitu lebar cetak kertas 58 mm.
Future<List<int>> escposLogo(Uint8List png) async {
  final image = (await (await instantiateImageCodec(png)).getNextFrame()).image;
  final rgba = (await image.toByteData())!.buffer.asUint8List();
  return [0x1B, 0x61, 0x01, ...escposRaster(rgba, image.width, image.height), 0x1B, 0x61, 0x00];
}

/// Piksel RGBA (alpha sudah dikalikan) → GS v 0: 1 bit per piksel, 1 = hitam, bit paling kiri = piksel pertama.
// ponytail: ambang 50% tanpa dithering, jadi logo foto/gradasi kurang halus; dan dikirim sekaligus (≤ 9,6 KB).
// Kalau printer murah mencetaknya terputus, pecah per ±24 baris.
List<int> escposRaster(Uint8List rgba, int width, int height) {
  final rowBytes = (width + 7) >> 3;
  final bits = Uint8List(rowBytes * height);
  for (var i = 0; i < width * height; i++) {
    final [r, g, b, a] = rgba.sublist(i * 4, i * 4 + 4);
    final light = (r * 299 + g * 587 + b * 114) ~/ 1000 + 255 - a; // bagian transparan = kertas putih
    if (light < 128) bits[i ~/ width * rowBytes + (i % width >> 3)] |= 0x80 >> (i % width & 7);
  }
  return [0x1D, 0x76, 0x30, 0x00, rowBytes & 0xFF, rowBytes >> 8, height & 0xFF, height >> 8, ...bits];
}

/// QR native ESC/POS (GS ( k, model 2, koreksi error M). Dipakai lembar uji dan struk member baru.
List<int> escposQr(String data, {int moduleSize = 6}) {
  final bytes = utf8.encode(data);
  final len = bytes.length + 3;
  return [
    0x1B, 0x61, 0x01, // rata tengah
    0x1D, 0x28, 0x6B, 0x04, 0x00, 0x31, 0x41, 0x32, 0x00, // model 2
    0x1D, 0x28, 0x6B, 0x03, 0x00, 0x31, 0x43, moduleSize, // ukuran modul
    0x1D, 0x28, 0x6B, 0x03, 0x00, 0x31, 0x45, 0x31, // koreksi error M
    0x1D, 0x28, 0x6B, len & 0xFF, len >> 8, 0x31, 0x50, 0x30, ...bytes, // simpan data
    0x1D, 0x28, 0x6B, 0x03, 0x00, 0x31, 0x51, 0x30, // cetak
    0x0A, 0x1B, 0x61, 0x00, // baris baru, rata kiri lagi
  ];
}
