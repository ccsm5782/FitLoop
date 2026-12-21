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
    "weight_kg": ("체중", 20, 400),
    "skeletal_muscle_mass_kg": ("골격근량", 5, 150),
    "body_fat_mass_kg": ("체지방량", 0.5, 300),
    "body_fat_percentage": ("체지방률", 1, 80),
    "bmi": ("BMI", 8, 99),
}


def extract_body_composition(upload):
    """업로드한 이미지에서 6개 항목을 읽어 dict로 돌려준다. AI가 실패하면 GMSError."""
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
        value = result[field]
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

    measured_at = parse_date(result["measured_at"])
    if measured_at is None:
        messages.append("측정 날짜를 확인하지 못했습니다. 직접 입력해 주세요.")
    return {
        "measured_at": measured_at,
        **values,
        "confidence": round(float(result["confidence"]), 2),
        "warnings": messages,
    }


def parse_date(text):
    try:
        value = date.fromisoformat((text or "")[:10])
    except ValueError:
        return None
    return value if value <= timezone.localdate() else None
