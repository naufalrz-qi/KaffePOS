# Panduan Delegasi: Opus merencanakan, Haiku dan Sonnet mengerjakan

## Gambaran

```
Rencana dari Opus
      |
/pecah-tugas        Opus extra (xhigh) menulis kartu dan papan
      |
/kerjakan           Sonnet medium jadi mandor: kirim kartu, periksa hasil
      |
      +-- Kotak A --> Haiku low    pekerjaan mekanis, meniru pola
      +-- Kotak B --> Sonnet low   logika standar, aturan jelas
      +-- Kotak C --> Opus high    uang, stok, nilai, login, hak akses
      |
Kartu Gerbang       Opus memeriksa seluruh fitur
```

"Extra" di Claude Code ditulis `xhigh`. Effort adalah pengatur seberapa lama model berpikir: makin rendah, makin cepat dan hemat.

## Sebelum mulai

1. Paketnya sudah terpasang di repo ini. Ketik `/` di Claude Code dan pastikan `pecah-tugas` dan `kerjakan` muncul.
2. Simpan rencana dari Opus sebagai file, misalnya `docs/rencana.md`.
3. Commit dulu. Mandor berhenti kalau ada perubahan yang belum di-commit di luar `docs/tugas/`.
4. **Pilih model sesi sendiri sebelum mengetik perintah:**

| Sebelum | Pilih model | Effort |
|---|---|---|
| `/pecah-tugas` | Opus | xhigh |
| `/kerjakan` | Sonnet | medium |

Model yang ditulis di file perintah hanya berlaku satu giliran, dan bisa tidak berlaku di auto mode. Laporan pelaksana datang di giliran berikutnya, jadi tanpa langkah ini mandor bisa kembali memakai Opus.

## Pakai

| Ketik | Yang terjadi |
|---|---|
| `/pecah-tugas docs/rencana.md` | Opus memecah satu fitur menjadi kartu di `docs/tugas/` |
| `/clear`, lalu ganti ke Sonnet medium | Mengosongkan percakapan supaya mandor tidak membawa konteks panjang. Membuka sesi baru juga bisa |
| `/kerjakan lanjut` | Mengerjakan satu kartu berikutnya |
| `/kerjakan T03` | Mengerjakan kartu tertentu |
| `/kerjakan semua` | Mengerjakan berurutan sampai Gerbang atau sampai ada yang macet |

Baca kartu buatan Opus sebelum `/kerjakan`. Salah di kartu lebih murah diperbaiki daripada salah di kode.

Mulai dengan `/kerjakan lanjut` untuk 3–5 kartu pertama. Pakai `semua` setelah hasilnya konsisten.

Setiap kartu yang lulus otomatis di-commit di komputermu (tidak di-push), supaya mudah dibatalkan satu per satu.

## Kalau tidak memakai Claude Code

Di chat biasa, pilih modelnya sendiri lalu tempel berurutan: isi `pelaksana-haiku.md` atau `pelaksana-sonnet.md` (tanpa bagian di antara `---`), kartu tugasnya, lalu isi file yang disebut di "Wajib dibaca". Satu chat untuk satu kartu. Perintah "Cara cek" kamu jalankan sendiri.

## Kalau hasilnya kurang bagus

| Gejala | Perbaikan |
|---|---|
| Haiku sering bertanya atau berhenti | Bagian Kontrak kurang lengkap. Minta Opus melengkapi kartunya |
| Kartu A sering naik ke B | Aturan kotak terlalu longgar. Pindahkan jenis tugas itu ke B di `pecah-tugas.md` |
| Kotak C terlalu banyak | Bagian berisiko belum dipisah dari tampilannya |
| Semua agen memakai effort yang sama | Cek environment variable `CLAUDE_CODE_EFFORT_LEVEL`. Kalau terisi, nilainya mengalahkan pengaturan di file agen. Hapus |

## Kapan tidak perlu ini

Untuk perubahan kecil, langsung minta saja tanpa kartu. Menulis kartunya lebih lama daripada mengerjakannya.
