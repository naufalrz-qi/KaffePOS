---
description: Mode Planning. Gunakan otomatis saat pengguna minta fitur atau aplikasi baru yang belum punya rencana, atau perubahan besar yang aturannya belum jelas. Bukan untuk tugas kecil atau bug biasa.
argument-hint: "[yang mau dibuat, atau path rencana yang mau direvisi]"
effort: xhigh
---

# Mode Planning

Permintaan: $ARGUMENTS

Kamu merencanakan, belum mengerjakan. Satu-satunya file yang boleh kamu tulis adalah `docs/rencana-<topik>.md`.

1. **Pahami kodenya.** Kalau perlu mencari di banyak file, suruh `haiku-extra` dan minta ringkasannya. Baca sendiri hanya file yang menentukan keputusan.
2. **Tanyakan yang belum jelas.** Pakai AskUserQuestion supaya tetap dalam giliran ini, paling banyak 5 pertanyaan sekali jalan. Tanyakan aturan bisnis, hak akses, dan hal yang mahal diubah belakangan. Hal kecil putuskan sendiri dan catat sebagai asumsi.
3. **Tulis rencana** dengan format di bawah.
4. **Berhenti.** Tampilkan ringkasan paling banyak 10 baris: isi versi pertama, keputusan penting beserta alasannya, asumsi, dan jumlah tugas per porsi. Kalau rencana pengguna kurang tepat, katakan terus terang. Tutup dengan: "Kalau setuju, ketik `/clear` lalu `/tasking`. Kalau mau revisi, ketik `/planning` dan sebutkan revisinya."

## Format rencana

```
# Rencana: <topik>

## Tujuan
<siapa penggunanya, masalahnya, alur utamanya>

## Scope
Wajib: ... / Nanti: ... / Tidak: ...

## Keputusan
<struktur data, aturan bisnis, hak akses, edge case, asumsi. Tulis nama dan nilai persis.>

## Tugas
- [ ] 1. <hasil yang bisa dicek>
  - Porsi: mudah / sedang / besar
  - Butuh: <nomor tugas, atau "-">
  - File: <path yang dibuat atau diubah>
  - Detail: <nama fungsi, kolom, URL, pesan error, contoh nilai benar dan salah>
  - Cek: `<perintah>` → <hasil yang diharapkan>

## Rencanakan ulang jika
- <kondisi yang berarti rencana ini salah, misalnya tabel X ternyata sudah dipakai fitur lain>
```

## Aturan membagi tugas

- Urutannya database → logika → tampilan.
- Porsi mengikuti tabel di aturan model. Perubahan logika uang, stok, nilai, login, hak akses, dan migration selalu besar.
- Pisahkan bagian mudah dari bagian besar, supaya bagian mudahnya bisa dikerjakan `haiku-extra`.
- Pelaksana hanya membaca file rencana, bukan percakapan ini. Jangan tulis "sesuaikan" atau "seperlunya".
- Gabungkan tugas yang hanya beberapa baris. Setiap tugas punya ongkos membaca ulang konteks.
- Kalau fitur menyentuh uang, stok, nilai, login, atau hak akses, tugas terakhir adalah pemeriksaan akhir dengan porsi besar: hak akses dicek di server, input salah ditolak, edge case dicoba, semua test lulus.
