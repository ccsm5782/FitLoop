from datetime import datetime

from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services


class DashboardSummaryView(APIView):
    """GET /api/dashboard/summary/?period=7d|30d|90d (기본 30d)"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        period = request.query_params.get("period", "30d")
        if period not in services.PERIODS:
            raise ValidationError({"period": [f"{', '.join(services.PERIODS)} 중 하나를 골라 주세요."]})
        return Response(services.summary(request.user, period))


class DashboardCalendarView(APIView):
    """GET /api/dashboard/calendar/?month=YYYY-MM (기본 이번 달)"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        value = request.query_params.get("month")
        if value is None:
            month = timezone.localdate().replace(day=1)
        else:
            try:
                month = datetime.strptime(value, "%Y-%m").date()
            except ValueError:
                month = None
            if month is None or not 2000 <= month.year <= 2100:
                raise ValidationError({"month": ["2026-12처럼 연도-월로 적어 주세요."]})
        return Response(services.calendar(request.user, month))
