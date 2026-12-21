from django.urls import path

from .views import (
    CompletedSessionListView,
    CurrentPlanView,
    ExerciseLogView,
    PlanAdjustView,
    PlanGenerateView,
    SessionCompleteView,
    SessionDetailView,
    SessionStartView,
    TodayWorkoutView,
)

urlpatterns = [
    path("plans/generate/", PlanGenerateView.as_view(), name="plan-generate"),
    path("plans/current/", CurrentPlanView.as_view(), name="plan-current"),
    path("plans/<int:pk>/adjust-next-week/", PlanAdjustView.as_view(), name="plan-adjust"),
    path("workouts/today/", TodayWorkoutView.as_view(), name="workout-today"),
    path("workout-days/<int:pk>/start/", SessionStartView.as_view(), name="session-start"),
    path("sessions/<int:pk>/", SessionDetailView.as_view(), name="session-detail"),
    path("sessions/<int:pk>/logs/", ExerciseLogView.as_view(), name="session-logs"),
    path("sessions/<int:pk>/complete/", SessionCompleteView.as_view(), name="session-complete"),
    path("workout-sessions/completed/", CompletedSessionListView.as_view(), name="session-completed-list"),
]
