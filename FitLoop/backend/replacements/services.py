"""대체 운동 후보와 운동 교체 (명세서 12절), 운동 화면에서 운동 추가.

대체 후보는 AI를 부르지 않고 DB 규칙으로 고른다. 바꾸거나 추가한 운동의 중량은 지난 기록을 먼저 쓰고, 없을 때만 AI에 묻는다.
"""

import logging

from django.db import transaction
from django.db.models import F, Max
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from ai.client import GMSClient
from ai.exceptions import GMSError
from ai.prompts import build_add_exercise_messages, build_replace_exercise_messages
from ai.schemas import ADD_EXERCISE_RESPONSE_SCHEMA
from exercises.models import Exercise
from profiles.models import UserProfile
from workouts.models import ExerciseLog, ExercisePreference, PainArea, PlannedExercise, WorkoutDay, WorkoutPlan
from workouts.selectors import (
    COMMON_EXERCISES,
    GYM_EQUIPMENT,
    HOME_EQUIPMENT,
    LEVELS_BY_PROFILE,
    PAIN_RULES,
    clean_weight,
    is_hold,
    is_risky,
    normalize_pain_areas,
    worked_today,
)
from workouts.services import MAX_EXERCISES_PER_DAY, MAX_SHIFT_DAYS, candidate_lines, profile_context

from .models import ReplaceReason, ReplacementHistory

logger = logging.getLogger(__name__)

ALTERNATIVE_COUNT = 5
# 보조근 목록에 있어도 자세를 잡아 주는 근육이라, 대신 채울 근육으로는 쓰지 않는다 (스쿼트의 허리 등)
STABILIZER_MUSCLES = {"lower back", "abdominals"}
# 루틴에 쓰는 종류. 스트레칭·유산소는 근력 운동의 대체로 맞지 않아 뺀다
ROUTINE_CATEGORIES = {"strength", "powerlifting", "plyometrics"}


def _preference_bonus(preference):
    """만족도 3을 기준으로 -3~+2, 자주 빼던 운동은 최대 2점 감점."""
    if preference is None:
        return 0
    bonus = round(preference.rating_avg - 3) if preference.rating_count else 0
    return bonus - min(preference.replace_out_count, 2)


def score(original, candidate, preference=None, targets=None):
    """주동근 일치 5 + 보조근 일치 2 + 종류 일치 2 + 동작 방식 일치 1 + 사용자 선호 보정 (근육은 겹치는 수만큼).

    targets는 대신 채울 근육이다. 기본은 원래 운동의 주동근이고, 통증으로 바꿀 때만 달라진다.
    """
    targets = set(original.primary_muscles) if targets is None else targets
    primary = len(targets & set(candidate.primary_muscles))
    secondary = len(set(original.secondary_muscles) & set(candidate.secondary_muscles))
    return (
        5 * primary
        + 2 * secondary
        + 2 * (original.category == candidate.category)
        + (bool(original.mechanic) and original.mechanic == candidate.mechanic)
        + _preference_bonus(preference)
    )


def find_alternatives(user, original, reason=None, pain_area=None, exclude_ids=()):
    """대체 후보 상위 5개를 [(점수, 운동)]으로 돌려준다."""
    profile = UserProfile.objects.filter(user=user).first()
    pain_areas = normalize_pain_areas([*(profile.pain_areas if profile else []), *([pain_area] if pain_area else [])])

    queryset = Exercise.objects.filter(
        is_active=True, category__in=ROUTINE_CATEGORIES | {original.category}
    ).exclude(pk__in={original.pk, *exclude_ids})
    if profile:
        queryset = queryset.filter(
            level__in=LEVELS_BY_PROFILE.get(profile.level, {"beginner"}),
            equipment__in=GYM_EQUIPMENT if profile.location == "GYM" else HOME_EQUIPMENT,
        )
    if reason == ReplaceReason.NO_EQUIPMENT:
        # 그 기구가 없으니 같은 기구를 쓰는 운동은 뺀다 (맨몸·다른 기구 운동만 남음)
        queryset = queryset.exclude(equipment=original.equipment)

    # 지금 아파서 바꾸는 경우, 아픈 부위에 부담을 주는 근육이 주동근인 운동은 난이도와 관계없이 뺀다.
    # 원래 운동의 주동근이 그 근육뿐이면 같이 쓰던 보조근을 대신 채운다 (무릎 통증: 스쿼트 → 엉덩이·햄스트링 운동)
    stressed = set(PAIN_RULES[pain_area][1]) if reason == ReplaceReason.PAIN and pain_area in PAIN_RULES else set()
    targets = (set(original.primary_muscles) - stressed) or (
        set(original.secondary_muscles) - stressed - STABILIZER_MUSCLES
    )

    preferences = {p.exercise_id: p for p in user.exercise_preferences.all()}
    candidates = []
    for exercise in queryset:
        primary = set(exercise.primary_muscles)
        if not targets & primary:
            continue  # 채울 근육을 주로 쓰지 않으면 대체가 아니다
        if stressed & primary or is_risky(exercise, pain_areas):
            continue
        candidates.append((score(original, exercise, preferences.get(exercise.pk), targets), exercise))

    # 점수가 같으면 자주 쓰는 운동, 사진이 있는 운동을 먼저 보여 준다
    candidates.sort(key=lambda item: (
        -item[0], item[1].external_id not in COMMON_EXERCISES, not item[1].image_paths, item[1].pk,
    ))
    return candidates[:ALTERNATIVE_COUNT]


def _bump(user, exercise, field):
    preference, _ = ExercisePreference.objects.get_or_create(user=user, exercise=exercise)
    ExercisePreference.objects.filter(pk=preference.pk).update(**{field: F(field) + 1})


def replace_exercise(user, workout_day, planned, to_exercise, reason, pain_area=None):
    """계획의 운동을 바꾼다. id와 순서는 그대로 두고, 처음 계획한 운동을 replaced_from에 남긴다.

    AI를 기다리는 동안 DB를 잡아 두지 않도록, 목표를 먼저 정하고 저장만 한 트랜잭션으로 묶는다.
    """
    if workout_day.status == WorkoutDay.Status.COMPLETED:
        raise ValidationError({"detail": "이미 완료한 운동은 바꿀 수 없습니다."})
    from_exercise = planned.exercise
    if to_exercise.pk == from_exercise.pk:
        raise ValidationError({"to_exercise_id": ["지금과 다른 운동을 골라 주세요."]})
    if workout_day.planned_exercises.filter(exercise=to_exercise).exclude(pk=planned.pk).exists():
        raise ValidationError({"to_exercise_id": ["이미 이날 계획에 있는 운동입니다."]})

    # 여러 번 바꿔도 처음 계획한 운동을 기억하고, 원래 운동으로 되돌리면 교체 표시를 지운다
    original = planned.replaced_from or from_exercise
    pain_area = pain_area if reason == ReplaceReason.PAIN else None
    target, note = replacement_target(user, planned, to_exercise, reason, pain_area)

    with transaction.atomic():
        # 목표를 정하는 사이에 다른 화면에서 운동을 바꾸거나 마쳤으면 덮어쓰지 않는다
        changed = PlannedExercise.objects.filter(
            pk=planned.pk, exercise=from_exercise,
            workout_day__in=WorkoutDay.objects.exclude(status=WorkoutDay.Status.COMPLETED),
        ).update(
            exercise=to_exercise,
            replaced_from=None if to_exercise.pk == original.pk else original,
            target_sets=target["sets"],
            target_reps_min=target["reps_min"],
            target_reps_max=target["reps_max"],
            target_weight=target["weight"],
            notes=note,
        )
        if not changed:
            raise ValidationError({"detail": "그 사이에 운동이 바뀌었어요. 화면을 새로 고쳐 주세요."})
        ReplacementHistory.objects.create(
            user=user, workout_day=workout_day, from_exercise=from_exercise, to_exercise=to_exercise,
            reason=reason, pain_area=pain_area,
        )
        _bump(user, from_exercise, "replace_out_count")
        _bump(user, to_exercise, "replace_in_count")
    planned.refresh_from_db()
    return planned


# ----------------------------------------------------------------------
# 바꾸거나 추가한 운동의 세트·횟수·중량
# ----------------------------------------------------------------------

# 운동 중에 기다리는 요청이라 루틴 생성(90초)보다 짧게 끊고, 실패하면 기본값으로 넣는다
TARGET_TIMEOUT_SECONDS = 20
DEFAULT_TARGET = {"sets": 3, "reps_min": 10, "reps_max": 12}
DEFAULT_HOLD_TARGET = {"sets": 3, "reps_min": 30, "reps_max": 45}


def last_record(user, exercise):
    """이 운동의 가장 최근 기록에서 완료한 세트로 (세트 수, 최소 횟수, 최대 횟수, 중량, 날짜)를 만든다. 없으면 None."""
    log = (
        ExerciseLog.objects.filter(session__user=user, exercise=exercise, sets__completed=True)
        .select_related("session").prefetch_related("sets").order_by("-session__started_at", "-id").first()
    )
    if log is None:
        return None
    done = [item for item in log.sets.all() if item.completed]
    reps = [item.reps for item in done]
    weight = max(item.weight_kg for item in done)
    return {
        "sets": min(len(done), 6),
        "reps_min": min(reps),
        "reps_max": max(reps),
        "weight": clean_weight(exercise, weight),
        "date": log.session.started_at.date(),
    }


def ask_ai_target(user, exercise, build_messages, context=None):
    """체성분과 프로필을 보고 AI가 세트, 횟수, 중량을 정한다. 프로필이 없거나 실패하면 None."""
    profile = UserProfile.objects.filter(user=user).first()
    if profile is None:
        return None
    messages = build_messages({**profile_context(profile), "exercise": candidate_lines([exercise]), **(context or {})})
    try:
        # GMS 키가 없으면 여기서 GMSConfigError가 난다. 이때도 기본값으로 넣을 수 있게 한다
        client = GMSClient(timeout=TARGET_TIMEOUT_SECONDS)
        client.max_attempts = 1
        data = client.generate_json(messages=messages, schema=ADD_EXERCISE_RESPONSE_SCHEMA)
    except GMSError as exc:
        logger.warning("운동 목표 AI 추천 실패 %s", type(exc).__name__)
        return None
    if data["reps_min"] > data["reps_max"]:
        data["reps_min"], data["reps_max"] = data["reps_max"], data["reps_min"]
    return {**data, "weight": clean_weight(exercise, data["weight_kg"])}


def ai_note(target):
    """AI가 정한 목표의 근거 문구. 맨몸 운동은 중량이 없어서 세트와 횟수만 말한다."""
    kind = "시작 중량이에요" if target["weight"] else "세트와 횟수예요"
    return f"체성분과 운동 수준을 보고 AI가 정한 {kind}."


def default_target(exercise):
    return DEFAULT_HOLD_TARGET if is_hold(exercise) else DEFAULT_TARGET


def short_date(date):
    return f"{date.month}/{date.day}"


def target_elsewhere(planned, exercise):
    """같은 플랜에서 이 운동을 하는 가장 가까운 다른 날의 목표. 없으면 None."""
    day = planned.workout_day
    others = PlannedExercise.objects.filter(
        workout_day__week__plan=day.week.plan_id, exercise=exercise
    ).exclude(pk=planned.pk).select_related("workout_day")
    if uses_weight(exercise):
        others = others.filter(target_weight__isnull=False)
    nearest = min(
        others, default=None,
        key=lambda item: (abs(item.workout_day.scheduled_date - day.scheduled_date), item.workout_day.scheduled_date),
    )
    if nearest is None:
        return None
    return {
        "sets": nearest.target_sets,
        "reps_min": nearest.target_reps_min,
        "reps_max": nearest.target_reps_max,
        "weight": clean_weight(exercise, nearest.target_weight),
        "date": nearest.workout_day.scheduled_date,
        "notes": nearest.notes,
    }


def uses_weight(exercise):
    """목표 중량을 적는 운동인지. 맨몸·밴드·버티는 운동은 아니다."""
    return clean_weight(exercise, 1) is not None


def replacement_target(user, planned, to_exercise, reason, pain_area=None):
    """바꾼 운동의 세트·횟수·중량과 근거 문구. 지난 기록 → 같은 플랜의 다른 날 → AI 순서로 정한다.

    전 운동의 중량은 기구와 동작이 달라서 이어 쓰지 않는다. 세트는 그 주의 운동량이라 그대로 두고,
    AI가 정할 때만 1세트까지 다르게 받는다.
    """
    elsewhere = target_elsewhere(planned, to_exercise)
    if elsewhere and planned.replaced_from_id == to_exercise.pk:
        # 원래 운동으로 되돌리면 이 플랜에서 정한 목표를 그대로 쓴다
        return elsewhere, elsewhere["notes"]

    reps = {"reps_min": planned.target_reps_min, "reps_max": planned.target_reps_max}
    same_unit = is_hold(planned.exercise) == is_hold(to_exercise)  # 횟수와 초가 서로 바뀌지 않는지
    record = last_record(user, to_exercise)
    for source, note in (
        (record, "지난 기록({})의 중량이에요."), (elsewhere, "이 플랜의 다른 날({})에 정한 중량이에요."),
    ):
        if source is None or (uses_weight(to_exercise) and source["weight"] is None):
            continue
        if not same_unit:
            reps = {"reps_min": source["reps_min"], "reps_max": source["reps_max"]}
        return (
            {"sets": planned.target_sets, **reps, "weight": source["weight"]},
            note.format(short_date(source["date"])) if source["weight"] else "",
        )

    target = ask_ai_target(user, to_exercise, build_replace_exercise_messages, replace_context(planned, reason, pain_area))
    if target:
        low, high = max(planned.target_sets - 1, 1), planned.target_sets + 1
        return {**target, "sets": min(max(target["sets"], low), high)}, ai_note(target)
    if not same_unit:
        reps = {key: default_target(to_exercise)[key] for key in reps}
    return {"sets": planned.target_sets, **reps, "weight": None}, ""


def replace_context(planned, reason, pain_area):
    """AI가 계획에 맞춰 정하도록 보내는 주차, 원래 운동, 바꾼 이유."""
    week = planned.workout_day.week
    unit = "초" if is_hold(planned.exercise) else "회"
    weight = f", {planned.target_weight.normalize():f}kg" if planned.target_weight else ""
    reason_text = ReplaceReason(reason).label
    return {
        "week_number": week.week_number,
        "focus": week.focus or "없음",
        "original": candidate_lines([planned.exercise]),
        "original_target": f"{planned.target_sets}세트 × {planned.target_reps_min}~{planned.target_reps_max}{unit}{weight}",
        "reason": f"{reason_text} ({PainArea(pain_area).label})" if pain_area else reason_text,
    }


# ----------------------------------------------------------------------
# 운동 화면에서 운동 추가
# ----------------------------------------------------------------------


def pain_warnings(exercise, pain_areas):
    """프로필의 통증 부위 중 이 운동이 부담을 줄 수 있는 부위. 막지 않고 화면에 알리기만 한다."""
    return [area for area in pain_areas if is_risky(exercise, [area])]


def suggest_target(user, exercise):
    """추가한 운동의 세트·횟수·중량과 근거 문구. 지난 기록 → AI → 기본값 순서."""
    record = last_record(user, exercise)
    if record:
        return record, f"지난 기록({short_date(record['date'])})대로 채웠어요."
    target = ask_ai_target(user, exercise, build_add_exercise_messages)
    if target:
        return target, ai_note(target)
    return {**default_target(exercise), "weight": None}, ""


def check_addable(workout_day, exercise):
    check_editable(workout_day)
    planned = workout_day.planned_exercises
    if planned.filter(exercise=exercise).exists():
        raise ValidationError({"exercise_id": ["이미 오늘 계획에 있는 운동이에요."]})
    if planned.count() >= MAX_EXERCISES_PER_DAY:
        raise ValidationError({"detail": f"하루 운동은 {MAX_EXERCISES_PER_DAY}개까지 넣을 수 있어요."})


def add_exercise(user, workout_day, exercise):
    """오늘 운동의 맨 뒤에 선택 운동으로 넣는다. 필수가 아니라서 출석 조건은 바뀌지 않는다.

    트랜잭션 안에서 AI를 기다리면 그동안 다른 사람의 저장이 막혀서(SQLite), 목표를 먼저 정하고 저장만 묶는다.
    """
    check_addable(workout_day, exercise)
    target, note = suggest_target(user, exercise)

    with transaction.atomic():
        # AI를 기다리는 사이에 운동을 마쳤거나 같은 운동을 넣었을 수 있어 다시 확인한다
        workout_day = WorkoutDay.objects.select_related("week__plan").get(pk=workout_day.pk)
        check_addable(workout_day, exercise)
        return PlannedExercise.objects.create(
            workout_day=workout_day,
            exercise=exercise,
            order=(workout_day.planned_exercises.aggregate(last=Max("order"))["last"] or 0) + 1,
            target_sets=target["sets"],
            target_reps_min=target["reps_min"],
            target_reps_max=target["reps_max"],
            target_weight=target["weight"],
            rest_seconds=60,
            notes=note,
            is_required=False,
            is_added=True,
        )


def remove_added_exercise(workout_day, planned):
    """직접 추가한 운동을 뺀다. 기록을 저장한 뒤에는 뺄 수 없다."""
    check_editable(workout_day)
    if not planned.is_added:
        raise ValidationError({"detail": "직접 추가한 운동만 뺄 수 있어요."})
    if planned.logs.exists():
        raise ValidationError({"detail": "기록을 저장한 운동은 뺄 수 없어요."})
    planned.delete()


def check_editable(workout_day):
    if workout_day.week.plan.status != WorkoutPlan.Status.ACTIVE:
        raise ValidationError({"detail": "지난 플랜의 운동은 바꿀 수 없어요."})
    if workout_day.status == WorkoutDay.Status.COMPLETED:
        raise ValidationError({"detail": "이미 완료한 운동은 바꿀 수 없어요."})


# ----------------------------------------------------------------------
# 쉬는 날에 다음 운동을 오늘로 당기기
# ----------------------------------------------------------------------


@transaction.atomic
def move_to_today(workout_day):
    """쉬는 날에 이번 주의 가장 가까운 다음 운동을 오늘로 옮긴다. 원래 날짜는 쉬는 날이 된다. (운동일, 원래 날짜)

    운동일의 날짜만 바꾸므로 오늘의 운동, 운동 시작, 출석과 연속 기록, 달력, 다음 주 조정이 모두
    오늘 계획한 운동으로 센다.
    """
    today = timezone.localdate()
    plan = workout_day.week.plan
    if plan.status != WorkoutPlan.Status.ACTIVE:
        raise ValidationError({"detail": "지난 플랜의 운동은 옮길 수 없어요."})
    if workout_day.status != WorkoutDay.Status.PLANNED:
        raise ValidationError({"detail": "이미 시작했거나 끝낸 운동은 옮길 수 없어요."})
    if workout_day.scheduled_date <= today:
        raise ValidationError({"detail": "앞으로 할 운동만 오늘로 당길 수 있어요."})
    days = WorkoutDay.objects.filter(week__plan=plan)
    if days.filter(scheduled_date=today).exists():
        raise ValidationError({"detail": "오늘 할 운동이 이미 있어요."})
    # 다음 주 운동을 당기면 주차별 완료율과 다음 주 조정이 어긋나서 이번 주 안에서만 옮긴다
    if workout_day.week.week_number != (today - plan.start_date).days // 7 + 1:
        raise ValidationError({"detail": "이번 주 운동만 오늘로 당길 수 있어요."})
    # 운동 순서(예: 하체 → 상체)가 바뀌지 않도록 가장 가까운 다음 운동만 당긴다
    if days.filter(scheduled_date__gt=today, scheduled_date__lt=workout_day.scheduled_date).exists():
        raise ValidationError({"detail": "가장 가까운 다음 운동만 오늘로 당길 수 있어요."})
    # 계획에서 너무 멀어지지 않게 하고, 하루에 두 번 몰아서 하지 않게 한다
    if (workout_day.scheduled_date - today).days > MAX_SHIFT_DAYS:
        raise ValidationError({"detail": f"{MAX_SHIFT_DAYS}일 안에 할 운동만 오늘로 당길 수 있어요."})
    if worked_today(plan.user):
        raise ValidationError({"detail": "오늘 이미 다른 운동을 시작했어요. 하루에 하나만 할 수 있어요."})
    original = workout_day.scheduled_date
    # 버튼을 두 번 눌러도 한 번만 옮긴다
    moved = WorkoutDay.objects.filter(
        pk=workout_day.pk, status=WorkoutDay.Status.PLANNED, scheduled_date=original
    ).update(scheduled_date=today)
    if not moved:
        raise ValidationError({"detail": "이미 옮긴 운동이에요. 오늘의 운동을 다시 불러와 주세요."})
    return workout_day, original
