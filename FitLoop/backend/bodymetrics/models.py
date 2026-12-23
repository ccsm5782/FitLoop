from django.conf import settings
from django.db import models


class BodyComposition(models.Model):
    """사용자가 확인한 체성분 수치. 원본 이미지와 그 경로는 저장하지 않는다."""

    class Source(models.TextChoices):
        IMAGE = "IMAGE", "이미지 분석"
        MANUAL = "MANUAL", "직접 입력"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="body_compositions")
    measured_at = models.DateField()
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1)
    # 결과지 머리글의 신장. 저장하면 프로필 키도 바뀐다 (profiles/services.py)
    height_cm = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    skeletal_muscle_mass_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    body_fat_mass_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    body_fat_percentage = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    bmi = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    inbody_score = models.PositiveSmallIntegerField(null=True, blank=True)
    # 부위별 근육 분석. {"trunk": {"kg": 24.1, "level": "NORMAL"}, ...} 형식이고 없으면 null이다
    segmental_muscle = models.JSONField(null=True, blank=True)
    extraction_confidence = models.FloatField(null=True, blank=True)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.MANUAL)
    user_confirmed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["measured_at", "id"]

    def __str__(self):
        return f"{self.user_id}: {self.measured_at} {self.weight_kg}kg"
