"""실제 GMS를 호출해서 연동을 확인하는 스크립트 (크레딧이 조금 사용됨).

실행 (backend 폴더에서):
    python -m ai.smoke_test

확인 항목:
1. 텍스트 호출
2. JSON 모드 + 스키마 검증
3. 이미지(멀티모달) 호출: 숫자가 적힌 이미지에서 체중·BMI 읽기
"""

import io
import logging
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image, ImageDraw

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

from ai.client import GMSClient  # noqa: E402  (.env를 먼저 읽어야 함)
from ai.exceptions import GMSError  # noqa: E402


def number_png(rows):
    """(라벨, 값) 목록을 흰 바탕에 적은 PNG 바이트를 만든다."""
    img = Image.new("RGB", (480, 80 * len(rows) + 40), "white")
    draw = ImageDraw.Draw(img)
    for i, (label, value) in enumerate(rows):
        draw.text((20, 30 + 80 * i), f"{label} {value}", fill="black", font_size=36)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def run(name, func):
    started = time.monotonic()
    try:
        result = func()
        print(f"[PASS] {name} ({time.monotonic() - started:.1f}s) -> {result}")
        return True
    except (GMSError, AssertionError) as exc:
        print(f"[FAIL] {name} ({time.monotonic() - started:.1f}s) -> {type(exc).__name__}: {exc}")
        return False


def main():
    logging.basicConfig(level=logging.INFO, format="  log: %(message)s")
    client = GMSClient()
    print(f"{client!r} url={client.url}")

    def text_call():
        reply = client.chat([{"role": "user", "content": "3 더하기 4는? 숫자만 답해."}], max_tokens=10)
        assert "7" in reply, reply
        return reply

    def json_call():
        schema = {
            "type": "object",
            "required": ["exercise", "sets", "reps"],
            "properties": {
                "exercise": {"type": "string"},
                "sets": {"type": "integer", "minimum": 1, "maximum": 10},
                "reps": {"type": "integer", "minimum": 1, "maximum": 30},
            },
        }
        messages = [
            {"role": "system", "content": "너는 운동 코치다. 반드시 JSON 객체로만 답한다."},
            {
                "role": "user",
                "content": '초보자용 스쿼트 처방을 {"exercise": str, "sets": int, "reps": int} JSON으로 줘.',
            },
        ]
        return client.generate_json(messages=messages, schema=schema, temperature=0.2)

    def vision_call():
        # 인바디 결과지처럼 숫자가 적힌 이미지를 만들어 읽히는지 확인
        image = number_png([("Weight", "72.4 kg"), ("BMI", "23.1")])
        messages = [
            {
                "role": "user",
                "content": '이미지에 적힌 체중과 BMI를 {"weight_kg": number, "bmi": number} JSON으로 답해.',
            }
        ]
        data = client.generate_json(messages=messages, image=image, image_mime="image/png")
        assert data.get("weight_kg") == 72.4 and data.get("bmi") == 23.1, data
        return data

    results = [
        run("1. 텍스트 호출", text_call),
        run("2. JSON 모드 + 스키마 검증", json_call),
        run("3. 이미지 호출", vision_call),
    ]
    print(f"\n{sum(results)}/{len(results)} 통과")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
