"""View-функции главной страницы и статистики."""

from django.db.models import Avg, Count, Max, Min, Q
from django.shortcuts import render
from django.views.generic import TemplateView

from attempts.models import Attempt, User
from constructor.utils import DataMixin
from quizzes.models import Test


class HomeView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    title_page = "Главная"


def statistics(request):
    """Страница статистики по тестам, попыткам и пользователям."""
    totals = dict(
        Attempt.objects.values("status").annotate(n=Count("pk")).values_list(
            "status", "n"
        )
    )
    completed = Q(attempts__status=Attempt.Status.COMPLETED)
    attempts_stats = Attempt.objects.completed().aggregate(
        count=Count("id"),
        avg_percent=Avg("percent"),
        best=Max("percent"),
        worst=Min("percent"),
    )

    tests_stats = Test.objects.annotate(
        attempts_count=Count("attempts", filter=completed),
        avg_percent=Avg("attempts__percent", filter=completed),
    ).order_by("-attempts_count", "title")

    users_stats = User.objects.annotate(
        attempts_count=Count("attempts", filter=completed),
        avg_percent=Avg("attempts__percent", filter=completed),
    ).order_by("-attempts_count", "name")

    if not request.user.has_perm("attempts.view_leaderboard"):
        users_stats = users_stats.none()

    return render(
        request,
        "homepage/statistics.html",
        {
            "statuses": [
                (status.label, totals.get(status, 0)) for status in Attempt.Status
            ],
            "attempts_stats": attempts_stats,
            "tests_stats": tests_stats,
            "users_stats": users_stats,
        },
    )
