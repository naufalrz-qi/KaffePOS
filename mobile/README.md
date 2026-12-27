# KaffePOS Kasir (Flutter)

App kasir Android offline-first.
- Desain: `docs/DESAIN-TEKNIS.md` §6.
- Rencana: `docs/superpowers/plans/2026-11-19-m2-app-kasir.md`.

## Prasyarat
- Flutter stable di PATH (`D:\dev\flutter\bin`).
- Android SDK (lewat Android Studio).
- HP Android 8+ dengan USB debugging aktif.

## Test (tanpa HP)
```powershell
flutter test
flutter analyze
```
Run pertama mengunduh `sqlite3.dll` untuk test, jadi butuh internet.

## Jalankan di HP terhadap server dev
1. Jalankan backend dari folder `backend`:
   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8010
   ```
2. Hubungkan port HP ke PC (ulangi setiap kabel dicabut):
   ```powershell
   adb reverse tcp:8010 tcp:8010
   ```
3. Jalankan app. App memakai `API_BASE` bawaan `http://127.0.0.1:8010/api/v1`:
   ```powershell
   flutter run
   ```

## Rilis uji (alpha)
APK untuk dicoba sendiri, sebelum kunci rilis dan server online ada. Memakai kunci debug PC ini dan server dev lewat kabel
(langkah 1 dan 2 di atas), jadi **jangan dipakai berjualan**: app-nya harus dihapus dulu sebelum memasang APK rilis.
```powershell
flutter build apk --profile --target-platform android-arm,android-arm64
```
Hasilnya `build/app/outputs/flutter-apk/app-profile.apk`. Terbitkan sebagai *pre-release* dengan tag seperti `v1.0.0-alpha.1`.

## Rilis APK

### Sekali saja: kunci rilis
Android hanya menerima update yang ditandatangani kunci yang sama. **Kunci atau password hilang = app di semua HP harus dihapus
dan dipasang ulang** (data yang belum terkirim ikut hilang), dan pendaftaran di Android harus diulang.

1. Buat kuncinya di luar folder repo (repo ini public). Password-nya ditanyakan:
   ```powershell
   & "C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe" -genkeypair -keystore D:\Kunci\kaffepos-rilis.p12 -alias kaffepos -keyalg RSA -keysize 4096 -validity 10000 -dname "CN=Arunika Solutions"
   ```
2. Simpan file `.p12` di dua tempat selain PC ini (mis. Google Drive dan flashdisk), dan password-nya di password manager.
3. Buat `android/key.properties` (tidak masuk git; pakai garis miring `/`):
   ```
   storeFile=D:/Kunci/kaffepos-rilis.p12
   storePassword=<password>
   ```
4. Buat `rilis.json` di folder ini (tidak masuk git). `SENTRY_DSN` boleh `""` kalau belum punya akun Sentry:
   ```json
   {"API_BASE": "https://kaffe.dearunika.my.id/api/v1", "SENTRY_DSN": "https://…@….ingest.sentry.io/…"}
   ```

### Setiap rilis
1. Naikkan `version` di `pubspec.yaml`, termasuk angka setelah `+`, dan samakan `appVersion` di `lib/config.dart`.
2. Build:
   ```powershell
   flutter build apk --release --target-platform android-arm,android-arm64 --dart-define-from-file=rilis.json
   ```
3. Pasang `build/app/outputs/flutter-apk/app-release.apk` di satu HP dulu **di atas versi lama** (jangan dihapus dulu), jual 1 transaksi,
   dan pastikan masuk dashboard. Baru bagikan ke HP lain.
4. Simpan APK itu bersama `build/app/outputs/mapping/release/mapping.txt` (untuk membaca laporan crash dari bagian Kotlin).

Catatan:
- Build rilis hanya mengizinkan HTTPS.
- App lama di HP uji (nama paket `id.kaffepos.kasir`) tidak tertimpa, tapi jadi app terpisah dengan data sendiri. Tutup shift dan sync
  dulu, hapus app lama, pasang yang baru, lalu aktivasi dengan device baru dari dashboard (yang lama dicabut).
- App dari `flutter run` memakai kunci debug. Sync dulu dan hapus app-nya sebelum memasang APK rilis pertama.

### Sekali saja: daftar ke Android
Google mewajibkan app Android terdaftar atas nama developer yang terverifikasi. Di Indonesia, sejak 30 September 2026 aturan ini
baru berlaku untuk app dari toko tertentu, jadi APK yang dipasang langsung belum kena. Mulai 2027 berlaku untuk semua app.

1. Daftar di <https://android.google.com/developerconsole>, pilih *full distribution* (US$25, verifikasi identitas).
   Nama developernya Arunika Solutions (PRD Q9). Kalau itu sudah badan usaha resmi: daftar sebagai organisasi, butuh nomor D-U-N-S
   (gratis, bisa sampai 28 hari) dan website terverifikasi. Kalau belum: daftar perorangan dengan nama sesuai KTP.
2. Daftarkan app **Arunika Kaffe** dengan nama paket `arunika.kaffe` (tidak bisa diganti setelah app dipakai) dan sidik jari SHA-256 dari kunci rilis:
   ```powershell
   & "C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe" -list -v -keystore D:\Kunci\kaffepos-rilis.p12 -alias kaffepos
   ```

Sumber: [panduan](https://developer.android.com/developer-verification/guides),
[tanya jawab](https://developer.android.com/developer-verification/guides/faq).

## Printer
Daftar printer yang sudah diuji ada di `docs/printer.md`.

## Kendala setup yang pernah terjadi
- **Build gagal "Android sdkmanager did not install NDK 28.2.13676358"**: Android CLI baru memakai nama paket `ndk/<versi>`, sedangkan Gradle mencari `ndk;<versi>`. Pasang manual:
  ```powershell
  & "$env:LOCALAPPDATA\Android\Sdk\cmdline-tools\latest\bin\android.exe" sdk install ndk/28.2.13676358
  ```
  NDK wajib karena plugin `jni` mengompilasi kode C.
- **Build gagal "Could not close incremental caches"** di Kotlin: sudah diatasi dengan `kotlin.incremental=false` di `android/gradle.properties`.
- **Uji di HP:** nyalakan Opsi pengembang → Tetap aktif, supaya layar tidak terkunci saat build/install.
