import pytest
from django.urls import reverse
from django.utils import timezone

from attempts.models import Attempt


@pytest.mark.parametrize("route", ["list", "create", "detail", "edit", "cancel"])
def test_guest_redirect(client, attempt, route):
    args = [] if route in ("list", "create") else [attempt.pk]
    url = reverse(f"attempts:{route}", args=args)
    response = client.post(url) if route == "cancel" else client.get(url)
    assert response.url == f"{reverse('login')}?next={url}"


@pytest.mark.parametrize("route, method", [
    ("detail", "get"), ("edit", "get"), ("edit", "post"), ("cancel", "post"),
])
def test_other_account(client, attempt, other, route, method):
    client.force_login(other)
    url = reverse(f"attempts:{route}", args=[attempt.pk])
    assert getattr(client, method)(url).status_code == 404
    attempt.refresh_from_db()
    assert attempt.status == Attempt.Status.ACTIVE
    assert attempt.user.account != other


def test_only_own_records(client, attempt, other):
    client.force_login(other)
    data = {"test": attempt.test_id, "date": f"{timezone.localdate()}T15:00",
            "user": attempt.user_id}
    assert client.post(reverse("attempts:create"), data).status_code == 302
    new = Attempt.objects.owned_by(other).get()
    assert new.pk != attempt.pk
    response = client.get(reverse("attempts:list"), {"user": attempt.user_id})
    assert [row["id"] for row in response.context["attempts"]] == [new.pk]
