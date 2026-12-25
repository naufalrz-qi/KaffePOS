# T04: Layar aktivasi, login, shift, dan Berhasil memakai warna dan tombol baru

- Kotak: A
- Fitur: Fondasi gaya app kasir (Paket 1)
- Bergantung pada: T01

## Tujuan

Layar-layar ini memakai `Warna` dan `TombolUtama`. Isi layar Berhasil bisa digulir kalau tidak muat, sedangkan tombolnya tetap di bawah.

## Wajib dibaca

- `mobile/lib/ui/theme.dart`: class `Warna`
- `mobile/lib/ui/widgets.dart`: widget `TombolUtama`
- `mobile/lib/ui/start_pages.dart` baris 62–103, 158–216, dan 298–352
- `mobile/lib/ui/shift_pages.dart` baris 76–100
- `mobile/lib/ui/success_page.dart`: seluruh file

## Boleh diubah

- `mobile/lib/ui/start_pages.dart` (ubah)
- `mobile/lib/ui/shift_pages.dart` (ubah)
- `mobile/lib/ui/success_page.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `TombolUtama` menerima `icon: Icons.xxx` (bukan `Icon(...)`) dan `label: '...'` (bukan `Text(...)`).
- `Scan QR` tetap `OutlinedButton.icon`, karena bukan aksi utama. Ukurannya mengikuti tema.
- `AnnotatedRegion` di `success_page.dart` dihapus dan tidak diganti. Alasannya: header baru sewarna latar, jadi ikon status bar dari layar sebelumnya sudah gelap. Ini sudah diuji.
- Urutan isi layar Berhasil tidak berubah: centang, `Berhasil`, nomor struk, total, kembalian, member, lalu tombol.
- Sampai T05 selesai, tulisan `Ganti staf` di layar buka shift memang sulit dibaca karena header masih biru. Itu wajar, jangan diperbaiki di sini.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan tidak boleh berubah satu huruf pun, karena dicari oleh test.
- Syarat `onPressed` tidak boleh berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Nama dan komentar kode memakai Bahasa Indonesia, seperti di diff.

## Langkah

Cara membaca blok diff: baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi dan tidak berubah. Tanda `+`/`-` di kolom pertama tidak ikut ditulis ke file. Angka di `@@` adalah nomor baris sebelum dan sesudah.

1. `mobile/lib/ui/start_pages.dart`:

```diff
@@ -66,11 +66,11 @@
           const CircleAvatar(
             radius: 44,
-            backgroundColor: Sky.c100,
-            child: Icon(Icons.local_cafe, size: 48, color: Sky.c700),
+            backgroundColor: Warna.aksenLembut,
+            child: Icon(Icons.local_cafe, size: 48, color: Warna.aksen),
           ),
           const SizedBox(height: 12),
           Text(appName,
               textAlign: TextAlign.center,
-              style: Theme.of(context).textTheme.headlineSmall?.copyWith(color: Sky.c900, fontWeight: FontWeight.bold)),
+              style: Theme.of(context).textTheme.headlineSmall),
           const SizedBox(height: 16),
           const Text('Minta kode atau QR aktivasi ke owner (menu Device di dashboard). Kode berlaku 15 menit, '
@@ -86,16 +86,14 @@
           ),
           const SizedBox(height: 8),
-          FilledButton.icon(
-            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56)),
+          TombolUtama(
+            icon: Icons.link,
+            label: _busy ? 'Menghubungi server…' : 'Aktifkan',
             onPressed: _busy ? null : _submit,
-            icon: const Icon(Icons.link),
-            label: Text(_busy ? 'Menghubungi server…' : 'Aktifkan', style: const TextStyle(fontSize: 20)),
           ),
           const SizedBox(height: 8),
           OutlinedButton.icon(
-            style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(56)),
             onPressed: _busy ? null : _scan,
             icon: const Icon(Icons.qr_code_scanner),
-            label: const Text('Scan QR', style: TextStyle(fontSize: 20)),
+            label: const Text('Scan QR'),
           ),
         ]),
@@ -168,5 +166,5 @@
             child: Column(mainAxisSize: MainAxisSize.min, children: [
               Icon(state.revoked ? Icons.block : Icons.cloud_download_outlined,
-                  size: 72, color: state.revoked ? Theme.of(context).colorScheme.error : Sky.c600),
+                  size: 72, color: state.revoked ? Warna.diBahaya : Warna.aksen),
               const SizedBox(height: 16),
               Text(state.revoked ? 'Device ini sudah dicabut owner.' : 'Data menu belum terunduh. Pastikan ada internet.',
@@ -203,6 +201,6 @@
               CircleAvatar(
                 radius: 24,
-                backgroundColor: Sky.c200,
-                foregroundColor: Sky.c900,
+                backgroundColor: Warna.aksenLembut,
+                foregroundColor: Warna.diAksenLembut,
                 child: Text(staff.name.isEmpty ? '?' : staff.name[0].toUpperCase(),
                     style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
@@ -211,5 +209,5 @@
               Text(staff.name,
                   maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
-              Text(_roleLabels[staff.role] ?? staff.role, style: const TextStyle(color: Sky.c700)),
+              Text(_roleLabels[staff.role] ?? staff.role, style: const TextStyle(color: Warna.teksRedup)),
             ]),
           ),
@@ -302,7 +300,5 @@
     return Scaffold(
       appBar: AppBar(title: Text('Halo, ${state.staff!.name}'), actions: [
-        // Warna TextButton bawaan (biru tua) tidak terbaca di header biru.
         TextButton.icon(
-          style: TextButton.styleFrom(foregroundColor: Theme.of(context).appBarTheme.foregroundColor),
           onPressed: state.logout,
           icon: const Icon(Icons.switch_account),
@@ -314,5 +310,5 @@
             PopupMenuItem(
               value: 'reset',
-              child: Row(children: [Icon(Icons.phonelink_erase, color: Sky.c700), SizedBox(width: 12), Text('Reset device')]),
+              child: Row(children: [Icon(Icons.phonelink_erase, color: Warna.teksRedup), SizedBox(width: 12), Text('Reset device')]),
             ),
           ],
@@ -341,9 +337,8 @@
         MoneyField(controller: _cash, label: 'Modal awal'),
         const SizedBox(height: 16),
-        FilledButton.icon(
-          style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56)),
+        TombolUtama(
+          icon: Icons.play_arrow,
+          label: 'Buka shift',
           onPressed: _busy || state.needsUpdate ? null : _open,
-          icon: const Icon(Icons.play_arrow),
-          label: const Text('Buka shift', style: TextStyle(fontSize: 20)),
         ),
       ]),
```

2. `mobile/lib/ui/shift_pages.dart`:

```diff
@@ -88,9 +88,8 @@
           child: Padding(
             padding: const EdgeInsets.all(12),
-            child: FilledButton.icon(
-              style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56)),
+            child: TombolUtama(
+              icon: Icons.lock_clock,
+              label: 'Tutup shift',
               onPressed: _busy || _counted.text.isEmpty ? null : _close,
-              icon: const Icon(Icons.lock_clock),
-              label: const Text('Tutup shift', style: TextStyle(fontSize: 20)),
             ),
           ),
```

3. `mobile/lib/ui/success_page.dart`: hapus baris pertama, `import 'package:flutter/services.dart';`. Import lain tetap.

4. `mobile/lib/ui/success_page.dart`: ganti seluruh method `build` milik `_SuccessPageState`, mulai dari `  @override` tepat di atas `Widget build` sampai akhir file, dengan isi ini:

```dart
  @override
  Widget build(BuildContext context) {
    final sale = widget.sale;
    final pay = (sale['payments'] as List).first as Map<String, dynamic>;
    final member = sale['local'] as Map?;
    final cardUrl = receiptCardUrl(sale);
    final text = Theme.of(context).textTheme;
    // Tanpa AppBar, ikon status bar tetap gelap: mengikuti header terang di layar sebelumnya.
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(children: [
            Expanded(
              child: Center(
                child: SingleChildScrollView(
                  child: Column(children: [
                    const CircleAvatar(
                      radius: 52,
                      backgroundColor: Warna.sukses,
                      child: CircleAvatar(
                        radius: 38,
                        backgroundColor: Warna.diSukses,
                        foregroundColor: Colors.white,
                        child: Icon(Icons.check_rounded, size: 48),
                      ),
                    ),
                    const SizedBox(height: 16),
                    Text('Berhasil', style: text.headlineMedium),
                    Text(sale['receipt_no'] as String, style: const TextStyle(color: Warna.teksRedup)),
                    const SizedBox(height: 16),
                    Text(rp(sale['total'] as int), style: text.displaySmall),
                    if (pay['change'] != null) ...[
                      const SizedBox(height: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                        decoration: const BoxDecoration(color: Warna.aksenLembut, borderRadius: BorderRadius.all(Radius.circular(999))),
                        child: Text('Kembalian ${rp(pay['change'] as int)}', style: text.headlineSmall?.copyWith(color: Warna.diAksenLembut)),
                      ),
                    ],
                    if (member != null) ...[
                      const SizedBox(height: 12),
                      Text((member['stamps'] as int) > 0 ? '${member['member']} · +${member['stamps']} stamp' : '${member['member']}',
                          style: text.titleMedium?.copyWith(color: Warna.teksRedup)),
                    ],
                  ]),
                ),
              ),
            ),
            const SizedBox(height: 12),
            if (cardUrl != null) ...[
              OutlinedButton.icon(
                onPressed: () => Navigator.of(context)
                    .push(MaterialPageRoute<void>(builder: (_) => CardQrPage(widget.state, cardUrl, '${member!['member']}'))),
                icon: const Icon(Icons.qr_code_2),
                label: const Text('QR kartu member'),
              ),
              const SizedBox(height: 12),
            ],
            Row(children: [
              Expanded(
                  child: OutlinedButton.icon(onPressed: _print, icon: const Icon(Icons.print_outlined), label: const Text('Cetak'))),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton.icon(
                    onPressed: () => shareLines(_lines, url: receiptCardUrl(widget.sale)), icon: const Icon(Icons.share), label: const Text('Bagikan')),
              ),
            ]),
            const SizedBox(height: 12),
            TombolUtama(
              icon: Icons.add,
              label: 'Transaksi baru',
              onPressed: () => Navigator.pop(context),
            ),
          ]),
        ),
      ),
    );
  }
}
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Penjualan tunai dengan kembalian 50000 | Layar Berhasil memuat `Kembalian Rp50.000` di kotak `Warna.aksenLembut` |
| Penjualan QRIS (`change` bernilai `null`) | Tidak ada kotak kembalian |
| Penjualan member dengan QR kartu di layar 360×640 | Tombol `QR kartu member`, `Cetak`, `Bagikan`, `Transaksi baru` terlihat; isi di atasnya bisa digulir; tidak meluber |
| Kode aktivasi salah | Pesan error dari server tetap muncul di bawah kolom `Kode aktivasi` seperti sebelumnya |
| Tutup shift dengan kolom kosong | Tombol `Tutup shift` mati |

## Kriteria selesai

- [ ] Ketiga file tidak lagi memuat `Sky.` dan `fromHeight(56)`.
- [ ] `success_page.dart` tidak lagi memuat `AnnotatedRegion`, `SystemUiOverlayStyle`, dan `Spacer`.
- [ ] Syarat `onPressed` di keempat `TombolUtama` sama persis dengan sebelumnya.
- [ ] Hanya tiga file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek.

```bash
(cd mobile && flutter test -r failures-only test/pages_test.dart test/member_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
grep -n "Sky\.\|fromHeight(56)\|AnnotatedRegion\|SystemUiOverlayStyle" mobile/lib/ui/start_pages.dart mobile/lib/ui/shift_pages.dart mobile/lib/ui/success_page.dart
```

Hasil yang diharapkan: `+25: All tests passed!`, lalu `No issues found!`, lalu `grep` tidak menampilkan apa pun. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `Warna` atau `TombolUtama` belum ada. Artinya T01 belum selesai.
- Baris berawalan `-` di diff tidak ditemukan persis di file.
