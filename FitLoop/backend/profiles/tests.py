from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from bodymetrics.models import BodyComposition

from .models import UserProfile


class ProfileApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="yumin", nickname="유민", password="fitloop1234!"
        )
        self.client.force_authenticate(self.user)
        self.payload = {
            "birth_year": 2000, "gender": "MALE", "height_cm": "175.0",
            "weight_kg": "72.4", "goal": "HYPERTROPHY", "level": "BEGINNER",
            "days_per_week": 3, "minutes_per_session": 60, "location": "GYM",
            "focus_muscles": ["chest"], "pain_areas": ["KNEE"],
            "pain_note": "가끔 불편함", "disclaimer_agreed": True,
        }

    def test_get_before_onboarding_returns_404(self):
        response = self.client.get("/api/profile/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_and_get_own_profile(self):
        response = self.client.patch("/api/profile/", self.payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["nickname"], "유민")
        self.assertEqual(response.data["goal"], "HYPERTROPHY")
        response = self.client.get("/api/profile/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_future_birth_year_is_rejected(self):
        year = timezone.localdate().year
        response = self.client.patch("/api/profile/", {**self.payload, "birth_year": year + 1}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["birth_year"], ["출생연도는 올해보다 뒤일 수 없습니다."])
        response = self.client.patch("/api/profile/", {**self.payload, "birth_year": year}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_disclaimer_is_required_on_creation(self):
        payload = {**self.payload, "disclaimer_agreed": False}
        response = self.client.patch("/api/profile/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_body_parts_are_normalized_and_deduplicated(self):
        payload = {
            **self.payload,
            "focus_muscles": ["Lower_Back", "chest", " chest "],
            "pain_areas": ["무릎", "knee", "lower back"],
        }
        response = self.client.patch("/api/profile/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["focus_muscles"], ["lower back", "chest"])
        self.assertEqual(response.data["pain_areas"], ["KNEE", "LOWER_BACK"])

    def test_unknown_body_parts_are_rejected(self):
        for field, value in (("focus_muscles", ["chest", "wings"]), ("pain_areas", ["TAIL"])):
            with self.subTest(field=field):
                response = self.client.patch("/api/profile/", {**self.payload, field: value}, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)

    def test_pain_note_is_limited_to_300_characters(self):
        response = self.client.patch("/api/profile/", {**self.payload, "pain_note": "가" * 301}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("pain_note", response.data)

        response = self.client.patch("/api/profile/", {**self.payload, "pain_note": "가" * 300}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_level_labels(self):
        self.assertEqual([label for _, label in UserProfile.Level.choices], ["초급", "중급", "고급"])

    def test_preferred_weekdays_are_sorted_and_match_days(self):
        response = self.client.patch("/api/profile/", {**self.payload, "preferred_weekdays": [4, 0, 2, 2]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["preferred_weekdays"], [0, 2, 4])

        for bad in ([0, 2], ["월", "수", "금"], [1, 3, 7], [True, 2, 4], "0,2,4"):
            with self.subTest(bad=bad):
                response = self.client.patch("/api/profile/", {"preferred_weekdays": bad}, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("preferred_weekdays", response.data)
        response = self.client.patch("/api/profile/", {"preferred_weekdays": []}, format="json")
        self.assertEqual(response.data["preferred_weekdays"], [])

    def test_changing_days_clears_weekdays_that_no_longer_fit(self):
        self.client.patch("/api/profile/", {**self.payload, "preferred_weekdays": [0, 2, 4]}, format="json")
        response = self.client.patch("/api/profile/", {"minutes_per_session": 50}, format="json")
        self.assertEqual(response.data["preferred_weekdays"], [0, 2, 4])
        response = self.client.patch("/api/profile/", {"days_per_week": 4}, format="json")
        self.assertEqual(response.data["preferred_weekdays"], [])
        response = self.client.patch(
            "/api/profile/", {"days_per_week": 2, "preferred_weekdays": [1, 3]}, format="json"
        )
        self.assertEqual((response.data["days_per_week"], response.data["preferred_weekdays"]), (2, [1, 3]))

    def test_latest_inbody_shows_the_newest_record(self):
        response = self.client.patch("/api/profile/", self.payload, format="json")
        self.assertIsNone(response.data["latest_inbody"])
        BodyComposition.objects.create(user=self.user, measured_at="2026-12-20", weight_kg="71.5", height_cm="175.2")
        BodyComposition.objects.create(user=self.user, measured_at="2026-12-01", weight_kg="73.0")
        response = self.client.get("/api/profile/")
        self.assertEqual(
            response.data["latest_inbody"], {"measured_at": "2026-12-20", "weight_kg": 71.5, "height_cm": 175.2}
        )
