from django.http import Http404
from rest_framework.views import exception_handler

NOT_FOUND_MESSAGE = "요청한 항목을 찾을 수 없습니다."


def api_exception_handler(exc, context):
    """DRF 기본 처리에 더해, get_object_or_404의 영어 문구("No Exercise matches the given query.")를 한글로 바꾼다.

    직접 Response로 돌려주는 404 문구(예: "프로필을 먼저 작성해 주세요.")는 그대로 둔다.
    """
    response = exception_handler(exc, context)
    if response is not None and isinstance(exc, Http404):
        response.data = {"detail": NOT_FOUND_MESSAGE}
    return response
