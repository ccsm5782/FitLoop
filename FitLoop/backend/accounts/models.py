from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    nickname = models.CharField(
        max_length=30,
        unique=True,
    )

    # createsuperuser에서 닉네임도 묻는다 (빈 닉네임 중복으로 두 번째 관리자 생성이 실패하던 문제)
    REQUIRED_FIELDS = ["email", "nickname"]

    def __str__(self):
        return self.nickname
