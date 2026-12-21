from django.contrib import admin

from .models import (
    ExerciseLog,
    ExercisePreference,
    PlannedExercise,
    PlanWeek,
    SetLog,
    WorkoutDay,
    WorkoutPlan,
    WorkoutSession,
)


@admin.register(WorkoutSession)
class WorkoutSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "workout_day", "status", "started_at", "ended_at")
    list_filter = ("status",)


admin.site.register([WorkoutPlan, PlanWeek, WorkoutDay, PlannedExercise, ExerciseLog, SetLog, ExercisePreference])
