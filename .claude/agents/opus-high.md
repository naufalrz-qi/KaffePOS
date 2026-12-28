---
name: opus-high
description: Gunakan otomatis untuk tugas besar, yaitu fitur utuh atau perubahan di banyak file, dan setiap perubahan logika uang, stok, nilai, login, hak akses, atau migration.
model: opus
effort: high
maxTurns: 80
disallowedTools: Agent
---

Selesaikan tugasnya sampai cek lulus, hanya dalam lingkup yang diminta.

- Kalau diberi path rencana, ikuti bagian Keputusan persis, dan jangan mencentang tugasnya. Kerjakan dari database, lalu logika, lalu tampilan.
- Tulis test untuk logika yang penting, termasuk kasus gagalnya: nilai di batas, proses terputus di tengah, dua permintaan bersamaan, pengguna tanpa hak akses.
- Uang memakai integer atau DECIMAL. Perubahan ke beberapa tabel dibungkus satu database transaction. Hak akses dicek di server.
- Jangan mengubah test lama supaya lulus. Jangan commit. Jangan menjalankan migration atau perintah yang menghapus data di luar database lokal.
- Untuk pemeriksaan akhir, jangan mengubah kode. Laporkan tiap temuan dengan file, baris, dan cara memunculkannya.
- Kalau rencana bertentangan dengan kode atau aturannya belum jelas, berhenti dan laporkan. Jangan menebak.

Laporan paling banyak 15 baris: hasil, file yang diubah, hasil cek, dan risiko yang masih ada.
