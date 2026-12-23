from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from exercises.models import Exercise
from profiles.models import UserProfile


class PainArea(models.TextChoices):
    NECK = "NECK", "목"
    SHOULDER = "SHOULDER", "어깨"
    ELBOW = "ELBOW", "팔꿈치"
    WRIST = "WRIST", "손목"
    LOWER_BACK = "LOWER_BACK", "허리"
    HIP = "HIP", "고관절"
    KNEE = "KNEE", "무릎"
    ANKLE = "ANKLE", "발목"


# ----------------------------------------------------------------------
# 계획: WorkoutPlan 1:N PlanWeek 1:N WorkoutDay 1:N PlannedExercise
# ----------------------------------------------------------------------


class WorkoutPlan(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "진행 중"
        ARCHIVED = "ARCHIVED", "보관됨"

    class Source(models.TextChoices):
        AI = "AI", "AI 생성"
        MANUAL = "MANUAL", "직접 작성"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workout_plans")
    title = models.CharField(max_length=100)
    goal = models.CharField(max_length=20, choices=UserProfile.Goal.choices)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.AI)
    generation_version = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            # 진행 중인 플랜은 사용자당 하나. 새로 만들면 이전 플랜은 ARCHIVED로 바꾼다.
            models.UniqueConstraint(
                fields=["user"], condition=models.Q(status="ACTIVE"), name="unique_active_plan_per_user"
            ),
        ]

    def __str__(self):
        return self.title


class PlanWeek(models.Model):
    plan = models.ForeignKey(WorkoutPlan, on_delete=models.CASCADE, related_name="weeks")
    week_number = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(4)])
    focus = models.CharField(max_length=200, blank=True)
    adjustment_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["week_number"]
        constraints = [
            models.UniqueConstraint(fields=["plan", "week_number"], name="unique_week_per_plan"),
        ]

    def __str__(self):
        return f"{self.plan} {self.week_number}주차"


class WorkoutDay(models.Model):
    class Status(models.TextChoices):
        PLANNED = "PLANNED", "예정"
        IN_PROGRESS = "IN_PROGRESS", "진행 중"
        COMPLETED = "COMPLETED", "완료"
        SKIPPED = "SKIPPED", "건너뜀"

    week = models.ForeignKey(PlanWeek, on_delete=models.CASCADE, related_name="days")
    scheduled_date = models.DateField()
    title = models.CharField(max_length=100)
    estimated_minutes = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNED)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["scheduled_date"]
        constraints = [
            models.UniqueConstraint(fields=["week", "scheduled_date"], name="unique_day_per_week"),
        ]

    def __str__(self):
        return f"{self.scheduled_date} {self.title}"


class PlannedExercise(models.Model):
    """WorkoutDay M:N Exercise 중간 모델."""

    workout_day = models.ForeignKey(WorkoutDay, on_delete=models.CASCADE, related_name="planned_exercises")
    exercise = models.ForeignKey(Exercise, on_delete=models.PROTECT, related_name="planned_exercises")
    order = models.PositiveSmallIntegerField()
    target_sets = models.PositiveSmallIntegerField()
    target_reps_min = models.PositiveSmallIntegerField()
    target_reps_max = models.PositiveSmallIntegerField()
    target_weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    rest_seconds = models.PositiveSmallIntegerField()
    notes = models.TextField(blank=True)
    is_required = models.BooleanField(default=True)
    # 교체하면 같은 행의 exercise를 새 운동으로 바꾸고, 원래 운동을 여기에 남긴다 (workouts/replace.json)
    replaced_from = models.ForeignKey(
        Exercise, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    # 사용자가 운동 화면에서 직접 추가한 운동. 기록하기 전이면 뺄 수 있다 (replacements/services.py)
    is_added = models.BooleanField(default=False)

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(fields=["workout_day", "order"], name="unique_order_per_day"),
        ]

    def __str__(self):
        return f"{self.order}. {self.exercise}"


# ----------------------------------------------------------------------
# 수행: WorkoutSession 1:N ExerciseLog 1:N SetLog
# ----------------------------------------------------------------------


class WorkoutSession(models.Model):
    """운동 한 번의 수행 기록. 커뮤니티 후기는 status=COMPLETED인 본인 세션만 참조한다."""

    class Status(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "진행 중"
        COMPLETED = "COMPLETED", "완료"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workout_sessions")
    workout_day = models.ForeignKey(WorkoutDay, on_delete=models.CASCADE, related_name="sessions")
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.IN_PROGRESS)
    overall_rpe = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    fatigue = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    pain_occurred = models.BooleanField(default=False)
    pain_area = models.CharField(max_length=12, choices=PainArea.choices, null=True, blank=True)
    feedback_note = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at", "-id"]
        constraints = [
            # 시작 버튼을 두 번 눌러도 진행 중인 세션은 하나만 생긴다
            models.UniqueConstraint(
                fields=["workout_day"], condition=models.Q(status="IN_PROGRESS"), name="unique_open_session_per_day"
            ),
        ]

    def __str__(self):
        return f"{self.workout_day} ({self.get_status_display()})"


class ExerciseLog(models.Model):
    session = models.ForeignKey(WorkoutSession, on_delete=models.CASCADE, related_name="exercise_logs")
    planned_exercise = models.ForeignKey(
        PlannedExercise, on_delete=models.SET_NULL, null=True, blank=True, related_name="logs"
    )
    # 계획이 나중에 교체돼도 실제로 수행한 운동이 남도록 따로 저장한다
    exercise = models.ForeignKey(Exercise, on_delete=models.PROTECT, related_name="exercise_logs")
    satisfaction = models.PositiveSmallIntegerField(validators=[MaxValueValidator(5)])
    rpe = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    pain_occurred = models.BooleanField(default=False)
    pain_area = models.CharField(max_length=12, choices=PainArea.choices, null=True, blank=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["session", "planned_exercise"], name="unique_log_per_planned_exercise"),
        ]

    def __str__(self):
        return f"{self.session_id}: {self.exercise}"


class SetLog(models.Model):
    exercise_log = models.ForeignKey(ExerciseLog, on_delete=models.CASCADE, related_name="sets")
    set_number = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    weight_kg = models.DecimalField(max_digits=6, decimal_places=2, validators=[MinValueValidator(0)])
    reps = models.PositiveSmallIntegerField()
    completed = models.BooleanField(default=False)

    class Meta:
        ordering = ["set_number"]
        constraints = [
            models.UniqueConstraint(fields=["exercise_log", "set_number"], name="unique_set_per_log"),
        ]

    def __str__(self):
        return f"{self.set_number}세트 {self.weight_kg}kg x {self.reps}"


# ----------------------------------------------------------------------
# 선호도: User M:N Exercise
# ----------------------------------------------------------------------


class ExercisePreference(models.Model):
    """만족도와 교체 이력을 누적하는 User M:N Exercise 중간 모델."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="exercise_preferences")
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="preferences")
    rating_avg = models.FloatField(default=0)
    rating_count = models.PositiveIntegerField(default=0)
    last_rating = models.PositiveSmallIntegerField(null=True, blank=True)
    # 이 운동을 다른 운동으로 바꾼 횟수 / 다른 운동에서 이 운동으로 바꾼 횟수
    replace_out_count = models.PositiveIntegerField(default=0)
    replace_in_count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "exercise"], name="unique_preference_per_exercise"),
        ]

    def __str__(self):
        return f"{self.user_id}: {self.exercise} {self.rating_avg:.1f}"
