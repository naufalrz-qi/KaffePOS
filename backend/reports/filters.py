"""Filter laporan (tanggal, outlet, staf) dan pembatasan outlet per peran (spec §5)."""
from datetime import timedelta

from django import forms
from django.core.exceptions import ValidationError
from django.http import Http404
from django.utils import timezone

from core.models import Outlet, User

MAX_DAYS = 366


def allowed_outlets(user):
    """Satu-satunya sumber pembatasan outlet: owner semua, manager hanya yang ditugaskan."""
    outlets = Outlet.objects.order_by("name")
    if user.role == User.Role.OWNER:
        return outlets
    return outlets.filter(pk__in=user.outlets.values("pk"))


class ReportFilter(forms.Form):
    dari = forms.DateField(label="Dari", widget=forms.DateInput(attrs={"type": "date"}))
    sampai = forms.DateField(label="Sampai", widget=forms.DateInput(attrs={"type": "date"}))
    outlet = forms.ModelChoiceField(queryset=Outlet.all_tenants.none(), required=False, empty_label="Semua outlet")
    staf = forms.ModelChoiceField(queryset=User.objects.none(), required=False, empty_label="Semua staf",
                                  to_field_name="pk")

    def __init__(self, data, user):
        super().__init__(data)
        self.allowed = allowed_outlets(user)
        self.fields["outlet"].queryset = self.allowed
        staf = User.in_tenant.exclude(role=User.Role.OWNER, pin_hash="")
        if user.role != User.Role.OWNER:
            staf = staf.filter(outlets__in=self.allowed).distinct()
        self.fields["staf"].queryset = staf.order_by("display_name")
        outlet_id = (data or {}).get("outlet")
        if outlet_id:
            try:
                found = self.allowed.filter(pk=outlet_id).exists()
            except (ValidationError, ValueError):
                found = False
            if not found:
                raise Http404("Outlet tidak ditemukan")

    def clean(self):
        cleaned = super().clean()
        dari, sampai = cleaned.get("dari"), cleaned.get("sampai")
        if dari and sampai:
            if dari > sampai:
                raise forms.ValidationError("Tanggal 'dari' harus sebelum 'sampai'.")
            if (sampai - dari).days + 1 > MAX_DAYS:
                raise forms.ValidationError(f"Rentang maksimal {MAX_DAYS} hari.")
        return cleaned

    @property
    def outlet_ids(self):
        chosen = self.cleaned_data.get("outlet")
        return [chosen.pk] if chosen else list(self.allowed.values_list("pk", flat=True))


class PeriodFilter(ReportFilter):
    """Filter tanpa pilihan staf, untuk angka yang bukan milik satu staf."""

    def __init__(self, data, user):
        super().__init__(data, user)
        del self.fields["staf"]

    @property
    def chosen(self):
        """Outlet yang dipilih, atau semuanya."""
        outlet = self.cleaned_data["outlet"]
        return [outlet] if outlet else list(self.allowed.defer("qris_image"))


class DateFilter(PeriodFilter):
    """Tanggal saja, untuk halaman satu barang atau catatan gudang."""

    def __init__(self, data, user):
        super().__init__(data, user)
        del self.fields["outlet"]


class TransactionFilter(ReportFilter):
    struk = forms.CharField(label="No struk", required=False, widget=forms.SearchInput)
    tinjau = forms.BooleanField(label="Hanya yang perlu ditinjau", required=False)


def default_dates(today=None):
    """Default filter = hari ini (WIB). Hari ini per zona outlet dipakai di beranda."""
    today = today or timezone.localdate()
    return {"dari": today.isoformat(), "sampai": today.isoformat()}


def presets(today):
    """Tombol cepat: (label, dari, sampai)."""
    first = today.replace(day=1)
    return [("Hari ini", today, today), ("Kemarin", today - timedelta(1), today - timedelta(1)),
            ("7 hari", today - timedelta(6), today), ("Bulan ini", first, today)]
