from django.contrib.auth import get_user_model
from django.test import TestCase


class RegistrationTests(TestCase):
    def test_register_and_login(self):
        data = dict(username="student", first_name="Анна", email="a@example.org",
                    password1="Good-pass-427!", password2="Good-pass-427!")
        self.assertRedirects(self.client.post("/accounts/register/", data),
                             "/accounts/registered/")
        account = get_user_model().objects.get()
        self.assertTrue(account.check_password(data["password1"]))
        ok = self.client.login(username=account.username, password=data["password1"])
        self.assertTrue(ok)
        self.assertContains(self.client.get("/"), "Анна")
        self.assertRedirects(self.client.post("/accounts/logout/"), "/")
        self.assertNotIn("_auth_user_id", self.client.session)
