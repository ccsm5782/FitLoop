from django.db.models import Case, Q, Value, When
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from exercises.models import Exercise
from exercises.selectors import filter_exercises
from exercises.serializers import ExerciseSummarySerializer
from profiles.models import UserProfile
from workouts.models import WorkoutDay
from workouts.selectors import COMMON_EXERCISES, normalize_pain_areas, workout_days
from workouts.serializers import PlannedExerciseSerializer, WorkoutDaySerializer

from . import services
from .serializers import (
    AddableExerciseSerializer,
    AddExerciseRequestSerializer,
    AlternativeQuerySerializer,
    ReplaceRequestSerializer,
)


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


# ----------------------------------------------------------------------
# 운동 화면에서 운동 추가
# ----------------------------------------------------------------------


class AddableExercisesView(generics.ListAPIView):
    """운동 추가 창의 목록. 전체 운동에서 이름과 주동근으로 찾고, 통증 부위에 부담이 되면 알려 준다."""

    permission_classes = [IsAuthenticated]
    serializer_class = AddableExerciseSerializer

    def get_day(self):
        if not hasattr(self, "_day"):
            self._day = own_day(self.request.user, self.kwargs["pk"])
        return self._day

    def get_queryset(self):
        self.get_day()
        queryset = filter_exercises(Exercise.objects.filter(is_active=True), self.request.query_params)
        # 널리 쓰는 기본 운동 → 한글 이름이 있는 운동 → 나머지 순서로 보여 준다
        rank = Case(
            When(external_id__in=COMMON_EXERCISES, then=Value(0)),
            When(Q(name_ko="") | Q(name_ko__isnull=True), then=Value(2)),
            default=Value(1),
        )
        return queryset.annotate(rank=rank).order_by("rank", "name_ko", "name_en")

    def get_serializer_context(self):
        profile = UserProfile.objects.filter(user=self.request.user).first()
        return {
            **super().get_serializer_context(),
            "pain_areas": normalize_pain_areas(profile.pain_areas if profile else []),
            "in_day": set(self.get_day().planned_exercises.values_list("exercise_id", flat=True)),
        }


class DayExercisesView(APIView):
    """오늘 운동의 맨 뒤에 운동을 추가한다. 세트·횟수·중량은 지난 기록, 없으면 AI 추천."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        day = own_day(request.user, pk)
        body = AddExerciseRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        exercise = get_object_or_404(Exercise, pk=body.validated_data["exercise_id"], is_active=True)
        planned = services.add_exercise(request.user, day, exercise)
        return Response(PlannedExerciseSerializer(planned).data, status=status.HTTP_201_CREATED)


class MoveToTodayView(APIView):
    """쉬는 날에 이번 주의 가장 가까운 다음 운동을 오늘로 당긴다. 원래 날짜는 쉬는 날이 된다."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        day, original = services.move_to_today(own_day(request.user, pk))
        return Response({
            "workout_day": WorkoutDaySerializer(workout_days().get(pk=day.pk)).data,
            "moved_from": original.isoformat(),
        })


class DayExerciseDetailView(APIView):
    """직접 추가한 운동을 기록하기 전에 뺀다."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk, planned_pk):
        day = own_day(request.user, pk)
        planned = get_object_or_404(day.planned_exercises, pk=planned_pk)
        services.remove_added_exercise(day, planned)
        return Response(status=status.HTTP_204_NO_CONTENT)

