"""대체 후보 규칙(명세서 12절)과 운동 교체 API 테스트."""

from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from workouts.models import ExercisePreference, PlannedExercise, PlanWeek, WorkoutDay, WorkoutPlan
from workouts.test_routine import create_exercise, create_profile, create_user

from .models import ReplacementHistory

QUAD = {"primary_muscles": ["quadriceps"], "secondary_muscles": ["glutes", "hamstrings"]}


def alternatives_url(exercise, **params):
    query = "&".join(f"{key}={value}" for key, value in params.items())
    return f"/api/exercises/{exercise.id}/alternatives/" + (f"?{query}" if query else "")


class ReplacementTestCase(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.profile = create_profile(self.user)
        self.client.force_authenticate(self.user)
        self.squat = create_exercise("Barbell_Squat", **QUAD)
        self.leg_press = create_exercise("Leg_Press", equipment="machine", **QUAD)
        self.goblet = create_exercise(
            "Goblet_Squat", equipment="kettlebells", primary_muscles=["quadriceps"], secondary_muscles=["glutes"]
        )
        self.lunge = create_exercise("Dumbbell_Lunges", equipment="dumbbell", **QUAD)
        self.front_squat = create_exercise("Front_Barbell_Squat", **QUAD)
        self.bench = create_exercise("Bench_Press")  # 가슴 운동이라 대체가 아니다

        today = timezone.localdate()
        plan = WorkoutPlan.objects.create(
            user=self.user, title="플랜", goal="HEALTH", start_date=today, end_date=today + timedelta(days=27)
        )
        week = PlanWeek.objects.create(plan=plan, week_number=1)
        self.day = WorkoutDay.objects.create(week=week, scheduled_date=today, title="1일차", estimated_minutes=60)
        self.planned = PlannedExercise.objects.create(
            workout_day=self.day, exercise=self.squat, order=1, target_sets=3,
            target_reps_min=8, target_reps_max=12, rest_seconds=90,
        )

    def ids(self, response):
        self.assertEqual(response.status_code, 200, response.data)
        return [item["exercise"]["id"] for item in response.data]

    def replace(self, to_exercise, reason="NO_EQUIPMENT", **extra):
        data = {"planned_exercise_id": self.planned.id, "to_exercise_id": to_exercise.id, "reason": reason, **extra}
        return self.client.post(f"/api/workout-days/{self.day.id}/replace/", data, format="json")


class AlternativesTests(ReplacementTestCase):
    def test_same_primary_muscle_only_and_sorted_by_score(self):
        res = self.client.get(alternatives_url(self.squat))
        ids = self.ids(res)
        self.assertNotIn(self.squat.id, ids)
        self.assertNotIn(self.bench.id, ids)
        # 보조근이 더 많이 겹치는 운동이 먼저 (주동근 5 + 보조근 2×2 + 종류 2 + 동작 방식 1 = 12)
        self.assertEqual(res.data[0]["score"], 12)
        self.assertEqual(res.data[-1]["exercise"]["id"], self.goblet.id)
        self.assertEqual(set(res.data[0]["exercise"]), {"id", "name_en", "name_ko", "equipment", "primary_muscles", "image_urls"})

    def test_no_equipment_excludes_same_equipment(self):
        ids = self.ids(self.client.get(alternatives_url(self.squat, reason="NO_EQUIPMENT")))
        self.assertNotIn(self.front_squat.id, ids)
        self.assertIn(self.leg_press.id, ids)

    def test_pain_area_excludes_risky_moves(self):
        ids = self.ids(self.client.get(alternatives_url(self.squat, reason="PAIN", pain_area="KNEE")))
        self.assertNotIn(self.lunge.id, ids)
        self.assertIn(self.leg_press.id, self.ids(self.client.get(alternatives_url(self.squat))))

    def test_knee_pain_replaces_quad_move_with_hip_and_hamstring_moves(self):
        # 무릎이 아파서 스쿼트를 바꾸면 초급 스쿼트도 빼고, 스쿼트가 같이 쓰던 엉덩이·햄스트링 운동을 보여 준다
        bridge = create_exercise(
            "Barbell_Glute_Bridge", primary_muscles=["glutes"], secondary_muscles=["hamstrings"]
        )
        curl = create_exercise(
            "Lying_Leg_Curls", equipment="machine", mechanic="isolation", primary_muscles=["hamstrings"]
        )
        res = self.client.get(alternatives_url(self.squat, reason="PAIN", pain_area="KNEE"))
        ids = self.ids(res)
        for quad_move in (self.leg_press, self.goblet, self.lunge, self.front_squat):
            self.assertNotIn(quad_move.id, ids)
        self.assertEqual(set(ids), {bridge.id, curl.id})
        self.assertEqual(ids[0], bridge.id)  # 보조근(햄스트링)까지 겹치는 쪽이 먼저

    def test_pain_elsewhere_keeps_same_muscle_moves(self):
        # 손목은 하체 근육과 관계가 없어서 대퇴사두 운동이 그대로 후보에 남는다
        ids = self.ids(self.client.get(alternatives_url(self.squat, reason="PAIN", pain_area="WRIST")))
        self.assertIn(self.leg_press.id, ids)
        self.assertIn(self.goblet.id, ids)

    def test_profile_level_and_location(self):
        expert = create_exercise("Expert_Squat", level="expert", **QUAD)
        self.assertNotIn(expert.id, self.ids(self.client.get(alternatives_url(self.squat))))
        self.profile.location = "HOME"
        self.profile.save()
        ids = self.ids(self.client.get(alternatives_url(self.squat)))
        self.assertNotIn(self.leg_press.id, ids)  # 집에는 머신이 없다
        self.assertIn(self.goblet.id, ids)

    def test_preference_changes_order(self):
        ExercisePreference.objects.create(user=self.user, exercise=self.goblet, rating_avg=5, rating_count=3)
        ExercisePreference.objects.create(user=self.user, exercise=self.leg_press, rating_avg=1, rating_count=2)
        res = self.client.get(alternatives_url(self.squat))
        self.assertEqual(res.data[-1]["exercise"]["id"], self.leg_press.id)

    def test_exclude_exercises_already_in_the_day(self):
        PlannedExercise.objects.create(
            workout_day=self.day, exercise=self.leg_press, order=2, target_sets=3,
            target_reps_min=8, target_reps_max=12, rest_seconds=90,
        )
        ids = self.ids(self.client.get(alternatives_url(self.squat, workout_day_id=self.day.id)))
        self.assertNotIn(self.leg_press.id, ids)

    def test_invalid_query(self):
        self.assertEqual(self.client.get(alternatives_url(self.squat, reason="BORED")).status_code, 400)
        self.assertEqual(self.client.get("/api/exercises/999999/alternatives/").status_code, 404)


class ReplaceTests(ReplacementTestCase):
    def test_replace_keeps_id_and_order(self):
        res = self.replace(self.leg_press)
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual((res.data["id"], res.data["order"]), (self.planned.id, 1))
        self.assertEqual(res.data["exercise"]["id"], self.leg_press.id)
        self.assertEqual(res.data["replaced_from"], {"exercise_id": self.squat.id, "name_en": "Barbell Squat", "name_ko": None})

        history = ReplacementHistory.objects.get()
        self.assertEqual((history.from_exercise, history.to_exercise, history.reason), (self.squat, self.leg_press, "NO_EQUIPMENT"))
        out = ExercisePreference.objects.get(user=self.user, exercise=self.squat)
        into = ExercisePreference.objects.get(user=self.user, exercise=self.leg_press)
        self.assertEqual((out.replace_out_count, into.replace_in_count), (1, 1))

    def test_replace_twice_remembers_first_and_back_clears(self):
        self.replace(self.leg_press)
        self.assertEqual(self.replace(self.goblet).data["replaced_from"]["exercise_id"], self.squat.id)
        self.assertIsNone(self.replace(self.squat).data["replaced_from"])

    def test_pain_needs_area(self):
        self.assertEqual(self.replace(self.leg_press, reason="PAIN").status_code, 400)
        self.assertEqual(self.replace(self.leg_press, reason="PAIN", pain_area="KNEE").status_code, 200)
        self.assertEqual(ReplacementHistory.objects.get().pain_area, "KNEE")

    def test_rejects_invalid_targets(self):
        self.assertEqual(self.replace(self.squat).status_code, 400)  # 같은 운동
        other = PlannedExercise.objects.create(
            workout_day=self.day, exercise=self.leg_press, order=2, target_sets=3,
            target_reps_min=8, target_reps_max=12, rest_seconds=90,
        )
        self.assertEqual(self.replace(self.leg_press).status_code, 400)  # 이미 이날 계획에 있음
        self.day.status = WorkoutDay.Status.COMPLETED
        self.day.save()
        self.assertEqual(self.replace(self.goblet).status_code, 400)  # 완료한 날
        self.assertFalse(ReplacementHistory.objects.exists())
        self.assertEqual(other.exercise, self.leg_press)

    def test_other_users_day_is_404(self):
        self.client.force_authenticate(create_user("jisu", "지수"))
        self.assertEqual(self.replace(self.leg_press).status_code, 404)
        self.assertEqual(self.client.get(alternatives_url(self.squat, workout_day_id=self.day.id)).status_code, 404)

    def test_planned_exercise_must_belong_to_day(self):
        data = {"planned_exercise_id": 999999, "to_exercise_id": self.leg_press.id, "reason": "PREFERENCE"}
        res = self.client.post(f"/api/workout-days/{self.day.id}/replace/", data, format="json")
        self.assertEqual(res.status_code, 404)
