"""Halaman stamp & member di dashboard (PRD W-03 & W-04). Hanya owner."""
import secrets
import uuid

import segno
from django import forms
from django.conf import settings
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.functional import cached_property
from django.utils.safestring import mark_safe
from django.views.generic import FormView, ListView, TemplateView

from catalog.models import Product
from core.audit import form_changes, record
from core.models import AuditLog
from dashboard.views import OwnerRequired

from . import members, stamps
from .models import CardActivation, Member, StampLedger, StampRule


class RuleForm(forms.ModelForm):
    # Diisi per request, supaya pilihannya mengikuti tenant yang aktif (lihat StaffForm).
    reward_products = forms.ModelMultipleChoiceField(Product.all_tenants.none(), label="Pilihan reward",
                                                     widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = StampRule
        fields = ["stamps_per_reward", "daily_cap", "expiry_months", "reward_products"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["reward_products"].queryset = Product.objects.filter(is_active=True).order_by("name")


class RuleUpdate(OwnerRequired, FormView):
    template_name = "loyalty/stamp.html"
    form_class = RuleForm
    success_url = reverse_lazy("stamp")

    @cached_property
    def rule(self):
        return StampRule.objects.order_by("-version").first()

    def get_form_kwargs(self):
        return super().get_form_kwargs() | {"instance": self.rule}

    def get_context_data(self, **kwargs):
        products = Product.objects.filter(is_active=True, earns_stamp=True).order_by("name")
        return super().get_context_data(rule=self.rule, earning=products, **kwargs)

    def form_valid(self, form):
        changes = form_changes(form)
        if self.rule and not changes:
            return super().form_valid(form)
        version = self.rule.version + 1 if self.rule else 1
        rule = form.save(commit=False)  # selalu baris baru: aturan lama masih dipakai transaksi offline (PRD L-05)
        rule.pk, rule.version, rule.effective_from, rule._state.adding = uuid.uuid7(), version, timezone.now(), True
        rule.save()
        form.save_m2m()
        record(AuditLog.Action.UPDATE if version > 1 else AuditLog.Action.CREATE, rule, f"Aturan stamp — {changes}",
               actor=self.request.user)
        messages.success(self.request, "Aturan stamp tersimpan. App kasir memakainya setelah sync berikutnya.")
        return super().form_valid(form)


class MemberList(OwnerRequired, ListView):
    template_name = "loyalty/member_list.html"
    paginate_by = 50

    def get_queryset(self):
        found = Member.objects.filter(anonymized_at=None).order_by("-last_activity_at", "pk")
        if "minus" in self.request.GET:
            found = found.filter(stamp_balance__lt=0)
        self.term = self.request.POST.get("cari", "").strip()
        if self.term:
            phone = members.normalize_phone(self.term)
            found = found.filter(Q(phone=phone) if phone else Q(username__icontains=self.term)
                                 | Q(code=self.term.upper()) | Q(phone__endswith=self.term))[:self.paginate_by]
        return found

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            term=self.term, query="minus=1" if "minus" in self.request.GET else "",
            minus=Member.objects.filter(anonymized_at=None, stamp_balance__lt=0).count(), **kwargs)

    def post(self, request):  # pencarian lewat POST: no HP di alamat akan ikut tersimpan di log server
        return self.get(request)


class AdjustForm(forms.Form):
    qty = forms.IntegerField(label="Tambah / kurangi stamp", min_value=-100, max_value=100,
                             help_text="Pakai tanda minus untuk mengurangi, mis. -2.")
    reason = forms.CharField(label="Alasan", max_length=120)

    def __init__(self, *args, member, **kwargs):
        super().__init__(*args, **kwargs)
        self.member = member

    def clean_qty(self):
        qty = self.cleaned_data["qty"]
        if qty == 0:
            raise forms.ValidationError("Isi selain 0.")
        if qty < 0 and self.member.stamp_balance + qty < 0:
            raise forms.ValidationError(f"Saldonya cuma {self.member.stamp_balance}.")
        return qty


class MemberDetail(OwnerRequired, TemplateView):
    template_name = "loyalty/member_detail.html"

    def get_context_data(self, pk, **kwargs):
        member = get_object_or_404(Member, pk=pk)
        # ponytail: 100 entri terakhir saja, tambah halaman kalau ada yang butuh lebih
        ledger = member.ledger.select_related("actor", "outlet").defer("outlet__qris_image").order_by("-at", "-pk")[:100]
        return super().get_context_data(**{"member": member, "ledger": ledger, "form": AdjustForm(member=member)} | kwargs)

    def post(self, request, pk):
        member = stamps.lock(get_object_or_404(Member, pk=pk, anonymized_at=None).pk)
        log = {"obj": member, "actor": request.user}
        if "adjust" in request.POST:
            form = AdjustForm(request.POST, member=member)
            if not form.is_valid():
                return self.render_to_response(self.get_context_data(pk=pk, form=form))
            qty, reason = form.cleaned_data["qty"], form.cleaned_data["reason"]
            stamps.post(member, StampLedger.Kind.ADJUST, qty, reason=reason, actor=request.user)
            record(AuditLog.Action.STAMP_ADJUST, detail=f"{member.code}: {qty:+d} stamp — {reason}", **log)
        elif "block" in request.POST:
            Member.objects.filter(pk=pk).update(is_blocked=not member.is_blocked)
            record(AuditLog.Action.MEMBER_BLOCK, detail=f"{member.code}: {'dibuka' if member.is_blocked else 'diblokir'}",
                   **log)
        elif "delete" in request.POST:
            members.anonymize(member, "Diminta pelanggan")
            record(AuditLog.Action.MEMBER_DELETE, detail=f"{member.code}: dihapus dari dashboard", **log)
            messages.success(request, "Data member sudah dihapus.")
            return redirect("member_list")
        elif "card" in request.POST:
            token = secrets.token_urlsafe(32)
            members.issue_card(member, token, CardActivation.Source.DASHBOARD)
            record(AuditLog.Action.CARD_ISSUE, detail=member.code, **log)
            url = f"{settings.CARD_BASE_URL}/a/{token}"  # ditampilkan sekali; server hanya menyimpan hash-nya
            return render(request, "loyalty/member_card.html", {
                "member": member, "url": url, "days": members.ACTIVATION_DAYS,
                "qr": mark_safe(segno.make(url, micro=False).svg_inline(scale=6, light="white"))})
        return redirect("member_detail", pk=pk)
