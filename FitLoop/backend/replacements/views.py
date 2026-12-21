from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from exercises.models import Exercise
from exercises.serializers import ExerciseSummarySerializer
from workouts.models import WorkoutDay
from workouts.serializers import PlannedExerciseSerializer

from . import services
from .serializers import AlternativeQuerySerializer, ReplaceRequestSerializer


def own_day(user, pk):
    return get_object_or_404(WorkoutDay.objects.select_related("week__plan"), pk=pk, week__plan__user=user)


class AlternativesView(APIView):
    """대체 후보 상위 5개 (docs/api-samples/exercises/alternatives.json)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        original = get_object_or_404(Exercise, pk=pk, is_active=True)
        query = AlternativeQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        params = query.validated_data

        exclude_ids = ()
        if params.get("workout_day_id"):
            day = own_day(request.user, params["workout_day_id"])
            exclude_ids = set(day.planned_exercises.values_list("exercise_id", flat=True))

        alternatives = services.find_alternatives(
            request.user, original, params.get("reason"), params.get("pain_area"), exclude_ids
        )
        return Response([
            {"score": value, "exercise": ExerciseSummarySerializer(exercise).data}
            for value, exercise in alternatives
        ])


class ReplaceView(APIView):
    """계획한 운동 하나를 바꾼다 (docs/api-samples/workouts/replace.json)."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        day = own_day(request.user, pk)
        body = ReplaceRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        data = body.validated_data

        planned = get_object_or_404(day.planned_exercises.select_related("exercise"), pk=data["planned_exercise_id"])
        to_exercise = get_object_or_404(Exercise, pk=data["to_exercise_id"], is_active=True)
        planned = services.replace_exercise(
            request.user, day, planned, to_exercise, data["reason"], data.get("pain_area")
        )
        return Response(PlannedExerciseSerializer(planned).data)
