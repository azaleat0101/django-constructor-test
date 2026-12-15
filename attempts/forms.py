from django import forms

from .models import Attempt, Test, User


class ParticipantDateForm(forms.Form):
    user = forms.ModelChoiceField(User.objects.all(), required=False, label="Участник")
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
    test = forms.ModelChoiceField(Test.objects.all(), required=False, label="Тест")
    status = forms.ChoiceField(
        choices=[("", "Все")] + Attempt.Status.choices, required=False, label="Статус"
    )
