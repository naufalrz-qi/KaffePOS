from django.urls import path

from dashboard.crud import crud

from . import views
from .models import Item

urlpatterns = [
    path("bahan/", views.ItemList.as_view(), name="bahan_list"),
    path("bahan/<uuid:pk>/stok/", views.ItemStock.as_view(), name="bahan_stok"),
    *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan")[1:],  # daftarnya punya halaman sendiri
]
