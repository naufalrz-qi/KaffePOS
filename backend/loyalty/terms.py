"""Teks persetujuan member (PRD K-22 & C-06). Ringkasannya dibacakan kasir di app; teks lengkapnya di
card/templates/card/privasi.html. Ubah VERSION setiap kali salah satunya berubah: versi ini ikut disimpan sebagai bukti."""

VERSION = "2026-12-25"
RETENTION_MONTHS = 24  # tidak bertransaksi selama ini = data dianonimkan (manage.py daily_jobs)

SUMMARY = (
    "Kami menyimpan username dan no HP kamu, hanya untuk mencatat stamp dan riwayat belanja member. "
    "Tidak dipakai untuk promosi dan tidak dibagikan ke pihak lain. "
    f"Kamu bisa minta datanya dihapus kapan saja, dan otomatis dihapus kalau {RETENTION_MONTHS} bulan tidak bertransaksi. "
    "Kalau umurmu di bawah 18 tahun, minta izin orang tua atau wali dulu."
)
