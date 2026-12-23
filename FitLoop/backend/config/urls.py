"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path

from replacements.views import (
    AddableExercisesView,
    AlternativesView,
    DayExerciseDetailView,
    DayExercisesView,
    MoveToTodayView,
    ReplaceView,
)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
    path("api/profile/", include("profiles.urls")),
    # 대체 운동 (replacements 앱). 주소는 명세서 10절에 맞춰 exercises·workout-days 아래에 둔다
    path("api/exercises/<int:pk>/alternatives/", AlternativesView.as_view(), name="exercise-alternatives"),
    path("api/workout-days/<int:pk>/replace/", ReplaceView.as_view(), name="workout-day-replace"),
    # 운동 화면에서 운동 추가 (replacements 앱)
    path("api/workout-days/<int:pk>/exercise-options/", AddableExercisesView.as_view(), name="workout-day-options"),
    path("api/workout-days/<int:pk>/exercises/", DayExercisesView.as_view(), name="workout-day-exercises"),
    # 쉬는 날에 다음 운동을 오늘로 당기기 (replacements 앱)
    path("api/workout-days/<int:pk>/move-to-today/", MoveToTodayView.as_view(), name="workout-day-move-to-today"),
    path(
        "api/workout-days/<int:pk>/exercises/<int:planned_pk>/",
        DayExerciseDetailView.as_view(),
        name="workout-day-exercise",
    ),
    path("api/exercises/", include("exercises.urls")),
    path("api/", include("workouts.urls")),
    path("api/body-compositions/", include("bodymetrics.urls")),
    path("api/community/", include("community.urls")),
    path("api/dashboard/", include("dashboard.urls")),
]

