"""Halaman stok di dashboard. Hanya owner, karena menampilkan harga modal."""
from django.views.generic import ListView

from dashboard.views import OwnerRequired

from .models import Item


class ItemList(OwnerRequired, ListView):
    template_name = "stock/bahan_list.html"

    def get_queryset(self):
        return Item.objects.order_by("-is_active", "name")
