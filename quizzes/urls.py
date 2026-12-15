"""Маршруты приложения quizzes."""

from django.urls import path

from . import views

app_name = "quizzes"

urlpatterns = [
    path("", views.quizzes, name="list"),
    path("create/", views.quiz_form, name="create"),
    path("test/<slug:slug>/edit/", views.quiz_form, name="edit"),
    path("test/<slug:slug>/", views.quiz_detail, name="detail"),
    path("<int:test_id>/", views.quiz_detail, name="detail"),
]
