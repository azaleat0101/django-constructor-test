from django import forms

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
