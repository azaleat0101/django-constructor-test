from datetime import timedelta

import pytest
from django.db.models import ProtectedError
from django.utils import timezone

from attempts.models import Attempt


def test_relations_and_managers(attempt, owner, other, quiz):
    assert attempt.test == quiz
    assert attempt.user.account == owner
    assert owner.display_name in str(attempt)
    assert quiz.title in str(attempt)
    day = timezone.localdate(attempt.date)
    assert Attempt.objects.active().owned_by(owner).for_date(day).get() == attempt
    assert not Attempt.objects.owned_by(other).exists()
    assert not Attempt.objects.for_date(day + timedelta(days=1)).exists()
    attempt.cancel()
    assert Attempt.objects.cancelled().get() == attempt
    assert not Attempt.objects.completed().exists()
    assert not Attempt.objects.active().exists()
    with pytest.raises(ProtectedError):
        quiz.delete()


@pytest.mark.parametrize("score, grade", [
    (59, "Неудовлетворительно"), (60, "Удовлетворительно"),
    (75, "Хорошо"), (90, "Отлично"),
])
def test_grade(score, grade):
    assert Attempt.grade_for(score) == grade
