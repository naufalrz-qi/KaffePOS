"""Halaman keuangan di dashboard. Hanya owner, karena menampilkan harga modal dan laba."""
import re
from datetime import timedelta

from django.contrib import messages
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import FormView, ListView, TemplateView, View

from core.audit import record
from core.models import AuditLog
from dashboard.views import OwnerRequired
from reports.filters import presets
from sales.models import CashMovement

from . import queries as q
from .forms import CashOutFilter, CashOutForm, ExpenseForm, FinanceFilter
from .models import Expense, ExpenseCategory

ROWS = 200  # baris terbanyak di satu halaman


class FinancePage(OwnerRequired):
    """Halaman di menu Keuangan. `tab` adalah tautan yang ditandai di finance/base.html."""
    tab = "keuangan"
    tabs = [("keuangan", "Laba rugi"), ("arus_kas", "Arus kas"), ("margin", "Margin"), ("pengeluaran_list", "Pengeluaran"), ("kas_keluar", "Kas keluar"), ("biaya_list", "Kategori")]


class FilteredPage(FinancePage, TemplateView):
    """Halaman dengan filter tanggal dan outlet. Tanpa pilihan, yang tampil bulan ini."""
    filter_class = FinanceFilter

    def get_context_data(self, **kwargs):
        today, data = timezone.localdate(), self.request.GET.copy()
        data.setdefault("dari", today.replace(day=1).isoformat())
        data.setdefault("sampai", today.isoformat())
        last = today.replace(day=1) - timedelta(1)
        form = self.filter_class(data, self.request.user)
        context = super().get_context_data(form=form, query=data.urlencode(), **kwargs,
                                           presets=[*presets(today), ("Bulan lalu", last.replace(day=1), last)])
        return context | (self.figures(form, **form.cleaned_data) if form.is_valid() else {})

    def figures(self, form, **choices):
        """Isi halaman untuk filter yang sah."""
        raise NotImplementedError


class Profit(FilteredPage):
    template_name = "finance/laba_rugi.html"

    def figures(self, form, dari, sampai, outlet):
        return {"p": q.profit(form.chosen, dari, sampai, general=not outlet)}


class CashFlow(FilteredPage):
    template_name = "finance/arus_kas.html"
    tab = "arus_kas"

    def figures(self, form, dari, sampai, outlet):
        found = {"k": q.cashflow(form.chosen, dari, sampai, general=not outlet)}
        if not outlet:  # pembelian milik gudang, bukan satu outlet
            debts = list(q.unpaid())
            found |= {"debts": debts[:ROWS], "debt": sum(doc.total for doc in debts), "more": len(debts) > ROWS}
        return found


class Margin(FilteredPage):
    template_name = "finance/margin.html"
    tab = "margin"

    def figures(self, form, dari, sampai, outlet):
        return {"m": q.margins(form.outlet_ids, dari, sampai)}


class ExpenseList(FilteredPage):
    template_name = "finance/pengeluaran_list.html"
    tab = "pengeluaran_list"

    def figures(self, form, dari, sampai, outlet):
        found = Expense.objects.filter(business_date__range=(dari, sampai))
        if outlet:
            found = found.filter(outlet=outlet)
        rows = found.select_related("category", "outlet", "actor").defer("outlet__qris_image").order_by("-business_date", "-at")[:ROWS + 1]
        return {"rows": rows[:ROWS], "more": len(rows) > ROWS, "total": found.aggregate(n=Sum("amount", filter=Q(cancelled_at=None)))["n"] or 0}


class ExpenseCreate(FinancePage, FormView):
    template_name = "finance/pengeluaran_form.html"
    tab = "pengeluaran_list"
    form_class = ExpenseForm
    success_url = reverse_lazy("pengeluaran_list")

    def form_valid(self, form):
        if form.save(self.request.user):
            messages.info(self.request, "Pengeluaran tersimpan.")
        else:
            messages.info(self.request, "Pengeluaran ini sudah tersimpan sebelumnya. Kalau isinya salah, batalkan lalu catat ulang.")
        return super().form_valid(form)


class ExpenseCancel(FinancePage, View):
    http_method_names = ["post"]

    def post(self, request, pk):
        expense = get_object_or_404(Expense.objects.select_related("category"), pk=pk)
        if Expense.objects.filter(pk=pk, cancelled_at=None).update(cancelled_at=timezone.now()):
            record(AuditLog.Action.UPDATE, expense, f"Pengeluaran {expense}: dibatalkan", actor=request.user)
        return redirect(f"{reverse('pengeluaran_list')}?{request.GET.urlencode()}")


class CashOut(FilteredPage):
    """Kas keluar dari HP kasir. Owner memilih jenisnya, supaya yang memang pengeluaran ikut dihitung di laba rugi."""
    template_name = "finance/kas_keluar.html"
    tab = "kas_keluar"
    filter_class = CashOutFilter
    kinds = None  # isian yang ditolak, supaya tampil lagi beserta pesannya

    def moves(self):
        return CashMovement.objects.filter(direction=CashMovement.Direction.OUT).select_related("shift__outlet", "staff", "category").defer(
            "shift__outlet__qris_image").order_by("-shift__business_date", "-at")

    def figures(self, form, dari, sampai, outlet, belum):
        found = self.moves().filter(shift__business_date__range=(dari, sampai), shift__outlet__in=form.outlet_ids)
        if belum:
            found = found.filter(purpose="")
        rows = list(found[:ROWS + 1])
        return {"kinds": self.kinds or CashOutForm(moves=rows[:ROWS]), "more": len(rows) > ROWS}

    def post(self, request):
        ids = [found[1] for key in request.POST if (found := re.fullmatch("jenis_([0-9a-f]{32})", key))]
        self.kinds = CashOutForm(request.POST, moves=self.moves().filter(pk__in=ids))
        if not self.kinds.is_valid():
            return self.render_to_response(self.get_context_data())
        saved = self.kinds.save(request.user)
        messages.info(request, f"{saved} kas keluar disimpan." if saved else "Tidak ada yang berubah.")
        return redirect(f"{request.path}?{request.GET.urlencode()}")


class CategoryList(FinancePage, ListView):
    template_name = "finance/biaya_list.html"
    tab = "biaya_list"

    def get_queryset(self):
        return ExpenseCategory.ready().order_by("-is_active", "-in_profit", "name")
