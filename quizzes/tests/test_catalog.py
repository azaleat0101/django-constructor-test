import pytest
from django.urls import reverse


def test_detail_and_relations(client, quiz):
    response = client.get(quiz.get_absolute_url())
    assert response.context["test"] == quiz
    assert response.context["questions"].get().test == quiz
    assert str(quiz) == quiz.title
    assert client.get("/quizzes/test/not-a-test/").status_code == 404


@pytest.mark.parametrize("limit", ["2", "9" * 30])
def test_question_count_limit(client, quiz, limit):
    response = client.get(reverse("quizzes:list"), {"min_q": limit})
    assert response.status_code == 200
    assert not response.context["tests"]


def test_title_search(client, quiz):
    response = client.get(reverse("quizzes:list"), {"q": "основы"})
    assert list(response.context["tests"]) == [quiz]


def test_search_treats_pattern_as_text(client, quiz):
    response = client.get(reverse("quizzes:list"), {"q": ".*"})
    assert not response.context["tests"]
