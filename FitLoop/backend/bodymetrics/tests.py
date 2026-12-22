import io
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

from ai.exceptions import GMSServerError, GMSTimeoutError, GMSValidationError

from profiles.models import UserProfile

from .models import BodyComposition

LIST_URL = "/api/body-compositions/"
EXTRACT_URL = "/api/body-compositions/extract/"

SEGMENTS = {
    "trunk": {"kg": 24.6, "level": "NORMAL"}, "left_arm": {"kg": 3.2, "level": "UNDER"},
    "right_arm": {"kg": 3.3, "level": "NORMAL"}, "left_leg": {"kg": 9.1, "level": "NORMAL"},
    "right_leg": {"kg": 9.2, "level": "OVER"},
}
AI_RESULT = {
    "measured_at": "2026-12-16", "height_cm": 175.0, "weight_kg": 72.4, "skeletal_muscle_mass_kg": 32.1,
    "body_fat_mass_kg": 14.8, "body_fat_percentage": 20.4, "bmi": 23.6, "inbody_score": 73,
    "segmental_muscle": SEGMENTS, "confidence": 0.91, "warnings": [],
}
# AI 답에는 결과지에 부위별 근육량·등급이 인쇄되어 있었는지도 들어 있다 (추출 API 응답에는 없음)
AI_ANSWER = {**AI_RESULT, "segmental_kg_printed": True, "segmental_level_printed": True}


def image_file(name="inbody.png", content_type="image/png", image_format="PNG", size=(60, 80)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "white").save(buffer, image_format)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)


class BodyTestCase(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="minsu", nickname="민수", password="fitloop1234!")
        self.client.force_authenticate(self.user)


class ExtractTests(BodyTestCase):
    def setUp(self):
        super().setUp()
        patcher = patch("bodymetrics.services.GMSClient")
        self.generate_json = patcher.start().return_value.generate_json
        self.generate_json.return_value = dict(AI_ANSWER)
        self.addCleanup(patcher.stop)
        # 임시 파일이 남는지 확인할 수 있도록 테스트 전용 폴더를 쓴다
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.temp_dir = Path(folder.name)
        temp_patcher = patch("bodymetrics.services.tempfile.tempdir", folder.name)
        temp_patcher.start()
        self.addCleanup(temp_patcher.stop)

    def extract(self, file=None):
        return self.client.post(EXTRACT_URL, {"image": file or image_file()}, format="multipart")

    def test_returns_values_without_saving(self):
        def check_temp_file(**kwargs):
            self.assertEqual(len(list(self.temp_dir.iterdir())), 1)
            self.assertTrue(kwargs["image"].startswith(b"\xff\xd8"))
            return dict(AI_ANSWER)

        self.generate_json.side_effect = check_temp_file
        res = self.extract()
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.json(), AI_RESULT)
        self.assertFalse(BodyComposition.objects.exists())
        self.assertEqual(list(self.temp_dir.iterdir()), [])

    def test_temp_image_is_deleted_on_every_failure(self):
        for error in (GMSTimeoutError("t"), GMSServerError("s"), GMSValidationError("v")):
            self.generate_json.side_effect = error
            res = self.extract()
            self.assertEqual(res.status_code, 503)
            self.assertEqual(res.data["detail"], error.user_message)
            self.assertEqual(list(self.temp_dir.iterdir()), [])
        self.generate_json.side_effect = RuntimeError("예상하지 못한 오류")
        with self.assertRaises(RuntimeError):
            self.extract()
        self.assertEqual(list(self.temp_dir.iterdir()), [])

    def test_rejects_files_that_are_not_images(self):
        fake = SimpleUploadedFile("inbody.png", b"not an image", content_type="image/png")
        gif = image_file("inbody.png", "image/png", "GIF")
        text = SimpleUploadedFile("inbody.txt", b"hello", content_type="text/plain")
        for file in (fake, gif, text):
            res = self.extract(file)
            self.assertEqual(res.status_code, 400)
            self.assertIn("image", res.data)
        self.assertEqual(self.client.post(EXTRACT_URL, {}, format="multipart").status_code, 400)
        with patch("bodymetrics.services.MAX_IMAGE_BYTES", 10):
            self.assertEqual(self.extract().status_code, 400)
        self.generate_json.assert_not_called()

    def test_accepts_jpg_png_webp(self):
        for args in (("a.jpg", "image/jpeg", "JPEG"), ("a.png", "image/png", "PNG"), ("a.webp", "image/webp", "WEBP")):
            self.assertEqual(self.extract(image_file(*args)).status_code, 200, args)

    def test_missing_and_strange_values(self):
        self.generate_json.return_value = {
            **AI_ANSWER, "measured_at": "2999-01-01", "bmi": None, "weight_kg": 724, "height_cm": 17.5,
        }
        res = self.extract()
        self.assertIsNone(res.data["measured_at"])
        self.assertIsNone(res.data["bmi"])
        self.assertEqual(res.data["weight_kg"], 724.0)
        text = " ".join(res.data["warnings"])
        self.assertIn("체중 값이 일반적인 범위", text)
        self.assertIn("키 값이 일반적인 범위", text)
        self.assertIn("측정 날짜", text)

    def test_reads_score_and_segment_words(self):
        segments = {
            "trunk": {"kg": 24.6, "level": "표준"}, "left_arm": {"kg": 3.2, "level": "표준 이하"},
            "right_arm": {"kg": 33, "level": "Over"}, "left_leg": {"kg": None, "level": "모르겠음"},
        }
        self.generate_json.return_value = {**AI_ANSWER, "inbody_score": 72.6, "segmental_muscle": segments}
        res = self.extract()
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["inbody_score"], 73)
        result = res.data["segmental_muscle"]
        self.assertEqual(
            [result[key]["level"] for key in SEGMENTS], ["NORMAL", "UNDER", "OVER", None, None]
        )
        self.assertEqual(result["right_leg"], {"kg": None, "level": None})
        text = " ".join(res.data["warnings"])
        self.assertIn("오른팔 근육량이 일반적인 범위", text)
        self.assertIn("부위별 등급 일부", text)

    def test_segment_kg_not_printed_is_left_blank(self):
        # 결과지에 근육량 숫자가 없는데 AI가 막대 등을 보고 숫자를 채운 경우: 숫자는 비우고 등급만 남긴다
        self.generate_json.return_value = {**AI_ANSWER, "segmental_kg_printed": False}
        res = self.extract()
        self.assertEqual(res.status_code, 200, res.data)
        result = res.data["segmental_muscle"]
        self.assertEqual([result[key]["kg"] for key in SEGMENTS], [None] * 5)
        self.assertEqual([result[key]["level"] for key in SEGMENTS], [item["level"] for item in SEGMENTS.values()])
        self.assertIn("부위별 근육량(kg) 숫자를 찾지 못해", " ".join(res.data["warnings"]))

        # AI가 처음부터 숫자를 비워 두었으면 안내도 붙이지 않는다
        levels_only = {key: {"kg": None, "level": item["level"]} for key, item in SEGMENTS.items()}
        self.generate_json.return_value = {**AI_ANSWER, "segmental_kg_printed": False, "segmental_muscle": levels_only}
        res = self.extract()
        self.assertEqual(res.data["segmental_muscle"], levels_only)
        self.assertEqual(res.data["warnings"], [])

    def test_segments_are_blank_unless_marked_printed(self):
        # 인쇄 여부를 답하지 않았거나 둘 다 아니라고 하면 부위별 값을 하나도 채우지 않는다
        answers = (
            dict(AI_RESULT),
            {**AI_ANSWER, "segmental_kg_printed": False, "segmental_level_printed": False},
            {**AI_ANSWER, "segmental_kg_printed": "true", "segmental_level_printed": 1},
        )
        for answer in answers:
            self.generate_json.return_value = answer
            res = self.extract()
            self.assertEqual(res.status_code, 200, res.data)
            self.assertIsNone(res.data["segmental_muscle"])
            self.assertEqual(res.data["weight_kg"], 72.4)

    def test_old_answer_without_new_items_still_works(self):
        answer = dict(AI_RESULT)
        del answer["inbody_score"], answer["segmental_muscle"], answer["height_cm"]
        self.generate_json.return_value = answer
        res = self.extract()
        self.assertEqual(res.status_code, 200, res.data)
        self.assertIsNone(res.data["height_cm"])
        self.assertIsNone(res.data["inbody_score"])
        self.assertIsNone(res.data["segmental_muscle"])

    def test_nothing_found(self):
        self.generate_json.return_value = {
            key: (None if key not in ("confidence", "warnings") else value) for key, value in AI_RESULT.items()
        }
        res = self.extract()
        self.assertEqual(res.status_code, 400)
        self.assertIn("찾지 못했습니다", res.data["detail"])


class BodyCompositionTests(BodyTestCase):
    def save(self, **overrides):
        data = {"measured_at": "2026-12-16", "weight_kg": 72.4, "source": "IMAGE", "extraction_confidence": 0.9}
        data.update(overrides)
        return self.client.post(LIST_URL, data, format="json")

    def test_save_confirmed_values(self):
        res = self.save(skeletal_muscle_mass_kg=32.1)
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual((res.data["weight_kg"], res.data["bmi"]), (72.4, None))
        self.assertNotIn("extraction_confidence", res.data)
        self.assertTrue(BodyComposition.objects.get(user=self.user).user_confirmed)

    def test_rejects_impossible_values(self):
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        for field, bad in (("weight_kg", None), ("weight_kg", 724), ("body_fat_percentage", 99), ("measured_at", tomorrow)):
            res = self.save(**{field: bad})
            self.assertEqual(res.status_code, 400, (field, bad))
            self.assertIn(field, res.data)

    def test_save_score_and_segments(self):
        partial = {"trunk": {"kg": "24.62", "level": "NORMAL"}, "left_arm": {"kg": "", "level": "UNDER"}}
        res = self.save(inbody_score=73, segmental_muscle=partial)
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["inbody_score"], 73)
        self.assertEqual(res.data["segmental_muscle"]["trunk"], {"kg": 24.6, "level": "NORMAL"})
        self.assertEqual(res.data["segmental_muscle"]["left_arm"], {"kg": None, "level": "UNDER"})
        self.assertEqual(res.data["segmental_muscle"]["right_leg"], {"kg": None, "level": None})
        empty = {key: {"kg": None, "level": ""} for key in SEGMENTS}
        self.assertIsNone(self.save(segmental_muscle=empty).data["segmental_muscle"])

    def test_rejects_wrong_score_and_segments(self):
        bad_values = (
            ("inbody_score", 150), ("inbody_score", -1),
            ("segmental_muscle", {"head": {"kg": 3}}),
            ("segmental_muscle", {"trunk": {"kg": 24, "level": "GOOD"}}),
            ("segmental_muscle", {"left_arm": {"kg": 40}}),
            ("segmental_muscle", {"left_arm": {"kg": "많음"}}),
            ("segmental_muscle", {"left_arm": {"kg": True}}),
            ("segmental_muscle", ["trunk"]),
        )
        for field, bad in bad_values:
            res = self.save(**{field: bad})
            self.assertEqual(res.status_code, 400, (field, bad))
            self.assertIn(field, res.data)
        self.assertFalse(BodyComposition.objects.exists())

    def test_delete_own_record_only(self):
        mine = self.save().data["id"]
        other = get_user_model().objects.create_user(username="other", nickname="다른사람", password="fitloop1234!")
        theirs = BodyComposition.objects.create(user=other, measured_at="2026-12-01", weight_kg=90).id
        res = self.client.delete(f"{LIST_URL}{theirs}/")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.data["detail"], "요청한 항목을 찾을 수 없습니다.")
        self.assertTrue(BodyComposition.objects.filter(id=theirs).exists())
        self.assertEqual(self.client.delete(f"{LIST_URL}{mine}/").status_code, 204)
        self.assertFalse(BodyComposition.objects.filter(id=mine).exists())
        self.assertEqual(self.client.delete(f"{LIST_URL}{mine}/").status_code, 404)

    def test_newest_record_updates_profile_height_and_weight(self):
        res = self.save(measured_at="2026-12-16", weight_kg=72.4, height_cm=175.5)  # 프로필이 없어도 저장된다
        self.assertEqual((res.status_code, res.data["height_cm"]), (201, 175.5))
        profile = UserProfile.objects.create(
            user=self.user, birth_year=2000, height_cm=170, weight_kg=70, goal="HEALTH", level="BEGINNER",
            days_per_week=3, minutes_per_session=60, location="GYM", disclaimer_agreed_at=timezone.now(),
        )

        def body():
            profile.refresh_from_db()
            return float(profile.height_cm), float(profile.weight_kg)

        self.save(measured_at="2026-12-18", weight_kg=71.8, height_cm=175.4)
        self.assertEqual(body(), (175.4, 71.8))
        self.save(measured_at="2026-12-01", weight_kg=74.0, height_cm=175.0)  # 지난 기록은 반영하지 않는다
        self.assertEqual(body(), (175.4, 71.8))
        self.save(measured_at="2026-12-18", weight_kg=71.2)  # 키를 못 읽었으면 체중만 바꾼다
        self.assertEqual(body(), (175.4, 71.2))
        self.assertEqual(self.save(height_cm=30).status_code, 400)

    def test_list_is_own_array_sorted_by_date(self):
        self.save(measured_at="2026-12-16")
        self.save(measured_at="2026-11-20")
        other = get_user_model().objects.create_user(username="other", nickname="다른사람", password="fitloop1234!")
        BodyComposition.objects.create(user=other, measured_at="2026-12-01", weight_kg=90)
        res = self.client.get(LIST_URL)
        self.assertEqual([item["measured_at"] for item in res.data], ["2026-11-20", "2026-12-16"])

    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(LIST_URL).status_code, 401)
        self.assertEqual(self.client.post(EXTRACT_URL).status_code, 401)
        self.assertEqual(self.client.delete(f"{LIST_URL}1/").status_code, 401)
