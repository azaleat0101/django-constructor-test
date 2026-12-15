from attempts.models import Attempt
from quizzes.models import Test


def site_info(request):
    return {
        "site_name": "Конструктор тестов",
        "tests_count": Test.objects.count,
        "attempt_status": Attempt.Status,
    }
