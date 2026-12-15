"""View-функции приложения attempts на Django ORM."""

from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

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


class AttemptDetailView(DataMixin, DetailView):
    queryset = Attempt.objects.select_related("user", "test")
    pk_url_kwarg = "attempt_id"
    context_object_name = "attempt"
    template_name = "attempts/attempt_detail.html"

    def get_mixin_context(self, **context):
        self.title_page = f"Попытка №{self.object.pk}"
        return super().get_mixin_context(**context)


class AttemptFormMixin(DataMixin):
    model = Attempt
    form_class = AttemptForm
    template_name = "attempts/attempt_form.html"
    http_method_names = ["get", "post", "head", "options"]

    def get_success_url(self):
        return reverse("attempts:detail", args=[self.object.pk])


class AttemptCreateView(AttemptFormMixin, CreateView):
    title_page = "Новая попытка"


class AttemptUpdateView(AttemptFormMixin, UpdateView):
    title_page = "Редактирование попытки"
    pk_url_kwarg = "attempt_id"

    def dispatch(self, request, *args, **kwargs):
        self.attempt = super().get_object()
        if self.attempt.status != Attempt.Status.ACTIVE:
            return redirect("attempts:detail", attempt_id=self.attempt.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_object(self, queryset=None):
        return self.attempt


@require_POST
def attempt_cancel(request, attempt_id):
    attempt = get_object_or_404(Attempt, pk=attempt_id)
    attempt.cancel()
    return redirect("attempts:detail", attempt_id=attempt.pk)
