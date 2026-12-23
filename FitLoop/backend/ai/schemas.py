"""AI 응답 검증용 JSON Schema (명세서 부록 B, C).

스키마 원본은 같은 폴더의 JSON 파일이다. 형식을 바꿀 때는 JSON 파일만 고친다.
- routine_response.schema.json: 4주 루틴 생성 응답
- inbody_response.schema.json: 인바디 이미지 수치 추출 응답
다음 주 조정 응답은 4주 루틴의 한 주 구조를 그대로 쓴다.
운동 화면에서 추가한 운동의 응답은 운동 한 개 항목이라 여기에 바로 적었다.
"""

import json
from pathlib import Path

_SCHEMA_DIR = Path(__file__).resolve().parent


def _load(filename):
    return json.loads((_SCHEMA_DIR / filename).read_text(encoding="utf-8"))


ROUTINE_RESPONSE_SCHEMA = _load("routine_response.schema.json")
INBODY_RESPONSE_SCHEMA = _load("inbody_response.schema.json")
ADD_EXERCISE_RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["sets", "reps_min", "reps_max", "weight_kg"],
    "properties": {
        "sets": {"type": "integer", "minimum": 1, "maximum": 6},
        "reps_min": {"type": "integer", "minimum": 1, "maximum": 100},
        "reps_max": {"type": "integer", "minimum": 1, "maximum": 100},
        "weight_kg": {"type": ["number", "null"], "minimum": 0, "maximum": 400},
    },
}
ADJUST_RESPONSE_SCHEMA = {
    "type": "object",
    "required": ["adjustment_reason", "week"],
    "properties": {
        "adjustment_reason": {"type": "string"},
        "week": ROUTINE_RESPONSE_SCHEMA["properties"]["weeks"]["items"],
    },
}
