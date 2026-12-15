"""Только для первого перехода с базы ПР13 с таблицей auth_user."""
from .settings import *  # noqa: F403,F401

AUTH_USER_MODEL = "auth.User"
