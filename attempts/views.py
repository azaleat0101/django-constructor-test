"""View-функции приложения attempts на Django ORM."""

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .forms import AttemptFilters
from .models import Attempt


SORT_OPTIONS = {
    "-date": "-date",
    "date": "date",
    "-percent": "-percent",
    "percent": "percent",
    "user": "user__name",
    "-user": "-user__name",
    "test": "test__title",
    "-test": "-test__title",
}


def attempts(request):
    """Список попыток: поиск, фильтр, сортировка, пагинация."""
    query = request.GET.get("q", "").strip()
    success = request.GET.get("success") == "1"
    hide_failed = request.GET.get("hide_failed") == "1"
    sort = request.GET.get("sort", "-date")

    form = AttemptFilters(request.GET)
    queryset = Attempt.objects.all()
    if form.is_valid():
        for field in ("user", "test", "status"):
            if value := form.cleaned_data[field]:
                queryset = queryset.filter(**{field: value})
        if day := form.cleaned_data["date"]:
            queryset = queryset.for_date(day)
    else:
        queryset = queryset.none()

    if query:
        queryset = queryset.filter(
            Q(user__name__icontains=query) | Q(test__title__icontains=query)
        )
    if success:
        queryset = queryset.completed().filter(percent__gte=60)
    if hide_failed:
        queryset = queryset.completed().exclude(percent__lt=60)

    if sort not in SORT_OPTIONS:
        sort = "-date"
    queryset = queryset.for_list().order_by(SORT_OPTIONS[sort], "pk")

    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    for row in page_obj:
        row["status_label"] = Attempt.Status(row["status"]).label
        row["grade"] = Attempt.grade_for(row["percent"])

    return render(
        request,
        "attempts/attempt_list.html",
        {
            "filters": form,
            "page_obj": page_obj,
            "query": query,
            "success": success,
            "hide_failed": hide_failed,
            "sort": sort,
        },
    )


def attempt_detail(request, attempt_id):
    """Страница одной попытки. 404 при отсутствии."""
    attempt = get_object_or_404(
        Attempt.objects.select_related("user", "test"),
        pk=attempt_id,
    )
    return render(
        request,
        "attempts/attempt_detail.html",
        {"attempt": attempt},
    )
