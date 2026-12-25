# T02: Layar keranjang, member, dan pembayaran memakai warna dan tombol baru

- Kotak: A
- Fitur: Fondasi gaya app kasir (Paket 1)
- Bergantung pada: T01

## Tujuan

Tiga layar ini memakai `Warna` dan `TombolUtama` dari T01, dan total di layar pembayaran memakai ukuran huruf dari tema. Cara kerjanya tidak berubah.

## Wajib dibaca

- `mobile/lib/ui/theme.dart`: class `Warna`
- `mobile/lib/ui/widgets.dart`: widget `TombolUtama`
- `mobile/lib/ui/cart_page.dart` baris 28–95
- `mobile/lib/ui/member_page.dart` baris 80–125
- `mobile/lib/ui/payment_page.dart` baris 26–175

## Boleh diubah

- `mobile/lib/ui/cart_page.dart` (ubah)
- `mobile/lib/ui/member_page.dart` (ubah)
- `mobile/lib/ui/payment_page.dart` (ubah)

File lain tidak boleh diubah.

## Kontrak

- `TombolUtama` menerima `icon: Icons.xxx` (bukan `Icon(...)`) dan `label: '...'` (bukan `Text(...)`).
- Ketiga file sudah mengimpor `theme.dart` dan `widgets.dart`. Tidak ada import yang berubah.
- Di `payment_page.dart`, variabel `scheme` dihapus **hanya** di `build` milik `_PaymentPageState`, karena tidak dipakai lagi di sana. `scheme` di class `_MethodTile` tetap ada.

Aturan proyek yang berlaku:

- Teks tombol, label, dan pesan tidak boleh berubah satu huruf pun, karena dicari oleh test.
- Syarat `onPressed` tidak boleh berubah.
- Tidak menambah paket di `pubspec.yaml`.
- Nama dan komentar kode memakai Bahasa Indonesia, seperti di diff.

## Langkah

Cara membaca blok diff: baris berawalan `-` dihapus, baris berawalan `+` ditambahkan, baris lain hanya penanda posisi dan tidak berubah. Tanda `+`/`-` di kolom pertama tidak ikut ditulis ke file. Angka di `@@` adalah nomor baris sebelum dan sesudah.

1. `mobile/lib/ui/cart_page.dart`:

```diff
@@ -39,5 +39,5 @@
                   ].join('\n')),
                   trailing: DecoratedBox(
-                    decoration: const BoxDecoration(color: Sky.c100, borderRadius: BorderRadius.all(Radius.circular(999))),
+                    decoration: const BoxDecoration(color: Warna.aksenLembut, borderRadius: BorderRadius.all(Radius.circular(999))),
                     child: Row(mainAxisSize: MainAxisSize.min, children: [
                       IconButton(onPressed: () => cart.setQty(l, l.qty - 1), icon: const Icon(Icons.remove)),
@@ -82,9 +82,8 @@
               child: Padding(
                 padding: const EdgeInsets.all(12),
-                child: FilledButton.icon(
-                  style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56)),
+                child: TombolUtama(
+                  icon: Icons.payments_outlined,
+                  label: 'Bayar ${rp(t.total)}',
                   onPressed: cart.isEmpty ? null : () => _pay(context),
-                  icon: const Icon(Icons.payments_outlined),
-                  label: Text('Bayar ${rp(t.total)}', style: const TextStyle(fontSize: 20)),
                 ),
               ),
```

2. `mobile/lib/ui/member_page.dart`:

```diff
@@ -82,9 +82,8 @@
         appBar: AppBar(title: const Text('Member')),
         body: ListView(padding: const EdgeInsets.all(16), children: [
-          FilledButton.icon(
-            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56)),
+          TombolUtama(
+            icon: Icons.qr_code_scanner,
+            label: 'Scan kartu',
             onPressed: _scan,
-            icon: const Icon(Icons.qr_code_scanner),
-            label: const Text('Scan kartu', style: TextStyle(fontSize: 20)),
           ),
           const SizedBox(height: 20),
@@ -111,5 +110,5 @@
         Card(
           child: ListTile(
-            leading: const Icon(Icons.loyalty, color: Sky.c700),
+            leading: const Icon(Icons.loyalty, color: Warna.aksen),
             title: Text(m.username!, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
             subtitle: Text(m.blocked
```

3. `mobile/lib/ui/payment_page.dart`:

```diff
@@ -32,5 +32,4 @@
     final cash = _method == 'CASH';
     final qris = snap.outlet.qrisImage;
-    final scheme = Theme.of(context).colorScheme;
     final enough = tendered >= total;
     return Scaffold(
@@ -41,6 +40,6 @@
             padding: const EdgeInsets.symmetric(vertical: 12),
             child: Column(children: [
-              const Text('Total', style: TextStyle(color: Sky.c700)),
-              Text(rp(total), style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold, color: Sky.c900)),
+              const Text('Total', style: TextStyle(color: Warna.teksRedup)),
+              Text(rp(total), style: Theme.of(context).textTheme.displaySmall),
             ]),
           ),
@@ -73,10 +72,10 @@
               padding: const EdgeInsets.all(16),
               decoration: BoxDecoration(
-                color: enough ? Sky.c100 : scheme.errorContainer,
+                color: enough ? Warna.aksenLembut : Warna.bahaya,
                 borderRadius: BorderRadius.circular(16),
               ),
               child: Text(enough ? 'Kembalian ${rp(tendered - total)}' : 'Kurang ${rp(total - tendered)}',
                   style: TextStyle(
-                      fontSize: 24, fontWeight: FontWeight.bold, color: enough ? Sky.c900 : scheme.onErrorContainer)),
+                      fontSize: 24, fontWeight: FontWeight.bold, color: enough ? Warna.diAksenLembut : Warna.diBahaya)),
             ),
         ] else ...[
@@ -102,9 +101,8 @@
         child: Padding(
           padding: const EdgeInsets.all(12),
-          child: FilledButton.icon(
-            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(56)),
+          child: TombolUtama(
+            icon: Icons.check,
+            label: cash ? 'Selesai' : 'Sudah dibayar',
             onPressed: _busy || (cash && tendered < total) ? null : () => _pay(total, tendered),
-            icon: const Icon(Icons.check),
-            label: Text(cash ? 'Selesai' : 'Sudah dibayar', style: const TextStyle(fontSize: 20)),
           ),
         ),
@@ -149,5 +147,5 @@
   Widget build(BuildContext context) {
     final scheme = Theme.of(context).colorScheme;
-    final fg = selected ? scheme.onPrimary : Sky.c800;
+    final fg = selected ? scheme.onPrimary : Warna.teks;
     return Semantics(
       button: true,
@@ -158,5 +156,5 @@
         shape: RoundedRectangleBorder(
           borderRadius: BorderRadius.circular(14),
-          side: BorderSide(color: selected ? scheme.primary : Sky.c200),
+          side: BorderSide(color: selected ? scheme.primary : Warna.garis),
         ),
         child: InkWell(
```

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| Total Rp50.000, uang diterima 100000 | Kotak `Warna.aksenLembut` bertuliskan `Kembalian Rp50.000`, tombol `Selesai` aktif |
| Total Rp50.000, uang diterima 50000 (pas) | `Kembalian Rp0`, tombol `Selesai` aktif |
| Total Rp50.000, uang diterima 40000 (salah, kurang) | Kotak `Warna.bahaya` bertuliskan `Kurang Rp10.000`, tombol `Selesai` mati |
| Keranjang kosong | Tombol `Bayar Rp0` mati |

## Kriteria selesai

- [ ] Ketiga file tidak lagi memuat `Sky.` dan `fromHeight(56)`.
- [ ] Syarat `onPressed` di ketiga `TombolUtama` sama persis dengan sebelumnya.
- [ ] Hanya tiga file di "Boleh diubah" yang berubah.

## Cara cek

Jalankan dari folder utama proyek.

```bash
(cd mobile && flutter test -r failures-only test/pages_test.dart test/member_test.dart)
(cd mobile && flutter analyze 2>&1 | tail -3)
grep -n "Sky\.\|fromHeight(56)" mobile/lib/ui/cart_page.dart mobile/lib/ui/member_page.dart mobile/lib/ui/payment_page.dart
```

Hasil yang diharapkan: `+25: All tests passed!`, lalu `No issues found!`, lalu `grep` tidak menampilkan apa pun. Baris `sync gagal: ...` dan `cari member gagal: ...` di tengah test itu wajar.

## Berhenti jika

- `Warna` atau `TombolUtama` belum ada. Artinya T01 belum selesai.
- Baris berawalan `-` di diff tidak ditemukan persis di file.
