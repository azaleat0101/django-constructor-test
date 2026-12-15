from django.contrib.auth import views as auth
from django.urls import path
from django.views.generic import TemplateView

from .views import RegisterView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("registered/", TemplateView.as_view(
        template_name="registration/message.html",
        extra_context={"title": "Регистрация завершена", "message": "Аккаунт создан."},
    ), name="registered"),
    path("login/", auth.LoginView.as_view(
        template_name="registration/form.html",
        extra_context={"title": "Вход", "button": "Войти"},
    ), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
]
