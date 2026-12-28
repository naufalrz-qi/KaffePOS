from django.urls import path

from dashboard.crud import crud

from . import views
from .models import ExpenseCategory

urlpatterns = [
    path("biaya/", views.CategoryList.as_view(), name="biaya_list"),
    *crud(ExpenseCategory, ["name", "in_profit", "is_active"], [], "biaya", "Kategori pengeluaran")[1:],  # daftarnya punya halaman sendiri
]
