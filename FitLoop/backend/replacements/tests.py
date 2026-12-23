"""대체 후보 규칙(명세서 12절), 운동 교체, 운동 화면에서 운동 추가, 다음 운동을 오늘로 당기기 API 테스트."""

from datetime import timedelta
from unittest.mock import patch

from django.utils import timezone
from rest_framework.test import APITestCase

from ai.exceptions import GMSConfigError, GMSTimeoutError
from attendance.services import planned_dates
from bodymetrics.models import BodyComposition
from workouts.models import ExercisePreference, PlannedExercise, PlanWeek, WorkoutDay, WorkoutPlan, WorkoutSession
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


class AddExerciseTests(ReplacementTestCase):
    def setUp(self):
        super().setUp()
        self.url = f"/api/workout-days/{self.day.id}/exercises/"
        patcher = patch("replacements.services.GMSClient")
        self.generate_json = patcher.start().return_value.generate_json
        self.generate_json.return_value = {"sets": 3, "reps_min": 8, "reps_max": 12, "weight_kg": 21.3}
        self.addCleanup(patcher.stop)

    def add(self, exercise, status=201):
        res = self.client.post(self.url, {"exercise_id": exercise.id}, format="json")
        self.assertEqual(res.status_code, status, res.data)
        return res.data

    def log(self, exercise, sets, day_offset=-3):
        """지난 운동 기록 하나를 만든다. sets는 (중량, 횟수, 완료) 목록."""
        today = timezone.localdate()
        week = PlanWeek.objects.create(plan=self.day.week.plan, week_number=9)
        day = WorkoutDay.objects.create(
            week=week, scheduled_date=today + timedelta(days=day_offset), title="지난 운동", estimated_minutes=60
        )
        session = WorkoutSession.objects.create(
            user=self.user, workout_day=day, started_at=timezone.now() + timedelta(days=day_offset)
        )
        log = session.exercise_logs.create(exercise=exercise, satisfaction=4)
        for number, (weight, reps, completed) in enumerate(sets, start=1):
            log.sets.create(set_number=number, weight_kg=weight, reps=reps, completed=completed)
        return session

    def test_ai_recommends_from_body_composition_when_no_record(self):
        BodyComposition.objects.create(
            user=self.user, measured_at=timezone.localdate(), weight_kg="72.1", skeletal_muscle_mass_kg="33.6"
        )
        data = self.add(self.bench)
        self.assertEqual((data["order"], data["is_required"], data["is_added"]), (2, False, True))
        # 0.5kg 단위로 맞춘다
        self.assertEqual((data["target_sets"], data["target_reps_min"], data["target_reps_max"]), (3, 8, 12))
        self.assertEqual(data["target_weight"], 21.5)
        self.assertEqual(data["notes"], "체성분과 운동 수준을 보고 AI가 정한 시작 중량이에요.")
        prompt = str(self.generate_json.call_args.kwargs["messages"])
        self.assertIn("골격근량 33.6kg", prompt)
        self.assertIn("Bench Press|chest|barbell", prompt)
        self.assertNotIn(self.user.username, prompt)

    def test_last_record_comes_first(self):
        self.log(self.bench, [(40, 10, True), (42.5, 8, True), (45, 3, False)])
        data = self.add(self.bench)
        self.generate_json.assert_not_called()
        # 완료한 세트만 본다
        self.assertEqual(
            (data["target_sets"], data["target_reps_min"], data["target_reps_max"], data["target_weight"]),
            (2, 8, 10, 42.5),
        )
        self.assertTrue(data["notes"].startswith("지난 기록("))

    def test_ai_failure_uses_defaults(self):
        self.generate_json.side_effect = GMSTimeoutError("timeout")
        data = self.add(self.bench)
        self.assertEqual(
            (data["target_sets"], data["target_reps_min"], data["target_reps_max"], data["target_weight"], data["notes"]),
            (3, 10, 12, None, ""),
        )

    def test_missing_gms_key_uses_defaults(self):
        with patch("replacements.services.GMSClient", side_effect=GMSConfigError("GMS_API_KEY")):
            data = self.add(self.bench)
        self.assertEqual((data["target_sets"], data["target_weight"]), (3, None))

    def test_bodyweight_exercise_has_no_weight(self):
        pushup = create_exercise("Pushups", equipment="body only")
        self.assertIsNone(self.add(pushup)["target_weight"])

    def test_rejects_duplicates_full_days_and_finished_days(self):
        self.assertEqual(self.add(self.squat, 400)["exercise_id"], ["이미 오늘 계획에 있는 운동이에요."])
        for order in range(2, 11):
            PlannedExercise.objects.create(
                workout_day=self.day, exercise=create_exercise(f"Extra_{order}"), order=order, target_sets=3,
                target_reps_min=8, target_reps_max=12, rest_seconds=60,
            )
        self.assertIn("10개까지", str(self.add(self.bench, 400)))
        self.day.planned_exercises.filter(order__gt=1).delete()
        WorkoutDay.objects.filter(pk=self.day.pk).update(status=WorkoutDay.Status.COMPLETED)
        self.assertIn("이미 완료한 운동", str(self.add(self.bench, 400)))

    def test_other_users_day_is_404(self):
        other = create_user("jisu", "지수")
        self.client.force_authenticate(other)
        self.add(self.bench, 404)

    def test_remove_only_added_and_unrecorded(self):
        added = self.add(self.bench)
        detail = f"{self.url}{added['id']}/"
        self.assertEqual(self.client.delete(f"{self.url}{self.planned.id}/").status_code, 400)
        session = WorkoutSession.objects.create(user=self.user, workout_day=self.day)
        log = session.exercise_logs.create(exercise=self.bench, planned_exercise_id=added["id"], satisfaction=3)
        res = self.client.delete(detail)
        self.assertEqual((res.status_code, res.data["detail"]), (400, "기록을 저장한 운동은 뺄 수 없어요."))
        log.delete()
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertFalse(PlannedExercise.objects.filter(pk=added["id"]).exists())

    def test_options_warn_about_pain_and_mark_todays_exercises(self):
        self.profile.pain_areas = ["KNEE"]
        self.profile.save()
        res = self.client.get(f"/api/workout-days/{self.day.id}/exercise-options/?search=squat")
        self.assertEqual(res.status_code, 200, res.data)
        rows = {row["id"]: row for row in res.data["results"]}
        self.assertTrue(rows[self.squat.id]["in_day"])
        self.assertEqual(rows[self.squat.id]["pain_areas"], [])  # 초급 대퇴사두 운동은 무릎 규칙에 걸리지 않는다
        self.assertFalse(rows[self.front_squat.id]["in_day"])
        lunge = self.client.get(f"/api/workout-days/{self.day.id}/exercise-options/?search=lunge").data["results"]
        self.assertEqual(lunge[0]["pain_areas"], ["KNEE"])

    def test_options_list_common_then_korean_names_first(self):
        self.bench.name_ko = "벤치 프레스"
        self.bench.save()
        res = self.client.get(f"/api/workout-days/{self.day.id}/exercise-options/")
        ids = [row["id"] for row in res.data["results"]]
        # 기본 운동(이름순) → 한글 이름이 있는 운동 → 나머지
        common = [self.squat.id, self.lunge.id, self.goblet.id, self.leg_press.id]
        self.assertEqual(ids, [*common, self.bench.id, self.front_squat.id])


class MoveToTodayTests(APITestCase):
    """어제 시작한 플랜. 오늘(화)은 쉬는 날이고 다음 운동은 내일(수), 그다음은 모레+1(금)이다."""

    def setUp(self):
        self.user = create_user()
        self.client.force_authenticate(self.user)
        self.today = timezone.localdate()
        start = self.today - timedelta(days=1)
        self.plan = WorkoutPlan.objects.create(
            user=self.user, title="플랜", goal="HEALTH", start_date=start, end_date=start + timedelta(days=27)
        )
        self.week1 = PlanWeek.objects.create(plan=self.plan, week_number=1)
        self.week2 = PlanWeek.objects.create(plan=self.plan, week_number=2)
        self.yesterday = self.day(self.week1, -1, "하체")
        self.next = self.day(self.week1, 1, "가슴·삼두")
        self.later = self.day(self.week1, 3, "등·이두")
        self.next_week = self.day(self.week2, 6, "하체")
        PlannedExercise.objects.create(
            workout_day=self.next, exercise=create_exercise("Bench_Press"), order=1, target_sets=3,
            target_reps_min=8, target_reps_max=12, rest_seconds=90,
        )

    def day(self, week, offset, title):
        return WorkoutDay.objects.create(
            week=week, scheduled_date=self.today + timedelta(days=offset), title=title, estimated_minutes=60
        )

    def move(self, day, status=200):
        res = self.client.post(f"/api/workout-days/{day.id}/move-to-today/")
        self.assertEqual(res.status_code, status, res.data)
        return res.data

    def test_moves_the_next_workout_to_today(self):
        data = self.move(self.next)
        self.assertEqual(data["workout_day"]["scheduled_date"], self.today.isoformat())
        self.assertEqual(data["moved_from"], (self.today + timedelta(days=1)).isoformat())
        self.assertEqual(len(data["workout_day"]["exercises"]), 1)
        # 오늘의 운동이 되고 바로 시작할 수 있다. 원래 날짜(수)는 쉬는 날이 된다
        self.assertEqual(self.client.get("/api/workouts/today/").data["workout_day"]["id"], self.next.id)
        self.assertEqual(self.client.post(f"/api/workout-days/{self.next.id}/start/").status_code, 201)
        dates = planned_dates(self.user, self.today + timedelta(days=1))
        self.assertIn(self.today, dates)
        self.assertNotIn(self.today + timedelta(days=1), dates)

    def test_only_the_nearest_workout_of_this_week(self):
        self.assertIn("가장 가까운", str(self.move(self.later, 400)))
        self.next.delete()
        self.later.delete()
        self.assertIn("이번 주", str(self.move(self.next_week, 400)))

    def test_only_within_two_days(self):
        self.next.delete()
        self.assertIn("2일 안에", str(self.move(self.later, 400)))  # 3일 뒤
        self.later.scheduled_date = self.today + timedelta(days=2)
        self.later.save(update_fields=["scheduled_date"])
        self.move(self.later)

    def test_not_after_a_workout_today(self):
        WorkoutSession.objects.create(user=self.user, workout_day=self.yesterday)  # 놓친 운동을 오늘 했다
        self.assertIn("오늘 이미 다른 운동을 시작했어요", str(self.move(self.next, 400)))

    def test_not_when_today_already_has_a_workout(self):
        self.day(self.week1, 0, "오늘 운동")
        self.assertIn("오늘 할 운동", str(self.move(self.next, 400)))

    def test_past_started_or_archived_days_stay(self):
        self.move(self.yesterday, 400)
        self.next.status = WorkoutDay.Status.IN_PROGRESS
        self.next.save(update_fields=["status"])
        self.move(self.next, 400)
        self.plan.status = WorkoutPlan.Status.ARCHIVED
        self.plan.save(update_fields=["status"])
        self.move(self.later, 400)
        self.assertEqual(WorkoutDay.objects.get(pk=self.later.pk).scheduled_date, self.today + timedelta(days=3))

    def test_other_users_day_is_404(self):
        self.client.force_authenticate(create_user(username="jisu", nickname="지수"))
        self.move(self.next, 404)
