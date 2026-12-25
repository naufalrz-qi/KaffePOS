import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:kasir/print/escpos.dart';

import 'fixtures.dart';

void main() {
  test('teks: reset, ASCII apa adanya, karakter lain jadi ?, lalu feed & potong', () {
    expect(escposText(['Ab', 'é']), [0x1B, 0x40, 0x41, 0x62, 0x0A, 0x3F, 0x0A, 0x0A, 0x0A, 0x0A, 0x1D, 0x56, 0x42, 0x00]);
  });

  test('logo: 1 bit per piksel, baris digenapkan ke byte, transparan = putih', () async {
    expect(await escposLogo(base64.decode(logoPng)), [
      0x1B, 0x61, 0x01, // rata tengah
      0x1D, 0x76, 0x30, 0x00, 2, 0, 2, 0, // 2 byte per baris, 2 baris
      0xFF, 0x80, 0x00, 0x00,
      0x1B, 0x61, 0x00,
    ]);
  });

  test('QR: panjang data dikodekan sebagai pL pH, diakhiri perintah cetak', () {
    final bytes = escposQr('KP1:ABC'); // 7 byte data + 3
    final store = bytes.indexOf(0x50); // fungsi 80 = simpan data
    expect(bytes.sublist(store - 3, store + 3), [10, 0, 0x31, 0x50, 0x30, 0x4B]);
    expect(bytes.sublist(bytes.length - 12), [0x1D, 0x28, 0x6B, 0x03, 0x00, 0x31, 0x51, 0x30, 0x0A, 0x1B, 0x61, 0x00]);
  });

  test('lembar uji: angka pas selebar kertas, gambar A dikirim sekaligus dan B per 24 baris', () {
    for (final width in [32, 48]) {
      final (text, images) = _print(escposTestPage(width));
      expect(text, contains('\n${('1234567890' * 5).substring(0, width)}\n'));
      expect(images, [(48, 200), for (var i = 0; i < 8; i++) (48, 24), (48, 8)]);
    }
  });
}

/// Printer tiruan: urai perintah satu per satu → teks & ukuran gambar (byte per baris, jumlah baris).
(String, List<(int, int)>) _print(List<int> bytes) {
  final text = StringBuffer(), images = <(int, int)>[];
  for (var i = 0; i < bytes.length;) {
    switch (bytes.sublist(i)) {
      case [0x1B, 0x40, ...]:
        i += 2;
      case [0x1B, 0x61, _, ...]:
        i += 3;
      case [0x1D, 0x76, 0x30, 0, final xl, final xh, final yl, final yh, ...]:
        images.add((xl + xh * 256, yl + yh * 256));
        i += 8 + images.last.$1 * images.last.$2;
      case [0x1D, 0x28, 0x6B, final pl, final ph, ...]:
        i += 5 + pl + ph * 256;
      case [0x1D, 0x56, 0x42, _, ...]:
        i += 4;
      case [final c, ...] when c == 0x0A || c >= 0x20 && c < 0x7F:
        text.writeCharCode(c);
        i++;
      default:
        fail('byte tak dikenal di $i: ${bytes.skip(i).take(8)}');
    }
  }
  return ('$text', images);
}
