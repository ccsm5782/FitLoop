import logging

from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ai.exceptions import GMSError
from profiles.services import sync_body_from_inbody

from .models import BodyComposition
from .serializers import BodyCompositionSerializer
from .services import extract_body_composition

logger = logging.getLogger(__name__)


class BodyCompositionExtractView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def post(self, request):
        upload = request.FILES.get("image")
        if upload is None:
            return Response({"image": ["이미지를 선택해 주세요."]}, status=status.HTTP_400_BAD_REQUEST)
        try:
            result = extract_body_composition(upload)
        except GMSError as exc:
            # 체성분 수치가 로그에 남지 않도록 오류 종류만 적는다
            logger.warning("인바디 분석 실패 %s", type(exc).__name__)
            return Response({"detail": exc.user_message}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(result)


class BodyCompositionListCreateView(generics.ListCreateAPIView):
    serializer_class = BodyCompositionSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None  # 차트에서 전체 기록을 쓰므로 배열로 응답한다

    def get_queryset(self):
        return BodyComposition.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        record = serializer.save(user=self.request.user, user_confirmed=True)
        # 가장 최근 측정이면 프로필의 체중과 키도 이 값으로 바꾼다
        sync_body_from_inbody(record)


class BodyCompositionDetailView(generics.DestroyAPIView):
    """내 체성분 기록 삭제. 다른 사람의 기록은 찾을 수 없다고 응답한다(404)."""

    serializer_class = BodyCompositionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return BodyComposition.objects.filter(user=self.request.user)
