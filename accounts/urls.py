from django.contrib.auth import views as auth
from django.urls import path
from django.views.generic import TemplateView

from .views import ProfileView, RegisterView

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


def password_page(view, title, message=None):
    if message:
        return view.as_view(template_name="registration/message.html",
                            extra_context={"title": title, "message": message})
    return view.as_view(template_name="registration/form.html",
                        extra_context={"title": title, "button": title})


urlpatterns += [
    path("profile/", ProfileView.as_view(), name="profile"),
    path("password/change/", password_page(
        auth.PasswordChangeView, "Изменить пароль"), name="password_change"),
    path("password/changed/", password_page(
        auth.PasswordChangeDoneView, "Пароль изменён", "Новый пароль сохранён."),
        name="password_change_done"),
    path("password/reset/", password_page(
        auth.PasswordResetView, "Восстановить пароль"), name="password_reset"),
    path("password/sent/", password_page(
        auth.PasswordResetDoneView, "Проверьте почту",
        "Если указанный адрес зарегистрирован, на него отправлена ссылка."),
        name="password_reset_done"),
    path("reset/<uidb64>/<token>/", password_page(
        auth.PasswordResetConfirmView, "Задать новый пароль"),
        name="password_reset_confirm"),
    path("reset/done/", password_page(
        auth.PasswordResetCompleteView, "Пароль восстановлен",
        "Теперь вы можете войти с новым паролем."), name="password_reset_complete"),
]
