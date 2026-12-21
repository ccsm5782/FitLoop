from rest_framework import serializers

from workouts.models import PainArea

from .models import ReplaceReason


class AlternativeQuerySerializer(serializers.Serializer):
    """GET /api/exercises/{id}/alternatives/?reason=&pain_area=&workout_day_id="""

    reason = serializers.ChoiceField(choices=ReplaceReason.choices, required=False)
    pain_area = serializers.ChoiceField(choices=PainArea.choices, required=False)
    # 주면 그날 이미 계획에 있는 운동을 후보에서 뺀다
    workout_day_id = serializers.IntegerField(required=False)


class ReplaceRequestSerializer(serializers.Serializer):
    """POST /api/workout-days/{id}/replace/ (docs/api-samples/workouts/replace.request.json)"""

    planned_exercise_id = serializers.IntegerField()
    to_exercise_id = serializers.IntegerField()
    reason = serializers.ChoiceField(choices=ReplaceReason.choices)
    pain_area = serializers.ChoiceField(choices=PainArea.choices, required=False, allow_null=True)

    def validate(self, attrs):
        if attrs["reason"] == ReplaceReason.PAIN and not attrs.get("pain_area"):
            raise serializers.ValidationError({"pain_area": ["통증 때문에 바꿀 때는 통증 부위를 골라 주세요."]})
        return attrs
