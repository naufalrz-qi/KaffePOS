"""Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import ListView, TemplateView

from dashboard.forms import NumberField
from dashboard.views import OwnerRequired

from . import ledger
from .models import Item, StockEntry

Kind = StockEntry.Kind


class ItemList(OwnerRequired, ListView):
    template_name = "stock/bahan_list.html"

    def get_queryset(self):
        return Item.objects.order_by("-is_active", "name")


class OpeningForm(forms.Form):
    qty = NumberField(min_value=1, max_value=10**9)
    value = NumberField(label="Total harga (Rp)", min_value=1, max_value=10**11,
                        help_text="Harga untuk seluruh jumlah di atas, bukan per satuan.")

    def __init__(self, *args, item, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["qty"].label = f"Jumlah ({item.unit})"


class ItemStock(OwnerRequired, TemplateView):
    template_name = "stock/bahan_stok.html"

    def get_context_data(self, pk, **kwargs):
        item = get_object_or_404(Item, pk=pk)
        # ponytail: 100 entri terakhir saja, tambah halaman kalau ada yang butuh lebih
        entries = item.entries.select_related("actor").order_by("-pk")[:100]
        return super().get_context_data(**{"item": item, "entries": entries, "blank": ledger.is_blank(item),
                                           "opening": ledger.live_opening(item), "form": OpeningForm(item=item)} | kwargs)

    def post(self, request, pk):
        item = ledger.lock(get_object_or_404(Item, pk=pk).pk)
        if "opening" in request.POST:
            form = OpeningForm(request.POST, item=item)
            if not ledger.is_blank(item):
                messages.error(request, "Stok awal sudah diisi. Batalkan dulu kalau angkanya salah.")
            elif not form.is_valid():
                return self.render_to_response(self.get_context_data(pk=pk, form=form))
            else:
                ledger.receive(item.pk, Kind.OPENING, form.cleaned_data["qty"], form.cleaned_data["value"], actor=request.user)
        elif "cancel" in request.POST:
            opening = ledger.live_opening(item)
            if opening:
                ledger.cancel(opening, actor=request.user)
        return redirect("bahan_stok", pk=pk)
