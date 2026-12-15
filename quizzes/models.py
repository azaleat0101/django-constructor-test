"""Модели приложения quizzes: Test и Question."""

from uuid import uuid4

from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Test(models.Model):
    """Тест: набор вопросов с названием и описанием."""

    slug = models.SlugField(max_length=100, unique=True, editable=False)
    cover = models.ImageField(
        "Обложка", upload_to="quizzes/", blank=True,
        help_text="JPEG, PNG или WebP до 5 МБ и 16 мегапикселей.",
    )

    def save(self, *args, **kwargs):
        if not self.slug:
            prefix = slugify(self.title)[:60] or "test"
            self.slug = f"{prefix}-{uuid4().hex[:12]}"
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("quizzes:detail", kwargs={"slug": self.slug})

    title = models.CharField(
        max_length=200,
        verbose_name="Название теста",
    )
    description = models.TextField(
        blank=True,
        default="",
        verbose_name="Описание",
    )

    class Meta:
        ordering = ["title"]
        verbose_name = "Тест"
        verbose_name_plural = "Тесты"

    def __str__(self) -> str:
        return self.title


class Question(models.Model):
    """Вопрос теста с вариантами ответов и правильным вариантом."""

    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,       # вопросы не существуют без теста
        related_name="questions",
        verbose_name="Тест",
    )
    text = models.TextField(verbose_name="Текст вопроса")
    options = models.JSONField(
        default=list,
        verbose_name="Варианты ответов",
        help_text='Введите список в формате JSON, например ["Да", "Нет"].',
    )
    correct_answer = models.CharField(
        max_length=255,
        verbose_name="Правильный ответ",
    )

    class Meta:
        ordering = ["id"]
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"

    def __str__(self) -> str:
        return self.text[:60]
