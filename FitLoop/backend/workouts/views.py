import logging

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ai.exceptions import GMSError, GMSValidationError

from . import adjustments, selectors, services
from .models import WorkoutDay, WorkoutSession
from .serializers import (
    CompletedSessionSerializer,
    ExerciseLogDetailSerializer,
    ExerciseLogInputSerializer,
    SessionCompleteInputSerializer,
    SessionDetailSerializer,
    SessionSummarySerializer,
    WorkoutDaySerializer,
    WorkoutPlanSerializer,
)

logger = logging.getLogger(__name__)


class PlanGenerateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            plan = services.generate_plan(request.user)
        except GMSError as exc:
            # 검증 오류 메시지에는 AI가 쓴 문장이 섞일 수 있어서 로그에 남기지 않는다
            reason = "응답 검증 실패" if isinstance(exc, GMSValidationError) else exc
            logger.warning("루틴 생성 실패 %s: %s", type(exc).__name__, reason)
            return Response({"detail": exc.user_message}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(WorkoutPlanSerializer(plan).data, status=status.HTTP_201_CREATED)


class CurrentPlanView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        plan = selectors.get_current_plan(request.user)
        if plan is None:
            return Response({"detail": "아직 만든 운동 플랜이 없습니다."}, status=status.HTTP_404_NOT_FOUND)
        return Response(WorkoutPlanSerializer(plan).data)


class PlanAdjustView(APIView):
    """이번 주 기록으로 다음 주 계획을 조정한다. AI가 실패해도 규칙으로 조정하므로 503이 없다."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        plan = selectors.get_current_plan(request.user)
        if plan is None or plan.pk != pk:
            return Response({"detail": "진행 중인 플랜이 아닙니다."}, status=status.HTTP_404_NOT_FOUND)
        adjustments.adjust_next_week(request.user, plan)
        return Response(WorkoutPlanSerializer(selectors.get_current_plan(request.user)).data)


class TodayWorkoutView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        day = selectors.get_today_workout_day(request.user)
        return Response({
            "workout_day": WorkoutDaySerializer(day).data if day else None,
            # 쉬는 날에 놓친 운동을 이미 했으면 다음 운동을 당기는 버튼을 보여 주지 않는다 (김유민)
            "worked_today": selectors.worked_today(request.user),
        })


class SessionStartView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        day = get_object_or_404(
            WorkoutDay.objects.select_related("week__plan"), pk=pk, week__plan__user=request.user
        )
        session, created = services.start_session(request.user, day)
        session = selectors.workout_sessions(request.user).get(pk=session.pk)
        return Response(
            SessionDetailSerializer(session).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class SessionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        session = get_object_or_404(selectors.workout_sessions(request.user), pk=pk)
        return Response(SessionDetailSerializer(session).data)


class ExerciseLogView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        session = get_object_or_404(selectors.workout_sessions(request.user), pk=pk)
        serializer = ExerciseLogInputSerializer(data=request.data, context={"session": session})
        serializer.is_valid(raise_exception=True)
        log = services.save_exercise_log(session, **serializer.validated_data)
        return Response(ExerciseLogDetailSerializer(log).data, status=status.HTTP_201_CREATED)


class SessionCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        session = get_object_or_404(selectors.workout_sessions(request.user), pk=pk)
        serializer = SessionCompleteInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attendance = services.complete_session(session, **serializer.validated_data)
        session = selectors.workout_sessions(request.user).get(pk=pk)
        return Response({"session": SessionSummarySerializer(session).data, "attendance": attendance})


class CompletedSessionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = selectors.workout_sessions(request.user).filter(status=WorkoutSession.Status.COMPLETED)
        posted_ids = selectors.posted_session_ids(request.user)
        if request.query_params.get("unposted", "").lower() == "true":
            sessions = sessions.exclude(pk__in=posted_ids)
        serializer = CompletedSessionSerializer(sessions, many=True, context={"posted_ids": posted_ids})
        return Response(serializer.data)
