"""출석과 연속 운동일(Streak). 운동 완료 API(workouts.services.complete_session)가 record_attendance를 부른다."""

from datetime import timedelta

from django.utils import timezone

from workouts.models import ExerciseLog, WorkoutSession

from .models import Attendance


def required_exercises_done(user, workout_day):
    """그날의 필수 종목을 모두 했는지. 완료한 세트가 하나 이상 있어야 한 것으로 본다.

    운동을 교체해도 계획 id(planned_exercise_id)는 그대로라서, 운동 id(exercise_id)까지 같아야
    지금 계획된 운동을 한 것으로 센다. 교체 전 운동의 기록은 완료로 치지 않는다.
    """
    required = set(
        workout_day.planned_exercises.filter(is_required=True).values_list("id", "exercise_id")
    )
    done = set(
        ExerciseLog.objects.filter(
            session__user=user,
            session__workout_day=workout_day,
            session__status=WorkoutSession.Status.COMPLETED,
            sets__completed=True,
        ).values_list("planned_exercise_id", "exercise_id")
    )
    return required <= done


def current_streak(user, today=None):
    """오늘 출석했으면 오늘부터, 아니면 어제부터 거꾸로 이어진 날 수. 둘 다 아니면 0."""
    today = today or timezone.localdate()
    dates = set(user.attendances.filter(date__lte=today).values_list("date", flat=True))
    day = today if today in dates else today - timedelta(days=1)
    streak = 0
    while day in dates:
        streak += 1
        day -= timedelta(days=1)
    return streak


def best_streak(user):
    """지금까지 가장 길게 이어진 연속 운동일 (대시보드용)."""
    best = run = 0
    previous = None
    for day in user.attendances.order_by("date").values_list("date", flat=True):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return best


def record_attendance(user, workout_day):
    """필수 운동을 모두 했으면 오늘 출석을 만든다. 같은 날 두 번 완료해도 한 건만 남는다.

    반환값은 운동 완료 응답의 attendance에 그대로 들어간다 (docs/api-samples/workouts/session_complete.json).
    created는 이번 완료로 출석이 새로 생겼는지다. 필수 운동을 다 하지 않았거나 오늘 이미 출석했으면 false.
    """
    today = timezone.localdate()
    created = False
    if required_exercises_done(user, workout_day):
        _, created = Attendance.objects.get_or_create(
            user=user, date=today, defaults={"workout_day": workout_day}
        )
    return {"date": today.isoformat(), "created": created, "current_streak": current_streak(user, today)}
