from django.contrib import admin
from django.db.models import Count
from attempts.admin import AttemptInline
from .forms import QuizForm
from .models import Test, Question


class QuestionInline(admin.TabularInline):
    """Встроенная форма для вопросов внутри теста."""
    model = Question
    extra = 1
    fields = ("text", "options", "correct_answer")


@admin.register(Test)
class TestAdmin(admin.ModelAdmin):
    form = QuizForm
    list_display = ("id", "title", "questions_count_display")
    list_display_links = ("title",)
    search_fields = ("title", "description")
    ordering = ("title",)
    list_per_page = 20
    inlines = (QuestionInline, AttemptInline)

    # Оптимизация: считаем количество вопросов одним запросом
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(_questions_count=Count("questions"))

    @admin.display(description="Кол-во вопросов", ordering="_questions_count")
    def questions_count_display(self, obj):
        return obj._questions_count


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "test", "text_preview", "correct_answer")
    list_display_links = ("id",)
    search_fields = ("text", "test__title")
    list_filter = ("test",)
    ordering = ("test", "id")
    list_select_related = ("test",)  # Оптимизация SQL

    @admin.display(description="Текст вопроса")
    def text_preview(self, obj):
        return obj.text[:50] + "..." if len(obj.text) > 50 else obj.text
