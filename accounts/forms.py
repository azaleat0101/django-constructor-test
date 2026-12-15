from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class ContactMixin:
    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        others = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if others.exists():
            raise forms.ValidationError("Этот адрес уже используется.")
        return email

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        self.fields["first_name"].label = "Отображаемое имя"
        self.fields["first_name"].required = True


class RegisterForm(ContactMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "email")
        labels = {"username": "Логин"}

    def clean_username(self):
        name = super().clean_username()
        if " " in name:
            raise forms.ValidationError("Логин не должен содержать пробелы.")
        return name


class ProfileForm(ContactMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "email")
