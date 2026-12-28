from django.urls import path

from dashboard.crud import crud

from . import views
from .forms import PurchaseForm
from .models import Item, StockDoc

Kind = StockDoc.Kind

urlpatterns = [
    path("bahan/", views.ItemList.as_view(), name="bahan_list"),
    path("bahan/<uuid:pk>/stok/", views.ItemStock.as_view(), name="bahan_stok"),
    path("bahan/<uuid:pk>/kartu/", views.ItemCard.as_view(), name="bahan_kartu"),
    path("bahan/<uuid:pk>/kartu/excel/", views.ItemCardExcel.as_view(), name="kartu_excel"),
    path("pembelian/", views.DocList.as_view(kinds=[Kind.PURCHASE], tab="pembelian_list", template_name="stock/pembelian_list.html"),
         name="pembelian_list"),
    path("pembelian/baru/", views.DocCreate.as_view(form_class=PurchaseForm, tab="pembelian_list", template_name="stock/pembelian_form.html"),
         name="pembelian_create"),
    path("catatan/<uuid:pk>/", views.DocDetail.as_view(), name="catatan"),
    path("resep/", views.RecipeList.as_view(), name="resep_list"),
    path("resep/<uuid:pk>/", views.RecipeEdit.as_view(), name="resep"),
    path("racik/", views.CookList.as_view(), name="racik_list"),
    path("racik/baru/<uuid:pk>/", views.CookCreate.as_view(), name="racik_create"),
    path("botol/", views.BottleList.as_view(), name="botol_list"),
    path("botol/minimum/", views.MinimumEdit.as_view(), name="minimum"),
    path("botol/minimum/<uuid:pk>/", views.MinimumEdit.as_view(), name="minimum"),
    path("botol/<uuid:pk>/", views.BottleOpen.as_view(), name="botol"),
    path("kirim/", views.MoveList.as_view(), name="kirim_list"),
    path("kirim/baru/<uuid:pk>/", views.MoveCreate.as_view(), name="kirim_create"),
    path("retur/baru/<uuid:pk>/", views.MoveCreate.as_view(kind=Kind.RETURN), name="retur_create"),
    path("hitung/", views.CountList.as_view(), name="hitung_list"),
    path("hitung/baru/", views.CountCreate.as_view(), name="hitung_create"),
    path("hitung/baru/<uuid:pk>/", views.CountCreate.as_view(), name="hitung_create"),
    path("rusak/baru/", views.WasteCreate.as_view(), name="rusak_create"),
    path("rusak/baru/<uuid:pk>/", views.WasteCreate.as_view(), name="rusak_create"),
    path("stok/laporan/", views.ValueReport.as_view(), name="stok_nilai"),
    path("stok/laporan/pembelian/", views.PurchaseReport.as_view(), name="stok_beli"),
    path("stok/laporan/racik/", views.CookReport.as_view(), name="stok_racik"),
    path("stok/laporan/rusak/", views.DamageReport.as_view(), name="stok_rusak"),
    path("stok/laporan/excel/", views.StockExcel.as_view(), name="stok_excel"),
    *crud(Item, ["name", "unit", "min_qty", "is_active"], [], "bahan", "Bahan", manager="ingredients")[1:],  # daftarnya punya halaman sendiri
]
