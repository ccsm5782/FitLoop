from django.contrib import admin

from .models import Exercise


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ("id", "name_en", "name_ko", "equipment", "level", "is_active")
    list_filter = ("category", "level", "equipment", "is_active")
    search_fields = ("external_id", "name_en", "name_ko")
