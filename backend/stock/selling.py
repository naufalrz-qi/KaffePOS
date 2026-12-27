"""Penjualan dan void menggerakkan stok botol outletnya (desain §7.6)."""
import logging
from contextlib import contextmanager

from django.db import transaction

from catalog.models import ModifierOption, Product
from sales.models import SaleItem

from . import ledger
from .models import Item, StockDoc, StockEntry

logger = logging.getLogger(__name__)
Kind = StockEntry.Kind


@contextmanager
def _sale_first(sale):
    """Penjualan tidak pernah hilang karena stok. Kalau stoknya gagal dihitung, penjualannya tetap diterima dan ditandai."""
    try:
        with transaction.atomic():
            yield
    except Exception:
        if transaction.get_rollback():  # database membatalkan seluruh push, jadi penjualannya sendiri ikut hilang
            raise
        logger.exception("Stok untuk penjualan %s gagal dihitung", sale.pk)
        sale.add_flags("stock_failed")


def _absorb(sale, at, entries):
    """`entries` terjadi pada `at`, tetapi baru sampai sekarang. Kalau botolnya sudah dihitung sesudah itu, hasil hitungnya sudah
    memuat kejadian ini. Jadi yang dibetulkan selisih hitungannya, dan stoknya tetap sama dengan hasil hitung."""
    counts = list(StockDoc.objects.filter(kind=StockDoc.Kind.COUNT, outlet=sale.outlet_id, cancelled_at=None, at__gt=at))
    for entry in entries if counts else []:
        first = StockEntry.objects.filter(doc__in=counts, item=entry.item, counted__isnull=False).order_by("pk").first()
        if first is None or entry.item.unit_cost is None:  # HPP belum diketahui: biarkan minus sampai kirimannya dicatat
            continue
        extra = {"doc": first.doc, "actor": entry.actor, "business_date": first.business_date}
        if entry.qty < 0:
            ledger.receive(entry.item_id, first.kind, -entry.qty, -entry.value, **extra)
        else:
            ledger.issue(entry.item_id, first.kind, entry.qty, **extra)


def sell(sale):
    """Kurangi stok botol di outletnya, lalu simpan HPP tiap item."""
    with _sale_first(sale):
        items = list(sale.items.prefetch_related("modifiers"))
        menus = Product.objects.defer("photo").in_bulk([i.product_id for i in items])
        extras = dict(ModifierOption.objects.filter(pk__in=[m.option_id for i in items for m in i.modifiers.all()]).values_list("pk", "cost"))
        entries = []
        for item in items:
            menu, cost = menus.get(item.product_id), None
            if menu and menu.track_stock:
                bottle = Item.bottle(menu, sale.outlet)
                entry = ledger.issue(bottle.pk, Kind.SALE, item.qty, ref=f"SALE:{item.pk}", sale=sale, actor=sale.staff, business_date=sale.business_date)
                entries.append(entry)
                cost = None if entry.item.unit_cost is None else -entry.value
            elif menu and menu.cost is not None:
                cost = menu.cost * item.qty
            if cost is not None:  # tanpa HPP menunya, HPP modifier saja akan membuat labanya terlihat terlalu besar
                cost += item.qty * sum(extras.get(m.option_id) or 0 for m in item.modifiers.all())
                SaleItem.objects.filter(pk=item.pk).update(cost=cost)
        _absorb(sale, sale.created_at, entries)


def unsell(sale, actor, at):
    """Kembalikan botolnya dengan nilai semula. `at`: waktu void-nya. Bertanggal hari penjualannya, karena laporan hari itu juga tidak menghitungnya lagi."""
    with _sale_first(sale):
        sold = StockEntry.objects.filter(sale=sale).exclude(kind__in=ledger.DERIVED).order_by("-pk")
        _absorb(sale, at, [ledger.cancel(entry, sale=sale, actor=actor, business_date=sale.business_date) for entry in sold])
