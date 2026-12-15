import pytest
from django.urls import reverse


@pytest.mark.django_db
@pytest.mark.parametrize("route", ["homepage:index", "homepage:statistics",
                                   "quizzes:list", "login", "register"])
def test_public_pages(client, route):
    assert client.get(reverse(route)).status_code == 200


def test_statistics_exclude_active(client, attempt):
    response = client.get(reverse("homepage:statistics"))
    assert response.context["attempts_stats"]["count"] == 0
    assert not response.context["users_stats"]
