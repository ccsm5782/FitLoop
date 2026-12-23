import math
from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import BodyComposition
from .services import LEVELS, SCORE_RANGE, SEGMENTS, VALUE_RANGES


def value_field(name, digits, **options):
    _, low, high = VALUE_RANGES[name]
    return serializers.DecimalField(
        max_digits=digits, decimal_places=1, min_value=Decimal(str(low)), max_value=Decimal(str(high)), **options
    )


class BodyCompositionSerializer(serializers.ModelSerializer):
    height_cm = value_field("height_cm", 4, allow_null=True, default=None)
    weight_kg = value_field("weight_kg", 5)
    skeletal_muscle_mass_kg = value_field("skeletal_muscle_mass_kg", 5, allow_null=True, default=None)
    body_fat_mass_kg = value_field("body_fat_mass_kg", 5, allow_null=True, default=None)
    body_fat_percentage = value_field("body_fat_percentage", 4, allow_null=True, default=None)
    bmi = value_field("bmi", 4, allow_null=True, default=None)
    inbody_score = serializers.IntegerField(
        min_value=SCORE_RANGE[0], max_value=SCORE_RANGE[1], allow_null=True, default=None
    )
    segmental_muscle = serializers.JSONField(allow_null=True, default=None)
    extraction_confidence = serializers.FloatField(
        min_value=0, max_value=1, allow_null=True, default=None, write_only=True
    )

    class Meta:
        model = BodyComposition
        fields = (
            "id", "measured_at", "height_cm", "weight_kg", "skeletal_muscle_mass_kg",
            "body_fat_mass_kg", "body_fat_percentage", "bmi", "inbody_score", "segmental_muscle", "source",
            "created_at", "extraction_confidence",
        )
        read_only_fields = ("created_at",)

    def validate_measured_at(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("측정 날짜는 오늘 이후일 수 없습니다.")
        return value

    def validate_segmental_muscle(self, value):
        """다섯 부위의 kg과 등급을 검사해 같은 형식으로 저장한다. 하나도 없으면 null."""
        if value is None:
            return None
        if not isinstance(value, dict) or set(value) - set(SEGMENTS):
            raise serializers.ValidationError("부위별 근육 분석 형식이 올바르지 않습니다.")
        cleaned = {}
        for key, (label, low, high) in SEGMENTS.items():
            item = value.get(key) or {}
            if not isinstance(item, dict) or set(item) - {"kg", "level"}:
                raise serializers.ValidationError("부위별 근육 분석 형식이 올바르지 않습니다.")
            kg, level = item.get("kg"), item.get("level")
            if kg == "":
                kg = None
            if kg is not None:
                try:
                    if isinstance(kg, bool):
                        raise TypeError
                    kg = round(float(kg), 1)
                except (TypeError, ValueError):
                    raise serializers.ValidationError(f"{label} 근육량은 숫자로 입력해 주세요.") from None
                if not math.isfinite(kg) or not low <= kg <= high:
                    raise serializers.ValidationError(f"{label} 근육량은 {low}~{high}kg 사이로 입력해 주세요.")
            if level in ("", None):
                level = None
            elif level not in LEVELS:
                raise serializers.ValidationError(f"{label} 등급을 다시 골라 주세요.")
            cleaned[key] = {"kg": kg, "level": level}
        if all(item["kg"] is None and item["level"] is None for item in cleaned.values()):
            return None
        return cleaned

    def to_representation(self, instance):
        # 체성분은 숫자로 응답한다 (docs/api-samples/body/body_compositions.json)
        data = super().to_representation(instance)
        for name in VALUE_RANGES:
            data[name] = None if data[name] is None else float(data[name])
        return data
