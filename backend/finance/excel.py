"""Isi unduhan Excel halaman Keuangan. Angkanya diambil dari queries.py, sama dengan yang tampil di halamannya."""
from sales.models import CashMovement

from . import queries as q
from .models import Expense


def _table(report):
    return ["Keterangan", *report["columns"]], [(row["label"], *row["cells"]) for row in report["rows"]]


def _margin(rows):
    return [(r["label"], r["qty"], r["net"], r["cost"], r["gross"], r["margin"], r["missing"]) for r in rows]


def content(form, dari, sampai, outlet):
    """(baris tambahan di lembar Ringkasan, lembar-lembar lainnya)"""
    days, ids, general = (dari, sampai), form.outlet_ids, not outlet
    profit, cash, margins = q.profit(form.chosen, *days, general), q.cashflow(form.chosen, *days, general), q.margins(ids, *days)
    paid = Expense.objects.filter(business_date__range=days, **({"outlet": outlet} if outlet else {})).select_related(
        "category", "outlet", "actor").defer("outlet__qris_image").order_by("business_date", "at")
    taken = CashMovement.objects.filter(direction=CashMovement.Direction.OUT, shift__business_date__range=days, shift__outlet__in=ids).select_related(
        "shift__outlet", "staff", "category").defer("shift__outlet__qris_image").order_by("shift__business_date", "at")
    notes = [("Laba bersih", profit["net"]), ("Arus bersih", cash["net"]), ("Item terjual tanpa HPP", profit["missing"]),
             ("Kas keluar yang belum dipilih jenisnya", profit["unsorted"]["n"]), ("Nilai kas keluar yang belum dipilih jenisnya", profit["unsorted"]["total"] or 0)]
    header = ["Terjual", "Penjualan bersih", "HPP", "Laba kotor", "Margin", "Terjual tanpa HPP"]
    sheets = [("Laba rugi", *_table(profit)), ("Arus kas", *_table(cash)),
              ("Margin menu", ["Menu", *header], _margin(margins["menus"])), ("Margin kategori", ["Kategori", *header], _margin(margins["categories"])),
              ("Pengeluaran", ["Tanggal", "Kategori", "Outlet", "Jumlah", "Catatan", "Dicatat oleh", "Masuk laba rugi", "Dibatalkan"],
               [(e.business_date, e.category.name, e.outlet.name if e.outlet else "Umum", e.amount, e.note, e.actor.display_name,
                 "Ya" if e.category.in_profit else "Tidak", "Ya" if e.cancelled_at else "") for e in paid]),
              ("Kas keluar", ["Tanggal", "Outlet", "Staf", "Jumlah", "Catatan", "Jenis"],
               [(m.shift.business_date, m.shift.outlet.name, m.staff.display_name, m.amount, m.note, m.purpose_label) for m in taken])]
    if general:
        debts = list(q.unpaid())
        notes.append(("Pembelian belum dibayar sampai sekarang", sum(doc.total for doc in debts)))
        sheets.append(("Belum dibayar", ["Tanggal", "Beli di", "Total"], [(d.business_date, d.supplier, d.total) for d in debts]))
    return notes, sheets
