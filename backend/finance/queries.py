"""Angka keuangan (docs/DESAIN-TEKNIS.md §7.7), dihitung langsung dari transaksi, buku stok, shift, dan pengeluaran."""
from collections import Counter, defaultdict
from itertools import groupby
from operator import itemgetter

from django.db.models import Count, F, Q, Sum

from reports.queries import sales_between
from sales.models import CashMovement, Sale, SaleItem, Shift
from stock.models import StockEntry

from .models import Expense

ZERO = {"qty": 0, "net": 0, "cost": 0, "missing": 0}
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


def _share(net, weights):
    """Bagi `net` menurut `weights`. Pecahan Rupiahnya terbawa ke bagian berikutnya, jadi jumlahnya selalu tepat `net`."""
    if not sum(weights):
        weights = [1] * len(weights)
    whole, seen, given = sum(weights), 0, 0
    for weight in weights:
        seen += weight
        part = net * seen // whole - given
        given += part
        yield part


def _margin_rows(totals):
    rows = [{"label": label, **t, "gross": t["net"] - t["cost"], "margin": percent(t["net"] - t["cost"], t["net"])} for label, t in totals.items()]
    return sorted(rows, key=lambda row: (-row["gross"], str(row["label"])))


def margins(outlet_ids, dari, sampai):
    """Laba kotor per menu dan per kategori. Diskon, pajak, dan pembulatan transaksi dibagi ke itemnya, jadi jumlahnya sama dengan laba rugi."""
    sales = sales_between(outlet_ids, dari, sampai).filter(status=Sale.Status.COMPLETED)
    items = SaleItem.objects.filter(sale__in=sales).order_by("sale_id", "pk").values_list(
        "sale_id", F("sale__total") - F("sale__tax_total"), "name", "category_name", "qty", "line_total", "cost")
    menus, categories, total = defaultdict(ZERO.copy), defaultdict(ZERO.copy), ZERO.copy()
    # ponytail: setiap item dibaca satu per satu; simpan penjualan bersih per item kalau rentang setahun sudah terasa lambat
    for _, group in groupby(items.iterator(), key=itemgetter(0)):
        lines = list(group)
        shares = _share(lines[0][1], [line[5] for line in lines])
        for (_, _, name, category, qty, _, cost), net in zip(lines, shares):
            for row in (menus[name], categories[category], total):
                row["qty"] += qty
                row["net"] += net
                row["cost"] += cost or 0
                row["missing"] += qty if cost is None else 0
    return {"menus": _margin_rows(menus), "categories": _margin_rows(categories), "total": _margin_rows({"Total": total})[0]}
