from datetime import datetime, time, timedelta

from django import forms
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from core.models import AuditLog, User
from dashboard.views import OwnerRequired
from sales.models import Sale
from sales.shifts import void_sale

from . import queries as q
from .excel import build_workbook, workbook
from .filters import PeriodFilter, ReportFilter, TransactionFilter, allowed_outlets, default_dates, presets
from .tindak import perlu_ditindak

TABS = [("laporan", "Penjualan"), ("laporan_produk", "Produk"), ("laporan_shift", "Shift"),
        ("laporan_void", "Void & diskon")]


class ReportAccess(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.role in (User.Role.OWNER, User.Role.MANAGER)


def _filter(request, form_cls=ReportFilter):
    data = request.GET.copy()
    data.pop("page", None)
    for k, v in default_dates().items():
        data.setdefault(k, v)
    return data, form_cls(data, user=request.user)


def download(body, name, form):
    response = HttpResponse(body, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f'attachment; filename="{name}-{form.cleaned_data["dari"]}_{form.cleaned_data["sampai"]}.xlsx"'
    return response


class PeriodExcel(View):
    """Unduhan Excel untuk halaman dengan filter tanggal."""
    filter_class = PeriodFilter
    file_name = "laporan"

    def get(self, request, **kwargs):
        form = _filter(request, self.filter_class)[1]
        if not form.is_valid():
            return HttpResponse("Filter tidak valid", status=400)
        return download(workbook(request.user.tenant.name, form, *self.content(form, **form.cleaned_data)), self.file_name, form)

    def content(self, form, **choices):
        """(baris tambahan di lembar Ringkasan, lembar-lembar lainnya)"""
        raise NotImplementedError


class PeriodPage(TemplateView):
    """Halaman dengan filter tanggal dan outlet. Tanpa pilihan, yang tampil bulan ini."""
    filter_class = PeriodFilter
    excel = None  # alamat unduhan Excel-nya

    def get_context_data(self, **kwargs):
        today, data = timezone.localdate(), self.request.GET.copy()
        data.setdefault("dari", today.replace(day=1).isoformat())
        data.setdefault("sampai", today.isoformat())
        last = today.replace(day=1) - timedelta(1)
        form = self.filter_class(data, self.request.user)
        context = super().get_context_data(form=form, query=data.urlencode(), excel=self.excel, **kwargs,
                                           presets=[*presets(today), ("Bulan lalu", last.replace(day=1), last)])
        return context | (self.figures(form, **form.cleaned_data) if form.is_valid() else {})

    def figures(self, form, **choices):
        """Isi halaman untuk filter yang sah."""
        raise NotImplementedError


class Beranda(ReportAccess, TemplateView):
    template_name = "reports/beranda.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        outlets = list(allowed_outlets(self.request.user))
        sales, devices = q.sales_today(outlets), q.device_status([o.pk for o in outlets])
        ctx.update(outlets=outlets, s=q.summary(sales), per_outlet=q.with_share(q.by_outlet(sales), "omzet"),
                   per_metode=q.by_method(sales), per_jam=q.by_hour(sales),
                   terlaris=q.with_share(q.by_product(sales)[:5], "qty"), devices=devices,
                   tindak=perlu_ditindak(self.request.user, outlets, devices))
        return ctx


class Laporan(ReportAccess, TemplateView):
    template_name = "reports/laporan.html"
    tab = "laporan"

    @property
    def visible_tabs(self):
        return TABS

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        data, form = _filter(self.request)
        ctx.update(form=form, tab=self.tab, presets=presets(timezone.localdate()), excel=reverse("laporan_excel"),
                   query=data.urlencode(), has_outlets=form.allowed.exists())
        if form.is_valid() and ctx["has_outlets"]:
            c = form.cleaned_data
            sales = q.sales_between(form.outlet_ids, c["dari"], c["sampai"], c["staf"])
            ctx["s"] = q.summary(sales)
            if self.tab == "laporan":
                ctx.update(harian=q.by_day(sales), per_outlet=q.by_outlet(sales), per_metode=q.by_method(sales),
                           per_staf=q.by_staff(sales), per_jam=q.by_hour(sales))
            elif self.tab == "laporan_produk":
                ctx.update(produk=q.by_product(sales), kategori=q.by_category(sales), modifier=q.by_modifier(sales))
            elif self.tab == "laporan_shift":
                ctx["shifts"] = q.shifts_between(form.outlet_ids, c["dari"], c["sampai"], c["staf"])
            else:
                ctx.update(voids=q.voids(sales), discounts=q.discounts(sales))
        return ctx


class Excel(ReportAccess, View):
    def get(self, request):
        _, form = _filter(request)
        if not form.is_valid():
            return HttpResponse("Filter tidak valid", status=400)
        c = form.cleaned_data
        body = build_workbook(form.outlet_ids, c["dari"], c["sampai"], c["staf"], judul=request.user.tenant.name)
        return download(body, "laporan", form)


class Transaksi(ReportAccess, ListView):
    """Daftar transaksi (PRD W-07)."""
    template_name = "reports/transaksi.html"
    paginate_by = 50

    def get_queryset(self):
        self.query, self.form = _filter(self.request, TransactionFilter)
        if not self.form.is_valid():
            return Sale.objects.none()
        c = self.form.cleaned_data
        return q.transactions(self.form.outlet_ids, c["dari"], c["sampai"], c["staf"], c["struk"], c["tinjau"])

    def get_context_data(self, **kwargs):
        return super().get_context_data(form=self.form, query=self.query.urlencode(),
                                        presets=presets(timezone.localdate()), **kwargs)


class VoidForm(forms.Form):
    alasan = forms.CharField(label="Alasan void", max_length=120)


class TransaksiDetail(ReportAccess, DetailView):
    template_name = "reports/transaksi_detail.html"

    def get_queryset(self):
        return (Sale.objects.filter(outlet__in=allowed_outlets(self.request.user))
                .select_related("outlet", "device", "shift", "staff", "member", "discount_approved_by", "voided_by",
                                "void_approved_by").defer("outlet__qris_image"))

    def get_context_data(self, **kwargs):
        return super().get_context_data(**{
            "sale": self.object, "items": self.object.items.prefetch_related("modifiers").order_by("pk"),
            "payments": self.object.payments.order_by("pk"), "form": VoidForm(),
            "is_owner": self.request.user.role == User.Role.OWNER} | kwargs)

    def post(self, request, pk):
        """Void oleh owner. Penjualan yang sudah di-void, atau shift-nya masih berjalan, dibiarkan apa adanya."""
        if request.user.role != User.Role.OWNER:
            raise PermissionDenied
        sale = self.object = self.get_object()
        if sale.voidable:
            form = VoidForm(request.POST)
            if not form.is_valid():
                return self.render_to_response(self.get_context_data(form=form))
            void_sale(sale, by=request.user, at=timezone.now(), reason=form.cleaned_data["alasan"])
        return redirect("transaksi_detail", pk=pk)


def _start_of(day):
    """Awal hari dalam zona TIME_ZONE (WIB)."""
    return timezone.make_aware(datetime.combine(day, time.min))


class Audit(OwnerRequired, ListView):
    template_name = "reports/audit.html"
    paginate_by = 50

    def get_queryset(self):
        logs = AuditLog.objects.select_related("actor", "device").order_by("-at")
        get = self.request.GET
        if get.get("aksi") in AuditLog.Action.values:
            logs = logs.filter(action=get["aksi"])
        try:  # tanggal rusak / di luar jangkauan = tanpa filter
            dari, sampai = parse_date(get.get("dari") or ""), parse_date(get.get("sampai") or "")
            start = _start_of(dari) if dari else None
            end = _start_of(sampai + timedelta(1)) if sampai else None
        except (ValueError, OverflowError):
            start = end = None
        if start:
            logs = logs.filter(at__gte=start)
        if end:
            logs = logs.filter(at__lt=end)
        return logs

    def get_context_data(self, **kwargs):
        get = self.request.GET.copy()
        get.pop("page", None)
        return super().get_context_data(actions=AuditLog.Action.choices, aksi=get.get("aksi", ""),
                                        dari=get.get("dari", ""), sampai=get.get("sampai", ""),
                                        query=get.urlencode(), **kwargs)
