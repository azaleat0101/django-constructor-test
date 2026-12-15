from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from .forms import ProfileForm, RegisterForm


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "registration/form.html"
    extra_context = {"title": "Регистрация", "button": "Создать аккаунт"}
    success_url = reverse_lazy("registered")


class ProfileView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "registration/form.html"
    extra_context = {"title": "Мой профиль"}
    success_url = reverse_lazy("profile")

    def form_valid(self, form):
        response = super().form_valid(form)
        from attempts.models import User

        User.objects.filter(account=self.object).update(name=self.object.display_name)
        return response

    def get_object(self, queryset=None):
        return self.request.user
