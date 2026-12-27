from django.urls import path

from dashboard.crud import crud

from . import views
from .models import Item

urlpatterns = [
    path("bahan/", views.ItemList.as_view(), name="bahan_list"),
    *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan")[1:],  # daftarnya punya halaman sendiri
]
