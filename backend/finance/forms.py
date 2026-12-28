"""Form dan filter keuangan."""
import uuid
from datetime import timedelta

from django import forms
from django.utils import timezone

from core.audit import record, rupiah
from core.models import AuditLog, Outlet
from core.tenancy import current_tenant_id
from dashboard.forms import NumberField
from reports.filters import MAX_DAYS, ReportFilter
from sales.models import CashMovement

from .models import Expense, ExpenseCategory


class FinanceFilter(ReportFilter):
    """Filter laporan tanpa pilihan staf, karena pengeluaran dan laba bukan milik satu staf."""

    def __init__(self, data, user):
        super().__init__(data, user)
        del self.fields["staf"]

    @property
    def chosen(self):
        """Outlet yang dipilih, atau semuanya."""
        outlet = self.cleaned_data["outlet"]
        return [outlet] if outlet else list(self.allowed.defer("qris_image"))


class ExpenseForm(forms.Form):
    """ID-nya dibuat saat form dibuka, jadi tombol Simpan yang tertekan dua kali tetap menghasilkan satu catatan."""
    id = forms.UUIDField(widget=forms.HiddenInput, initial=uuid.uuid7)
    business_date = forms.DateField(label="Tanggal", initial=timezone.localdate, widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    category = forms.ModelChoiceField(label="Kategori", queryset=ExpenseCategory.all_tenants.none(), empty_label="Pilih kategori")
    outlet = forms.ModelChoiceField(label="Outlet", queryset=Outlet.all_tenants.none(), required=False, empty_label="Umum",
                                    help_text="Pilih Umum kalau bukan biaya satu outlet, misalnya gaji peracik di gudang.")
    amount = NumberField(label="Jumlah (Rp)", min_value=1, max_value=10**11)
    note = forms.CharField(label="Catatan", max_length=200, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = ExpenseCategory.ready().filter(is_active=True)
        self.fields["outlet"].queryset = Outlet.objects.order_by("name")

    def clean_id(self):
        if Expense.all_tenants.filter(pk=self.cleaned_data["id"]).exclude(tenant=current_tenant_id()).exists():
            raise forms.ValidationError("ID catatan ini tidak bisa dipakai. Buka ulang halamannya, lalu isi lagi.")
        return self.cleaned_data["id"]

    def clean_business_date(self):
        date, today = self.cleaned_data["business_date"], timezone.localdate()
        if not today - timedelta(MAX_DAYS) <= date <= today:
            raise forms.ValidationError(f"Isi hari ini, atau paling lama {MAX_DAYS} hari yang lalu.")
        return date

    def save(self, actor):
        """False kalau catatan ini sudah tersimpan sebelumnya."""
        data = dict(self.cleaned_data)
        return Expense.objects.get_or_create(pk=data.pop("id"), defaults=data | {"actor": actor})[1]


class CashOutFilter(FinanceFilter):
    belum = forms.BooleanField(label="Hanya yang belum dipilih", required=False)


class CashOutForm(forms.Form):
    """Satu pilihan jenis per kas keluar. Isi awalnya ikut dikirim halaman, jadi yang disimpan hanya baris yang benar-benar diubah
    di halaman itu, dan perubahan dari tab lain tidak tertimpa."""

    def __init__(self, *args, moves, **kwargs):
        super().__init__(*args, **kwargs)
        self.moves = {f"jenis_{move.pk.hex}": move for move in moves}
        self.categories = {str(category.pk): category for category in ExpenseCategory.ready()}
        for name, move in self.moves.items():
            now = self._value(move)
            usable = [(pk, category.name) for pk, category in self.categories.items() if category.is_active or pk == now]
            field = forms.ChoiceField(required=False, initial=now, show_hidden_initial=True, choices=[
                ("", "Belum dipilih"), ("Pengeluaran", usable), ("Bukan pengeluaran", CashMovement.Purpose.choices[1:])])
            field.widget.attrs["aria-label"] = f"Jenis kas keluar {move.note} Rp{rupiah(move.amount)}"
            self.fields[name] = field

    @staticmethod
    def _value(move):
        return str(move.category_id) if move.category_id else move.purpose

    @property
    def rows(self):
        return [(move, self[name]) for name, move in self.moves.items()]

    def save(self, actor):
        """Simpan yang berubah, lalu kembalikan jumlahnya."""
        for name in self.changed_data:
            move, value = self.moves[name], self.cleaned_data[name]
            before = move.purpose_label
            move.category = self.categories.get(value)
            move.purpose = CashMovement.Purpose.EXPENSE if move.category else value
            move.save(update_fields=["purpose", "category"])
            record(AuditLog.Action.UPDATE, move, actor=actor, detail=f"Kas keluar {move.shift.business_date:%d/%m/%Y} {move.shift.outlet.name} "
                   f"Rp{rupiah(move.amount)} ({move.note or '-'}): {before} → {move.purpose_label}")
        return len(self.changed_data)
