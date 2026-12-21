from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import BodyComposition
from .services import VALUE_RANGES


def value_field(name, digits, **options):
    _, low, high = VALUE_RANGES[name]
    return serializers.DecimalField(
        max_digits=digits, decimal_places=1, min_value=Decimal(str(low)), max_value=Decimal(str(high)), **options
    )


class BodyCompositionSerializer(serializers.ModelSerializer):
    weight_kg = value_field("weight_kg", 5)
    skeletal_muscle_mass_kg = value_field("skeletal_muscle_mass_kg", 5, allow_null=True, default=None)
    body_fat_mass_kg = value_field("body_fat_mass_kg", 5, allow_null=True, default=None)
    body_fat_percentage = value_field("body_fat_percentage", 4, allow_null=True, default=None)
    bmi = value_field("bmi", 4, allow_null=True, default=None)
    extraction_confidence = serializers.FloatField(
        min_value=0, max_value=1, allow_null=True, default=None, write_only=True
    )

    class Meta:
        model = BodyComposition
        fields = (
            "id", "measured_at", "weight_kg", "skeletal_muscle_mass_kg",
            "body_fat_mass_kg", "body_fat_percentage", "bmi", "source",
            "created_at", "extraction_confidence",
        )
        read_only_fields = ("created_at",)

    def validate_measured_at(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("측정 날짜는 오늘 이후일 수 없습니다.")
        return value

    def to_representation(self, instance):
        # 체성분은 숫자로 응답한다 (docs/api-samples/body/body_compositions.json)
        data = super().to_representation(instance)
        for name in VALUE_RANGES:
            data[name] = None if data[name] is None else float(data[name])
        return data
