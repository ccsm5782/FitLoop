"""4주 루틴 생성, 현재 플랜, 오늘의 운동 테스트. GMS는 호출하지 않는다."""

import copy
from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from ai.exceptions import GMSTimeoutError
from bodymetrics.models import BodyComposition
from exercises.models import Exercise
from profiles.models import UserProfile

from .models import ExercisePreference, WorkoutDay, WorkoutPlan
from .selectors import normalize_pain_areas, select_candidates
from .services import day_offsets_by_week

GENERATE_URL = "/api/plans/generate/"
CURRENT_URL = "/api/plans/current/"
TODAY_URL = "/api/workouts/today/"


def create_user(username="minsu", nickname="민수"):
    return get_user_model().objects.create_user(username=username, nickname=nickname, password="fitloop1234!")


def create_profile(user, **overrides):
    data = {
        "birth_year": 2000, "gender": "MALE", "height_cm": 175, "weight_kg": 72.4,
        "goal": "HYPERTROPHY", "level": "BEGINNER", "days_per_week": 3, "minutes_per_session": 60,
        "location": "GYM", "focus_muscles": ["chest"], "pain_areas": [], "pain_note": "",
        "disclaimer_agreed_at": timezone.now(),
    }
    data.update(overrides)
    return UserProfile.objects.create(user=user, **data)


def create_exercise(external_id, **overrides):
    data = {
        "name_en": external_id.replace("_", " "), "level": "beginner", "category": "strength",
        "mechanic": "compound", "equipment": "barbell", "primary_muscles": ["chest"],
        "image_paths": [f"{external_id}/0.jpg", f"{external_id}/1.jpg"],
    }
    data.update(overrides)
    return Exercise.objects.create(external_id=external_id, **data)


def make_routine(exercise_ids, offsets=(0, 2, 4)):
    return {
        "title": "4주 근비대",
        "weeks": [
            {
                "week_number": week,
                "focus": f"{week}주차 목표",
                "days": [
                    {
                        "day_offset": (week - 1) * 7 + offset,
                        "title": "전신",
                        "estimated_minutes": 60,
                        "exercises": [
                            {"exercise_id": pk, "sets": 3, "reps_min": 8, "reps_max": 12, "rest_seconds": 90, "note": "천천히"}
                            for pk in exercise_ids
                        ],
                    }
                    for offset in offsets
                ],
            }
            for week in (1, 2, 3, 4)
        ],
    }


class RoutineTestCase(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.client.force_authenticate(self.user)
        self.exercises = [create_exercise(f"Lift_{i}") for i in range(4)]
        self.routine = make_routine([e.id for e in self.exercises])
        patcher = patch("workouts.services.GMSClient")
        self.generate_json = patcher.start().return_value.generate_json
        self.generate_json.return_value = self.routine
        self.addCleanup(patcher.stop)


class PlanGenerateTests(RoutineTestCase):
    def test_creates_four_week_plan_starting_today(self):
        create_profile(self.user)
        res = self.client.post(GENERATE_URL)
        self.assertEqual(res.status_code, 201, res.data)
        today = timezone.localdate()
        self.assertEqual(res.data["start_date"], today.isoformat())
        self.assertEqual(res.data["end_date"], (today + timedelta(days=27)).isoformat())
        self.assertEqual([w["week_number"] for w in res.data["weeks"]], [1, 2, 3, 4])
        self.assertEqual(WorkoutDay.objects.count(), 12)
        first_day = res.data["weeks"][0]["days"][0]
        self.assertEqual(first_day["scheduled_date"], today.isoformat())
        self.assertEqual([e["order"] for e in first_day["exercises"]], [1, 2, 3, 4])
        self.assertEqual([e["is_required"] for e in first_day["exercises"]], [True, True, True, False])
        self.assertEqual(res.data["weeks"][3]["days"][2]["scheduled_date"], (today + timedelta(days=25)).isoformat())

    def test_plan_days_follow_preferred_weekdays(self):
        create_profile(self.user, preferred_weekdays=[0, 2, 4])  # 월, 수, 금
        today = timezone.localdate()
        week_one = day_offsets_by_week(3, [0, 2, 4], today)[1]
        self.generate_json.return_value = make_routine([e.id for e in self.exercises], week_one)
        res = self.client.post(GENERATE_URL)
        self.assertEqual(res.status_code, 201, res.data)
        dates = list(WorkoutDay.objects.values_list("scheduled_date", flat=True))
        self.assertEqual(len(dates), 12)
        self.assertEqual({day.weekday() for day in dates}, {0, 2, 4})
        self.assertIn(str(week_one), str(self.generate_json.call_args.kwargs["messages"]))

    def test_day_offsets_by_week(self):
        thursday = date(2026, 12, 24)
        self.assertEqual(day_offsets_by_week(3)[1], [0, 2, 4])
        mon_wed_fri = day_offsets_by_week(3, [0, 2, 4], thursday)
        self.assertEqual((mon_wed_fri[1], mon_wed_fri[2]), ([1, 4, 6], [8, 11, 13]))
        self.assertEqual(day_offsets_by_week(3, [0, 2], thursday)[1], [0, 2, 4])  # 수가 안 맞으면 고르게 나눈다

    def test_ai_weight_is_saved_in_half_kg_steps(self):
        create_profile(self.user)
        Exercise.objects.filter(pk=self.exercises[1].pk).update(equipment="body only")
        Exercise.objects.filter(pk=self.exercises[2].pk).update(force="static")  # 버티는 운동
        for week in self.routine["weeks"]:
            for day in week["days"]:
                for item, weight in zip(day["exercises"], (52.3, 10, 15)):
                    item["weight_kg"] = weight
        res = self.client.post(GENERATE_URL)
        self.assertEqual(res.status_code, 201, res.data)
        first = res.data["weeks"][0]["days"][0]["exercises"]
        # 맨몸·버티는 운동과 중량을 주지 않은 운동은 비워 둔다
        self.assertEqual([item["target_weight"] for item in first], [52.5, None, None, None])

    def test_prompt_has_the_latest_body_composition(self):
        create_profile(self.user)
        BodyComposition.objects.create(user=self.user, measured_at=date(2026, 12, 1), weight_kg=75)
        BodyComposition.objects.create(
            user=self.user, measured_at=date(2026, 12, 20), weight_kg="72.1", skeletal_muscle_mass_kg="33.6",
            body_fat_percentage="18.0",
            segmental_muscle={"trunk": {"kg": 25.3, "level": "OVER"}, "left_leg": {"kg": None, "level": "UNDER"}},
        )
        self.client.post(GENERATE_URL)
        prompt = str(self.generate_json.call_args.kwargs["messages"])
        self.assertIn(
            "체성분: 2026-12-20 측정, 체중 72.1kg, 골격근량 33.6kg, 체지방률 18.0%, 부위별 근육 몸통 표준이상, 왼다리 표준이하",
            prompt,
        )
        self.assertIn("weight_kg", prompt)

    def test_prompt_without_body_composition(self):
        create_profile(self.user)
        self.client.post(GENERATE_URL)
        self.assertIn("체성분: 기록 없음 (키와 체중으로 판단)", str(self.generate_json.call_args.kwargs["messages"]))

    def test_new_routine_skips_exercises_rated_under_1_five_times(self):
        create_profile(self.user)
        disliked, few_ratings, one_point = self.exercises[:3]
        for exercise, avg, count in ((disliked, 0.8, 5), (few_ratings, 0, 4), (one_point, 1, 10)):
            ExercisePreference.objects.create(user=self.user, exercise=exercise, rating_avg=avg, rating_count=count)
        self.generate_json.return_value = make_routine([e.id for e in self.exercises[1:]])
        res = self.client.post(GENERATE_URL)
        self.assertEqual(res.status_code, 201, res.data)
        candidates = self.generate_json.call_args.kwargs["messages"][1]["content"]
        # 5번 이상 평가했고 평균 1점 미만인 운동만 빠진다
        self.assertNotIn(f"{disliked.id}|{disliked.name_en}|", candidates)
        for kept in (few_ratings, one_point, self.exercises[3]):
            self.assertIn(f"{kept.id}|{kept.name_en}|", candidates)

    def test_profile_and_exercises_are_required(self):
        res = self.client.post(GENERATE_URL)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.data["detail"], "프로필을 먼저 작성해 주세요.")
        create_profile(self.user)
        Exercise.objects.all().delete()
        self.assertEqual(self.client.post(GENERATE_URL).status_code, 400)
        self.generate_json.assert_not_called()

    def test_invalid_routines_are_never_saved(self):
        create_profile(self.user)
        unknown, duplicated, missing_week, reversed_reps, same_twice = (copy.deepcopy(self.routine) for _ in range(5))
        unknown["weeks"][0]["days"][0]["exercises"][0]["exercise_id"] = 999999
        duplicated["weeks"][1]["days"][1]["day_offset"] = 7
        missing_week["weeks"][3]["week_number"] = 1
        reversed_reps["weeks"][0]["days"][0]["exercises"][0]["reps_min"] = 20
        same_twice["weeks"][2]["days"][0]["exercises"][1]["exercise_id"] = self.exercises[0].id
        for bad in (unknown, duplicated, missing_week, reversed_reps, same_twice):
            self.generate_json.return_value = bad
            res = self.client.post(GENERATE_URL)
            self.assertEqual(res.status_code, 503)
            self.assertIn("detail", res.data)
            self.assertFalse(WorkoutPlan.objects.exists())

    def test_retries_once_with_the_problem(self):
        create_profile(self.user)
        bad = copy.deepcopy(self.routine)
        bad["weeks"][0]["days"][0]["exercises"][0]["exercise_id"] = 999999
        self.generate_json.side_effect = [bad, self.routine]
        self.assertEqual(self.client.post(GENERATE_URL).status_code, 201)
        self.assertEqual(self.generate_json.call_count, 2)
        retry_messages = self.generate_json.call_args.kwargs["messages"]
        self.assertIn("999999", retry_messages[-1]["content"])

    def test_ai_failure_keeps_the_current_plan(self):
        create_profile(self.user)
        self.client.post(GENERATE_URL)
        self.generate_json.side_effect = GMSTimeoutError("timeout")
        res = self.client.post(GENERATE_URL)
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.data["detail"], GMSTimeoutError.user_message)
        self.assertEqual(self.client.get(CURRENT_URL).status_code, 200)

    def test_regenerating_archives_the_previous_plan(self):
        create_profile(self.user)
        first = self.client.post(GENERATE_URL).data["id"]
        second = self.client.post(GENERATE_URL).data
        self.assertEqual(second["generation_version"], 2)
        self.assertEqual(WorkoutPlan.objects.get(pk=first).status, "ARCHIVED")
        self.assertEqual(self.client.get(CURRENT_URL).data["id"], second["id"])

    def test_prompt_has_no_account_information(self):
        create_profile(self.user, pain_areas=["KNEE"])
        self.client.post(GENERATE_URL)
        prompt = str(self.generate_json.call_args.kwargs["messages"])
        self.assertIn("KNEE", prompt)
        self.assertNotIn(self.user.username, prompt)
        self.assertNotIn(self.user.nickname, prompt)


class PlanReadTests(RoutineTestCase):
    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.post(GENERATE_URL).status_code, 401)
        self.assertEqual(self.client.get(CURRENT_URL).status_code, 401)
        self.assertEqual(self.client.get(TODAY_URL).status_code, 401)

    def test_no_plan(self):
        self.assertEqual(self.client.get(CURRENT_URL).status_code, 404)
        self.assertEqual(self.client.get(TODAY_URL).data, {"workout_day": None})

    def test_today_and_rest_day(self):
        create_profile(self.user)
        self.client.post(GENERATE_URL)
        day = self.client.get(TODAY_URL).data["workout_day"]
        self.assertEqual(day["scheduled_date"], timezone.localdate().isoformat())
        self.assertEqual(day["exercises"][0]["exercise"]["image_urls"][0], "/static/exercises/Lift_0/0.jpg")
        self.assertIsNone(day["session_id"])
        WorkoutDay.objects.filter(pk=day["id"]).delete()
        self.assertEqual(self.client.get(TODAY_URL).data, {"workout_day": None})

    def test_other_users_plan_is_hidden(self):
        create_profile(self.user)
        self.client.post(GENERATE_URL)
        self.client.force_authenticate(create_user("other", "다른사람"))
        self.assertEqual(self.client.get(CURRENT_URL).status_code, 404)
        self.assertEqual(self.client.get(TODAY_URL).data, {"workout_day": None})

    def test_plan_query_count_does_not_grow_with_days(self):
        create_profile(self.user)
        self.client.post(GENERATE_URL)
        with self.assertNumQueries(5):
            self.client.get(CURRENT_URL)


class CandidateTests(APITestCase):
    def names(self, **profile):
        return {e.external_id for e in select_candidates(create_profile(create_user(), **profile))}

    def test_level_and_location(self):
        create_exercise("Barbell_Lift")
        create_exercise("Pushup", equipment="body only")
        create_exercise("Hard_Pushup", equipment="body only", level="expert")
        create_exercise("Stretch", equipment="body only", category="stretching")
        self.assertEqual(self.names(location="HOME"), {"Pushup"})

    def test_pain_area_removes_risky_moves(self):
        create_exercise("Dumbbell_Lunges", primary_muscles=["quadriceps"])
        create_exercise("Leg_Press", primary_muscles=["quadriceps"])
        create_exercise("Hard_Squat", primary_muscles=["quadriceps"], level="intermediate")
        self.assertEqual(self.names(pain_areas=["무릎"], level="INTERMEDIATE"), {"Leg_Press"})

    def test_minor_muscles_only_when_focused(self):
        create_exercise("Wrist_Curl", primary_muscles=["forearms"])
        create_exercise("Bench")
        self.assertEqual(self.names(), {"Bench"})

    def test_normalize_pain_areas(self):
        self.assertEqual(normalize_pain_areas(["knee", "허리", "KNEE", "모르는값"]), ["KNEE", "LOWER_BACK"])
