from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase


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
