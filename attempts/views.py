"""View-функции приложения attempts на Django ORM."""

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .forms import AttemptFilters, AttemptForm
from .models import Attempt


def attempts(request):
    """Список попыток с проверкой параметров поиска и сортировки."""
    params = request.GET.copy()
    if params.pop("hide_failed", []) == ["1"]:
        params.setdefault("success", "1")
    form = AttemptFilters(params)
    queryset = Attempt.objects.none()
    ordering = "-date"
    if form.is_valid():
        data = form.cleaned_data
        queryset = Attempt.objects.all()
        for field in ("user", "test", "status"):
            if value := data[field]:
                queryset = queryset.filter(**{field: value})
        if day := data["date"]:
            queryset = queryset.for_date(day)
        if query := data["q"]:
            queryset = queryset.filter(
                Q(user__name__icontains=query) | Q(test__title__icontains=query)
            )
        if data["success"] == "1":
            queryset = queryset.completed().filter(percent__gte=60)
        elif data["success"] == "0":
            queryset = queryset.completed().filter(percent__lt=60)
        ordering = form.SORT_OPTIONS[data["sort"] or "-date"][0]

    queryset = queryset.for_list().order_by(ordering, "pk")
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


@require_http_methods(["GET", "POST"])
def attempt_form(request, attempt_id=None):
    attempt = None
    if attempt_id is not None:
        attempt = get_object_or_404(Attempt, pk=attempt_id)
        if attempt.status != Attempt.Status.ACTIVE:
            return redirect("attempts:detail", attempt_id=attempt.pk)

    form = AttemptForm(
        request.POST if request.method == "POST" else None, instance=attempt
    )
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        return redirect("attempts:detail", attempt_id=saved.pk)
    return render(request, "attempts/attempt_form.html", {"form": form})


@require_POST
def attempt_cancel(request, attempt_id):
    attempt = get_object_or_404(Attempt, pk=attempt_id)
    attempt.cancel()
    return redirect("attempts:detail", attempt_id=attempt.pk)
