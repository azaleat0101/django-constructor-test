from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from ..models import Test as Quiz


def cover(name="cover.png", fmt="PNG"):
    stream = BytesIO()
    Image.new("RGB", (8, 8), "blue").save(stream, fmt)
    return SimpleUploadedFile(name, stream.getvalue())


class QuizCoverTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(self.settings(MEDIA_ROOT=folder.name))
        self.client.force_login(get_user_model().objects.create_superuser("editor"))
        self.create = reverse("quizzes:create")

    def test_upload_replace_and_clear(self):
        page = self.client.get(self.create)
        self.assertContains(page, 'enctype="multipart/form-data"')
        r = self.client.post(self.create, {"title": "Тест", "cover": cover()})
        quiz = Quiz.objects.get()
        self.assertRedirects(r, quiz.get_absolute_url())
        self.assertTrue(quiz.cover.storage.exists(quiz.cover.name))
        self.assertTrue(quiz.cover.url.startswith("/media/quizzes/"))
        self.assertContains(self.client.get("/quizzes/"), quiz.cover.url)
        self.assertContains(self.client.get(quiz.get_absolute_url()), quiz.cover.url)
        edit = reverse("quizzes:edit", args=[quiz.slug])
        old = quiz.cover.name
        self.client.post(edit, {"title": "Новый", "cover": cover("new.jpg", "JPEG")})
        quiz.refresh_from_db()
        self.assertNotEqual(quiz.cover.name, old)
        self.assertContains(self.client.get(quiz.get_absolute_url()), quiz.cover.url)
        self.client.post(edit, {"title": "Новый", "cover-clear": "on"})
        quiz.refresh_from_db()
        self.assertFalse(quiz.cover)

    def test_optional_cover(self):
        self.client.post(self.create, {"title": "Без фото"})
        quiz = Quiz.objects.get()
        detail = self.client.get(quiz.get_absolute_url())
        self.assertContains(detail, "Обложка не загружена")
        missing = self.client.get("/quizzes/test/missing/edit/")
        self.assertEqual(missing.status_code, 404)

    def test_invalid_cover_preserves_quiz(self):
        quiz = Quiz.objects.create(title="Тест", cover=cover())
        original = quiz.cover.name
        edit = reverse("quizzes:edit", args=[quiz.slug])
        for upload in [
            cover("wrong.jpg"), SimpleUploadedFile("fake.png", b"not an image"),
            SimpleUploadedFile("big.png", b"x" * (5 * 1024 * 1024 + 1)),
        ]:
            response = self.client.post(edit, {"title": "Изменён", "cover": upload})
            self.assertIn("cover", response.context["form"].errors)
            quiz.refresh_from_db()
            self.assertEqual(quiz.cover.name, original)
            self.assertEqual(quiz.title, "Тест")

    def test_admin_upload_and_replace(self):
        self.client.force_login(get_user_model().objects.create_superuser("staff"))
        quiz = Quiz.objects.create(title="Тест")
        url = reverse("admin:quizzes_test_change", args=[quiz.pk])
        for name in ("first.png", "second.png"):
            r = self.client.post(url, {
                "title": quiz.title, "cover": cover(name), "_save": "Сохранить",
                "questions-TOTAL_FORMS": "0", "questions-INITIAL_FORMS": "0",
                "attempts-TOTAL_FORMS": "0", "attempts-INITIAL_FORMS": "0",
            })
            self.assertEqual(r.status_code, 302)
            quiz.refresh_from_db()
            self.assertTrue(quiz.cover.name.endswith(name))
            detail = self.client.get(quiz.get_absolute_url())
            self.assertContains(detail, quiz.cover.url)

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        r = client.post(self.create, {"title": "Тест", "cover": cover()})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Quiz.objects.exists())
