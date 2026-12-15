from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Назначить группе право просмотра сводки по участникам"

    def add_arguments(self, parser):
        parser.add_argument("username")

    @transaction.atomic
    def handle(self, *args, **options):
        account = get_user_model().objects.filter(username=options["username"]).first()
        if not account:
            raise CommandError("Укажите логин существующего пользователя.")
        group, _ = Group.objects.get_or_create(name="Преподаватели")
        group.permissions.add(Permission.objects.get(
            content_type__app_label="attempts", codename="view_leaderboard",
        ))
        group.permissions.add(*Permission.objects.filter(
            content_type__app_label="quizzes", codename__in=["add_test", "change_test"],
        ))
        account.groups.add(group)
        self.stdout.write(f"{account.username} — {group.name}")
