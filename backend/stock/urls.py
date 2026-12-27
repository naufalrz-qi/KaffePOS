from django.urls import path

from dashboard.crud import crud

from . import views
from .models import Item

urlpatterns = [
    path("bahan/", views.ItemList.as_view(), name="bahan_list"),
    path("bahan/<uuid:pk>/stok/", views.ItemStock.as_view(), name="bahan_stok"),
    path("resep/", views.RecipeList.as_view(), name="resep_list"),
    path("resep/<uuid:pk>/", views.RecipeEdit.as_view(), name="resep"),
    path("botol/", views.BottleList.as_view(), name="botol_list"),
    path("botol/<uuid:pk>/", views.BottleOpen.as_view(), name="botol"),
    *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
]
