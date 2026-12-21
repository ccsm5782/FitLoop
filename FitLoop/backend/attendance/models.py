from django.conf import settings
from django.db import models


class Attendance(models.Model):
    """하루의 필수 운동을 모두 마치고 운동을 완료한 날. 같은 날은 한 번만 센다 (명세서 14절)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendances")
    # 운동을 완료한 날 (Asia/Seoul). 예정일이 아니라 실제로 한 날로 연속 운동일을 센다
    date = models.DateField()
    # 플랜을 다시 만들어 운동 일정이 지워져도 출석 기록은 남긴다
    workout_day = models.ForeignKey(
        "workouts.WorkoutDay", on_delete=models.SET_NULL, null=True, blank=True, related_name="attendances"
    )
    achieved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["user", "date"], name="unique_attendance_per_day"),
        ]

    def __str__(self):
        return f"{self.user} {self.date}"
