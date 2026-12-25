# T01: Nama warna baru, durasi gerak, dan tombol utama siap dipakai

- Kotak: A
- Fitur: Fondasi gaya app kasir (Paket 1)
- Bergantung pada: -

## Tujuan

Halaman kasir bisa memakai warna bernama fungsi (`Warna.aksen`, `Warna.teksRedup`), fungsi `durasiGerak`, dan widget `TombolUtama`. Tema app belum berganti di kartu ini; itu tugas T05.

## Wajib dibaca

- `mobile/lib/ui/theme.dart`: class `Sky` dan fungsi `kasirTheme()` yang sekarang
- `mobile/lib/ui/widgets.dart` baris 1–70: `EmptyState` dan `StackedButton`, contoh gaya widget
- `mobile/test/theme_test.dart`: fungsi `contrast` yang dipakai ulang

## Boleh diubah

- `mobile/lib/ui/theme.dart` (ubah)
- `mobile/lib/ui/widgets.dart` (ubah)
- `mobile/test/theme_test.dart` (ubah, hanya menambah)

File lain tidak boleh diubah.

## Kontrak

- `abstract final class Warna` berisi 15 konstanta dengan nama dan nilai persis seperti di diff.
- `Duration durasiGerak(BuildContext context, Duration normal)`: mengembalikan `Duration.zero` kalau `MediaQuery.disableAnimationsOf(context)` bernilai `true`, selain itu `normal`. Fungsi ini belum dipanggil halaman mana pun; Paket 2 yang memakainya.
- `TombolUtama({required IconData icon, required String label, required VoidCallback? onPressed})`: tinggi minimal 56 dp.
- Class `Sky` dan isi `kasirTheme()` **tetap seperti sekarang**. Halaman lain masih memakainya sampai T05.
- Test lama di `theme_test.dart` tidak diubah.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan tidak boleh berubah satu huruf pun, karena dicari oleh test.
- Syarat `onPressed` tidak boleh berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Nama dan komentar kode memakai Bahasa Indonesia, seperti di diff.

## Langkah

Cara membaca blok diff: baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi dan tidak berubah. Tanda `+`/`-` di kolom pertama tidak ikut ditulis ke file. Angka di `@@` adalah nomor baris sebelum dan sesudah.

1. `mobile/lib/ui/theme.dart`: sisipkan `Warna` dan `durasiGerak` di antara class `Sky` dan komentar `/// Tema app kasir.`

```diff
@@ -14,4 +14,28 @@
   static const c950 = Color(0xFF082F49);
 }
+
+/// Warna app kasir, dinamai menurut fungsinya (docs/RENCANA-UI.md bagian 2).
+/// Kontras tiap pasangan latar dan teks diperiksa di test/theme_test.dart.
+abstract final class Warna {
+  static const latar = Color(0xFFF1F5F9);
+  static const permukaan = Color(0xFFFFFFFF);
+  static const garis = Color(0xFFCBD5E1); // hiasan saja, terlalu pucat untuk teks
+  static const garisIsian = Color(0xFF64748B);
+  static const teks = Color(0xFF0F172A);
+  static const teksRedup = Color(0xFF475569);
+  static const aksen = Color(0xFF0369A1);
+  static const aksenLembut = Color(0xFFE0F2FE);
+  static const diAksenLembut = Color(0xFF075985);
+  static const peringatan = Color(0xFFFEF3C7);
+  static const diPeringatan = Color(0xFF78350F);
+  static const bahaya = Color(0xFFFEE2E2);
+  static const diBahaya = Color(0xFF991B1B);
+  static const sukses = Color(0xFFDCFCE7);
+  static const diSukses = Color(0xFF166534);
+}
+
+/// Durasi gerak buatan sendiri. Nol kalau "hapus animasi" aktif di pengaturan HP.
+Duration durasiGerak(BuildContext context, Duration normal) =>
+    MediaQuery.disableAnimationsOf(context) ? Duration.zero : normal;
 
 /// Tema app kasir. Ukuran tombol besar tetap diatur di halaman masing-masing.
```

2. `mobile/lib/ui/widgets.dart`: ganti dua warna di `EmptyState`, lalu tambahkan `TombolUtama` tepat sebelum komentar `/// Tombol ikon di atas label untuk baris tiga tombol.`

```diff
@@ -31,9 +31,29 @@
           padding: const EdgeInsets.all(24),
           child: Column(mainAxisSize: MainAxisSize.min, children: [
-            Icon(icon, size: 64, color: Sky.c500),
+            Icon(icon, size: 64, color: Warna.garisIsian),
             const SizedBox(height: 12),
-            Text(message, textAlign: TextAlign.center, style: const TextStyle(fontSize: 16, color: Sky.c800)),
+            Text(message, textAlign: TextAlign.center, style: const TextStyle(fontSize: 16, color: Warna.teksRedup)),
           ]),
         ),
+      );
+}
+
+/// Tombol aksi utama setinggi 56 dp dan selebar tempatnya. Cukup satu per layar.
+class TombolUtama extends StatelessWidget {
+  const TombolUtama({super.key, required this.icon, required this.label, required this.onPressed});
+
+  final IconData icon;
+  final String label;
+  final VoidCallback? onPressed;
+
+  @override
+  Widget build(BuildContext context) => FilledButton.icon(
+        style: FilledButton.styleFrom(
+          minimumSize: const Size.fromHeight(56),
+          textStyle: Theme.of(context).textTheme.titleLarge,
+        ),
+        onPressed: onPressed,
+        icon: Icon(icon),
+        label: Text(label),
       );
 }
```

3. `mobile/test/theme_test.dart`: tambahkan test baru di dalam `main()`, setelah test yang sudah ada.

```diff
@@ -22,3 +22,41 @@
     expect(contrast(theme.appBarTheme.foregroundColor!, theme.appBarTheme.backgroundColor!), greaterThanOrEqualTo(3));
   });
+
+  const pasanganTeks = {
+    'teks di latar': (Warna.teks, Warna.latar),
+    'teks di permukaan': (Warna.teks, Warna.permukaan),
+    'teks redup di latar': (Warna.teksRedup, Warna.latar),
+    'teks redup di permukaan': (Warna.teksRedup, Warna.permukaan),
+    'aksen di latar': (Warna.aksen, Warna.latar),
+    'aksen di permukaan': (Warna.aksen, Warna.permukaan),
+    'putih di aksen': (Colors.white, Warna.aksen),
+    'aksen lembut': (Warna.diAksenLembut, Warna.aksenLembut),
+    'peringatan': (Warna.diPeringatan, Warna.peringatan),
+    'bahaya': (Warna.diBahaya, Warna.bahaya),
+    'bahaya di latar': (Warna.diBahaya, Warna.latar),
+    'sukses': (Warna.diSukses, Warna.sukses),
+  };
+  for (final MapEntry(key: nama, value: (teks, latar)) in pasanganTeks.entries) {
+    test('$nama terbaca di bawah matahari (kontras WCAG AA, PRD §12)', () {
+      expect(contrast(teks, latar), greaterThanOrEqualTo(4.5));
+    });
+  }
+
+  test('tepi kolom isian terlihat (kontras WCAG 1.4.11)', () {
+    expect(contrast(Warna.garisIsian, Warna.permukaan), greaterThanOrEqualTo(3));
+  });
+
+  testWidgets('durasi gerak jadi nol saat animasi dimatikan di pengaturan HP', (tester) async {
+    for (final (mati, hasil) in [(false, 150), (true, 0)]) {
+      late Duration durasi;
+      await tester.pumpWidget(MediaQuery(
+        data: MediaQueryData(disableAnimations: mati),
+        child: Builder(builder: (context) {
+          durasi = durasiGerak(context, const Duration(milliseconds: 150));
+          return const SizedBox();
+        }),
+      ));
+      expect(durasi.inMilliseconds, hasil);
+    }
+  });
 }
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| `contrast(Warna.teks, Warna.latar)` | sekitar 16,3 (lulus, batasnya 4,5) |
| `contrast(Warna.aksen, Warna.latar)` | sekitar 5,4 (lulus, paling dekat ke batas di antara teks di latar) |
| `contrast(Warna.garis, Warna.permukaan)` | sekitar 1,5: **gagal** untuk teks. Karena itu `Warna.garis` tidak ada di daftar `pasanganTeks` dan tidak boleh dipakai untuk teks |
| `durasiGerak(context, Duration(milliseconds: 150))`, animasi HP menyala | 150 ms |
| Sama, tetapi animasi HP dimatikan | 0 ms |

## Kriteria selesai

- [ ] `Warna`, `durasiGerak`, dan `TombolUtama` ada dengan nama persis seperti Kontrak.
- [ ] `Sky` dan isi `kasirTheme()` tidak berubah.
- [ ] `mobile/lib/ui/widgets.dart` tidak lagi memuat `Sky.`
- [ ] Hanya tiga file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek.

```bash
(cd mobile && flutter test -r failures-only test/theme_test.dart test/widgets_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
grep -c "Sky\." mobile/lib/ui/widgets.dart
```

Hasil yang diharapkan: `+18: All tests passed!`, lalu `No issues found!`, lalu `0`.

## Berhenti jika

- `theme.dart` sudah punya class `Warna`, atau `widgets.dart` sudah punya `TombolUtama`.
- Baris berawalan `-` di diff tidak ditemukan persis di file.
