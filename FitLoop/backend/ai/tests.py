"""GMSClient 단위 테스트 (네트워크 호출 없음).

실행 (backend 폴더에서):
    python -m unittest ai.tests -v
"""

import base64
import json
import unittest

import requests

from ai.client import GMSClient, attach_image, parse_json
from ai.exceptions import (
    GMSConfigError,
    GMSRateLimitError,
    GMSResponseError,
    GMSServerError,
    GMSTimeoutError,
    GMSValidationError,
)

FAKE_KEY = "TEST-KEY-1234"


class FakeResponse:
    def __init__(self, status_code=200, body=None, text=None):
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self._body = body
        self.text = text if text is not None else json.dumps(body or {})

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


class FakeSession:
    """post가 호출될 때마다 responses에서 하나씩 꺼내 반환하거나 예외를 던진다."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, url, headers=None, json=None, timeout=None):
        self.calls.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def ok_body(content, finish_reason="stop"):
    return {
        "choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": finish_reason}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
    }


def make_client(session, **kwargs):
    params = dict(
        base_url="https://example.test/v1/",
        chat_path="/chat/completions",
        api_key=FAKE_KEY,
        key_header="Authorization",
        use_bearer=True,
        model="text-model",
        vision_model="vision-model",
        timeout=5,
        session=session,
    )
    params.update(kwargs)
    client = GMSClient(**params)
    client.retry_delay = 0
    return client


class ConfigTests(unittest.TestCase):
    def test_missing_key_raises_config_error(self):
        with self.assertRaises(GMSConfigError):
            make_client(FakeSession(), api_key="")

    def test_url_joins_base_and_path(self):
        client = make_client(FakeSession())
        self.assertEqual(client.url, "https://example.test/v1/chat/completions")

    def test_bearer_header(self):
        client = make_client(FakeSession())
        self.assertEqual(client._headers()["Authorization"], f"Bearer {FAKE_KEY}")

    def test_raw_key_header(self):
        client = make_client(FakeSession(), key_header="X-API-Key", use_bearer="False")
        self.assertEqual(client._headers()["X-API-Key"], FAKE_KEY)

    def test_repr_hides_key(self):
        client = make_client(FakeSession())
        self.assertNotIn(FAKE_KEY, repr(client))


class ParseJsonTests(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(parse_json('{"a": 1}'), {"a": 1})

    def test_fenced_json(self):
        self.assertEqual(parse_json('```json\n{"a": 1}\n```'), {"a": 1})

    def test_json_with_extra_text(self):
        self.assertEqual(parse_json('결과입니다: {"a": 1} 끝'), {"a": 1})

    def test_invalid_json(self):
        with self.assertRaises(GMSResponseError):
            parse_json("not json")

    def test_array_is_rejected(self):
        with self.assertRaises(GMSResponseError):
            parse_json("[1, 2]")


class ChatTests(unittest.TestCase):
    def test_generate_json_success_and_payload(self):
        session = FakeSession(FakeResponse(200, ok_body('{"answer": 5}')))
        client = make_client(session)
        schema = {"type": "object", "required": ["answer"], "properties": {"answer": {"type": "integer"}}}

        data = client.generate_json(messages=[{"role": "user", "content": "JSON으로 답해"}], schema=schema)

        self.assertEqual(data, {"answer": 5})
        payload = session.calls[0]["json"]
        self.assertEqual(payload["model"], "text-model")
        self.assertEqual(payload["response_format"], {"type": "json_object"})

    def test_schema_validation_error_keeps_data(self):
        session = FakeSession(FakeResponse(200, ok_body('{"answer": "five"}')))
        client = make_client(session)
        schema = {"type": "object", "properties": {"answer": {"type": "integer"}}}

        with self.assertRaises(GMSValidationError) as ctx:
            client.generate_json(messages=[{"role": "user", "content": "JSON"}], schema=schema)
        self.assertEqual(ctx.exception.data, {"answer": "five"})
        self.assertIn("answer", str(ctx.exception))

    def test_timeout_retries_once_then_fails(self):
        session = FakeSession(requests.Timeout(), requests.Timeout())
        client = make_client(session)
        with self.assertRaises(GMSTimeoutError):
            client.chat([{"role": "user", "content": "hi"}])
        self.assertEqual(len(session.calls), 2)

    def test_5xx_retries_then_succeeds(self):
        session = FakeSession(FakeResponse(502, {"error": {"message": "bad gateway"}}), FakeResponse(200, ok_body("pong")))
        client = make_client(session)
        self.assertEqual(client.chat([{"role": "user", "content": "ping"}]), "pong")
        self.assertEqual(len(session.calls), 2)

    def test_429_raises_rate_limit_without_retry(self):
        session = FakeSession(FakeResponse(429, {"error": {"message": "rate limit"}}))
        client = make_client(session)
        with self.assertRaises(GMSRateLimitError):
            client.chat([{"role": "user", "content": "hi"}])
        self.assertEqual(len(session.calls), 1)

    def test_401_raises_server_error_with_masked_key(self):
        session = FakeSession(FakeResponse(401, {"error": {"message": f"invalid key {FAKE_KEY}"}}))
        client = make_client(session)
        with self.assertRaises(GMSServerError) as ctx:
            client.chat([{"role": "user", "content": "hi"}])
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertNotIn(FAKE_KEY, str(ctx.exception))

    def test_gms_nested_error_message(self):
        body = {
            "message": "[OpenAI 에러] Request failed with status code 400",
            "statusCode": 400,
            "error": {"error": {"message": "'messages' must contain the word 'json'"}},
        }
        client = make_client(FakeSession(FakeResponse(400, body)))
        with self.assertRaises(GMSServerError) as ctx:
            client.chat([{"role": "user", "content": "hi"}])
        self.assertIn("[OpenAI 에러]", str(ctx.exception))
        self.assertIn("must contain the word 'json'", str(ctx.exception))

    def test_gms_own_error_message(self):
        body = {"message": "[GMS 에러] Model x is not available", "statusCode": 400}
        client = make_client(FakeSession(FakeResponse(400, body)))
        with self.assertRaises(GMSServerError) as ctx:
            client.chat([{"role": "user", "content": "hi"}])
        self.assertIn("[GMS 에러] Model x is not available", str(ctx.exception))

    def test_empty_content_raises(self):
        session = FakeSession(FakeResponse(200, ok_body("   ")))
        client = make_client(session)
        with self.assertRaises(GMSResponseError):
            client.chat([{"role": "user", "content": "hi"}])

    def test_truncated_response_raises(self):
        session = FakeSession(FakeResponse(200, ok_body('{"a":', finish_reason="length")))
        client = make_client(session)
        with self.assertRaises(GMSResponseError):
            client.chat([{"role": "user", "content": "hi"}])

    def test_image_uses_vision_model_and_data_url(self):
        session = FakeSession(FakeResponse(200, ok_body('{"color": "red"}')))
        client = make_client(session)

        client.generate_json(messages=[{"role": "user", "content": "JSON"}], image=b"\x89PNG", image_mime="image/png")

        payload = session.calls[0]["json"]
        self.assertEqual(payload["model"], "vision-model")
        parts = payload["messages"][-1]["content"]
        self.assertEqual(parts[0], {"type": "text", "text": "JSON"})
        expected = "data:image/png;base64," + base64.b64encode(b"\x89PNG").decode()
        self.assertEqual(parts[1]["image_url"]["url"], expected)


class AttachImageTests(unittest.TestCase):
    def test_original_messages_unchanged(self):
        messages = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
        attach_image(messages, b"img")
        self.assertEqual(messages[1]["content"], "u")


if __name__ == "__main__":
    unittest.main()
