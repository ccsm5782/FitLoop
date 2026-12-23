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

    def test_familiar_exercises_come_first(self):
        # 널리 쓰는 기본 운동 → 한글 이름이 있는 운동 → 영어 이름만 있는 운동 (한글 이름은 NULL이거나 빈 글자)
        for external_id, name_ko in (("A_Move", None), ("B_Move", ""), ("C_Move", "가 운동")):
            Exercise.objects.create(external_id=external_id, name_en=external_id, name_ko=name_ko)
        response = self.client.get("/api/exercises/")
        names = [item["name_en"] for item in response.data["results"]]
        self.assertEqual(names[:2], ["Barbell Squat", "C_Move"])
        self.assertEqual(set(names[2:]), {"A_Move", "B_Move"})

    def test_detail(self):
        response = self.client.get(f"/api/exercises/{self.exercise.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["external_id"], "Barbell_Squat")

    def test_missing_exercise_returns_korean_message(self):
        # get_object_or_404의 영어 문구 대신 공통 한글 문구 (config/exceptions.py)
        response = self.client.get("/api/exercises/999999/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data, {"detail": "요청한 항목을 찾을 수 없습니다."})


class NamesKoTests(APITestCase):
    def test_common_exercises_all_have_korean_name(self):
        from workouts.selectors import COMMON_EXERCISES

        from .names_ko import NAMES_KO

        self.assertEqual(COMMON_EXERCISES - set(NAMES_KO), set())

    def test_korean_names_are_unique(self):
        # 대체 후보 창에서 서로 다른 운동이 같은 이름으로 보이면 고를 수 없다
        from collections import Counter

        from .names_ko import NAMES_KO

        duplicates = [name for name, count in Counter(NAMES_KO.values()).items() if count > 1]
        self.assertEqual(duplicates, [])

    def test_apply_names_ko_and_search(self):
        from .names_ko import apply_names_ko

        user = get_user_model().objects.create_user(username="yumin", nickname="유민", password="fitloop1234!")
        self.client.force_authenticate(user)
        Exercise.objects.create(external_id="Barbell_Squat", name_en="Barbell Squat")
        Exercise.objects.create(external_id="Unknown_Move", name_en="Unknown Move")

        self.assertEqual(apply_names_ko(Exercise), 1)
        self.assertEqual(apply_names_ko(Exercise), 0)  # 이미 같은 값이면 다시 저장하지 않는다
        self.assertEqual(Exercise.objects.get(external_id="Barbell_Squat").name_ko, "바벨 스쿼트")
        self.assertFalse(Exercise.objects.get(external_id="Unknown_Move").name_ko)

        response = self.client.get("/api/exercises/", {"search": "스쿼트"})
        self.assertEqual([item["name_ko"] for item in response.data["results"]], ["바벨 스쿼트"])
