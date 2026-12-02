from django.urls import path

from . import views

app_name = "surveys"

urlpatterns = [
    path("", views.response_list, name="list"),
    path("new/", views.response_create, name="create"),
    path("summary/", views.program_summary, name="summary"),
    path("<int:pk>/", views.response_detail, name="detail"),
    path("<int:pk>/edit/", views.response_edit, name="edit"),
    path("<int:pk>/delete/", views.response_delete, name="delete"),
]
