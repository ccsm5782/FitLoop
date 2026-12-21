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

from .models import BodyComposition

LIST_URL = "/api/body-compositions/"
EXTRACT_URL = "/api/body-compositions/extract/"

AI_RESULT = {
    "measured_at": "2026-12-16", "weight_kg": 72.4, "skeletal_muscle_mass_kg": 32.1,
    "body_fat_mass_kg": 14.8, "body_fat_percentage": 20.4, "bmi": 23.6, "confidence": 0.91, "warnings": [],
}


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
        self.generate_json.return_value = dict(AI_RESULT)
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
            return dict(AI_RESULT)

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
        self.generate_json.return_value = {**AI_RESULT, "measured_at": "2999-01-01", "bmi": None, "weight_kg": 724}
        res = self.extract()
        self.assertIsNone(res.data["measured_at"])
        self.assertIsNone(res.data["bmi"])
        self.assertEqual(res.data["weight_kg"], 724.0)
        text = " ".join(res.data["warnings"])
        self.assertIn("체중 값이 일반적인 범위", text)
        self.assertIn("측정 날짜", text)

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
