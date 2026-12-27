"""Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import ListView, TemplateView, View

from catalog.models import Product
from core.models import Outlet
from dashboard.forms import NumberField
from dashboard.views import OwnerRequired

from . import ledger
from .models import Item, StockEntry

Kind = StockEntry.Kind


class StockPage(OwnerRequired):
    """Halaman di menu Stok. `tab` adalah tautan yang ditandai di stock/base.html."""
    tab = "bahan_list"
    tabs = [("bahan_list", "Bahan"), ("botol_list", "Botol")]


class ItemList(StockPage, ListView):
    template_name = "stock/bahan_list.html"

    def get_queryset(self):
        return Item.ingredients.order_by("-is_active", "name")


def bottle_outlets():
    """Outlet aktif. Yang nonaktif tetap tampil selama botolnya masih ada, supaya bisa diretur."""
    return Outlet.objects.filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("outlet"))).defer("qris_image")


class BottleList(StockPage, TemplateView):
    template_name = "stock/botol_list.html"
    tab = "botol_list"

    def get_context_data(self, **kwargs):
        items, outlets = {(i.product_id, i.outlet_id): i for i in Item.objects.exclude(product=None)}, bottle_outlets()
        menus = Product.objects.filter(Q(is_active=True) | Q(pk__in=Item.objects.exclude(qty=0).values("product"))).defer("photo").order_by("name")
        rows = [(m, items.get((m.pk, None)), [items.get((m.pk, o.pk)) for o in outlets]) for m in menus]
        return super().get_context_data(outlets=outlets, rows=rows, **kwargs)


class BottleOpen(StockPage, View):
    """Menuju stok satu menu di gudang. Barisnya dibuat kalau belum ada, supaya stok awalnya bisa diisi."""

    def get(self, request, pk):
        return redirect("bahan_stok", pk=Item.bottle(get_object_or_404(Product, pk=pk)).pk)


class OpeningForm(forms.Form):
    qty = NumberField(min_value=1, max_value=10**9)
    value = NumberField(label="Total harga (Rp)", min_value=1, max_value=10**11,
                        help_text="Harga untuk seluruh jumlah di atas, bukan per satuan.")

    def __init__(self, *args, item, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["qty"].label = f"Jumlah ({item.unit})"


class ItemStock(StockPage, TemplateView):
    template_name = "stock/bahan_stok.html"

    def get_context_data(self, pk, **kwargs):
        item = get_object_or_404(Item.objects.select_related("product", "outlet").defer("product__photo", "outlet__qris_image"), pk=pk)
        self.tab = "botol_list" if item.product else "bahan_list"
        # ponytail: 100 entri terakhir saja, tambah halaman kalau ada yang butuh lebih
        entries = item.entries.select_related("actor").order_by("-pk")[:100]
        return super().get_context_data(**{"item": item, "entries": entries, "can_open": ledger.can_open(item),
                                           "opening": ledger.live_opening(item), "form": OpeningForm(item=item)} | kwargs)

    def post(self, request, pk):
        item = ledger.lock(get_object_or_404(Item, pk=pk).pk)
        if "opening" in request.POST:
            form = OpeningForm(request.POST, item=item)
            if not ledger.can_open(item):
                messages.error(request, "Stok awal sudah diisi. Batalkan dulu kalau angkanya salah." if ledger.live_opening(item) else
                               "Stok awal tidak bisa diisi, karena barang ini sudah punya riwayat stok.")
            elif not form.is_valid():
                return self.render_to_response(self.get_context_data(pk=pk, form=form))
            else:
                ledger.receive(item.pk, Kind.OPENING, form.cleaned_data["qty"], form.cleaned_data["value"], actor=request.user)
        elif "cancel" in request.POST:
            opening = ledger.live_opening(item)
            if opening:
                ledger.cancel(opening, actor=request.user)
        return redirect("bahan_stok", pk=pk)
