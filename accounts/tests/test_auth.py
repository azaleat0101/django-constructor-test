import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse


def test_user_and_password(owner):
    assert isinstance(owner, get_user_model())
    assert owner.password != "Exam-3742!"
    assert owner.check_password("Exam-3742!")
    assert not owner.check_password("wrong")


@pytest.mark.django_db
def test_registration_and_login(client):
    credentials = {"username": "olga", "password": "Start-4872!"}
    registration = dict(username="olga", email="olga@example.test", first_name="Оля",
                        password1=credentials["password"], password2="wrong")
    url = reverse("register")
    assert "password2" in client.post(url, registration).context["form"].errors
    registration["password2"] = credentials["password"]
    assert client.post(url, registration).url == reverse("registered")
    assert client.post(reverse("login"), credentials).status_code == 302
    assert "_auth_user_id" in client.session
    assert client.get(reverse("logout")).status_code == 405
    client.post(reverse("logout"))
    assert "_auth_user_id" not in client.session


def test_profile(signed_in, owner, attempt):
    data = {"username": "oleg", "email": "new@example.test", "first_name": "Аня"}
    assert signed_in.post(reverse("profile"), data).status_code == 302
    owner.refresh_from_db()
    attempt.user.refresh_from_db()
    assert owner.username == "anna"
    assert owner.email == data["email"]
    assert attempt.user.name == owner.display_name == "Аня"


def test_group_permissions(signed_in, owner, attempt):
    url = reverse("quizzes:create")
    assert signed_in.get(url).status_code == 403
    call_command("setup_reviewers", owner.username)
    assert signed_in.get(url).status_code == 200
    assert signed_in.get(reverse("homepage:statistics")).context["users_stats"].exists()
    owner.groups.clear()
    assert signed_in.get(url).status_code == 403


def test_password_change(signed_in, owner):
    new = "Next-Password471!"
    r = signed_in.post(reverse("password_change"), {
        "old_password": "Exam-3742!", "new_password1": new, "new_password2": new,
    })
    assert r.url == reverse("password_change_done")
    owner.refresh_from_db()
    assert owner.check_password(new)
    assert signed_in.get(reverse("profile")).status_code == 200
