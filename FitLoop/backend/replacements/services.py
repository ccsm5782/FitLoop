"""대체 운동 후보와 운동 교체 (명세서 12절). AI를 부르지 않고 DB 규칙으로 고른다."""

from django.db import transaction
from django.db.models import F
from rest_framework.exceptions import ValidationError

from exercises.models import Exercise
from profiles.models import UserProfile
from workouts.models import ExercisePreference, WorkoutDay
from workouts.selectors import (
    COMMON_EXERCISES,
    GYM_EQUIPMENT,
    HOME_EQUIPMENT,
    LEVELS_BY_PROFILE,
    PAIN_RULES,
    is_risky,
    normalize_pain_areas,
)

from .models import ReplaceReason, ReplacementHistory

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


@transaction.atomic
def replace_exercise(user, workout_day, planned, to_exercise, reason, pain_area=None):
    """계획의 운동을 바꾼다. id와 순서는 그대로 두고, 처음 계획한 운동을 replaced_from에 남긴다."""
    if workout_day.status == WorkoutDay.Status.COMPLETED:
        raise ValidationError({"detail": "이미 완료한 운동은 바꿀 수 없습니다."})
    from_exercise = planned.exercise
    if to_exercise.pk == from_exercise.pk:
        raise ValidationError({"to_exercise_id": ["지금과 다른 운동을 골라 주세요."]})
    if workout_day.planned_exercises.filter(exercise=to_exercise).exclude(pk=planned.pk).exists():
        raise ValidationError({"to_exercise_id": ["이미 이날 계획에 있는 운동입니다."]})

    # 여러 번 바꿔도 처음 계획한 운동을 기억하고, 원래 운동으로 되돌리면 교체 표시를 지운다
    original = planned.replaced_from or from_exercise
    planned.exercise = to_exercise
    planned.replaced_from = None if to_exercise.pk == original.pk else original
    planned.save(update_fields=["exercise", "replaced_from"])

    ReplacementHistory.objects.create(
        user=user, workout_day=workout_day, from_exercise=from_exercise, to_exercise=to_exercise,
        reason=reason, pain_area=pain_area if reason == ReplaceReason.PAIN else None,
    )
    _bump(user, from_exercise, "replace_out_count")
    _bump(user, to_exercise, "replace_in_count")
    return planned
