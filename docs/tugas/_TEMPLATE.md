# T00: <judul, berupa hasil yang bisa dilihat>

- Kotak: <A / B / C>
- Fitur: <nama fitur>
- Bergantung pada: <nomor kartu, atau "-">

## Tujuan

<1–2 kalimat: apa yang bisa dilakukan setelah kartu ini selesai, dan oleh siapa.>

## Wajib dibaca

- `<path>`: <apa yang perlu dilihat di sana>
- `<path>`: <contoh gaya yang harus ditiru>

## Boleh diubah

- `<path>` (baru / ubah)

File lain tidak boleh diubah.

## Kontrak

<Yang harus persis: nama class dan fungsi, parameter dan hasilnya, nama kolom dan tipenya, URL, hak akses, pesan error.>

## Langkah

1. <Satu tindakan, satu file.>
2. ...

## Contoh input dan hasil

| Input | Hasil |
|---|---|
| <nilai konkret yang benar> | <hasil persis> |
| <nilai di batas> | <hasil persis> |
| <nilai salah> | <ditolak, pesan persis> |

## Kriteria selesai

- [ ] <Bisa dijawab ya atau tidak.>

## Cara cek

Jalankan dari folder utama proyek. Hanya test modul yang terdampak; hapus baris yang tidak dipakai.

```bash
(cd backend && .venv/Scripts/python.exe -m pytest tests/test_<modul>.py)
(cd mobile && flutter test -r failures-only test/<modul>_test.dart)
```

Hasil yang diharapkan: <misalnya `7 passed`, `All tests passed!`, atau isi halaman>

## Berhenti jika

- <Kondisi khusus kartu ini yang berarti rencananya perlu ditinjau lagi.>
