from django import forms
from django.utils import timezone

from .models import Attempt, Test, User


class ObjectChoiceField(forms.ModelChoiceField):
    def to_python(self, value):
        if isinstance(value, str) and value and (
            not value.isdecimal() or len(value) > 19 or int(value) > 2**63 - 1
        ):
            raise forms.ValidationError("Выберите объект из списка.")
        return super().to_python(value)


class ParticipantDateForm(forms.Form):
    user = ObjectChoiceField(User.objects.all(), required=False, label="Участник")
    date = forms.DateField(
        required=False, label="Дата",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )


class AvailabilityForm(ParticipantDateForm):
    def clean(self):
        data = super().clean()
        if bool(data.get("user")) != bool(data.get("date")):
            raise forms.ValidationError("Выберите и участника, и дату.")
        return data


class AttemptFilters(ParticipantDateForm):
    SORT_OPTIONS = {
        "-date": ("-date", "Сначала новые"),
        "date": ("date", "Сначала старые"),
        "-percent": ("-percent", "Процент по убыванию"),
        "percent": ("percent", "Процент по возрастанию"),
        "user": ("user__name", "Участник А–Я"),
        "-user": ("-user__name", "Участник Я–А"),
        "test": ("test__title", "Тест А–Я"),
        "-test": ("-test__title", "Тест Я–А"),
    }
    q = forms.CharField(
        required=False, max_length=100, label="Поиск",
        widget=forms.TextInput(attrs={"placeholder": "Имя или название теста"}),
    )
    test = ObjectChoiceField(Test.objects.all(), required=False, label="Тест")
    status = forms.ChoiceField(
        choices=[("", "Все")] + Attempt.Status.choices, required=False, label="Статус"
    )
    success = forms.ChoiceField(
        required=False, label="Результат",
        choices=[("", "Все"), ("1", "Успешные (от 60%)"), ("0", "Ниже 60%")],
    )
    sort = forms.ChoiceField(
        required=False, label="Сортировка",
        choices=[(key, label) for key, (_, label) in SORT_OPTIONS.items()],
    )
    field_order = ["q", "user", "test", "date", "status", "success", "sort"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            select = isinstance(field.widget, forms.Select)
            field.widget.attrs["class"] = "form-select" if select else "form-control"

    def clean(self):
        data = super().clean()
        if data.get("success") and data.get("status") in (
            Attempt.Status.ACTIVE, Attempt.Status.CANCELLED,
        ):
            raise forms.ValidationError(
                "Для фильтра по результату выберите завершённые попытки "
                "или оставьте все статусы."
            )
        return data


class AttemptForm(forms.ModelForm):
    user = ObjectChoiceField(
        User.objects.all(), label="Участник", empty_label="Выберите участника",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    test = ObjectChoiceField(
        Test.objects.all(), label="Тест", empty_label="Выберите тест",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Attempt
        fields = ("user", "test", "date")
        labels = {"date": "Дата и время (Москва)"}
        help_texts = {"date": "Выберите сегодняшний день или более позднюю дату."}
        widgets = {
            "date": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={"type": "datetime-local", "class": "form-control"},
            ),
        }

    def clean_date(self):
        value = self.cleaned_data["date"]
        if timezone.localdate(value) < timezone.localdate():
            raise forms.ValidationError("Нельзя выбрать прошедшую дату.")
        return value

    def clean(self):
        data = super().clean()
        if not all(data.get(key) for key in self.Meta.fields):
            return data
        active = Attempt.objects.active().for_date(timezone.localdate(data["date"]))
        active = active.filter(user=data["user"], test=data["test"])
        if self.instance.pk:
            active = active.exclude(pk=self.instance.pk)
        if active.exists():
            raise forms.ValidationError(
                "У участника уже есть активная попытка по тесту на выбранную дату."
            )
        if self.instance.pk and self.instance.correct and (
            self.instance.test_id != data["test"].pk
            or self.instance.user_id != data["user"].pk
        ):
            raise forms.ValidationError(
                "Нельзя перенести уже полученные ответы на другой тест или участника."
            )
        return data

    def save(self, commit=True):
        if "test" in self.changed_data or not self.instance.pk:
            self.instance.total = self.cleaned_data["test"].questions.count()
            self.instance.correct = 0
            self.instance.percent = 0
        self.instance.status = Attempt.Status.ACTIVE
        return super().save(commit=commit)
