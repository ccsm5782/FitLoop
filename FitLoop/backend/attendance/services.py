"""출석과 연속 운동일(Streak). 운동 완료 API(workouts.services.complete_session)가 record_attendance를 부른다."""

from django.db.models import Min
from django.utils import timezone

from workouts.models import ExerciseLog, WorkoutDay, WorkoutPlan, WorkoutSession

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


def planned_dates(user, today):
    """오늘까지 운동하기로 한 날짜(오래된 순). 쉬는 날은 들어가지 않는다.

    플랜을 다시 만들면 이전 플랜은 보관(ARCHIVED)되고 날짜가 새 플랜과 겹친다.
    보관된 플랜의 날짜는 지금 플랜이 시작되기 전까지만 센다.
    """
    active_start = (
        WorkoutPlan.objects.filter(user=user, status=WorkoutPlan.Status.ACTIVE)
        .aggregate(start=Min("start_date"))["start"]
    )
    days = WorkoutDay.objects.filter(week__plan__user=user, scheduled_date__lte=today)
    if active_start:
        days = days.exclude(week__plan__status=WorkoutPlan.Status.ARCHIVED, scheduled_date__gte=active_start)
    return sorted(set(days.values_list("scheduled_date", flat=True)))


def _kept_dates(user, today):
    """[(운동하기로 한 날, 지켰는지)]. 그날 출석했거나, 그날 계획을 나중에라도 해서 출석했으면 지킨 것이다."""
    attendances = user.attendances.filter(date__lte=today)
    attended_dates = set(attendances.values_list("date", flat=True))
    attended_day_dates = set(
        attendances.filter(workout_day__isnull=False).values_list("workout_day__scheduled_date", flat=True)
    )
    dates = planned_dates(user, today)
    kept = [(day, day in attended_dates or day in attended_day_dates) for day in dates]
    # 오늘 운동을 아직 안 했으면 끊긴 것이 아니라 아직 안 한 것이다
    if kept and kept[-1] == (today, False):
        kept.pop()
    return kept


def current_streak(user, today=None):
    """운동하기로 한 날을 최근부터 거꾸로 세어 연속으로 지킨 횟수. 쉬는 날은 건너뛴다 (S-11).

    월·수·금 플랜을 모두 지켰으면 3일 연속이다. 운동하기로 한 날을 빠뜨리면 거기서 끊긴다.
    """
    today = today or timezone.localdate()
    streak = 0
    for _, kept in reversed(_kept_dates(user, today)):
        if not kept:
            break
        streak += 1
    return streak


def best_streak(user, today=None):
    """지금까지 운동하기로 한 날을 가장 길게 연속으로 지킨 횟수 (대시보드용)."""
    best = run = 0
    for _, kept in _kept_dates(user, today or timezone.localdate()):
        run = run + 1 if kept else 0
        best = max(best, run)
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
