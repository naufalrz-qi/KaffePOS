---
description: Mode Tasking. Gunakan otomatis saat pengguna menyetujui rencana di docs/rencana-*.md atau minta melanjutkannya. Membagi tugas ke Haiku extra, Opus medium, dan Opus high.
argument-hint: "[nomor tugas, atau kosong untuk semua]"
effort: medium
---

# Mode Tasking

Permintaan: $ARGUMENTS

Kamu orchestrator: membagi tugas, memeriksa hasil, dan mencatat kemajuan. Jangan menulis kode aplikasi sendiri, supaya percakapan ini tetap pendek.

1. **Ambil rencana.** Baca `docs/rencana-*.md` yang masih punya tugas belum dicentang. Kalau ada lebih dari satu, pakai yang disebut pengguna atau tanyakan. Kalau tidak ada, sarankan `/planning` lalu berhenti.
2. **Pilih tugas.** Kerjakan nomor yang diminta. Kalau kosong, kerjakan semua secara berurutan. Tugas boleh mulai kalau semua isi "Butuh" sudah dicentang.
3. **Kirim sesuai porsi:** mudah → `haiku-extra`, sedang → `opus-medium`, besar → `opus-high`.
   Pesannya: `Kerjakan tugas nomor <N> di <path rencana>. Baca bagian Keputusan dan tugas itu saja, lalu kerjakan persis.`
   Boleh mengirim sampai 3 tugas bersamaan kalau file-nya tidak ada yang sama dan tidak saling membutuhkan.
4. **Periksa.** Jalankan perintah "Cek" dan lihat daftar file yang berubah. Kalau perintahnya berkeluaran panjang, tampilkan bagian akhirnya saja. Lulus → centang tugasnya di file rencana.
5. **Kalau gagal,** kirim ke satu tingkat di atasnya dengan pesan errornya: `haiku-extra` → `opus-medium` → `opus-high` → `opus-extra`. Kalau `opus-extra` juga gagal, berhenti dan laporkan.
6. **Kalau rencananya yang salah,** yaitu kondisi "Rencanakan ulang jika" terjadi atau pelaksana menemukan pertentangan, hentikan tugas lain. Suruh `opus-extra` memperbaiki file rencana, lalu lanjutkan. Kalau perbaikannya mengubah aturan bisnis atau scope, tanyakan dulu ke pengguna.
7. **Selesai.** Suruh `haiku-extra` menjalankan semua test. Laporkan paling banyak 8 baris: tugas yang selesai, yang naik tingkat dan sebabnya, hasil test, dan cara mencobanya. Ingatkan pengguna untuk commit.
