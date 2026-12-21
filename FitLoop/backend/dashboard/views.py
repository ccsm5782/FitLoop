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
