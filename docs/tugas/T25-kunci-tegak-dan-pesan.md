# T25: App dikunci tegak dan pesan terbaru langsung tampil

- Kotak: A
- Fitur: Layar pendukung kasir (Paket 3)
- Bergantung pada: T23

## Tujuan

Memperbaiki dua temuan Gerbang T24:

1. Di HP yang dipegang mendatar, tombol utama menutupi kolom isian saat keyboard terbuka, jadi kasir mengetik modal awal tanpa melihat angkanya. App dikunci ke posisi tegak (diputuskan pemilik, 26 Desember 2026).
2. Kasir yang cepat salah PIN 5 kali masih melihat `Sisa 1 kesempatan` beberapa detik padahal login sudah terkunci. Pesan terbaru sekarang langsung menggantikan pesan lama.

## Wajib dibaca

- `docs/tugas/PAPAN.md`: Temuan 1 di bagian Catatan
- `mobile/lib/ui/widgets.dart`: `snack`
- `mobile/android/app/src/main/AndroidManifest.xml`: bagian `<activity>`

## Boleh diubah

- `mobile/android/app/src/main/AndroidManifest.xml` (ubah)
- `mobile/lib/ui/widgets.dart` (ubah)
- `mobile/test/widgets_test.dart` (ubah)
- `mobile/test/tampilan_test.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `android:screenOrientation="portrait"` hanya dipasang di `.MainActivity`.
- Di layar yang sisi pendeknya 600 dp ke atas (tablet), Android 16 mengabaikan kunci ini. Itu tidak masalah: di tablet mendatar kolom isian tetap terlihat.
- `void snack(BuildContext context, String message)` tetap menerima parameter yang sama. Semua pemanggilnya tidak diubah, dan pesan tetap paling banyak 5 baris.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan ditulis persis seperti di diff, karena dicari oleh test. Yang tidak disebut di kartu ini tidak berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Tidak mengubah `mobile/lib/core`, `mobile/lib/data`, `mobile/lib/sync`, `mobile/lib/app`, `mobile/lib/print`, dan `backend/`.
- Nama dan komentar kode baru memakai Bahasa Indonesia, seperti di diff.

## Langkah

1. Baca semua blok diff di bawah sampai paham. Baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi.
2. Terapkan semuanya sekaligus dari folder utama proyek. Jangan mengetik ulang isinya dengan tangan. Tidak ada keluaran berarti berhasil; kalau satu bagian saja tidak cocok, tidak ada file yang diubah.

```bash
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' docs/tugas/T25-kunci-tegak-dan-pesan.md | git apply
```

3. Jalankan "Cara cek", lalu cocokkan "Kriteria selesai".

Isi yang diterapkan di langkah 2, per file:

**`mobile/android/app/src/main/AndroidManifest.xml`**: satu atribut baru di `.MainActivity`.

```diff
--- a/mobile/android/app/src/main/AndroidManifest.xml
+++ b/mobile/android/app/src/main/AndroidManifest.xml
@@ -14,6 +14,7 @@
             android:taskAffinity=""
             android:theme="@style/LaunchTheme"
             android:configChanges="orientation|keyboardHidden|keyboard|screenSize|smallestScreenSize|locale|layoutDirection|fontScale|screenLayout|density|uiMode"
+            android:screenOrientation="portrait"
             android:hardwareAccelerated="true"
             android:windowSoftInputMode="adjustResize">
             <!-- Specifies an Android theme to apply to this Activity as soon as
```

**`mobile/lib/ui/widgets.dart`**: `snack` membuang pesan lama sebelum menampilkan yang baru.

```diff
--- a/mobile/lib/ui/widgets.dart
+++ b/mobile/lib/ui/widgets.dart
@@ -186,9 +186,11 @@ class ReceiptPaper extends StatelessWidget {
       );
 }
 
-/// Pesan singkat di bawah layar. Paling banyak 5 baris: pesan error database bisa ratusan huruf dan menutupi layar.
+/// Pesan singkat di bawah layar. Pesan terbaru menggantikan yang lama, tidak mengantre di belakangnya.
+/// Paling banyak 5 baris: pesan error database bisa ratusan huruf dan menutupi layar.
 void snack(BuildContext context, String message) => ScaffoldMessenger.of(context)
-    .showSnackBar(SnackBar(content: Text(message, maxLines: 5, overflow: TextOverflow.ellipsis)));
+  ..clearSnackBars()
+  ..showSnackBar(SnackBar(content: Text(message, maxLines: 5, overflow: TextOverflow.ellipsis)));
 
 /// Kolom nominal Rupiah: hanya angka, huruf besar.
 class MoneyField extends StatelessWidget {
```

**`mobile/test/widgets_test.dart`**: satu test baru untuk pesan yang datang beruntun.

```diff
--- a/mobile/test/widgets_test.dart
+++ b/mobile/test/widgets_test.dart
@@ -71,6 +71,22 @@ void main() {
     expect(tester.getSize(find.text('Batal')).height, tester.getSize(find.text('1')).height);
   });
 
+  testWidgets('pesan terbaru langsung menggantikan pesan lama, tidak mengantre', (tester) async {
+    late BuildContext layar;
+    await tester.pumpWidget(MaterialApp(home: Scaffold(body: Builder(builder: (context) {
+      layar = context;
+      return const SizedBox();
+    }))));
+    for (final sisa in [4, 3, 2, 1]) {
+      snack(layar, 'PIN salah. Sisa $sisa kesempatan.');
+      await tester.pump(const Duration(milliseconds: 100)); // lebih cepat dari gerak pesannya
+    }
+    snack(layar, 'PIN salah 5 kali. Login dikunci 5 menit.');
+    await tester.pumpAndSettle(); // gerak ganti pesan selesai, jauh sebelum 4 detik
+    expect(find.textContaining('Login dikunci'), findsOneWidget);
+    expect(find.textContaining('Sisa'), findsNothing);
+  });
+
   testWidgets('kolom uang hanya menerima angka', (tester) async {
     final controller = TextEditingController();
     await tester.pumpWidget(MaterialApp(home: Scaffold(body: MoneyField(controller: controller, label: 'Modal'))));
```

**`mobile/test/tampilan_test.dart`**: satu test baru yang menjaga kunci posisi tegak.

```diff
--- a/mobile/test/tampilan_test.dart
+++ b/mobile/test/tampilan_test.dart
@@ -419,6 +419,10 @@ void main() {
     });
   }
 
+  test('app dikunci tegak: di posisi mendatar tombol utama menutupi kolom isian saat keyboard terbuka', () {
+    expect(File('android/app/src/main/AndroidManifest.xml').readAsStringSync(), contains('android:screenOrientation="portrait"'));
+  });
+
   test('judul dialog 20 dan memakai jenis huruf tema', () {
     final tema = kasirTheme();
     final judul = tema.dialogTheme.titleTextStyle!;
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| PIN salah 5 kali beruntun dengan cepat (salah) | `PIN salah 5 kali. Login dikunci 5 menit.` langsung tampil, tidak ada `Sisa … kesempatan` lagi |
| Satu pesan saja | Tampil sekitar 4 detik, seperti sekarang |
| HP dimiringkan mendatar | App tetap tegak |

## Kriteria selesai

- [ ] Test `pesan terbaru langsung menggantikan pesan lama, tidak mengantre` lulus.
- [ ] Test `app dikunci tegak: …` lulus.
- [ ] Tidak ada baris test yang dihapus.
- [ ] Hanya file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek. Perintah test dan `analyze` boleh dijalankan bersamaan.

```bash
(cd mobile && flutter test -r failures-only test/member_test.dart test/pages_test.dart test/tampilan_test.dart test/widgets_test.dart)
git diff -- mobile/test | grep "^-[^-]"
(cd mobile && flutter analyze 2>&1 | tail -3)
git status --porcelain
```

Hasil yang diharapkan: `+73: All tests passed!`, lalu kosong, lalu `No issues found!`, lalu hanya empat file di atas dan file di `docs/tugas/`. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `git apply` menolak. Laporkan pesannya. Jangan memakai `--reject` atau `--3way`, dan jangan menyunting diff.
