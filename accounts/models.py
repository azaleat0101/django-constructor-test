from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    # Сохраняем исходные идентификаторы, пароли, группы и журнал админки.
    id = models.AutoField(primary_key=True)

    class Meta(AbstractUser.Meta):
        db_table = "auth_user"
        swappable = "AUTH_USER_MODEL"

    @property
    def display_name(self):
        return self.first_name or self.username
