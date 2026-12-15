from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import RegisterForm


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "registration/form.html"
    extra_context = {"title": "Регистрация", "button": "Создать аккаунт"}
    success_url = reverse_lazy("registered")
