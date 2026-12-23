"""대체 후보 규칙(명세서 12절), 운동 교체, 운동 화면에서 운동 추가, 다음 운동을 오늘로 당기기 API 테스트."""

from datetime import timedelta
from unittest.mock import patch

from django.db import connection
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
        # 처음 하는 운동으로 바꾸거나 추가할 때 부르는 AI를 가짜로 바꾼다
        patcher = patch("replacements.services.GMSClient")
        self.generate_json = patcher.start().return_value.generate_json
        self.generate_json.return_value = {"sets": 3, "reps_min": 8, "reps_max": 12, "weight_kg": 21.3}
        self.addCleanup(patcher.stop)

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


class ReplaceTargetTests(ReplacementTestCase):
    """바꾼 운동의 중량·세트·횟수는 전 운동의 값을 이어 쓰지 않는다."""

    def setUp(self):
        super().setUp()
        PlannedExercise.objects.filter(pk=self.planned.pk).update(target_weight=55, notes="허리를 곧게")

    def plan_elsewhere(self, exercise, weight, days, **extra):
        day = WorkoutDay.objects.create(
            week=self.day.week, scheduled_date=self.day.scheduled_date + timedelta(days=days), title="다른 날",
            estimated_minutes=60,
        )
        values = {"target_sets": 5, "target_reps_min": 6, "target_reps_max": 8, "rest_seconds": 90, **extra}
        return PlannedExercise.objects.create(workout_day=day, exercise=exercise, order=1, target_weight=weight, **values)

    def target(self, response):
        self.assertEqual(response.status_code, 200, response.data)
        data = response.data
        return data["target_sets"], data["target_reps_min"], data["target_reps_max"], data["target_weight"]

    def test_last_record_weight_comes_first(self):
        self.plan_elsewhere(self.leg_press, 70, days=2)
        self.log(self.leg_press, [(60, 10, True), (62.5, 8, True), (80, 2, False)])
        res = self.replace(self.leg_press)
        # 중량만 바꾸고 그 주의 세트와 횟수는 그대로 둔다
        self.assertEqual(self.target(res), (3, 8, 12, 62.5))
        self.assertTrue(res.data["notes"].startswith("지난 기록("))
        self.generate_json.assert_not_called()

    def test_nearest_day_in_plan_when_no_record(self):
        self.log(self.leg_press, [(0, 10, True)])  # 중량을 적지 않은 기록은 건너뛴다
        self.plan_elsewhere(self.leg_press, 75, days=7)
        self.plan_elsewhere(self.leg_press, 70, days=2)
        res = self.replace(self.leg_press)
        self.assertEqual(self.target(res), (3, 8, 12, 70))
        self.assertTrue(res.data["notes"].startswith("이 플랜의 다른 날("))
        self.generate_json.assert_not_called()

    def test_other_users_plan_and_record_are_not_used(self):
        today = self.day.scheduled_date
        other_plan = WorkoutPlan.objects.create(
            user=create_user("jisu", "지수"), title="지수 플랜", goal="HEALTH", start_date=today, end_date=today
        )
        self.log(self.leg_press, [(200, 10, True)])
        WorkoutSession.objects.update(user=other_plan.user)
        self.plan_elsewhere(self.leg_press, 200, days=2)
        other_week = PlanWeek.objects.create(plan=other_plan, week_number=1)
        WorkoutDay.objects.exclude(pk=self.day.pk).update(week=other_week)
        self.assertEqual(self.target(self.replace(self.leg_press))[3], 21.5)  # 남의 200kg이 아니라 AI가 정한 값

    def test_ai_sets_weight_and_sets_for_first_time_exercise(self):
        PlanWeek.objects.filter(pk=self.day.week_id).update(focus="세트를 줄이고 회복")
        self.generate_json.return_value = {"sets": 6, "reps_min": 10, "reps_max": 12, "weight_kg": 14.2}
        res = self.replace(self.goblet, reason="PAIN", pain_area="KNEE")
        # 세트는 원래 운동(3세트)에서 1세트까지만 다르게 받는다
        self.assertEqual(self.target(res), (4, 10, 12, 14))
        self.assertEqual(res.data["notes"], "체성분과 운동 수준을 보고 AI가 정한 시작 중량이에요.")
        prompt = str(self.generate_json.call_args.kwargs["messages"])
        for text in ("1주차", "세트를 줄이고 회복", "Barbell Squat|quadriceps|barbell", "3세트 × 8~12회, 55kg", "통증 (무릎)", "Goblet Squat|"):
            self.assertIn(text, prompt)
        self.assertNotIn(self.user.username, prompt)

    def test_ai_failure_leaves_weight_blank(self):
        self.generate_json.side_effect = GMSTimeoutError("timeout")
        res = self.replace(self.goblet)
        self.assertEqual(self.target(res), (3, 8, 12, None))
        self.assertEqual(res.data["notes"], "")

    def test_bodyweight_and_hold_exercises(self):
        plank = create_exercise("Plank", equipment="body only", force="static", primary_muscles=["abdominals"])
        self.generate_json.return_value = {"sets": 3, "reps_min": 20, "reps_max": 30, "weight_kg": 10}
        res = self.replace(plank)
        self.assertEqual(self.target(res), (3, 20, 30, None))  # AI가 중량을 줘도 비운다
        self.assertEqual(res.data["notes"], "체성분과 운동 수준을 보고 AI가 정한 세트와 횟수예요.")
        # 초로 하는 운동에서 횟수로 하는 운동으로 바꾸면 20~30초를 20~30회로 쓰지 않는다
        self.generate_json.side_effect = GMSTimeoutError("timeout")
        self.assertEqual(self.target(self.replace(self.goblet)), (3, 10, 12, None))

    def test_back_to_original_restores_plan_target(self):
        self.plan_elsewhere(self.squat, 57.5, days=7, target_sets=4, notes="허리를 곧게")
        self.log(self.squat, [(50, 10, True)])
        self.replace(self.leg_press)
        res = self.replace(self.squat)
        self.assertEqual(self.target(res), (4, 6, 8, 57.5))
        self.assertEqual((res.data["notes"], res.data["replaced_from"]), ("허리를 곧게", None))

    def test_day_finished_while_waiting_for_ai(self):
        def finish(**kwargs):
            WorkoutDay.objects.filter(pk=self.day.pk).update(status=WorkoutDay.Status.COMPLETED)
            return {"sets": 3, "reps_min": 8, "reps_max": 12, "weight_kg": 20}

        self.generate_json.side_effect = finish
        self.assertEqual(self.replace(self.goblet).status_code, 400)
        self.planned.refresh_from_db()
        self.assertEqual((self.planned.exercise, self.planned.target_weight), (self.squat, 55))
        self.assertFalse(ReplacementHistory.objects.exists())


class AddExerciseTests(ReplacementTestCase):
    def setUp(self):
        super().setUp()
        self.url = f"/api/workout-days/{self.day.id}/exercises/"

    def add(self, exercise, status=201):
        res = self.client.post(self.url, {"exercise_id": exercise.id}, format="json")
        self.assertEqual(res.status_code, status, res.data)
        return res.data

    def test_ai_recommends_from_body_composition_when_no_record(self):
        BodyComposition.objects.create(
            user=self.user, measured_at=timezone.localdate(), weight_kg="72.1", skeletal_muscle_mass_kg="33.6"
        )
        # AI는 트랜잭션 밖에서 기다린다. 안에서 기다리면 그동안 다른 사람의 저장이 막힌다
        depth = len(connection.savepoint_ids)
        depths = []

        def answer(**kwargs):
            depths.append(len(connection.savepoint_ids))
            return self.generate_json.return_value

        self.generate_json.side_effect = answer
        data = self.add(self.bench)
        self.assertEqual(depths, [depth])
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

        # AI를 기다리는 사이에 운동을 마친 경우
        def finish(**kwargs):
            WorkoutDay.objects.filter(pk=self.day.pk).update(status=WorkoutDay.Status.COMPLETED)
            return self.generate_json.return_value

        self.generate_json.side_effect = finish
        self.assertIn("이미 완료한 운동", str(self.add(self.bench, 400)))
        self.assertEqual(self.day.planned_exercises.count(), 1)
        # 처음부터 완료한 날이면 AI를 부르지 않는다
        self.generate_json.reset_mock()
        self.assertIn("이미 완료한 운동", str(self.add(self.bench, 400)))
        self.generate_json.assert_not_called()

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
