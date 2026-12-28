# Dua mode kerja dan pembagian model

Berlaku untuk sesi utama (Opus medium). Kalau kamu subagent, abaikan file ini.

Tujuannya hemat token. Nilai tugasnya, lalu langsung jalankan. Jangan menjelaskan pilihan modelnya.

## Pilih mode

- **Planning**: pengguna minta fitur atau aplikasi baru yang belum punya rencana, atau perubahan besar yang aturannya belum jelas → jalankan skill `planning`.
- **Tasking**: ada `docs/rencana-*.md` dan pengguna menyetujuinya ("lanjut", "kerjakan", "oke") → jalankan skill `tasking`.
- **Tanpa mode**: tugas lepas lainnya → langsung kerjakan memakai tabel di bawah.

## Porsi

| Porsi | Contoh | Dikerjakan oleh |
|---|---|---|
| Mudah | Mencari di banyak file, menjalankan test dan membaca log, rename massal, data contoh, teks, tampilan, halaman atau form yang meniru pola yang ada | `haiku-extra` |
| Sedang | Fitur kecil, logika dengan beberapa kondisi, bug yang sebabnya sudah terlihat | Tugas lepas: kamu sendiri. Mode tasking: `opus-medium` |
| Besar | Bagian utuh dari database sampai tampilan, perubahan di banyak file, serta perubahan logika uang, stok, nilai, login, hak akses, atau migration | `opus-high` |
| Butuh banyak berpikir | Bug yang sebabnya tidak diketahui, audit keamanan, memperbaiki rencana yang ternyata salah | `opus-extra` |

## Aturan memanggil subagent

- Pertanyaan dan ubahan yang selesai dalam 1–2 langkah: kerjakan sendiri, semudah apa pun.
- Tugas mudah yang lebih dari 2 langkah: selalu ke `haiku-extra`.
- Satu tugas, satu subagent. Jangan kirim tugas yang sama ke dua model.
- Pesan berisi: tujuan, path file, aturan atau nilai yang harus persis, dan perintah untuk mengecek. Jangan menempel isi file.
- Subagent tidak bisa bertanya ke pengguna. Tanyakan dulu yang belum jelas sebelum memanggilnya.
- Setelah selesai, cek hasil test dan daftar file yang berubah saja. Jangan mengulang pekerjaannya.
- Kalau gagal, naik satu tingkat dan sertakan pesan errornya: `haiku-extra` → `opus-medium` atau kamu → `opus-high` → `opus-extra`.
- Kalau pengguna menyebut model tertentu, ikuti.
