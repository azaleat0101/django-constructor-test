"""Маршруты приложения attempts."""

from django.urls import path

from . import views

app_name = "attempts"

urlpatterns = [
    path("", views.AttemptListView.as_view(), name="list"),
    path("create/", views.AttemptCreateView.as_view(), name="create"),
    path("<int:attempt_id>/edit/", views.AttemptUpdateView.as_view(), name="edit"),
    path("<int:attempt_id>/cancel/", views.attempt_cancel, name="cancel"),
    path("<int:attempt_id>/", views.AttemptDetailView.as_view(), name="detail"),
]
