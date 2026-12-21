from django.db import models


class Exercise(models.Model):
    external_id = models.CharField(max_length=255, unique=True)
    name_en = models.CharField(max_length=255)
    name_ko = models.CharField(max_length=255, blank=True, null=True)
    force = models.CharField(max_length=50, blank=True)
    level = models.CharField(max_length=50, blank=True)
    mechanic = models.CharField(max_length=50, blank=True)
    equipment = models.CharField(max_length=100, blank=True)
    primary_muscles = models.JSONField(default=list, blank=True)
    secondary_muscles = models.JSONField(default=list, blank=True)
    instructions = models.JSONField(default=list, blank=True)
    category = models.CharField(max_length=100, blank=True)
    image_paths = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name_ko or self.name_en
