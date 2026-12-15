"""View-функции приложения attempts на Django ORM."""

import re
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from constructor.utils import DataMixin
from .forms import AttemptFilters, AttemptForm
from .models import Attempt, User


class AttemptListView(LoginRequiredMixin, DataMixin, ListView):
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
            queryset = Attempt.objects.owned_by(self.request.user)
            for field in ("test", "status"):
                if value := data[field]:
                    queryset = queryset.filter(**{field: value})
            if day := data["date"]:
                queryset = queryset.for_date(day)
            if query := data["q"]:
                queryset = queryset.filter(test__title__iregex=re.escape(query))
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


class OwnerMixin(LoginRequiredMixin):
    def get_queryset(self):
        return super().get_queryset().owned_by(self.request.user)


class AttemptDetailView(OwnerMixin, DataMixin, DetailView):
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

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["account"] = self.request.user
        return kwargs

    def get_success_url(self):
        return reverse("attempts:detail", args=[self.object.pk])


class AttemptCreateView(LoginRequiredMixin, AttemptFormMixin, CreateView):
    title_page = "Новая попытка"

    def form_valid(self, form):
        account = self.request.user
        form.instance.user, _ = User.objects.get_or_create(
            account=account, defaults={"name": account.display_name},
        )
        return super().form_valid(form)


class ActiveAttemptMixin:
    def dispatch(self, request, *args, **kwargs):
        self.attempt = super().get_object()
        if self.attempt.status != Attempt.Status.ACTIVE:
            return redirect("attempts:detail", attempt_id=self.attempt.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_object(self, queryset=None):
        return self.attempt


class AttemptUpdateView(OwnerMixin, ActiveAttemptMixin, AttemptFormMixin, UpdateView):
    title_page = "Редактирование попытки"
    pk_url_kwarg = "attempt_id"


@login_required
@require_POST
def attempt_cancel(request, attempt_id):
    attempt = get_object_or_404(Attempt.objects.owned_by(request.user), pk=attempt_id)
    attempt.cancel()
    return redirect("attempts:detail", attempt_id=attempt.pk)
