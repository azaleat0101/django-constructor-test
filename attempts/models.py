"""Модели приложения attempts: User и Attempt."""

from django.conf import settings
from django.db import models

from quizzes.models import Test


class User(models.Model):
    """Пользователь, проходящий тесты."""

    account = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="participant", verbose_name="Учётная запись",
    )
    name = models.CharField(
        max_length=150,
        verbose_name="Имя пользователя",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self) -> str:
        return self.name


class AttemptQuerySet(models.QuerySet):
    def owned_by(self, account):
        if not account.is_authenticated:
            return self.none()
        return self.filter(user__account=account)

    def active(self):
        return self.filter(status=Attempt.Status.ACTIVE)

    def cancelled(self):
        return self.filter(status=Attempt.Status.CANCELLED)

    def completed(self):
        return self.filter(status=Attempt.Status.COMPLETED)

    def for_date(self, day):
        return self.filter(date__date=day)

    def for_list(self):
        return self.annotate(
            user_name=models.F("user__name"),
            test_title=models.F("test__title"),
        ).values("id", "date", "user_name", "test_title", "percent", "status")


class Attempt(models.Model):
    """Попытка прохождения теста пользователем."""

    class Status(models.TextChoices):
        ACTIVE = "active", "В процессе"
        COMPLETED = "completed", "Завершена"
        CANCELLED = "cancelled", "Отменена"

    objects = AttemptQuerySet.as_manager()
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.COMPLETED,
        verbose_name="Статус",
    )
    incorrect = models.GeneratedField(
        expression=models.F("total") - models.F("correct"),
        output_field=models.IntegerField(),
        db_persist=True,
        verbose_name="Ошибок",
    )

    test = models.ForeignKey(
        Test,
        on_delete=models.PROTECT,        # сохраняем историю попыток
        related_name="attempts",
        verbose_name="Тест",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,        # сохраняем историю попыток
        related_name="attempts",
        verbose_name="Пользователь",
    )
    date = models.DateTimeField(verbose_name="Дата попытки")
    correct = models.PositiveIntegerField(verbose_name="Правильных ответов")
    total = models.PositiveIntegerField(verbose_name="Всего вопросов")
    percent = models.FloatField(verbose_name="Процент")

    class Meta:
        ordering = ["-date", "pk"]
        permissions = [("view_leaderboard", "Просмотр статистики участников")]
        verbose_name = "Попытка"
        verbose_name_plural = "Попытки"

    def __str__(self) -> str:
        return f"Попытка #{self.pk} — {self.user.name} — {self.test.title}"

    def cancel(self):
        """Отменить активную попытку, сохранив её в истории."""
        if self.status == self.Status.ACTIVE:
            updated = Attempt.objects.active().filter(pk=self.pk).update(
                status=self.Status.CANCELLED
            )
            if updated:
                self.status = self.Status.CANCELLED

    @property
    def grade(self) -> str:
        """Текстовая оценка по проценту."""
        return self.grade_for(self.percent)

    @staticmethod
    def grade_for(percent):
        if percent >= 90:
            return "Отлично"
        if percent >= 75:
            return "Хорошо"
        if percent >= 60:
            return "Удовлетворительно"
        return "Неудовлетворительно"
