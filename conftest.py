"""Общие фикстуры. Данные создаются в изолированной тестовой БД."""
import pytest
from django.utils import timezone

from attempts.models import Attempt, User
from quizzes.models import Test as Quiz


@pytest.fixture
def owner(db, django_user_model):
    return django_user_model.objects.create_user(
        "anna", first_name="Анна", email="anna@example.test", password="Exam-3742!",
    )


@pytest.fixture
def other(db, django_user_model):
    return django_user_model.objects.create_user("oleg", first_name="Олег")


@pytest.fixture
def signed_in(client, owner):
    client.force_login(owner)
    return client


@pytest.fixture
def quiz(db):
    test = Quiz.objects.create(title="Основы Python")
    test.questions.create(text="2 + 2", options=["3", "4"], correct_answer="4")
    return test


@pytest.fixture
def attempt(owner, quiz):
    participant = User.objects.create(name=owner.display_name, account=owner)
    return Attempt.objects.create(
        user=participant, test=quiz, date=timezone.now(), status=Attempt.Status.ACTIVE,
        correct=0, total=1, percent=0,
    )
