"""인바디 이미지에서 수치를 추출한다 (명세서 16절).

이미지 검사 → 임시 파일 → GMS 분석 → 응답 검증 → 임시 파일 삭제 → 추출값 반환.
DB 저장은 여기서 하지 않는다. 사용자가 확인한 값을 별도 API로 저장한다.
"""

import os
import tempfile
import warnings as python_warnings
from datetime import date
from pathlib import Path

from django.utils import timezone
from PIL import Image, ImageOps
from rest_framework.exceptions import ValidationError

from ai.client import GMSClient
from ai.prompts import build_inbody_messages
from ai.schemas import INBODY_RESPONSE_SCHEMA

MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_SIDE = 2000
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_FORMATS = ["JPEG", "PNG", "WEBP"]
EXTRACT_TIMEOUT_SECONDS = 60

# (이름, 최솟값, 최댓값) 이 범위를 벗어나면 저장할 수 없고, 추출 결과에는 확인 안내를 붙인다
VALUE_RANGES = {
    "height_cm": ("키", 50, 250),
    "weight_kg": ("체중", 20, 400),
    "skeletal_muscle_mass_kg": ("골격근량", 5, 150),
    "body_fat_mass_kg": ("체지방량", 0.5, 300),
    "body_fat_percentage": ("체지방률", 1, 80),
    "bmi": ("BMI", 8, 99),
}
SCORE_RANGE = (0, 120)  # 근육량이 많으면 100점을 넘기도 한다

# 부위별 근육 분석: (이름, 최솟값, 최댓값) kg
SEGMENTS = {
    "trunk": ("몸통", 5, 80),
    "left_arm": ("왼팔", 0.3, 15),
    "right_arm": ("오른팔", 0.3, 15),
    "left_leg": ("왼다리", 1, 40),
    "right_leg": ("오른다리", 1, 40),
}
LEVELS = ("UNDER", "NORMAL", "OVER")
# 결과지에 적힌 말을 저장하는 값으로 바꾼다 (띄어쓰기를 빼고 소문자로 비교)
LEVEL_ALIASES = {
    "표준이하": "UNDER", "under": "UNDER", "low": "UNDER",
    "표준": "NORMAL", "normal": "NORMAL",
    "표준이상": "OVER", "over": "OVER", "high": "OVER",
}


def extract_body_composition(upload):
    """업로드한 이미지에서 체성분, 인바디 점수, 부위별 근육을 읽어 dict로 돌려준다. AI가 실패하면 GMSError."""
    temp_path = save_temp_image(upload)
    try:
        client = GMSClient(timeout=EXTRACT_TIMEOUT_SECONDS)
        client.max_attempts = 1
        result = client.generate_json(
            messages=build_inbody_messages(),
            schema=INBODY_RESPONSE_SCHEMA,
            image=temp_path.read_bytes(),
            image_mime="image/jpeg",
        )
    finally:
        # 성공, 실패, timeout 모두 원본 이미지를 남기지 않는다
        temp_path.unlink(missing_ok=True)
    return clean_result(result)


def save_temp_image(upload):
    """확장자, MIME, 용량, 실제 디코딩을 검사하고 JPEG 임시 파일 경로를 돌려준다."""
    if Path(upload.name).suffix.lower() not in ALLOWED_EXTENSIONS or upload.content_type not in ALLOWED_MIME_TYPES:
        raise ValidationError({"image": ["jpg, png, webp 이미지만 올릴 수 있습니다."]})
    if upload.size > MAX_IMAGE_BYTES:
        raise ValidationError({"image": ["이미지는 10MB 이하만 올릴 수 있습니다."]})
    try:
        with python_warnings.catch_warnings():
            # 압축을 풀면 비정상적으로 커지는 이미지는 열지 않는다
            python_warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(upload, formats=ALLOWED_FORMATS) as image:
                # 회전 정보를 반영하고, 다시 저장하면서 위치 같은 EXIF 정보를 없앤다
                picture = ImageOps.exif_transpose(image).convert("RGB")
    except Exception as exc:
        raise ValidationError({"image": ["이미지를 읽을 수 없습니다. 다른 파일로 시도해 주세요."]}) from exc
    picture.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))

    handle, name = tempfile.mkstemp(prefix="fitloop_inbody_", suffix=".jpg")
    path = Path(name)
    try:
        with os.fdopen(handle, "wb") as file:
            picture.save(file, "JPEG", quality=90)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path


def clean_result(result):
    """AI가 읽은 값을 정리하고, 이상한 값에는 확인 안내를 붙인다. 값을 지어내지 않는다."""
    messages = [str(item)[:200] for item in result["warnings"][:5]]
    values = {}
    for field, (label, low, high) in VALUE_RANGES.items():
        value = result.get(field)  # 키는 예전 응답에 없을 수 있다
        values[field] = None if value is None else round(float(value), 1)
        if value is not None and not low <= value <= high:
            messages.append(f"{label} 값이 일반적인 범위를 벗어납니다. 결과지와 비교해 주세요.")
    if all(value is None for value in values.values()):
        raise ValidationError({"detail": "인바디 수치를 찾지 못했습니다. 결과지 전체가 선명하게 보이도록 다시 올려 주세요."})

    weight, fat, percentage = (
        values["weight_kg"], values["body_fat_mass_kg"], values["body_fat_percentage"]
    )
    if weight and fat and percentage and abs(fat / weight * 100 - percentage) > 2:
        messages.append("체중, 체지방량, 체지방률이 서로 맞지 않습니다. 결과지와 비교해 주세요.")

    score = result.get("inbody_score")
    if score is not None:
        score = round(float(score))
        if not SCORE_RANGE[0] <= score <= SCORE_RANGE[1]:
            messages.append("인바디 점수가 일반적인 범위를 벗어납니다. 결과지와 비교해 주세요.")

    measured_at = parse_date(result["measured_at"])
    if measured_at is None:
        messages.append("측정 날짜를 확인하지 못했습니다. 직접 입력해 주세요.")
    return {
        "measured_at": measured_at,
        **values,
        "inbody_score": score,
        "segmental_muscle": clean_segments(
            result.get("segmental_muscle"), messages,
            kg_printed=result.get("segmental_kg_printed") is True,
            level_printed=result.get("segmental_level_printed") is True,
        ),
        "confidence": round(float(result["confidence"]), 2),
        "warnings": messages,
    }


def normalize_level(text):
    """'표준 이하', 'Under' 같은 말을 UNDER / NORMAL / OVER로 바꾼다. 모르는 말이면 None."""
    if text is None:
        return None
    key = str(text).replace(" ", "").strip()
    return key.upper() if key.upper() in LEVELS else LEVEL_ALIASES.get(key.lower())


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def clean_segments(raw, messages, kg_printed=False, level_printed=False):
    """AI가 읽은 부위별 근육 분석을 다섯 부위 형식으로 맞춘다. 읽은 부위가 없으면 None.

    결과지에 근육량 숫자나 등급이 인쇄되어 있다고 AI가 답한 경우에만 그 값을 남긴다.
    막대 길이나 다른 값으로 짐작한 숫자가 사용자 화면에 채워지지 않게 한다.
    """
    if not isinstance(raw, dict):
        return None
    items = {key: raw.get(key) if isinstance(raw.get(key), dict) else {} for key in SEGMENTS}
    if not kg_printed and any(is_number(item.get("kg")) for item in items.values()):
        messages.append("결과지에서 부위별 근육량(kg) 숫자를 찾지 못해 비워 두었습니다. 결과지에 있으면 직접 입력해 주세요.")
    if not level_printed and any(item.get("level") is not None for item in items.values()):
        messages.append("결과지에서 부위별 등급 표시를 찾지 못해 비워 두었습니다. 결과지에 있으면 직접 골라 주세요.")
    segments = {}
    unknown_level = False
    for key, (label, low, high) in SEGMENTS.items():
        item = items[key]
        kg = round(float(item["kg"]), 1) if kg_printed and is_number(item.get("kg")) else None
        if kg is not None and not low <= kg <= high:
            messages.append(f"{label} 근육량이 일반적인 범위를 벗어납니다. 결과지와 비교해 주세요.")
        level = normalize_level(item.get("level")) if level_printed else None
        unknown_level = unknown_level or (level_printed and item.get("level") is not None and level is None)
        segments[key] = {"kg": kg, "level": level}
    if unknown_level:
        messages.append("부위별 등급 일부를 확인하지 못했습니다. 결과지를 보고 골라 주세요.")
    if all(item["kg"] is None and item["level"] is None for item in segments.values()):
        return None
    return segments


def parse_date(text):
    try:
        value = date.fromisoformat((text or "")[:10])
    except ValueError:
        return None
    return value if value <= timezone.localdate() else None
