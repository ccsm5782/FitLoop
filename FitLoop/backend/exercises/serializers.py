from django.templatetags.static import static
from rest_framework import serializers

from .models import Exercise


class ExerciseSummarySerializer(serializers.ModelSerializer):
    image_urls = serializers.SerializerMethodField()

    class Meta:
        model = Exercise
        fields = (
            "id", "name_en", "name_ko", "equipment",
            "primary_muscles", "image_urls",
        )

    def get_image_urls(self, obj):
        return [static(f"exercises/{path.lstrip('/')}") for path in obj.image_paths]


class ExerciseDetailSerializer(ExerciseSummarySerializer):
    class Meta(ExerciseSummarySerializer.Meta):
        fields = (
            "id", "external_id", "name_en", "name_ko", "level",
            "category", "mechanic", "force", "equipment",
            "primary_muscles", "secondary_muscles", "instructions",
            "image_urls",
        )
