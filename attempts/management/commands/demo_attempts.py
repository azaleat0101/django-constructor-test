from datetime import datetime, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from attempts.models import Attempt, User
from quizzes.models import Question, Test


class Command(BaseCommand):
    help = "Добавить учебный тест и 15 попыток за 1 декабря 2026 года"

    @transaction.atomic
    def handle(self, *args, **options):
        quiz, created = Test.objects.get_or_create(
            slug="demo-orm", defaults={"title": "Практикум Django ORM"}
        )
        if not created:
            self.stdout.write("Тест demo-orm уже существует. Данные не изменены.")
            return
        user = User.objects.create(name="Демо ПР10")
        for task, answer in [
            ("Выборка по условию", "filter"),
            ("Сортировка", "order_by"),
            ("Подсчёт записей", "count"),
        ]:
            Question.objects.create(
                test=quiz, text=task, options=["filter", "order_by", "count"],
                correct_answer=answer,
            )
        start = timezone.make_aware(datetime(2026, 12, 1, 10))
        statuses = [Attempt.Status.COMPLETED] * 13 + [
            Attempt.Status.ACTIVE, Attempt.Status.CANCELLED,
        ]
        for i, status in enumerate(statuses):
            score = i % 4 if status == Attempt.Status.COMPLETED else 0
            Attempt.objects.create(
                test=quiz, user=user, date=start + timedelta(minutes=i * 5),
                status=status, correct=score, total=3,
                percent=round(score * 100 / 3, 2),
            )
        self.stdout.write("Создано 15 попыток.")
