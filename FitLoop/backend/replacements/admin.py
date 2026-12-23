from django.contrib import admin

from .models import ReplacementHistory


@admin.register(ReplacementHistory)
class ReplacementHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "from_exercise", "to_exercise", "reason", "pain_area", "created_at")
    list_filter = ("reason",)
