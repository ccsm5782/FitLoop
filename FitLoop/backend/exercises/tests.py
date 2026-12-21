from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Exercise


class ExerciseApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="yumin", nickname="유민", password="fitloop1234!"
        )
        self.client.force_authenticate(self.user)
        self.exercise = Exercise.objects.create(
            external_id="Barbell_Squat",
            name_en="Barbell Squat",
            equipment="barbell",
            primary_muscles=["quadriceps"],
            image_paths=["Barbell_Squat/0.jpg", "Barbell_Squat/1.jpg"],
        )

    def test_list_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/exercises/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_search_and_image_urls(self):
        response = self.client.get("/api/exercises/?search=squat")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        item = response.data["results"][0]
        self.assertEqual(item["id"], self.exercise.id)
        self.assertEqual(item["image_urls"][0], "/static/exercises/Barbell_Squat/0.jpg")

    def test_detail(self):
        response = self.client.get(f"/api/exercises/{self.exercise.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["external_id"], "Barbell_Squat")
