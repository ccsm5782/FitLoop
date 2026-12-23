"""대시보드 집계 (명세서 15절). API를 거치지 않고 운동 기록·체성분 모델을 직접 읽는다."""

from collections import defaultdict
from datetime import timedelta

from django.db.models import Min, Prefetch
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


def _session_volume(session):
    return sum(
        float(item.weight_kg) * item.reps for log in session.exercise_logs.all() for item in log.sets.all() if item.completed
    )


def _calendar_days(user, first, last):
    """first~last에 운동하기로 한 날. 출석(attendance.planned_dates)과 같은 규칙으로 플랜을 고른다.

    플랜을 다시 만들면 이전 플랜은 보관되고 날짜가 겹친다. 보관된 플랜의 날짜는 지금 플랜이 시작되기 전까지만 쓴다.
    """
    active_start = (
        WorkoutPlan.objects.filter(user=user, status=WorkoutPlan.Status.ACTIVE).aggregate(start=Min("start_date"))["start"]
    )
    days = WorkoutDay.objects.filter(week__plan__user=user, scheduled_date__gte=first, scheduled_date__lte=last)
    if active_start:
        days = days.exclude(week__plan__status=WorkoutPlan.Status.ARCHIVED, scheduled_date__gte=active_start)
    done = WorkoutSession.objects.filter(status=WorkoutSession.Status.COMPLETED).order_by("ended_at")
    planned = {}
    for day in days.order_by("scheduled_date", "id").prefetch_related(Prefetch("sessions", queryset=done, to_attr="done_sessions")):
        planned.setdefault(day.scheduled_date, day)  # 같은 날 계획이 둘이면 먼저 만든 것
    return planned


def calendar(user, month, today=None):
    """한 달 달력. 운동하기로 한 날과 운동을 완료한 날만 담는다 (쉬는 날은 빠진다).

    state는 하나만 고른다.
    - done: 그날 완료한 운동이 있다 (계획이 없던 날에 한 운동도 포함)
    - moved: 그날 계획을 다른 날에 했다 (done_on에 한 날)
    - planned: 오늘이거나 앞으로 할 계획
    - missed: 지난 계획인데 하지 않았다

    plan은 지금 플랜의 기간이다. 기록이 없는 날이 쉬는 날인지, 플랜이 없거나 끝난 날인지 화면이 구분한다.
    """
    today = today or timezone.localdate()
    first = month.replace(day=1)
    last = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    planned = _calendar_days(user, first, last)
    sessions = defaultdict(list)
    for session in _sessions(user, first, last).select_related("workout_day"):
        sessions[timezone.localtime(session.ended_at).date()].append(session)

    days = []
    for date in sorted(set(planned) | set(sessions)):
        day = planned.get(date)
        done_on = timezone.localtime(day.done_sessions[0].ended_at).date() if day and day.done_sessions else None
        if sessions[date]:
            state = "done"
        elif done_on:
            state = "moved"
        elif date >= today:
            state = "planned"
        else:
            state = "missed"
        days.append({
            "date": date.isoformat(),
            "state": state,
            "workout_day": day and {
                "id": day.id, "title": day.title, "status": day.status,
                "done_on": done_on and done_on.isoformat(),
            },
            "sessions": [
                {
                    "id": item.id, "workout_day_id": item.workout_day_id, "title": item.workout_day.title,
                    "volume_kg": _round(_session_volume(item)),
                }
                for item in sessions[date]
            ],
        })
    plan = WorkoutPlan.objects.filter(user=user, status=WorkoutPlan.Status.ACTIVE).values("start_date", "end_date").first()
    return {
        "month": first.strftime("%Y-%m"),
        "today": today.isoformat(),
        "days": days,
        "plan": plan and {"start_date": plan["start_date"].isoformat(), "end_date": plan["end_date"].isoformat()},
    }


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
