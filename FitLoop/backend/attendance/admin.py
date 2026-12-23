from django.contrib import admin

from .models import Attendance


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "date", "workout_day", "achieved_at")
    list_filter = ("date",)
    search_fields = ("user__username", "user__nickname")
