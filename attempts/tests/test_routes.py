from django.urls import reverse


def test_owner_detail(signed_in, attempt):
    url = reverse("attempts:detail", args=[attempt.pk])
    response = signed_in.get(url)
    assert response.status_code == 200
    assert response.context["attempt"] == attempt
    assert "attempts/attempt_detail.html" in [t.name for t in response.templates]
    assert signed_in.get("/attempts/99999/").status_code == 404


def test_filtered_list(signed_in, attempt):
    response = signed_in.get(reverse("attempts:list"), {"q": "основы"})
    rows = response.context["attempts"]
    assert [row["id"] for row in rows] == [attempt.pk]
    assert response.context["paginator"].count == 1
