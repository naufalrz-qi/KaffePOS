from django.urls import path

from . import views

urlpatterns = [
    path("stamp/", views.RuleUpdate.as_view(), name="stamp"),
    path("member/", views.MemberList.as_view(), name="member_list"),
    path("member/<uuid:pk>/", views.MemberDetail.as_view(), name="member_detail"),
]
