"""Halaman keuangan di dashboard. Hanya owner, karena menampilkan harga modal dan laba."""
from django.views.generic import ListView

from dashboard.views import OwnerRequired

from .models import ExpenseCategory


class FinancePage(OwnerRequired):
    """Halaman di menu Keuangan. `tab` adalah tautan yang ditandai di finance/base.html."""
    tab = "biaya_list"
    tabs = [("biaya_list", "Kategori")]


class CategoryList(FinancePage, ListView):
    template_name = "finance/biaya_list.html"

    def get_queryset(self):
        return ExpenseCategory.ready().order_by("-is_active", "-in_profit", "name")
