from datetime import timedelta


from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from quizzes.models import Test as Quiz
from ..models import Attempt, User


class AttemptInlineTests(TestCase):
    def test_history_on_both_admin_pages(self):
        self.client.force_login(get_user_model().objects.create_superuser("admin"))
        quiz = Quiz.objects.create(title="История")
        user = User.objects.create(name="Ирина")
        attempt = Attempt.objects.create(
            test=quiz, user=user, date=timezone.now(), correct=1, total=2, percent=50,
        )
        link = reverse("admin:attempts_attempt_change", args=[attempt.pk])
        for obj in (user, quiz):
            with self.subTest(model=obj._meta.model_name):
                url = reverse(
                    f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change",
                    args=[obj.pk],
                )
                response = self.client.get(url)
                self.assertContains(response, link)
                self.assertNotContains(response, 'name="attempts-0-DELETE"')
                self.assertNotContains(response, 'name="attempts-0-percent"')


class AttemptViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        from io import StringIO

        call_command("demo_attempts", stdout=StringIO())
        cls.user = User.objects.get()
        cls.quiz = Quiz.objects.get()
        cls.day = "2026-12-01"

    def setUp(self):
        account = get_user_model().objects.create_user("demo")
        self.user.account = account
        self.user.save()
        self.client.force_login(account)

    def test_filters_and_pagination(self):
        filters = dict(user=self.user.pk, test=self.quiz.pk, date=self.day,
                       status="completed", sort="-percent", q="ORM")
        response = self.client.get("/attempts/", filters)
        self.assertContains(response, "sort=-percent")
        self.assertContains(response, "page=2")
        second = self.client.get("/attempts/", dict(filters, page=2))
        page = second.context["page_obj"]
        self.assertEqual(page.paginator.count, 13)
        self.assertEqual(len(page), 3)
        self.assertEqual(page[0]["percent"], 0)
        self.assertContains(second, "Неудовлетворительно")
        self.assertContains(response, "Демо ПР10")

    def test_filter_errors_and_empty_results(self):
        for args in ({"date": "bad"}, {"date": "2026-12-02"}, {"test": "xxx"}):
            response = self.client.get("/attempts/", args)
            self.assertEqual(response.context["page_obj"].paginator.count, 0)

    def test_invalid_query_parameters(self):
        for field, value in [
            ("sort", "password"), ("q", "x" * 101), ("date", "2026-02-31"),
            ("status", "unknown"), ("success", "oops"), ("test", "9" * 50),
            ("test", "9999"),
        ]:
            with self.subTest(field=field):
                r = self.client.get("/attempts/", {field: value})
                self.assertIn(field, r.context["filters"].errors)
                self.assertContains(r, "Исправьте ошибки")
                self.assertNotContains(r, "По выбранным условиям попыток нет.")

    def test_incompatible_filters(self):
        r = self.client.get("/attempts/", {"status": "cancelled", "success": "1"})
        self.assertContains(r, "Для фильтра по результату")
        self.assertContains(r, 'value="cancelled" selected')

    def test_result_filter_and_legacy_link(self):
        for params, count in [
            ({"success": "1"}, 6), ({"success": "0"}, 7), ({"hide_failed": "1"}, 6),
        ]:
            r = self.client.get("/attempts/", params)
            self.assertEqual(r.context["page_obj"].paginator.count, count)

    def test_availability(self):
        params = {"user": self.user.pk, "date": self.day}
        response = self.client.get("/quizzes/", params)
        self.assertNotContains(response, self.quiz.get_absolute_url())
        Attempt.objects.active().update(status=Attempt.Status.CANCELLED)
        response = self.client.get("/quizzes/", params)
        self.assertContains(response, self.quiz.get_absolute_url())

    def test_stats(self):
        r = self.client.get("/statistics/")
        self.assertEqual(r.context["attempts_stats"]["count"], 13)
        self.assertContains(r, "В процессе: 1")
        self.assertContains(r, "Отменена: 1")
        self.assertEqual(r.context["tests_stats"][0].attempts_count, 13)

    def test_links(self):
        url = self.quiz.get_absolute_url()
        self.quiz.title = "Новое имя"
        self.quiz.save()
        self.assertEqual(self.quiz.get_absolute_url(), url)
        self.assertContains(self.client.get(url), "Новое имя")
        self.assertContains(self.client.get(f"/quizzes/{self.quiz.pk}/"), "Новое имя")
        for path in ("/quizzes/test/missing/", "/attempts/99999/"):
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_generated_field(self):
        obj = Attempt.objects.completed().first()
        obj.correct = 2
        obj.save()
        obj.refresh_from_db()
        self.assertEqual(obj.incorrect, 1)

    def test_query_counts(self):
        obj = Attempt.objects.active().get()
        with self.assertNumQueries(4):
            self.assertContains(self.client.get(f"/attempts/{obj.pk}/"), "В процессе")
        with self.assertNumQueries(6):
            self.assertContains(self.client.get("/attempts/"), "Отменена")


class AdminQuestionTests(TestCase):
    def test_create_question_inline(self):
        self.client.force_login(get_user_model().objects.create_superuser("staff"))
        quiz = Quiz.objects.create(title="Django")
        response = self.client.post(
            reverse("admin:quizzes_test_change", args=[quiz.pk]),
            {
                "title": quiz.title,
                "questions-TOTAL_FORMS": "1",
                "questions-INITIAL_FORMS": "0",
                "questions-0-text": "Django написан на Python?",
                "questions-0-options": '["Да", "Нет"]',
                "questions-0-correct_answer": "Да",
                "attempts-TOTAL_FORMS": "0",
                "attempts-INITIAL_FORMS": "0",
                "_save": "Сохранить",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(quiz.questions.get().options, ["Да", "Нет"])


class AttemptFormTests(TestCase):
    def setUp(self):
        self.account = get_user_model().objects.create_user("maria")
        self.client.force_login(self.account)
        self.user = User.objects.create(name="Мария", account=self.account)
        self.quiz = Quiz.objects.create(title="Математика")
        self.quiz.questions.create(text="2 + 2", options=["3", "4"], correct_answer="4")
        self.today = timezone.localdate()
        self.data = {
            "user": self.user.pk, "test": self.quiz.pk, "date": f"{self.today}T10:00",
        }
        self.create = reverse("attempts:create")

    def create_attempt(self):
        response = self.client.post(self.create, self.data)
        attempt = Attempt.objects.get()
        self.assertRedirects(response, reverse("attempts:detail", args=[attempt.pk]))
        return attempt

    def test_create_and_edit(self):
        self.assertContains(self.client.get(self.create), "Новая попытка")
        self.data.update(status="completed", correct=99, percent=100)
        obj = self.create_attempt()
        self.assertEqual(obj.status, Attempt.Status.ACTIVE)
        self.assertEqual((obj.total, obj.correct, obj.percent), (1, 0, 0))
        edit = reverse("attempts:edit", args=[obj.pk])
        self.assertContains(self.client.get(edit), self.data["date"])
        self.assertEqual(self.client.post(edit, self.data).status_code, 302)
        self.data["date"] = f"{self.today}T11:00"
        self.assertEqual(self.client.post(edit, self.data).status_code, 302)
        obj.refresh_from_db()
        self.assertEqual(timezone.localtime(obj.date).hour, 11)

    def test_invalid_dates(self):
        for value in ("", "bad", f"{self.today - timedelta(days=1)}T12:00"):
            r = self.client.post(self.create, dict(self.data, date=value))
            self.assertIn("date", r.context["form"].errors)
            self.assertFalse(Attempt.objects.exists())

    def test_conflicts_and_cancellation(self):
        obj = self.create_attempt()
        data = dict(self.data, date=f"{self.today}T19:00")
        self.assertContains(self.client.post(self.create, data), "активная попытка")
        tomorrow = self.today + timedelta(days=1)
        self.client.post(self.create, dict(data, date=f"{tomorrow}T10:00"))
        second = Attempt.objects.exclude(pk=obj.pk).get()
        edit = reverse("attempts:edit", args=[second.pk])
        self.assertContains(self.client.post(edit, data), "активная попытка")
        second.refresh_from_db()
        self.assertEqual(timezone.localdate(second.date), tomorrow)
        cancel = reverse("attempts:cancel", args=[obj.pk])
        self.assertEqual(self.client.get(cancel).status_code, 405)
        self.assertEqual(self.client.post(cancel).status_code, 302)
        self.assertEqual(self.client.post(edit, data).status_code, 302)
        self.assertEqual(Attempt.objects.cancelled().get().pk, obj.pk)
        self.assertEqual(Attempt.objects.active().get().user, self.user)

    def test_history_and_missing_records(self):
        obj = self.create_attempt()
        for status in (Attempt.Status.COMPLETED, Attempt.Status.CANCELLED):
            obj.status = status
            obj.save()
            for action in ("edit", "cancel"):
                url = reverse(f"attempts:{action}", args=[obj.pk])
                self.client.post(url, self.data)
                obj.refresh_from_db()
                self.assertEqual(obj.status, status)
        for action in ("edit", "cancel"):
            url = reverse(f"attempts:{action}", args=[9999])
            self.assertEqual(self.client.post(url).status_code, 404)

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.account)
        obj = self.create_attempt()
        for path in (self.create, f"/attempts/{obj.pk}/edit/",
                     f"/attempts/{obj.pk}/cancel/"):
            self.assertEqual(client.post(path, self.data).status_code, 403)
        detail = reverse("attempts:detail", args=[obj.pk])
        self.assertContains(client.get(detail), "csrfmiddlewaretoken")
        token = client.cookies["csrftoken"].value
        r = client.post(f"{detail}cancel/", {"csrfmiddlewaretoken": token})
        self.assertRedirects(r, detail)
        self.assertTrue(Attempt.objects.cancelled().exists())


class ClassViewTests(TestCase):
    def setUp(self):
        self.account = get_user_model().objects.create_user("student")
        self.client.force_login(self.account)

    def test_titles_and_empty_page(self):
        for url, title in [
            ("/", "Главная"), ("/attempts/", "Попытки"),
            ("/attempts/create/", "Новая попытка"),
        ]:
            response = self.client.get(url)
            self.assertEqual(response.context["title"], title)
            self.assertContains(response, f"<title>{title} — Конструктор тестов")
        self.assertEqual(self.client.get("/attempts/?page=2").status_code, 404)

    def test_pagination_links(self):
        from django.core.management import call_command
        from io import StringIO

        call_command("demo_attempts", stdout=StringIO())
        User.objects.update(account=self.account)
        r = self.client.get("/attempts/?status=completed&sort=date")
        self.assertContains(r, "status=completed&amp;sort=date&amp;page=2")
        self.assertEqual(r.context["paginator"].count, 13)


class OwnershipTests(TestCase):
    def test_private_attempts(self):
        owner = get_user_model().objects.create_user("owner")
        other = get_user_model().objects.create_user("other")
        quiz = Quiz.objects.create(title="Закрытый результат")
        profile = User.objects.create(name="Другой", account=other)
        self.assertRedirects(self.client.get("/attempts/"),
                             "/accounts/login/?next=/attempts/")
        self.client.force_login(owner)
        data = dict(user=profile.pk, test=quiz.pk, date=f"{timezone.localdate()}T12:00")
        self.client.post("/attempts/create/", data)
        obj = Attempt.objects.get()
        self.assertEqual(obj.user.account, owner)
        self.client.force_login(other)
        self.assertEqual(self.client.get("/attempts/").context["paginator"].count, 0)
        path = f"/attempts/{obj.pk}/"
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.post(path + "edit/", data).status_code, 404)
        self.assertEqual(self.client.post(path + "cancel/").status_code, 404)
        self.assertTrue(Attempt.objects.active().exists())
