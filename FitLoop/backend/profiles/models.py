from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class UserProfile(models.Model):
    class Gender(models.TextChoices):
        MALE = "MALE", "남성"
        FEMALE = "FEMALE", "여성"
        OTHER = "OTHER", "기타/미응답"

    class Goal(models.TextChoices):
        WEIGHT_LOSS = "WEIGHT_LOSS", "체중 감량"
        HYPERTROPHY = "HYPERTROPHY", "근육 증가"
        FITNESS = "FITNESS", "체력 향상"
        HEALTH = "HEALTH", "건강 관리"

    class Level(models.TextChoices):
        BEGINNER = "BEGINNER", "초급"
        INTERMEDIATE = "INTERMEDIATE", "중급"
        ADVANCED = "ADVANCED", "고급"

    class Location(models.TextChoices):
        GYM = "GYM", "헬스장"
        HOME = "HOME", "집"
        OUTDOOR = "OUTDOOR", "야외"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    birth_year = models.PositiveSmallIntegerField(validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    gender = models.CharField(max_length=10, choices=Gender.choices, default=Gender.OTHER)
    height_cm = models.DecimalField(max_digits=5, decimal_places=1, validators=[MinValueValidator(50), MaxValueValidator(250)])
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1, validators=[MinValueValidator(20), MaxValueValidator(400)])
    goal = models.CharField(max_length=20, choices=Goal.choices)
    level = models.CharField(max_length=20, choices=Level.choices)
    days_per_week = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(7)])
    # 운동하고 싶은 요일(0=월 ~ 6=일). 비어 있으면 플랜 시작일부터 쉬는 날이 고르게 들어가게 나눈다
    preferred_weekdays = models.JSONField(default=list, blank=True)
    minutes_per_session = models.PositiveSmallIntegerField(validators=[MinValueValidator(20), MaxValueValidator(180)])
    location = models.CharField(max_length=10, choices=Location.choices)
    focus_muscles = models.JSONField(default=list, blank=True)
    pain_areas = models.JSONField(default=list, blank=True)
    pain_note = models.TextField(blank=True)
    disclaimer_agreed_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.nickname} profile"
