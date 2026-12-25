from django.core.management.base import BaseCommand
from django.db.models import F
from django.utils import timezone

from core.models import Tenant


class Command(BaseCommand):
    help = "Setelah restore backup: minta semua HP mengirim ulang transaksi 7 hari terakhir. Aman diulang."

    def handle(self, *args, **options):
        # Lompat 1000: nomor versi sesudah backup sudah pernah dipakai HP untuk isi yang sekarang hilang. Kalau nomornya
        # terpakai lagi untuk isi lain, HP itu mengira datanya sudah terbaru.
        Tenant.objects.update(resend_requested_at=timezone.now(), master_version=F("master_version") + 1000)
        self.stdout.write(self.style.SUCCESS("HP akan mengirim ulang transaksinya saat sync berikutnya."))
