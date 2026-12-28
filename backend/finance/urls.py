from django.urls import path

from dashboard.crud import crud

from . import views
from .models import ExpenseCategory

urlpatterns = [
    path("keuangan/", views.Profit.as_view(), name="keuangan"),
    path("keuangan/arus-kas/", views.CashFlow.as_view(), name="arus_kas"),
    path("keuangan/excel/", views.FinanceExcel.as_view(), name="keuangan_excel"),
    path("keuangan/margin/", views.Margin.as_view(), name="margin"),
    path("pengeluaran/", views.ExpenseList.as_view(), name="pengeluaran_list"),
    path("pengeluaran/baru/", views.ExpenseCreate.as_view(), name="pengeluaran_create"),
    path("pengeluaran/<uuid:pk>/batal/", views.ExpenseCancel.as_view(), name="pengeluaran_batal"),
    path("kas-keluar/", views.CashOut.as_view(), name="kas_keluar"),
    path("biaya/", views.CategoryList.as_view(), name="biaya_list"),
    *crud(ExpenseCategory, ["name", "in_profit", "for_cashier", "is_active"], [], "biaya", "Kategori pengeluaran")[1:],  # daftarnya punya halaman sendiri
]
