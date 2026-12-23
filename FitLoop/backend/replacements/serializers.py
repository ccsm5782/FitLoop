from rest_framework import serializers

from exercises.serializers import ExerciseSummarySerializer
from workouts.models import PainArea

from .models import ReplaceReason
from .services import pain_warnings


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


class AddExerciseRequestSerializer(serializers.Serializer):
    """POST /api/workout-days/{id}/exercises/"""

    exercise_id = serializers.IntegerField()


class AddableExerciseSerializer(ExerciseSummarySerializer):
    """운동 추가 창의 한 줄. pain_areas는 프로필 통증 부위 중 부담을 줄 수 있는 곳, in_day는 오늘 이미 있는지."""

    pain_areas = serializers.SerializerMethodField()
    in_day = serializers.SerializerMethodField()

    class Meta(ExerciseSummarySerializer.Meta):
        fields = (*ExerciseSummarySerializer.Meta.fields, "pain_areas", "in_day")

    def get_pain_areas(self, obj):
        return pain_warnings(obj, self.context["pain_areas"])

    def get_in_day(self, obj):
        return obj.id in self.context["in_day"]

