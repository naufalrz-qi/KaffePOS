"""Angka keuangan (docs/DESAIN-TEKNIS.md §7.7), dihitung langsung dari transaksi, buku stok, shift, dan pengeluaran."""
from collections import Counter, defaultdict

from django.db.models import Count, F, Q, Sum

from reports.queries import sales_between
from sales.models import CashMovement, Sale, SaleItem, Shift
from stock.models import StockEntry

from .models import Expense

Kind = StockEntry.Kind


def _sums(rows, place, value):
    """{ID outlet: jumlah}. None = Umum."""
    return Counter({key: n or 0 for key, n in rows.order_by().values_list(place).annotate(n=Sum(value))})


def percent(part, whole):
    return f"{round(100 * part / whole)}%" if whole > 0 else "-"


def profit(outlets, dari, sampai, general=True):
    """Laba rugi. Satu kolom per outlet di `outlets`, dan `general` = tambah kolom Umum: gudang dan pengeluaran tanpa outlet.
    Angka yang mengurangi laba bernilai minus, jadi setiap kolom bisa dijumlahkan dari atas ke bawah."""
    ids, days = [outlet.pk for outlet in outlets], (dari, sampai)

    def at(place):
        found = Q(**{f"{place}__in": ids})
        return found | Q(**{place: None}) if general else found

    sales = sales_between(ids, dari, sampai).filter(status=Sale.Status.COMPLETED)
    items = SaleItem.objects.filter(sale__in=sales)
    entries = StockEntry.objects.filter(at("item__outlet"), business_date__range=days)
    # Catatan yang dibatalkan dianggap tidak pernah ada, dan stok awal dari hitungan pertama bukan selisih
    losses = entries.filter(kind__in=[Kind.WASTE, Kind.COUNT], doc__cancelled_at=None)
    shifts = Shift.objects.filter(outlet__in=ids, business_date__range=days, closed_at__isnull=False)
    taken = CashMovement.objects.filter(shift__outlet__in=ids, shift__business_date__range=days, direction=CashMovement.Direction.OUT)
    paid = Expense.objects.filter(at("outlet"), business_date__range=days, cancelled_at=None)

    net = _sums(sales, "outlet", F("total") - F("tax_total"))
    cost = _sums(items, "sale__outlet", -F("cost"))
    others = [("Rusak dan selisih stok", _sums(losses, "item__outlet", "value")),
              ("Koreksi HPP", _sums(entries.filter(kind=Kind.COST_FIX), "item__outlet", "value")),
              ("Selisih kas shift", _sums(shifts, "outlet", F("counted_cash") - F("expected_cash")))]
    spent = defaultdict(Counter)  # nama kategori → {ID outlet: jumlah}
    for rows, place in ((paid, "outlet"), (taken, "shift__outlet")):
        for name, key, n in rows.filter(category__in_profit=True).order_by().values_list("category__name", place).annotate(n=Sum("amount")):
            spent[name][key] -= n
    expenses = sorted(spent.items())

    parts = [net, cost, *(amounts for _, amounts in [*others, *expenses])]
    columns = [(o.pk, o.name) for o in outlets if o.is_active or not general or any(part[o.pk] for part in parts)] + ([(None, "Umum")] if general else [])

    def line(label, *amounts, strong=False):
        cells = [sum(part[key] for part in amounts) for key, _ in columns]
        return {"label": label, "cells": [sum(cells), *cells] if len(cells) > 1 else cells, "strong": strong}

    sold, gross = line("Penjualan bersih", net), line("Laba kotor", net, cost, strong=True)
    margin = {"label": "Margin kotor", "cells": [percent(g, n) for g, n in zip(gross["cells"], sold["cells"])], "text": True}
    rows = [sold, line("HPP terjual", cost), gross, margin, *(line(label, amounts) for label, amounts in [*others, *expenses]),
            line("Laba bersih", *parts, strong=True)]
    extra = items.aggregate(missing=Sum("qty", filter=Q(cost=None)), gifts=Sum("cost", filter=Q(is_reward=True)))
    return {"columns": [*(["Total"] if len(columns) > 1 else []), *(name for _, name in columns)], "rows": rows,
            "sold": sold["cells"][0], "gross": gross["cells"][0], "margin": margin["cells"][0], "net": rows[-1]["cells"][0],
            "spent": -sum(amounts.total() for _, amounts in expenses), "missing": extra["missing"] or 0, "gifts": extra["gifts"] or 0,
            "unsorted": taken.filter(purpose="").aggregate(n=Count("pk"), total=Sum("amount"))}
