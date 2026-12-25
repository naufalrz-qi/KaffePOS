/// Nama yang tampil di app. Samakan dengan android:label di AndroidManifest.xml.
const appName = 'Arunika Kaffe';

/// URL API diset saat build lewat rilis.json (mobile/README.md).
/// Nilai bawaan = server dev di PC lewat `adb reverse tcp:8010 tcp:8010`.
const apiBase = String.fromEnvironment('API_BASE', defaultValue: 'http://127.0.0.1:8010/api/v1');

/// Samakan dengan `version` di pubspec.yaml (bagian sebelum tanda +). Dikirim di header X-App-Version.
const appVersion = '1.0.0';
