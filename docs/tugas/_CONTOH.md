# T03: Form tambah produk menolak data yang salah

> Ini contoh tingkat detail, bukan tugas sungguhan. Contohnya memakai Django.

- Kotak: A
- Fitur: Master produk
- Bergantung pada: T02 (model Produk)

## Tujuan

Admin yang mengisi form tambah produk dengan data salah melihat pesan yang jelas, dan datanya tidak tersimpan.

## Wajib dibaca

- `backend/produk/models.py`: model `Produk`, hasil kartu T02
- `backend/pelanggan/forms.py`: gaya penulisan form yang harus ditiru

## Boleh diubah

- `backend/produk/forms.py` (baru)
- `backend/tests/test_produk_forms.py` (baru)

File lain tidak boleh diubah.

## Kontrak

- Class `ProdukForm`, turunan `forms.ModelForm`, dengan field `nama`, `sku`, `harga` dalam urutan itu.
- `harga` bertipe `forms.IntegerField`, dalam rupiah, minimal 1 dan maksimal 100000000.
- `sku` diubah menjadi huruf besar di method `clean_sku`, sebelum disimpan.
- SKU ganda ditolak lewat `unique=True` yang sudah ada di model. Pesannya diatur di `Meta.error_messages` dengan kunci `unique`.
- Pesan error, persis:

| Kondisi | Field | Pesan |
|---|---|---|
| Nama kosong | `nama` | `Nama produk wajib diisi.` |
| SKU kosong | `sku` | `SKU wajib diisi.` |
| SKU sudah ada | `sku` | `SKU ini sudah dipakai produk lain.` |
| Harga kosong | `harga` | `Harga wajib diisi.` |
| Harga di bawah 1 | `harga` | `Harga minimal Rp1.` |
| Harga di atas batas | `harga` | `Harga maksimal Rp100.000.000.` |

## Langkah

1. Buat `backend/produk/forms.py` berisi `ProdukForm` sesuai Kontrak.
2. Buat `backend/tests/test_produk_forms.py`. Satu fungsi test untuk setiap baris di tabel contoh di bawah.
3. Jalankan Cara cek.

## Contoh input dan hasil

Sebelum setiap test, sudah ada satu produk dengan SKU `KOP-01`.

| nama | sku | harga | Hasil |
|---|---|---|---|
| Kopi Susu | `kop-02` | 18000 | Valid, tersimpan dengan SKU `KOP-02` |
| Kopi Susu | `KOP-02` | 1 | Valid |
| Kopi Susu | `KOP-02` | 100000000 | Valid |
| (kosong) | `KOP-02` | 18000 | Ditolak: `Nama produk wajib diisi.` |
| Kopi Susu | ` kop-01 ` | 18000 | Ditolak: `SKU ini sudah dipakai produk lain.` |
| Kopi Susu | `KOP-02` | 0 | Ditolak: `Harga minimal Rp1.` |
| Kopi Susu | `KOP-02` | 100000001 | Ditolak: `Harga maksimal Rp100.000.000.` |

## Kriteria selesai

- [ ] Ketujuh contoh di atas punya test dan lulus.
- [ ] Semua pesan sama persis dengan Kontrak.
- [ ] Hanya dua file di "Boleh diubah" yang berubah.

## Cara cek

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_produk_forms.py)
```

Hasil yang diharapkan: baris terakhir menulis `7 passed`.

## Berhenti jika

- Model `Produk` tidak punya kolom `nama`, `sku`, atau `harga`.
- Kolom `sku` di model tidak `unique=True`. Itu urusan migration, jadi harus lewat kartu lain.
