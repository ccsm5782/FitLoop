"""workouts 앱에서 DB를 바꾸는 로직. 조회는 selectors.py에 둔다."""

import json
import logging
from datetime import timedelta

from django.apps import apps
from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from ai.client import GMSClient
from ai.exceptions import GMSValidationError
from ai.prompts import ROUTINE_RETRY_PROMPT, build_routine_messages
from ai.schemas import ROUTINE_RESPONSE_SCHEMA
from exercises.models import Exercise
from profiles.models import UserProfile

from .models import (
    ExerciseLog,
    ExercisePreference,
    PlannedExercise,
    PlanWeek,
    SetLog,
    WorkoutDay,
    WorkoutPlan,
    WorkoutSession,
)
from .selectors import (
    NEW_ROUTINE_MIN_RATINGS,
    body_summary,
    clean_weight,
    disliked_exercise_ids,
    get_current_plan,
    is_hold,
    normalize_muscles,
    normalize_pain_areas,
    select_candidates,
    worked_today,
)

logger = logging.getLogger(__name__)

WEEKS = 4
# 4주 전체를 한 번에 만들어서 일반 호출(GMS_TIMEOUT_SECONDS)보다 오래 걸린다
ROUTINE_TIMEOUT_SECONDS = 90
# 하루 운동 중 앞의 3개(핵심 운동)를 모두 해야 출석으로 인정한다
REQUIRED_EXERCISES_PER_DAY = 3
MAX_EXERCISES_PER_DAY = 10
# 놓친 운동을 늦게 하거나 다음 운동을 당겨서 할 수 있는 범위(일). 화면은 utils/schedule.js가 같은 값을 쓴다 (김유민)
# 2일이면 기본 요일 배치에서 주 4일까지는 놓친 운동을 모두 쉬는 날에 할 수 있다
MAX_SHIFT_DAYS = 2

# 주당 운동일 수별 요일 배치 (플랜 시작일 = 0). 쉬는 날이 고르게 들어가게 한다.
WEEKLY_OFFSETS = {
    1: [0],
    2: [0, 3],
    3: [0, 2, 4],
    4: [0, 1, 3, 4],
    5: [0, 1, 2, 4, 5],
    6: [0, 1, 2, 3, 4, 5],
    7: [0, 1, 2, 3, 4, 5, 6],
}


# ----------------------------------------------------------------------
# 4주 루틴 생성
# ----------------------------------------------------------------------


def generate_plan(user):
    """AI로 4주 플랜을 만들어 저장한다. AI가 실패하면 GMSError가 나고 DB는 바뀌지 않는다."""
    profile = UserProfile.objects.filter(user=user).first()
    if profile is None:
        raise ValidationError({"detail": "프로필을 먼저 작성해 주세요."})
    # 5번 이상 평가했는데 평균이 1점 미만인 운동은 새 루틴 후보에서 뺀다
    candidates = select_candidates(profile, exclude_ids=disliked_exercise_ids(user, NEW_ROUTINE_MIN_RATINGS))
    if not candidates:
        raise ValidationError({"detail": "조건에 맞는 운동이 없습니다. 운동 데이터를 먼저 가져왔는지 확인해 주세요."})

    start_date = timezone.localdate()
    offsets = day_offsets_by_week(profile.days_per_week, profile.preferred_weekdays, start_date)
    routine = request_routine(profile, candidates, offsets)
    save_routine(user, profile, routine, start_date=start_date)
    return get_current_plan(user)


def day_offsets_by_week(days_per_week, weekdays=(), start_date=None):
    """{1: [0, 2, 4], 2: [7, 9, 11], ...} 플랜 시작일 기준 운동 날짜.

    희망 요일(0=월 ~ 6=일)이 운동일 수만큼 있으면 주차마다 그 요일에 맞춘다.
    7일씩 끊으면 요일이 한 번씩 들어 있으므로 주차마다 운동일 수가 같다.
    """
    if weekdays and len(set(weekdays)) == days_per_week:
        start_date = start_date or timezone.localdate()
        wanted = set(weekdays)
        return {
            week: [
                offset for offset in range((week - 1) * 7, week * 7)
                if (start_date + timedelta(days=offset)).weekday() in wanted
            ]
            for week in range(1, WEEKS + 1)
        }
    return {
        week: [(week - 1) * 7 + offset for offset in WEEKLY_OFFSETS[days_per_week]]
        for week in range(1, WEEKS + 1)
    }


def profile_context(profile):
    """루틴 생성과 추가한 운동의 중량 추천이 함께 쓰는 프로필 값. 중량은 가장 최근 체성분을 보고 정한다."""
    return {
        "age": timezone.localdate().year - profile.birth_year,
        "gender": profile.get_gender_display(),
        "height_cm": profile.height_cm,
        "weight_kg": profile.weight_kg,
        "body": body_summary(profile.user) or "기록 없음 (키와 체중으로 판단)",
        "goal": profile.get_goal_display(),
        "level": profile.get_level_display(),
    }


def build_routine_context(profile, candidates, offsets):
    # 운동 하나에 세트와 휴식을 합쳐 12분 정도로 본다
    exercise_max = min(max(round(profile.minutes_per_session / 12), 3), 8)
    return {
        **profile_context(profile),
        "days_per_week": profile.days_per_week,
        "minutes_per_session": profile.minutes_per_session,
        "location": profile.get_location_display(),
        "focus_muscles": ", ".join(normalize_muscles(profile.focus_muscles)) or "없음",
        "pain_areas": ", ".join(normalize_pain_areas(profile.pain_areas)) or "없음",
        "pain_note": profile.pain_note.strip()[:300] or "없음",
        "day_offsets": "\n".join(f"- {week}주차: {days}" for week, days in offsets.items()),
        "exercise_min": max(exercise_max - 1, 3),
        "exercise_max": exercise_max,
        "candidates": candidate_lines(candidates),
    }


def candidate_lines(candidates):
    return "\n".join(
        f"{e.id}|{e.name_en}|{e.primary_muscles[0]}|{e.equipment}|{'hold' if is_hold(e) else e.mechanic or '-'}"
        for e in candidates
    )


def request_routine(profile, candidates, offsets):
    candidate_ids = {exercise.id for exercise in candidates}
    return request_valid_json(
        build_routine_messages(build_routine_context(profile, candidates, offsets)),
        ROUTINE_RESPONSE_SCHEMA,
        lambda routine: find_routine_errors(routine, candidate_ids, offsets),
        ROUTINE_TIMEOUT_SECONDS,
    )


def request_valid_json(messages, schema, find_errors, timeout):
    """AI에 요청하고 검증한다. 검증에 걸리면 문제를 알려주고 한 번만 다시 요청한다."""
    client = GMSClient(timeout=timeout)
    client.max_attempts = 1  # 오래 걸리는 요청이라 자동 재시도 대신 화면의 재시도 버튼을 쓴다

    for attempt in (1, 2):
        try:
            data = client.generate_json(messages=messages, schema=schema)
            errors = find_errors(data)
            if errors:
                raise GMSValidationError("\n".join(f"- {error}" for error in errors[:10]), data=data)
            return data
        except GMSValidationError as exc:
            logger.warning("AI 응답 검증 실패 attempt=%d", attempt)
            if attempt == 2:
                raise
            messages = [
                *messages,
                {"role": "assistant", "content": json.dumps(exc.data, ensure_ascii=False)},
                {"role": "user", "content": ROUTINE_RETRY_PROMPT.format(errors=exc)},
            ]


def find_routine_errors(routine, candidate_ids, offsets):
    """JSON Schema로 잡을 수 없는 문제를 찾는다. 문제가 없으면 빈 리스트."""
    errors = []
    week_numbers = sorted(week["week_number"] for week in routine["weeks"])
    if week_numbers != list(offsets):
        return [f"weeks의 week_number는 {list(offsets)}가 한 번씩 있어야 한다. 받은 값: {week_numbers}"]

    for week in routine["weeks"]:
        errors += find_week_errors(week, candidate_ids, offsets[week["week_number"]])
    return errors


def find_week_errors(week, candidate_ids, expected_offsets):
    errors = []
    number = week["week_number"]
    day_offsets = sorted(day["day_offset"] for day in week["days"])
    if day_offsets != expected_offsets:
        errors.append(f"{number}주차 day_offset은 {expected_offsets}이어야 한다. 받은 값: {day_offsets}")
    for day in week["days"]:
        where = f"{number}주차 day_offset {day['day_offset']}"
        ids = [item["exercise_id"] for item in day["exercises"]]
        if not 1 <= len(ids) <= MAX_EXERCISES_PER_DAY:
            errors.append(f"{where}: 운동은 1~{MAX_EXERCISES_PER_DAY}개여야 한다. 받은 개수: {len(ids)}")
        unknown = sorted(set(ids) - candidate_ids)
        if unknown:
            errors.append(f"{where}: 후보 목록에 없는 exercise_id {unknown}")
        if len(ids) != len(set(ids)):
            errors.append(f"{where}: 같은 운동이 두 번 들어 있다")
        if any(item["reps_min"] > item["reps_max"] for item in day["exercises"]):
            errors.append(f"{where}: reps_min이 reps_max보다 크다")
    return errors


@transaction.atomic
def save_routine(user, profile, routine, start_date=None):
    """검증을 마친 루틴을 저장하고, 기존 플랜은 보관 상태로 바꾼다. 시작일의 기본값은 오늘이다."""
    start_date = start_date or timezone.localdate()
    WorkoutPlan.objects.filter(user=user, status=WorkoutPlan.Status.ACTIVE).update(
        status=WorkoutPlan.Status.ARCHIVED
    )
    plan = WorkoutPlan.objects.create(
        user=user,
        title=routine["title"].strip()[:100] or "4주 운동 루틴",
        goal=profile.goal,
        start_date=start_date,
        end_date=start_date + timedelta(days=WEEKS * 7 - 1),
        source=WorkoutPlan.Source.AI,
        generation_version=WorkoutPlan.objects.filter(user=user).count() + 1,
    )
    planned = []
    for week_data in routine["weeks"]:
        week = PlanWeek.objects.create(
            plan=plan, week_number=week_data["week_number"], focus=week_data["focus"].strip()[:200]
        )
        for day_data in week_data["days"]:
            day = WorkoutDay.objects.create(
                week=week,
                scheduled_date=start_date + timedelta(days=day_data["day_offset"]),
                title=day_data["title"].strip()[:100] or "오늘의 운동",
                estimated_minutes=day_data["estimated_minutes"],
            )
            planned += build_planned_exercises(day, day_data["exercises"])
    PlannedExercise.objects.bulk_create(planned)
    return plan


def build_planned_exercises(day, items, weights=None):
    """검증을 마친 AI 운동 목록을 PlannedExercise로 바꾼다.

    weights는 {exercise_id: 목표 중량}이고 실제 기록에서 정한 값이라 AI가 준 weight_kg보다 먼저 쓴다.
    """
    exercises = Exercise.objects.in_bulk({item["exercise_id"] for item in items})
    return [
        PlannedExercise(
            workout_day=day,
            exercise_id=item["exercise_id"],
            order=order,
            target_sets=item["sets"],
            target_reps_min=item["reps_min"],
            target_reps_max=item["reps_max"],
            target_weight=(weights or {}).get(item["exercise_id"])
            or clean_weight(exercises[item["exercise_id"]], item.get("weight_kg")),
            rest_seconds=item["rest_seconds"],
            notes=item.get("note", "").strip(),
            is_required=order <= REQUIRED_EXERCISES_PER_DAY,
        )
        for order, item in enumerate(items, start=1)
    ]


# ----------------------------------------------------------------------
# 운동 수행
# ----------------------------------------------------------------------


@transaction.atomic
def check_late_start(user, workout_day):
    """놓친 운동은 2일 안에, 쉬는 날에, 하루에 하나만 할 수 있다. (김유민)

    계획에서 너무 멀어지지 않게 하고, 하루에 두 번 몰아서 하지 않게 한다. 출석이 하루 한 번이라
    오늘 운동이 있는 날에 하면 연속 기록에도 들어가지 않는다.
    """
    today = timezone.localdate()
    if (today - workout_day.scheduled_date).days > MAX_SHIFT_DAYS:
        raise ValidationError({"detail": f"놓친 운동은 계획한 날부터 {MAX_SHIFT_DAYS}일 안에만 할 수 있습니다."})
    if WorkoutDay.objects.filter(week__plan=workout_day.week.plan, scheduled_date=today).exists():
        raise ValidationError({"detail": "오늘 할 운동이 있습니다. 놓친 운동은 쉬는 날에 할 수 있습니다."})
    if worked_today(user):
        raise ValidationError({"detail": "오늘 이미 다른 운동을 시작했습니다. 놓친 운동은 하루에 하나만 할 수 있습니다."})


def start_session(user, workout_day):
    """세션을 시작한다. 이미 진행 중인 세션이 있으면 그 세션을 돌려준다. (세션, 새로 만들었는지)"""
    if workout_day.week.plan.status != WorkoutPlan.Status.ACTIVE:
        raise ValidationError({"detail": "지난 플랜의 운동은 시작할 수 없습니다."})
    if workout_day.status == WorkoutDay.Status.COMPLETED:
        raise ValidationError({"detail": "이미 완료한 운동입니다."})
    if workout_day.scheduled_date > timezone.localdate():
        raise ValidationError({"detail": "아직 운동할 날이 아닙니다. 예정된 날에 시작해 주세요."})
    # 이미 시작한 운동은 며칠이 지나도 이어서 할 수 있다
    if workout_day.scheduled_date < timezone.localdate() and workout_day.status == WorkoutDay.Status.PLANNED:
        check_late_start(user, workout_day)
    session, created = WorkoutSession.objects.get_or_create(
        user=user, workout_day=workout_day, status=WorkoutSession.Status.IN_PROGRESS
    )
    if created:
        workout_day.status = WorkoutDay.Status.IN_PROGRESS
        workout_day.save(update_fields=["status"])
    return session, created


@transaction.atomic
def save_exercise_log(session, planned_exercise, sets, **values):
    """종목 하나의 기록을 저장한다. 같은 종목을 다시 보내면 덮어쓴다."""
    if session.status != WorkoutSession.Status.IN_PROGRESS:
        raise ValidationError({"detail": "이미 완료한 운동은 수정할 수 없습니다."})

    exercise = planned_exercise.exercise
    # 통증 등으로 기록한 뒤 다른 운동으로 교체했다면, 원래 운동의 기록은 지우지 않고 따로 남긴다
    session.exercise_logs.filter(planned_exercise=planned_exercise).exclude(exercise=exercise).update(
        planned_exercise=None
    )
    log, _ = ExerciseLog.objects.update_or_create(
        session=session, planned_exercise=planned_exercise, defaults={"exercise": exercise, **values}
    )
    log.sets.all().delete()
    SetLog.objects.bulk_create([SetLog(exercise_log=log, **item) for item in sets])
    update_preference(session.user, exercise, log.satisfaction)
    return log


def update_preference(user, exercise, last_rating):
    """만족도 평균을 다시 계산한다. 기록을 수정해도 같은 평가가 두 번 더해지지 않는다."""
    rating = ExerciseLog.objects.filter(session__user=user, exercise=exercise).aggregate(
        avg=Avg("satisfaction"), count=Count("id")
    )
    ExercisePreference.objects.update_or_create(
        user=user,
        exercise=exercise,
        defaults={"rating_avg": rating["avg"] or 0, "rating_count": rating["count"], "last_rating": last_rating},
    )


@transaction.atomic
def complete_session(session, **values):
    """세션을 완료하고 출석을 기록한다. 반환값은 출석 결과(dict) 또는 None."""
    if not session.exercise_logs.exists():
        raise ValidationError({"detail": "기록한 운동이 없습니다. 한 종목 이상 기록해 주세요."})
    now = timezone.now()
    updated = WorkoutSession.objects.filter(pk=session.pk, status=WorkoutSession.Status.IN_PROGRESS).update(
        status=WorkoutSession.Status.COMPLETED, ended_at=now, **values
    )
    if not updated:
        raise ValidationError({"detail": "이미 완료한 운동입니다."})
    day = session.workout_day
    day.status = WorkoutDay.Status.COMPLETED
    day.completed_at = now
    day.save(update_fields=["status", "completed_at"])
    return record_attendance(session.user, day)


def record_attendance(user, workout_day):
    """김유민 담당 attendance 앱의 함수를 호출한다. 앱이 아직 없으면 None."""
    if not apps.is_installed("attendance"):
        return None
    from attendance.services import record_attendance as record

    return record(user, workout_day)
