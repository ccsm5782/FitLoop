from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    nickname = models.CharField(
        max_length=30,
        unique=True,
    )

    def __str__(self):
        return self.nickname
