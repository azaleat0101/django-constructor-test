from django.contrib import admin
from .models import User, Attempt


class AttemptInline(admin.TabularInline):
    """История попыток в карточке пользователя или теста."""

    model = Attempt
    fields = ("user", "test", "date", "status", "correct", "total", "percent")
    readonly_fields = fields
    can_delete = False
    show_change_link = True
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "test")


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    inlines = (AttemptInline,)
    list_display = ("id", "name")
    list_display_links = ("name",)
    search_fields = ("name",)
    ordering = ("name",)
    list_per_page = 20


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "test", "date", "status", "percent", "grade_display")
    list_display_links = ("id",)
    search_fields = ("user__name", "test__title")
    list_filter = ("status", "date", "test", "user")
    ordering = ("-date",)
    list_per_page = 20
    date_hierarchy = "date"  # Навигация по датам над списком

    # Оптимизация: подтягиваем связанные объекты одним запросом
    list_select_related = ("user", "test")

    # Удобный поиск в выпадающих списках при редактировании
    autocomplete_fields = ("user", "test")

    @admin.display(description="Оценка")
    def grade_display(self, obj):
        return obj.grade if obj.status == Attempt.Status.COMPLETED else "—"
