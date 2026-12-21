"""대시보드 집계 (명세서 15절). API를 거치지 않고 운동 기록·체성분 모델을 직접 읽는다."""

from collections import defaultdict
from datetime import timedelta

from django.db.models import Prefetch
from django.utils import timezone

from attendance.services import best_streak, current_streak
from bodymetrics.models import BodyComposition
from workouts.models import ExerciseLog, PlannedExercise, WorkoutDay, WorkoutPlan, WorkoutSession
from workouts.selectors import is_hold

PERIODS = {"7d": 7, "30d": 30, "90d": 90}
ONE_RM_EXERCISES = 3
BODY_FIELDS = ("weight_kg", "skeletal_muscle_mass_kg", "body_fat_mass_kg", "body_fat_percentage", "bmi")


def epley(weight, reps):
    """예상 1RM = 중량 × (1 + 횟수 / 30)."""
    return weight * (1 + reps / 30)


def _round(value):
    return None if value is None else round(float(value), 1)


def _sessions(user, start, end):
    """기간 안에 완료한 운동 (완료 시각의 한국 날짜 기준)."""
    return (
        WorkoutSession.objects.filter(
            user=user, status=WorkoutSession.Status.COMPLETED,
            ended_at__date__gte=start, ended_at__date__lte=end,
        )
        .order_by("ended_at")
        .prefetch_related(Prefetch("exercise_logs", queryset=ExerciseLog.objects.select_related("exercise").prefetch_related("sets")))
    )


def _planned_days(user, start, end):
    """지금 플랜에서 start~end에 운동하기로 한 날."""
    return WorkoutDay.objects.filter(
        week__plan__user=user, week__plan__status=WorkoutPlan.Status.ACTIVE,
        scheduled_date__gte=start, scheduled_date__lte=end,
    )


def workout_metrics(sessions):
    """볼륨 추이, 종목별 예상 1RM 추이, 부위별 볼륨. 모두 완료한 세트만 센다."""
    volume_by_date = defaultdict(float)
    muscle_volume = defaultdict(float)
    one_rm = defaultdict(dict)  # exercise_id -> {날짜: 그날 최고 1RM}
    exercises = {}

    for session in sessions:
        day = timezone.localtime(session.ended_at).date()
        volume_by_date[day] += 0  # 볼륨이 0인 날(맨몸 운동만 한 날)도 표시한다
        for log in session.exercise_logs.all():
            sets = [item for item in log.sets.all() if item.completed]
            volume = sum(float(item.weight_kg) * item.reps for item in sets)
            volume_by_date[day] += volume
            muscles = log.exercise.primary_muscles or []
            for muscle in muscles:
                muscle_volume[muscle] += volume / len(muscles)
            # 플랭크처럼 버티는 운동은 reps가 초라서 1RM에서 뺀다
            if is_hold(log.exercise):
                continue
            best = max((epley(float(item.weight_kg), item.reps) for item in sets if item.weight_kg > 0 and item.reps > 0), default=None)
            if best is not None:
                exercises[log.exercise_id] = log.exercise
                one_rm[log.exercise_id][day] = max(best, one_rm[log.exercise_id].get(day, 0))

    # 기록한 날이 많은 종목부터 3개 (같으면 1RM이 큰 종목)
    top = sorted(one_rm, key=lambda pk: (-len(one_rm[pk]), -max(one_rm[pk].values())))[:ONE_RM_EXERCISES]
    return {
        "total_volume_kg": _round(sum(volume_by_date.values())),
        "volume_trend": [{"date": day.isoformat(), "volume_kg": _round(value)} for day, value in sorted(volume_by_date.items())],
        "one_rm": [
            {
                "exercise": {"id": pk, "name_en": exercises[pk].name_en, "name_ko": exercises[pk].name_ko or ""},
                "best_kg": _round(max(one_rm[pk].values())),
                "trend": [{"date": day.isoformat(), "one_rm_kg": _round(value)} for day, value in sorted(one_rm[pk].items())],
            }
            for pk in top
        ],
        "muscle_volume": [
            {"muscle": muscle, "volume_kg": _round(value)}
            for muscle, value in sorted(muscle_volume.items(), key=lambda item: -item[1]) if value > 0
        ],
    }


def completion_rate(user, start, today):
    """완료한 필수 종목 ÷ 계획한 필수 종목 × 100. 오늘 운동은 하기 전이면 빼고 센다."""
    days = _planned_days(user, start, today).exclude(scheduled_date=today, status__in=["PLANNED", "IN_PROGRESS"])
    required = set(
        PlannedExercise.objects.filter(workout_day__in=days, is_required=True).values_list("id", "exercise_id")
    )
    if not required:
        return None
    done = set(
        ExerciseLog.objects.filter(
            session__user=user, session__status=WorkoutSession.Status.COMPLETED,
            session__workout_day__in=days, sets__completed=True,
        ).values_list("planned_exercise_id", "exercise_id")
    )
    return round(len(required & done) / len(required) * 100)


def body_composition(user):
    """측정일 오름차순 기록, 마지막 측정값, 이전 측정 대비 증감."""
    rows = [
        {"measured_at": item.measured_at.isoformat(), **{field: _round(getattr(item, field)) for field in BODY_FIELDS}}
        for item in BodyComposition.objects.filter(user=user).order_by("measured_at", "id")
    ]
    latest = rows[-1] if rows else None
    change = None
    if len(rows) >= 2:
        previous = rows[-2]
        change = {
            field: None if latest[field] is None or previous[field] is None else round(latest[field] - previous[field], 1)
            for field in BODY_FIELDS
        }
    return {"history": rows, "latest": latest, "change": change}


def summary(user, period="30d"):
    today = timezone.localdate()
    start = today - timedelta(days=PERIODS[period] - 1)
    week_start = today - timedelta(days=today.weekday())  # 이번 주 월요일
    sessions = list(_sessions(user, start, today))

    return {
        "period": {"key": period, "start": start.isoformat(), "end": today.isoformat()},
        "streak": {"current": current_streak(user, today), "best": best_streak(user, today)},
        "this_week": {
            "completed_sessions": _sessions(user, week_start, today).count(),
            "planned_days": _planned_days(user, week_start, week_start + timedelta(days=6)).count(),
        },
        "completed_sessions": len(sessions),
        "completion_rate": completion_rate(user, start, today),
        **workout_metrics(sessions),
        "body_composition": body_composition(user),
    }
