class DataMixin:
    """Общие параметры страниц конструктора."""

    title_page = ""
    paginate_by = 10
    extra_context = None

    def get_mixin_context(self, **context):
        context["title"] = self.title_page
        return context

    def get_context_data(self, **kwargs):
        return self.get_mixin_context(**super().get_context_data(**kwargs))
