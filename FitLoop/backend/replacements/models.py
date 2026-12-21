from django.conf import settings
from django.db import models

from workouts.models import PainArea


class ReplaceReason(models.TextChoices):
    NO_EQUIPMENT = "NO_EQUIPMENT", "기구 없음"
    PAIN = "PAIN", "통증"
    PREFERENCE = "PREFERENCE", "선호"


class ReplacementHistory(models.Model):
    """운동 교체 기록 (명세서 8절). 교체 자체는 PlannedExercise.exercise와 replaced_from을 바꾼다."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="replacement_histories")
    # 플랜을 다시 만들어 일정이 지워져도 교체 기록은 남긴다
    workout_day = models.ForeignKey(
        "workouts.WorkoutDay", on_delete=models.SET_NULL, null=True, blank=True, related_name="replacement_histories"
    )
    from_exercise = models.ForeignKey("exercises.Exercise", on_delete=models.PROTECT, related_name="+")
    to_exercise = models.ForeignKey("exercises.Exercise", on_delete=models.PROTECT, related_name="+")
    reason = models.CharField(max_length=20, choices=ReplaceReason.choices)
    pain_area = models.CharField(max_length=12, choices=PainArea.choices, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user_id}: {self.from_exercise} → {self.to_exercise} ({self.reason})"
