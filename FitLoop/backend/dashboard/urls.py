from django.urls import path

from .views import DashboardCalendarView, DashboardSummaryView

urlpatterns = [
    path("summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("calendar/", DashboardCalendarView.as_view(), name="dashboard-calendar"),
]
