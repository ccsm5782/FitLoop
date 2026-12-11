"""GMS 호출에서 발생하는 예외.

View에서는 GMSError 하나만 잡아도 모든 AI 실패를 처리할 수 있고,
필요하면 하위 예외로 나눠 사용자 메시지를 다르게 보여준다.
"""


class GMSError(Exception):
    """모든 GMS 관련 오류의 부모 클래스."""

    user_message = "AI 응답을 받지 못했습니다. 잠시 후 다시 시도해 주세요."


class GMSConfigError(GMSError):
    """.env에 GMS 설정이 비어 있거나 잘못됨."""

    user_message = "AI 서버 설정이 올바르지 않습니다. 관리자에게 문의하세요."


class GMSTimeoutError(GMSError):
    """요청 시간이 초과됨 (재시도 후에도 실패)."""

    user_message = "AI 응답이 지연되고 있습니다. 잠시 후 다시 시도해 주세요."


class GMSRateLimitError(GMSError):
    """사용량 제한(HTTP 429)."""

    user_message = "AI 사용량이 많습니다. 잠시 후 다시 시도해 주세요."


class GMSServerError(GMSError):
    """GMS 또는 모델 서버 오류(HTTP 5xx), 인증 실패 등 정상 응답이 아닌 경우."""

    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


class GMSResponseError(GMSError):
    """응답은 왔지만 비어 있거나 JSON으로 해석할 수 없음."""


class GMSValidationError(GMSError):
    """JSON은 맞지만 스키마 검증에 실패함."""

    def __init__(self, message, data=None):
        super().__init__(message)
        self.data = data
