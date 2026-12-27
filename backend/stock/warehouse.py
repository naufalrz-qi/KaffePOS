"""Catatan gudang (desain §7.6). Satu catatan menulis beberapa entri buku stok sekaligus, dan dibatalkan sekaligus."""
from django.utils import timezone

from . import ledger
from .models import StockBook, StockDoc


def cancel(doc, actor):
    """Batalkan semua entri satu catatan. False kalau catatannya sudah pernah dibatalkan."""
    StockBook.lock()
    if not StockDoc.objects.filter(pk=doc.pk, cancelled_at=None).update(cancelled_at=timezone.now()):
        return False
    for entry in doc.entries.exclude(kind__in=ledger.DERIVED).order_by("-pk"):
        ledger.cancel(entry, doc=doc, actor=actor)
    return True
