from datetime import timedelta

from django.utils import timezone

from attempts.forms import AttemptForm


def test_past_date(owner, quiz):
    yesterday = timezone.localdate() - timedelta(days=1)
    form = AttemptForm({"date": f"{yesterday}T15:00", "test": quiz.pk}, account=owner)
    assert not form.is_valid()
    assert "date" in form.errors


def test_same_day_and_cancellation(owner, other, attempt):
    data = {"date": f"{timezone.localdate()}T19:00", "test": attempt.test_id}
    conflict = AttemptForm(data, account=owner)
    assert not conflict.is_valid()
    assert conflict.non_field_errors()
    assert AttemptForm(data, account=owner, instance=attempt).is_valid()
    assert AttemptForm(data, account=other).is_valid()
    attempt.cancel()
    assert AttemptForm(data, account=owner).is_valid()
