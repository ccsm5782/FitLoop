from django.contrib import admin

from .models import BodyComposition


@admin.register(BodyComposition)
class BodyCompositionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "measured_at", "weight_kg", "source")
    list_filter = ("source",)
