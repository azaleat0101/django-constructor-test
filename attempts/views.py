"""View-функции приложения attempts на Django ORM."""

from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from django.views.generic import ListView

from constructor.utils import DataMixin
from .forms import AttemptFilters, AttemptForm
from .models import Attempt


class AttemptListView(DataMixin, ListView):
    template_name = "attempts/attempt_list.html"
    title_page = "Попытки"
    allow_empty = True
    context_object_name = "attempts"

    def get_queryset(self):
        params = self.request.GET.copy()
        if params.pop("hide_failed", []) == ["1"]:
            params.setdefault("success", "1")
        self.filters = form = AttemptFilters(params)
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
        return queryset.for_list().order_by(ordering, "pk")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filters"] = self.filters
        for row in context["attempts"]:
            row["status_label"] = Attempt.Status(row["status"]).label
            row["grade"] = Attempt.grade_for(row["percent"])
        return context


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
