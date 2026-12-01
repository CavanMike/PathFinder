from django.urls import path

from . import views

app_name = "explore"

urlpatterns = [
    path("", views.home, name="home"),
    path("programs/", views.program_list, name="programs"),
    path("programs/<int:pk>/", views.program_detail, name="detail"),
    path("heatmap/", views.challenge_heatmap, name="heatmap"),
    path("compare/", views.compare, name="compare"),
    path("compare/export/", views.export_comparison_pdf, name="export"),
]
