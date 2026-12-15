"""View-функции приложения quizzes на Django ORM."""

import re
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from attempts.forms import ParticipantDateForm
from attempts.models import Attempt
from .forms import QuizForm
from .models import Test


SORT_OPTIONS = {
    "title": "title",
    "-title": "-title",
    "questions": "question_count",
    "-questions": "-question_count",
}


def quizzes(request):
    """Список тестов: поиск, фильтр по числу вопросов, сортировка."""
    query = request.GET.get("q", "").strip()
    min_questions = request.GET.get("min_q", "").strip()
    sort = request.GET.get("sort", "title")

    queryset = Test.objects.annotate(question_count=Count("questions"))

    form = ParticipantDateForm(request.GET or None)
    if request.user.is_authenticated and form.is_valid() and form.cleaned_data["date"]:
        started = Attempt.objects.active().for_date(form.cleaned_data["date"])
        started = started.owned_by(request.user)
        queryset = queryset.exclude(pk__in=started.values("test_id"))

    if query:
        queryset = queryset.filter(title__iregex=re.escape(query))

    if min_questions:
        try:
            queryset = queryset.filter(question_count__gte=int(min_questions))
        except ValueError:
            min_questions = ""

    queryset = queryset.order_by(SORT_OPTIONS.get(sort, "title"))

    return render(
        request,
        "quizzes/quiz_list.html",
        {
            "tests": queryset,
            "availability": form,
            "query": query,
            "min_questions": min_questions,
            "sort": sort,
        },
    )


def quiz_detail(request, test_id=None, slug=None):
    """Страница теста с вопросами. 404 при отсутствии."""
    lookup = {"slug": slug} if slug else {"pk": test_id}
    test = get_object_or_404(Test.objects.prefetch_related("questions"), **lookup)
    questions = test.questions.all()
    return render(
        request,
        "quizzes/quiz_detail.html",
        {"test": test, "questions": questions},
    )


@login_required
@require_http_methods(["GET", "POST"])
def quiz_form(request, slug=None):
    permission = "quizzes.change_test" if slug else "quizzes.add_test"
    if not request.user.has_perm(permission):
        raise PermissionDenied
    quiz = get_object_or_404(Test, slug=slug) if slug else None
    form = QuizForm(instance=quiz)
    if request.method == "POST":
        form = QuizForm(request.POST, request.FILES, instance=quiz)
        if form.is_valid():
            return redirect(form.save())
    return render(request, "quizzes/quiz_form.html", {"form": form})
