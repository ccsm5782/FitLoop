"""조회 전용 함수. DB를 바꾸는 코드는 services.py에 둔다."""

from decimal import ROUND_HALF_UP, Decimal

from django.apps import apps
from django.db.models import Prefetch, Q
from django.utils import timezone

from bodymetrics.models import BodyComposition
from exercises.models import Exercise

from .models import (
    ExerciseLog,
    ExercisePreference,
    PainArea,
    PlannedExercise,
    WorkoutDay,
    WorkoutPlan,
    WorkoutSession,
)

# ----------------------------------------------------------------------
# AI에 보낼 후보 운동
# ----------------------------------------------------------------------

LEVELS_BY_PROFILE = {
    "BEGINNER": {"beginner"},
    "INTERMEDIATE": {"beginner", "intermediate"},
    "ADVANCED": {"beginner", "intermediate", "expert"},
}

GYM_EQUIPMENT = {
    "barbell", "dumbbell", "cable", "machine", "kettlebells", "bands",
    "body only", "e-z curl bar", "exercise ball", "medicine ball",
}
HOME_EQUIPMENT = {"body only", "bands", "kettlebells", "dumbbell"}

# 만족도 평균이 이 점수보다 낮으면(0점대 = 매우 불만족) 계획에서 뺀다
DISLIKED_RATING = 1
# 새 4주 루틴은 몇 번의 낮은 점수로 운동이 빠지지 않게, 평가가 이만큼 쌓인 운동만 뺀다
NEW_ROUTINE_MIN_RATINGS = 5

# 통증 부위별로 후보에서 빼는 동작(운동 이름에 포함된 단어)과 부담이 큰 근육.
# 의료 판단이 아니라 무리한 동작을 피하기 위한 보수적인 규칙이다.
PAIN_RULES = {
    PainArea.NECK: (("neck", "shrug", "upright row", "headstand"), {"neck", "traps"}),
    PainArea.SHOULDER: (("behind the neck", "behind neck", "upright row", "snatch", "jerk", "dip"), {"shoulders"}),
    PainArea.ELBOW: (("skull", "lying triceps", "close-grip", "dip"), {"triceps", "biceps"}),
    PainArea.WRIST: (("wrist", "clean", "front squat", "handstand"), {"forearms"}),
    PainArea.LOWER_BACK: (("deadlift", "good morning", "bent over", "hyperextension", "clean", "snatch"), {"lower back"}),
    PainArea.HIP: (("sumo", "lunge", "split", "step-up", "step up"), {"glutes", "adductors", "abductors"}),
    PainArea.KNEE: (("jump", "lunge", "split", "pistol", "step-up", "step up", "leg extension", "hop"), {"quadriceps"}),
    PainArea.ANKLE: (("jump", "hop", "calf", "sprint"), {"calves"}),
}

# 온보딩의 통증 부위는 자유 입력이라 한글로 적은 경우도 받아준다
PAIN_AREA_KO = {
    "목": PainArea.NECK, "어깨": PainArea.SHOULDER, "팔꿈치": PainArea.ELBOW, "손목": PainArea.WRIST,
    "허리": PainArea.LOWER_BACK, "고관절": PainArea.HIP, "골반": PainArea.HIP, "엉덩이": PainArea.HIP,
    "무릎": PainArea.KNEE, "발목": PainArea.ANKLE,
}

# 데이터셋에는 인기도가 없어서, 널리 쓰는 기본 운동을 먼저 후보로 넣는다 (Exercise.external_id)
COMMON_EXERCISES = {
    # 가슴
    "Barbell_Bench_Press_-_Medium_Grip", "Barbell_Incline_Bench_Press_-_Medium_Grip", "Dumbbell_Bench_Press",
    "Incline_Dumbbell_Press", "Machine_Bench_Press", "Leverage_Chest_Press", "Pushups", "Incline_Push-Up",
    "Decline_Push-Up", "Dumbbell_Flyes", "Butterfly", "Cable_Crossover",
    # 등
    "Wide-Grip_Lat_Pulldown", "Pullups", "Chin-Up", "Seated_Cable_Rows", "Bent_Over_Barbell_Row",
    "One-Arm_Dumbbell_Row", "Bent_Over_Two-Dumbbell_Row", "Straight-Arm_Pulldown", "Underhand_Cable_Pulldowns",
    "Dumbbell_Shrug", "Barbell_Deadlift", "Leverage_High_Row",
    # 하체
    "Barbell_Squat", "Goblet_Squat", "Dumbbell_Squat", "Bodyweight_Squat", "Leg_Press", "Hack_Squat",
    "Leg_Extensions", "Dumbbell_Lunges", "Bodyweight_Walking_Lunge", "Smith_Machine_Squat", "Squats_-_With_Bands",
    "Romanian_Deadlift", "Stiff-Legged_Dumbbell_Deadlift", "Lying_Leg_Curls", "Seated_Leg_Curl", "Ball_Leg_Curl",
    "One-Arm_Kettlebell_Swings", "Barbell_Hip_Thrust", "Butt_Lift_Bridge", "Single_Leg_Glute_Bridge",
    "Glute_Kickback", "Standing_Calf_Raises", "Seated_Calf_Raise", "Calf_Raises_-_With_Bands",
    # 어깨
    "Standing_Military_Press", "Dumbbell_Shoulder_Press", "Machine_Shoulder_Military_Press", "Side_Lateral_Raise",
    "Seated_Side_Lateral_Raise", "Reverse_Flyes", "Face_Pull", "Shoulder_Press_-_With_Bands",
    "Lateral_Raise_-_With_Bands",
    # 팔
    "Barbell_Curl", "Dumbbell_Bicep_Curl", "Hammer_Curls", "EZ-Bar_Curl", "Preacher_Curl", "Concentration_Curls",
    "Triceps_Pushdown", "Triceps_Pushdown_-_Rope_Attachment", "Standing_Dumbbell_Triceps_Extension", "Bench_Dips",
    "Tricep_Dumbbell_Kickback", "EZ-Bar_Skullcrusher",
    # 코어
    "Plank", "Crunches", "Dead_Bug", "Reverse_Crunch", "Side_Bridge", "Russian_Twist", "Cable_Crunch",
}

# 루틴의 중심이 아닌 근육은 사용자가 집중 부위로 고른 경우에만 후보에 넣는다
MINOR_MUSCLES = {"neck", "forearms", "abductors", "adductors"}

CANDIDATES_PER_MUSCLE = 5
CANDIDATES_PER_FOCUS_MUSCLE = 9


def normalize_pain_areas(values):
    """프로필의 통증 부위에서 아는 값만 PainArea 코드로 바꿔 순서대로 돌려준다."""
    result = []
    for value in values or []:
        text = str(value).strip()
        code = PAIN_AREA_KO.get(text, text.upper().replace(" ", "_"))
        if code in PainArea.values and code not in result:
            result.append(str(code))
    return result


def normalize_muscles(values):
    """운동 데이터는 'lower back'처럼 공백을 쓴다. 'lower_back'으로 적어도 맞춰준다."""
    return [str(value).strip().lower().replace("_", " ") for value in values or [] if str(value).strip()]


def is_hold(exercise):
    """플랭크처럼 횟수가 아니라 시간(초)으로 하는 운동인지."""
    return exercise.force == "static"


# 예상 시간을 계산하는 기준 (김유민)
WARMUP_SECONDS = 5 * 60
REP_SECONDS = 4  # 한 번 들고 내리는 시간
MOVE_SECONDS = 2 * 60  # 다음 운동으로 옮기고 기구를 준비하는 시간


def estimate_minutes(workout_day):
    """계획한 운동으로 계산한 예상 시간(분). 5분 단위로 맞춘다.

    AI가 준 값은 프로필의 1회 운동 시간을 거의 그대로 돌려준 것이라 세트 수와 맞지 않았다.
    """
    seconds = WARMUP_SECONDS
    for planned in workout_day.planned_exercises.all():
        reps = (planned.target_reps_min + planned.target_reps_max) / 2
        # 버티는 운동은 target_reps가 초다
        set_seconds = reps if is_hold(planned.exercise) else reps * REP_SECONDS
        seconds += planned.target_sets * (set_seconds + planned.rest_seconds) + MOVE_SECONDS
    return 5 * round(seconds / 60 / 5)


def is_risky(exercise, pain_areas):
    """아픈 부위에 부담이 될 수 있어 추천에서 빼는 운동인지."""
    name = exercise.name_en.lower()
    for area in pain_areas:
        words, muscles = PAIN_RULES[area]
        if any(word in name for word in words):
            return True
        # 아픈 부위에 직접 부담을 주는 근육은 초급 난이도만 남긴다
        if exercise.primary_muscles[0] in muscles and exercise.level != "beginner":
            return True
    return False


# 중량이 의미 없는 기구. 이 기구와 버티는 운동은 목표 중량을 비워 둔다
NO_WEIGHT_EQUIPMENT = {"body only", "bands", "exercise ball", "foam roll"}
WEIGHT_STEP = Decimal("0.5")


def clean_weight(exercise, value):
    """AI가 준 중량을 저장할 값으로 바꾼다. 맨몸·밴드·버티는 운동이거나 0 이하면 None, 나머지는 0.5kg 단위."""
    if value is None or exercise.equipment in NO_WEIGHT_EQUIPMENT or is_hold(exercise):
        return None
    weight = (Decimal(str(value)) / WEIGHT_STEP).quantize(Decimal(1), ROUND_HALF_UP) * WEIGHT_STEP
    return weight if weight > 0 else None


SEGMENT_NAMES = (("trunk", "몸통"), ("left_arm", "왼팔"), ("right_arm", "오른팔"), ("left_leg", "왼다리"), ("right_leg", "오른다리"))
SEGMENT_LEVELS = {"UNDER": "표준이하", "NORMAL": "표준", "OVER": "표준이상"}


def body_summary(user):
    """AI에 보낼 가장 최근 체성분 한 줄. 기록이 없으면 빈 문자열."""
    record = BodyComposition.objects.filter(user=user).order_by("-measured_at", "-id").first()
    if record is None:
        return ""
    parts = [f"{record.measured_at} 측정", f"체중 {record.weight_kg}kg"]
    if record.skeletal_muscle_mass_kg is not None:
        parts.append(f"골격근량 {record.skeletal_muscle_mass_kg}kg")
    if record.body_fat_percentage is not None:
        parts.append(f"체지방률 {record.body_fat_percentage}%")
    segments = record.segmental_muscle or {}
    levels = [
        f"{name} {SEGMENT_LEVELS[segments[key]['level']]}"
        for key, name in SEGMENT_NAMES
        if isinstance(segments.get(key), dict) and segments[key].get("level") in SEGMENT_LEVELS
    ]
    if levels:
        parts.append("부위별 근육 " + ", ".join(levels))
    return ", ".join(parts)


def disliked_exercise_ids(user, min_ratings=1):
    """만족도 평균이 1점 미만인 운동 id. min_ratings번 이상 평가한 운동만 센다.

    다음 주 조정은 한 번만 평가해도 빼고, 새 4주 루틴은 NEW_ROUTINE_MIN_RATINGS번 쌓였을 때만 뺀다.
    """
    return set(
        ExercisePreference.objects.filter(
            user=user, rating_count__gte=min_ratings, rating_avg__lt=DISLIKED_RATING
        ).values_list("exercise_id", flat=True)
    )


def select_candidates(profile, extra_pain_areas=(), exclude_ids=()):
    """프로필 조건에 맞는 운동을 근육별로 골고루 골라 돌려준다.

    전체 운동을 AI에 보내지 않고 수준, 장소, 종류, 통증 부위로 먼저 거른다 (명세서 11.2).
    """
    pain_areas = normalize_pain_areas([*profile.pain_areas, *extra_pain_areas])
    focus = set(normalize_muscles(profile.focus_muscles))
    levels = LEVELS_BY_PROFILE.get(profile.level, {"beginner"})
    equipment = GYM_EQUIPMENT if profile.location == "GYM" else HOME_EQUIPMENT

    categories = {"strength"}
    if profile.level != "BEGINNER":
        categories.add("powerlifting")
    if profile.goal in {"WEIGHT_LOSS", "FITNESS"}:
        categories.add("plyometrics")

    by_muscle = {}
    queryset = Exercise.objects.filter(
        is_active=True, category__in=categories, level__in=levels, equipment__in=equipment
    ).exclude(pk__in=exclude_ids)
    for exercise in queryset:
        if exercise.primary_muscles and not is_risky(exercise, pain_areas):
            by_muscle.setdefault(exercise.primary_muscles[0], []).append(exercise)

    candidates = []
    for muscle, exercises in sorted(by_muscle.items()):
        if muscle in MINOR_MUSCLES and muscle not in focus:
            continue
        # 기본 운동 → 점프 동작이 아닌 것 → 사진 있는 것 → 복합 운동 → 이름이 짧은(기본형) 것 순서
        exercises.sort(key=lambda e: (
            e.external_id not in COMMON_EXERCISES, e.category == "plyometrics", not e.image_paths,
            e.mechanic != "compound", len(e.name_en), e.id,
        ))
        limit = CANDIDATES_PER_FOCUS_MUSCLE if muscle in focus else CANDIDATES_PER_MUSCLE
        candidates.extend(exercises[:limit])
    return candidates


# ----------------------------------------------------------------------
# 계획 조회
# ----------------------------------------------------------------------


def workout_days():
    """WorkoutDaySerializer가 추가 쿼리 없이 쓰도록 미리 불러온 WorkoutDay 쿼리셋."""
    return WorkoutDay.objects.select_related("week").prefetch_related(
        Prefetch(
            "planned_exercises",
            queryset=PlannedExercise.objects.select_related("exercise", "replaced_from"),
        ),
        "sessions",
    )


def get_current_plan(user):
    return (
        WorkoutPlan.objects.filter(user=user, status=WorkoutPlan.Status.ACTIVE)
        .prefetch_related("weeks", Prefetch("weeks__days", queryset=workout_days()))
        .first()
    )


def get_today_workout_day(user):
    """오늘 날짜(KST)의 운동일. 쉬는 날이거나 플랜이 없으면 None."""
    return workout_days().filter(
        week__plan__user=user,
        week__plan__status=WorkoutPlan.Status.ACTIVE,
        scheduled_date=timezone.localdate(),
    ).first()


# ----------------------------------------------------------------------
# 수행 기록 조회
# ----------------------------------------------------------------------


def worked_today(user):
    """오늘 시작했거나 마친 운동이 있는지. 운동을 옮겨서 하는 것은 하루에 하나까지다. (김유민)"""
    today = timezone.localdate()
    return WorkoutSession.objects.filter(user=user).filter(Q(started_at__date=today) | Q(ended_at__date=today)).exists()


def workout_sessions(user):
    """본인 세션만. 다른 사용자의 세션은 여기서 걸러져 404가 된다."""
    return (
        WorkoutSession.objects.filter(user=user)
        .select_related("workout_day")
        .prefetch_related(
            Prefetch(
                "exercise_logs",
                queryset=ExerciseLog.objects.select_related("exercise").prefetch_related("sets"),
            )
        )
    )


def posted_session_ids(user):
    """커뮤니티에 후기로 올린 세션 id."""
    post_model = apps.get_model("community", "CommunityPost")
    return set(
        post_model.objects.filter(workout_session__user=user).values_list("workout_session_id", flat=True)
    )
