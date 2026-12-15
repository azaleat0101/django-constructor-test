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

    def test_profile_and_password_reset(self):
        from django.core import mail

        account = get_user_model().objects.create_user("anna", password="Initial-197!")
        self.client.force_login(account)
        response = self.client.post("/accounts/profile/", {
            "first_name": "Анна", "email": "anna@example.org", "username": "other",
        })
        self.assertRedirects(response, "/accounts/profile/")
        account.refresh_from_db()
        self.assertEqual(account.username, "anna")
        self.assertEqual(account.email, "anna@example.org")
        self.client.logout()
        self.client.post("/accounts/password/reset/", {"email": account.email})
        link = mail.outbox[0].body.splitlines()[2]
        response = self.client.get(link, follow=True)
        self.assertTrue(response.context["validlink"])
        path = response.redirect_chain[-1][0]
        password = "New-password-193!"
        self.client.post(path, {"new_password1": password, "new_password2": password})
        account.refresh_from_db()
        self.assertTrue(account.check_password(password))
        self.assertFalse(self.client.get(link).context["validlink"])
