"""Halaman di alamat kartu member (settings.CARD_HOST). Dipilih oleh card.middleware."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="card_home"),
    path("a/<str:token>", views.activate, name="card_activate"),
    # <key> = kunci pribadi kartu, sengaja ada di alamat: di iPhone, ikon layar utama tidak berbagi cookie dengan
    # Safari, jadi satu-satunya bekal ikon itu adalah alamatnya (PRD C-07).
    path("k/<str:key>/", views.card, name="card"),
    path("k/<str:key>/riwayat/", views.history, name="card_history"),
    path("k/<str:key>/hapus/", views.delete, name="card_delete"),
    path("k/<str:key>/manifest.webmanifest", views.manifest, name="card_manifest"),
    path("privasi/", views.privacy, name="card_privacy"),
    path("ikon/<uuid:tenant_id>/<int:size>.png", views.icon, name="card_icon"),
    path("sw.js", views.service_worker, name="card_sw"),
    path("robots.txt", views.robots),
]
