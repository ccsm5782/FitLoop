from rest_framework import serializers

from exercises.serializers import ExerciseSummarySerializer

from .models import (
    ExerciseLog,
    PainArea,
    PlannedExercise,
    PlanWeek,
    SetLog,
    WorkoutDay,
    WorkoutPlan,
    WorkoutSession,
)
from .selectors import estimate_minutes, is_hold, posted_session_ids

# ----------------------------------------------------------------------
# 계획 (docs/api-samples/workouts/plan.json, today.json)
# ----------------------------------------------------------------------


class PlannedExerciseSerializer(serializers.ModelSerializer):
    exercise = ExerciseSummarySerializer(read_only=True)
    target_weight = serializers.FloatField(read_only=True)
    is_hold = serializers.SerializerMethodField()
    replaced_from = serializers.SerializerMethodField()

    class Meta:
        model = PlannedExercise
        fields = (
            "id", "order", "exercise", "target_sets", "target_reps_min",
            "target_reps_max", "target_weight", "rest_seconds", "notes",
            "is_required", "is_hold", "replaced_from", "is_added",
        )

    def get_is_hold(self, obj):
        # true면 target_reps는 횟수가 아니라 초다 (플랭크 등)
        return is_hold(obj.exercise)

    def get_replaced_from(self, obj):
        original = obj.replaced_from
        if original is None:
            return None
        return {"exercise_id": original.id, "name_en": original.name_en, "name_ko": original.name_ko}


class WorkoutDaySerializer(serializers.ModelSerializer):
    plan_id = serializers.IntegerField(source="week.plan_id", read_only=True)
    week_number = serializers.IntegerField(source="week.week_number", read_only=True)
    estimated_minutes = serializers.SerializerMethodField()
    session_id = serializers.SerializerMethodField()
    exercises = PlannedExerciseSerializer(source="planned_exercises", many=True, read_only=True)

    class Meta:
        model = WorkoutDay
        fields = (
            "id", "plan_id", "week_number", "scheduled_date", "title",
            "estimated_minutes", "status", "session_id", "exercises",
        )

    def get_estimated_minutes(self, obj):
        # 저장된 AI 값 대신 지금 계획으로 계산해서, 운동을 바꾸거나 추가해도 맞는다
        return estimate_minutes(obj)

    def get_session_id(self, obj):
        # 가장 최근 세션. 진행 중이면 이어서 하고, 완료했으면 결과를 보여준다.
        return max((session.id for session in obj.sessions.all()), default=None)


class PlanWeekSerializer(serializers.ModelSerializer):
    days = WorkoutDaySerializer(many=True, read_only=True)

    class Meta:
        model = PlanWeek
        fields = ("id", "week_number", "focus", "adjustment_reason", "days")


class WorkoutPlanSerializer(serializers.ModelSerializer):
    weeks = PlanWeekSerializer(many=True, read_only=True)

    class Meta:
        model = WorkoutPlan
        fields = (
            "id", "title", "goal", "start_date", "end_date", "status",
            "source", "generation_version", "created_at", "weeks",
        )


# ----------------------------------------------------------------------
# 수행 기록 응답 (sessions_completed.json, session_complete.json)
# ----------------------------------------------------------------------


class SetLogSerializer(serializers.ModelSerializer):
    weight_kg = serializers.FloatField(read_only=True)

    class Meta:
        model = SetLog
        fields = ("set_number", "weight_kg", "reps", "completed")


class ExerciseLogSerializer(serializers.ModelSerializer):
    exercise = ExerciseSummarySerializer(read_only=True)
    is_hold = serializers.SerializerMethodField()
    completed_sets = serializers.SerializerMethodField()
    sets = SetLogSerializer(many=True, read_only=True)

    class Meta:
        model = ExerciseLog
        fields = (
            "id", "exercise", "is_hold", "satisfaction", "rpe", "pain_occurred",
            "pain_area", "completed_sets", "sets",
        )

    def get_is_hold(self, obj):
        # true면 sets의 reps는 횟수가 아니라 초
        return is_hold(obj.exercise)

    def get_completed_sets(self, obj):
        return sum(item.completed for item in obj.sets.all())


class ExerciseLogDetailSerializer(ExerciseLogSerializer):
    """수행 화면용. 어떤 계획 종목의 기록인지와 메모가 더 들어간다."""

    class Meta(ExerciseLogSerializer.Meta):
        fields = (*ExerciseLogSerializer.Meta.fields, "planned_exercise_id", "note")


class SessionSummarySerializer(serializers.ModelSerializer):
    total_volume_kg = serializers.SerializerMethodField()

    class Meta:
        model = WorkoutSession
        fields = (
            "id", "workout_day_id", "status", "started_at", "ended_at",
            "overall_rpe", "total_volume_kg",
        )

    def get_total_volume_kg(self, obj):
        # 완료한 세트만 더한다 (명세서 15절)
        return float(sum(
            item.weight_kg * item.reps
            for log in obj.exercise_logs.all()
            for item in log.sets.all()
            if item.completed
        ))


class SessionDetailSerializer(SessionSummarySerializer):
    is_posted = serializers.SerializerMethodField()
    workout_day = WorkoutDaySerializer(read_only=True)
    exercise_logs = ExerciseLogDetailSerializer(many=True, read_only=True)

    class Meta(SessionSummarySerializer.Meta):
        fields = (*SessionSummarySerializer.Meta.fields, "is_posted", "workout_day", "exercise_logs")

    def get_is_posted(self, obj):
        return obj.id in posted_session_ids(obj.user)


class CompletedSessionSerializer(SessionSummarySerializer):
    title = serializers.CharField(source="workout_day.title", read_only=True)
    workout_date = serializers.DateField(source="workout_day.scheduled_date", read_only=True)
    is_posted = serializers.SerializerMethodField()
    exercise_logs = ExerciseLogSerializer(many=True, read_only=True)

    class Meta(SessionSummarySerializer.Meta):
        fields = (
            "id", "workout_day_id", "title", "workout_date", "started_at",
            "ended_at", "status", "overall_rpe", "total_volume_kg",
            "is_posted", "exercise_logs",
        )

    def get_is_posted(self, obj):
        return obj.id in self.context["posted_ids"]


# ----------------------------------------------------------------------
# 입력
# ----------------------------------------------------------------------


class PainInputSerializer(serializers.Serializer):
    pain_occurred = serializers.BooleanField(default=False)
    pain_area = serializers.ChoiceField(choices=PainArea.choices, allow_null=True, default=None)

    def validate(self, attrs):
        if attrs["pain_occurred"] and not attrs["pain_area"]:
            raise serializers.ValidationError({"pain_area": ["통증 부위를 선택해 주세요."]})
        if not attrs["pain_occurred"]:
            attrs["pain_area"] = None
        return attrs


class SetInputSerializer(serializers.Serializer):
    set_number = serializers.IntegerField(min_value=1, max_value=30)
    weight_kg = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=0, max_value=1000)
    reps = serializers.IntegerField(min_value=0, max_value=1000)
    completed = serializers.BooleanField(default=False)


class ExerciseLogInputSerializer(PainInputSerializer):
    planned_exercise_id = serializers.IntegerField()
    satisfaction = serializers.IntegerField(min_value=0, max_value=5)
    rpe = serializers.IntegerField(min_value=1, max_value=10, allow_null=True, default=None)
    note = serializers.CharField(allow_blank=True, max_length=500, default="")
    sets = SetInputSerializer(many=True, allow_empty=False)

    def validate_planned_exercise_id(self, value):
        day = self.context["session"].workout_day
        planned = day.planned_exercises.select_related("exercise").filter(pk=value).first()
        if planned is None:
            raise serializers.ValidationError("이 운동일의 계획에 없는 운동입니다.")
        return planned

    def validate_sets(self, value):
        numbers = [item["set_number"] for item in value]
        if len(numbers) != len(set(numbers)):
            raise serializers.ValidationError("세트 번호가 겹칩니다.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        attrs["planned_exercise"] = attrs.pop("planned_exercise_id")
        return attrs


class SessionCompleteInputSerializer(PainInputSerializer):
    overall_rpe = serializers.IntegerField(min_value=1, max_value=10, allow_null=True, default=None)
    fatigue = serializers.IntegerField(min_value=1, max_value=10, allow_null=True, default=None)
    feedback_note = serializers.CharField(allow_blank=True, max_length=1000, default="")
