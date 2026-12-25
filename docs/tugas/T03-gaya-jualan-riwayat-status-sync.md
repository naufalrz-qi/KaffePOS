# T03: Layar jualan, riwayat, dan bar status sync memakai warna baru

- Kotak: A
- Fitur: Fondasi gaya app kasir (Paket 1)
- Bergantung pada: T01

## Tujuan

Layar jualan dan riwayat memakai `Warna`. Bar status sync tampil tenang saat online dan kuning saat offline, dan tidak lagi meluber 19 piksel di HP 360 dp yang hurufnya diperbesar 1,3×.

## Wajib dibaca

- `mobile/lib/ui/theme.dart`: class `Warna`
- `mobile/lib/ui/sync_status.dart` baris 1–55
- `mobile/lib/ui/pos_page.dart` baris 76–90 dan 176–245
- `mobile/lib/ui/history_page.dart` baris 30–48
- `mobile/test/sync_status_test.dart`: teks yang dicari test

## Boleh diubah

- `mobile/lib/ui/pos_page.dart` (ubah)
- `mobile/lib/ui/history_page.dart` (ubah)
- `mobile/lib/ui/sync_status.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- Tiga keterangan sync harus **selalu terlihat** (PRD K-27): `Online`/`Offline`, `Menunggu <jumlah>`, dan `Sync <jam>` atau `Belum pernah sync`.
- `Menunggu ...` dan `Sync ...` tetap dua widget `Text` terpisah, karena `sync_status_test.dart` mencari keduanya sendiri-sendiri. Jangan digabung menjadi satu teks.
- Seluruh bar tetap bisa diketuk untuk sync (`onTap: state.syncNow`).
- Daftar `warnings` di `sync_status.dart` tidak berubah.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan tidak boleh berubah satu huruf pun, karena dicari oleh test.
- Syarat `onPressed` tidak boleh berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Nama dan komentar kode memakai Bahasa Indonesia, seperti di diff.

## Langkah

Cara membaca blok diff: baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi dan tidak berubah. Tanda `+`/`-` di kolom pertama tidak ikut ditulis ke file. Angka di `@@` adalah nomor baris sebelum dan sesudah.

1. `mobile/lib/ui/pos_page.dart`:

```diff
@@ -83,5 +83,5 @@
                 PopupMenuItem(
                   value: action,
-                  child: Row(children: [Icon(icon, color: Sky.c700), const SizedBox(width: 12), Text(label)]),
+                  child: Row(children: [Icon(icon, color: Warna.teksRedup), const SizedBox(width: 12), Text(label)]),
                 ),
             ],
@@ -192,9 +192,9 @@
     final picked = qty > 0;
     return Card(
-      color: picked ? Sky.c100 : Colors.white,
+      color: picked ? Warna.aksenLembut : Warna.permukaan,
       clipBehavior: Clip.antiAlias,
       shape: RoundedRectangleBorder(
         borderRadius: BorderRadius.circular(16),
-        side: BorderSide(color: picked ? Sky.c500 : Sky.c200, width: picked ? 2 : 1),
+        side: BorderSide(color: picked ? Warna.aksen : Warna.garis, width: picked ? 2 : 1),
       ),
       child: InkWell(
@@ -214,5 +214,5 @@
                     style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                 if (photo == null) const SizedBox(height: 4),
-                Text(rp(product.price), style: const TextStyle(color: Sky.c700, fontWeight: FontWeight.w600)),
+                Text(rp(product.price), style: TextStyle(color: picked ? Warna.diAksenLembut : Warna.teksRedup, fontWeight: FontWeight.w600)),
               ]),
             ),
@@ -224,5 +224,5 @@
               child: Badge(
                 label: Text('$qty'),
-                backgroundColor: Sky.c700,
+                backgroundColor: Warna.aksen,
                 textColor: Colors.white,
                 largeSize: 22,
```

2. `mobile/lib/ui/history_page.dart`:

```diff
@@ -34,6 +34,6 @@
                   return ListTile(
                     leading: CircleAvatar(
-                      backgroundColor: Sky.c100,
-                      foregroundColor: Sky.c700,
+                      backgroundColor: Warna.aksenLembut,
+                      foregroundColor: Warna.diAksenLembut,
                       child: Icon(paymentIcons[((s.payload['payments'] as List).first as Map)['method']] ?? Icons.receipt_long),
                     ),
```

3. `mobile/lib/ui/sync_status.dart`:

```diff
@@ -6,7 +6,4 @@
 import 'theme.dart';
 import 'widgets.dart';
-
-const _offlineBg = Color(0xFFFEF3C7); // amber-100
-const _offlineFg = Color(0xFF78350F); // amber-900, kontras 8:1 di atas amber-100
 
 /// Indikator sync yang selalu terlihat + peringatan (PRD K-27..K-29). Ketuk untuk sync sekarang.
@@ -27,8 +24,8 @@
       if (state.needsUpdate) 'Versi aplikasi terlalu lama. Update sebelum buka shift berikutnya.',
     ];
-    // Offline tetap kuning, bukan biru, supaya langsung terlihat beda.
-    final fg = state.online ? Sky.c800 : _offlineFg;
+    // Tenang saat online, kuning saat offline supaya langsung terlihat beda.
+    final fg = state.online ? Warna.teksRedup : Warna.diPeringatan;
     return Material(
-      color: state.online ? Sky.c100 : _offlineBg,
+      color: state.online ? Warna.latar : Warna.peringatan,
       child: InkWell(
         onTap: state.syncNow,
@@ -42,8 +39,11 @@
                 const SizedBox(width: 6),
                 Text(state.online ? 'Online' : 'Offline', style: const TextStyle(fontWeight: FontWeight.w600)),
-                const Spacer(),
-                Text('Menunggu ${state.pending}'),
                 const SizedBox(width: 12),
-                Text(last == null ? 'Belum pernah sync' : 'Sync ${jam(outletTime(last, tz))}'),
+                Expanded(
+                  child: Wrap(alignment: WrapAlignment.end, spacing: 12, children: [
+                    Text('Menunggu ${state.pending}'),
+                    Text(last == null ? 'Belum pernah sync' : 'Sync ${jam(outletTime(last, tz))}'),
+                  ]),
+                ),
               ]),
               for (final w in warnings) Text(w, style: TextStyle(color: Theme.of(context).colorScheme.error)),
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Online, 0 menunggu, sync terakhir 10:05 | Latar `Warna.latar`, teks `Warna.teksRedup`: `Online`, `Menunggu 0`, `Sync 10:05` |
| Offline, 3 menunggu, belum pernah sync | Latar `Warna.peringatan`, teks `Warna.diPeringatan`: `Offline`, `Menunggu 3`, `Belum pernah sync` |
| Lebar 360 dp, huruf 1,3×, `Belum pernah sync` | `Belum pernah sync` turun ke baris kedua, tidak meluber |
| 1 data ditolak server | Baris tambahan `1 data ditolak server. Lihat menu Masalah sync.` |
| Produk belum dipilih / sudah dipilih 2 | Tile `Warna.permukaan` / tile `Warna.aksenLembut` dengan lencana `2` |

## Kriteria selesai

- [ ] Ketiga file tidak lagi memuat `Sky.`
- [ ] `sync_status.dart` tidak lagi memuat `_offlineBg`, `_offlineFg`, dan `Spacer`.
- [ ] Hanya tiga file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek.

```bash
(cd mobile && flutter test -r failures-only test/pages_test.dart test/sync_status_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
grep -n "Sky\.\|_offline\|Spacer" mobile/lib/ui/history_page.dart mobile/lib/ui/sync_status.dart
grep -n "Sky\." mobile/lib/ui/pos_page.dart
```

Hasil yang diharapkan: `+12: All tests passed!`, lalu `No issues found!`, lalu kedua `grep` tidak menampilkan apa pun.

## Berhenti jika

- `Warna` belum ada di `theme.dart`. Artinya T01 belum selesai.
- Baris berawalan `-` di diff tidak ditemukan persis di file.
