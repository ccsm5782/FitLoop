"""SSAFY GMS 호출 어댑터.

GMS 호출은 이 파일 한 곳에서만 한다. URL, 헤더, 모델 같은 규격이 바뀌면
.env 값이나 이 파일만 고치면 된다.

확인된 GMS 규격 (2026-12-11 실제 호출로 확인):
- OpenAI Chat Completions 호환
- Base URL: https://gms.ssafy.io/gmsapi/api.openai.com/v1
- 경로: /chat/completions
- 헤더: Authorization: Bearer <GMS_API_KEY>
- 응답 확인한 모델: gpt-4o-mini, gpt-4.1-mini, gpt-5-mini
- GET /models 는 지원하지 않음 (500)

사용 예시:
    from ai.client import GMSClient
    from ai.schemas import ROUTINE_RESPONSE_SCHEMA

    client = GMSClient()
    routine = client.generate_json(messages=messages, schema=ROUTINE_RESPONSE_SCHEMA)

설정은 Django settings에 있으면 그 값을, 없으면 환경변수(os.environ)를 사용한다.
Django settings.py에서 load_dotenv(BASE_DIR / ".env")를 호출하면 환경변수로 읽힌다.
"""

import base64
import json
import logging
import os
import re
import time

import jsonschema
import requests

from .exceptions import (
    GMSConfigError,
    GMSRateLimitError,
    GMSResponseError,
    GMSServerError,
    GMSTimeoutError,
    GMSValidationError,
)

logger = logging.getLogger(__name__)

RETRY_STATUS_CODES = {500, 502, 503, 504}
_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _setting(name, default=None):
    """Django settings 값 우선, 없으면 환경변수."""
    try:
        from django.conf import settings

        if settings.configured and hasattr(settings, name):
            return getattr(settings, name)
    except ImportError:
        pass
    return os.getenv(name, default)


def _to_bool(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _pick(explicit, name, default=None):
    """생성자 인자로 직접 넘긴 값이 있으면 그 값, 없으면 설정값."""
    return explicit if explicit is not None else _setting(name, default)


class GMSClient:
    """GMS Chat Completions 호출 클라이언트.

    - timeout과 연결 오류, 5xx는 1회 재시도
    - 429는 재시도하지 않고 GMSRateLimitError
    - API Key, 프롬프트, 이미지 Base64는 로그에 남기지 않음
    """

    max_attempts = 2
    retry_delay = 1.0

    def __init__(
        self,
        *,
        base_url=None,
        chat_path=None,
        api_key=None,
        key_header=None,
        use_bearer=None,
        model=None,
        vision_model=None,
        timeout=None,
        session=None,
    ):
        self.base_url = (_pick(base_url, "GMS_BASE_URL") or "").rstrip("/")
        self.chat_path = _pick(chat_path, "GMS_CHAT_PATH") or "/chat/completions"
        self._api_key = _pick(api_key, "GMS_API_KEY") or ""
        self.key_header = _pick(key_header, "GMS_API_KEY_HEADER") or "Authorization"
        self.use_bearer = _to_bool(_pick(use_bearer, "GMS_USE_BEARER", True))
        self.model = _pick(model, "GMS_MODEL") or ""
        self.vision_model = _pick(vision_model, "GMS_VISION_MODEL") or self.model
        self.timeout = float(_pick(timeout, "GMS_TIMEOUT_SECONDS") or 30)
        self.session = session or requests.Session()

        missing = [
            name
            for name, value in (
                ("GMS_BASE_URL", self.base_url),
                ("GMS_API_KEY", self._api_key),
                ("GMS_MODEL", self.model),
            )
            if not value
        ]
        if missing:
            raise GMSConfigError(f"GMS 설정이 비어 있습니다: {', '.join(missing)}")

    def __repr__(self):
        return f"<GMSClient model={self.model!r} vision_model={self.vision_model!r}>"

    @property
    def url(self):
        path = self.chat_path if self.chat_path.startswith("/") else f"/{self.chat_path}"
        return f"{self.base_url}{path}"

    def _headers(self):
        value = f"Bearer {self._api_key}" if self.use_bearer else self._api_key
        return {self.key_header: value, "Content-Type": "application/json"}

    def _mask(self, text):
        """오류 메시지에 키가 섞여 나오는 경우를 대비해 가린다."""
        if self._api_key:
            text = text.replace(self._api_key, "***")
        return text

    # ------------------------------------------------------------------
    # 공개 메서드
    # ------------------------------------------------------------------
    def chat(self, messages, *, model=None, json_mode=False, temperature=None, max_tokens=None):
        """메시지를 보내고 모델 응답 텍스트를 반환한다."""
        payload = {"model": model or self.model, "messages": messages}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_completion_tokens"] = max_tokens

        data = self._post(payload)
        return self._extract_content(data)

    def generate_json(
        self,
        *,
        messages,
        schema=None,
        image=None,
        image_mime="image/jpeg",
        model=None,
        temperature=None,
        max_tokens=None,
    ):
        """JSON 응답을 받아 dict로 반환한다.

        schema를 주면 jsonschema로 검증하고, 실패하면 GMSValidationError.
        image(bytes)를 주면 마지막 user 메시지에 이미지를 붙이고 vision_model을 사용한다.
        프롬프트 어딘가에 'JSON'이라는 단어가 있어야 JSON 모드가 동작한다.
        """
        if image is not None:
            messages = attach_image(messages, image, image_mime)
            model = model or self.vision_model

        text = self.chat(
            messages,
            model=model,
            json_mode=True,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        data = parse_json(text)

        if schema is not None:
            try:
                jsonschema.validate(data, schema)
            except jsonschema.ValidationError as exc:
                where = "/".join(str(p) for p in exc.absolute_path) or "(root)"
                raise GMSValidationError(f"AI 응답 스키마 검증 실패: {where}: {exc.message}", data=data) from None
        return data

    # ------------------------------------------------------------------
    # 내부 처리
    # ------------------------------------------------------------------
    def _post(self, payload):
        model = payload.get("model")
        for attempt in range(1, self.max_attempts + 1):
            started = time.monotonic()
            try:
                resp = self.session.post(self.url, headers=self._headers(), json=payload, timeout=self.timeout)
            except requests.Timeout:
                logger.warning("GMS timeout model=%s attempt=%d", model, attempt)
                if attempt < self.max_attempts:
                    continue
                raise GMSTimeoutError(f"GMS 응답 시간 초과 ({self.timeout:g}초)") from None
            except requests.RequestException as exc:
                logger.warning("GMS 연결 실패 model=%s attempt=%d error=%s", model, attempt, type(exc).__name__)
                if attempt < self.max_attempts:
                    time.sleep(self.retry_delay)
                    continue
                raise GMSServerError(f"GMS 연결 실패: {type(exc).__name__}") from None

            elapsed = time.monotonic() - started
            logger.info("GMS model=%s status=%s %.2fs attempt=%d", model, resp.status_code, elapsed, attempt)

            if resp.status_code == 429:
                raise GMSRateLimitError("GMS 사용량 제한(429)")
            if resp.status_code in RETRY_STATUS_CODES and attempt < self.max_attempts:
                time.sleep(self.retry_delay)
                continue
            if not resp.ok:
                raise GMSServerError(
                    f"GMS HTTP {resp.status_code}: {self._error_summary(resp)}",
                    status_code=resp.status_code,
                )
            try:
                data = resp.json()
            except ValueError:
                raise GMSResponseError("GMS 응답이 JSON 형식이 아닙니다.") from None

            usage = data.get("usage") or {}
            if usage:
                logger.info(
                    "GMS usage model=%s prompt=%s completion=%s",
                    model,
                    usage.get("prompt_tokens"),
                    usage.get("completion_tokens"),
                )
            return data

        raise GMSServerError("GMS 요청 실패")  # 반복문에서 항상 return 또는 raise 되므로 도달하지 않음

    def _error_summary(self, resp):
        """GMS 오류 본문에서 메시지를 모은다.

        GMS 오류 형식 (실제 응답으로 확인):
        - GMS 자체 오류: {"message": "[GMS 에러] ...", "statusCode": 400}
        - 모델 서버 오류: {"message": "[OpenAI 에러] ...", "error": {"error": {"message": "원본 메시지"}}}
        """
        try:
            body = resp.json()
        except ValueError:
            return self._mask(resp.text[:300])

        messages = []
        node = body
        while isinstance(node, dict):
            if isinstance(node.get("message"), str):
                messages.append(node["message"])
            node = node.get("error")
        if isinstance(node, str):
            messages.append(node)
        return self._mask((" / ".join(messages) or resp.text)[:300])

    @staticmethod
    def _extract_content(data):
        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise GMSResponseError("GMS 응답에 choices[0].message.content가 없습니다.") from None
        if choice.get("finish_reason") == "length":
            raise GMSResponseError("AI 응답이 길이 제한으로 잘렸습니다. max_tokens를 늘려 주세요.")
        if not content or not content.strip():
            raise GMSResponseError("AI 응답이 비어 있습니다.")
        return content


def parse_json(text):
    """모델 응답 텍스트를 dict로 변환한다. ```json 코드 블록도 처리한다."""
    cleaned = _FENCE_RE.sub("", text.strip()).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise GMSResponseError("AI 응답을 JSON으로 해석할 수 없습니다.") from None
        try:
            data = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError:
            raise GMSResponseError("AI 응답을 JSON으로 해석할 수 없습니다.") from None
    if not isinstance(data, dict):
        raise GMSResponseError("AI 응답이 JSON 객체가 아닙니다.")
    return data


def attach_image(messages, image_bytes, mime="image/jpeg"):
    """마지막 user 메시지에 이미지를 data URL로 붙인 새 messages를 반환한다."""
    data_url = f"data:{mime};base64,{base64.b64encode(image_bytes).decode('ascii')}"
    image_part = {"type": "image_url", "image_url": {"url": data_url}}

    result = [dict(m) for m in messages]
    for message in reversed(result):
        if message.get("role") == "user":
            content = message.get("content")
            if isinstance(content, list):
                message["content"] = [*content, image_part]
            else:
                message["content"] = [{"type": "text", "text": content or ""}, image_part]
            return result

    result.append({"role": "user", "content": [image_part]})
    return result
