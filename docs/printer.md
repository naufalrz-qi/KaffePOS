# Printer thermal yang didukung

Diuji dengan app Arunika Kaffe: Bluetooth Classic SPP lewat `mobile/android/.../MainActivity.kt`, perintah ESC/POS
dari `mobile/lib/print/escpos.dart`. Printer harus di-pair dulu di pengaturan Bluetooth HP.

## Cara uji (±10 menit per printer)

1. Pasang logo bisnis di dashboard (menu Bisnis), lalu sinkronkan HP.
2. App → Menu → Printer → pilih printer & lebar kertas → **Cetak tes**. Cocokkan dengan nomor di lembarnya:

   | No | Yang benar | Kalau salah |
   |---|---|---|
   | Logo | Utuh, di tengah | Lihat gambar A dan B |
   | 1 | Angka pas satu baris, tidak turun ke baris berikutnya | Ganti lebar 58 ↔ 80 mm |
   | 2 | Gambar A: kotak bersilang utuh, tanpa sobekan atau huruf acak | A rusak tapi B utuh: buffer printer kecil. Pecah kiriman logo per 24 baris di `escposRaster` |
   | 3 | Gambar B: sama seperti A | A dan B rusak: printer tidak mendukung gambar (`GS v 0`). Kosongkan logo |
   | 4 | QR terbaca kamera HP, isinya `KP1:K7F3X9QA` | Printer tidak mendukung QR. Dibutuhkan struk member baru; kalau gagal, pelanggan scan QR di layar kasir |
   | 5 | Kertas terpotong, atau cukup ruang untuk disobek | Catat saja |

3. Jual 1 transaksi dengan cetak otomatis aktif. Struk keluar lengkap.
4. Matikan printer, jual 1 transaksi: muncul pesan gagal, transaksi tetap tersimpan. Nyalakan lagi → Riwayat → **Cetak**.
5. Bawa HP menjauh ±10 meter sampai Bluetooth putus, kembali, lalu jual 1 transaksi lagi: struk keluar tanpa pairing ulang.

## Hasil

Isi 1 baris per kombinasi printer dan HP. Uji 2–3 printer sebelum pilot (PRD §17).

| Printer (merk/model) | Lebar | HP & versi Android | Logo & gambar | Teks & potong | QR | Sambung ulang | Catatan |
|---|---|---|---|---|---|---|---|
