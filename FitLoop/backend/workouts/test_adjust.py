"""이번 주 기록으로 다음 주를 조정하는 기능 테스트. GMS는 호출하지 않는다."""

import copy
import json
from datetime import timedelta

from django.utils import timezone

from ai.exceptions import GMSTimeoutError

from .adjustments import decide_intensity, sets_range
from .models import PlannedExercise, WorkoutDay, WorkoutPlan
from .test_routine import RoutineTestCase, create_exercise, create_profile, create_user


class AdjustTestCase(RoutineTestCase):
    """운동 4개를 3세트씩 주 3일 하는 플랜에서 첫날 운동을 마친 상태로 시작한다."""

    def setUp(self):
        super().setUp()
        create_profile(self.user)
        # 처음에는 플랜에 없는 운동. 통증 운동을 대신할 후보가 된다.
        self.spare = create_exercise("Spare_Lift")
        self.plan_id = self.client.post("/api/plans/generate/").data["id"]
        self.url = f"/api/plans/{self.plan_id}/adjust-next-week/"
        # 기본값은 AI 실패. AI 응답이 필요한 테스트에서만 바꾼다.
        self.generate_json.reset_mock()
        self.generate_json.side_effect = GMSTimeoutError("timeout")

    def finish_today(self, rpe=7, weight=20, **first_log):
        """오늘 운동을 모두 기록하고 완료한다. first_log는 첫 종목에만 적용한다."""
        day = self.client.get("/api/workouts/today/").data["workout_day"]
        session_id = self.client.post(f"/api/workout-days/{day['id']}/start/").data["id"]
        for index, planned in enumerate(day["exercises"]):
            data = {
                "planned_exercise_id": planned["id"], "satisfaction": 4, "rpe": rpe,
                "sets": [{"set_number": 1, "weight_kg": weight, "reps": 10, "completed": True}],
                **(first_log if index == 0 else {}),
            }
            self.assertEqual(self.client.post(f"/api/sessions/{session_id}/logs/", data, format="json").status_code, 201)
        res = self.client.post(f"/api/sessions/{session_id}/complete/", {"overall_rpe": rpe}, format="json")
        self.assertEqual(res.status_code, 200)

    def ai_week(self, sets=3, exercises=None):
        week = copy.deepcopy(self.routine["weeks"][1])
        for day in week["days"]:
            for item in day["exercises"]:
                item["sets"] = sets
            for item, exercise in zip(day["exercises"], exercises or []):
                item["exercise_id"] = exercise.id
        return {"adjustment_reason": "보조 운동을 바꿨습니다.", "week": week}

    def set_ai(self, *responses):
        self.generate_json.side_effect = list(responses)

    def adjusted(self, status=200):
        res = self.client.post(self.url)
        self.assertEqual(res.status_code, status, res.data)
        return res.data["weeks"][1] if status == 200 else res.data


class AdjustRuleTests(AdjustTestCase):
    def test_intensity_table(self):
        for completion_rate, rpe, expected in [
            (100, 5, "INCREASE"), (80, 4.5, "INCREASE"), (79, 5, "KEEP"), (100, 7, "KEEP"), (100, 8.9, "KEEP"),
            (100, 9, "REDUCE"), (59, 5, "REDUCE"), (60, 7, "KEEP"), (100, None, "KEEP"),
        ]:
            self.assertEqual(decide_intensity(completion_rate, rpe), expected, (completion_rate, rpe))
        self.assertEqual(decide_intensity(100, 5, had_pain=True), "KEEP")
        self.assertEqual(decide_intensity(100, 9, had_pain=True), "REDUCE")

    def test_sets_range(self):
        self.assertEqual(sets_range(40, "REDUCE"), (24, 39))
        self.assertEqual(sets_range(40, "KEEP"), (36, 44))
        self.assertEqual(sets_range(39, "INCREASE"), (39, 43))

    def test_keep_copies_the_plan_and_uses_recorded_weight(self):
        self.finish_today()
        week = self.adjusted()
        first = week["days"][0]["exercises"]
        self.assertEqual([item["exercise"]["id"] for item in first], [e.id for e in self.exercises])
        self.assertEqual({item["target_sets"] for item in first}, {3})
        self.assertEqual({item["target_weight"] for item in first}, {20.0})
        self.assertIn("완료율은 100%, 평균 RPE는 7.0", week["adjustment_reason"])

    def test_unrecorded_exercise_keeps_the_planned_weight(self):
        # 처음 루틴에서 AI가 정한 중량은 이번 주에 무게를 기록하지 않았으면 다음 주에도 이어 쓴다
        PlannedExercise.objects.filter(workout_day__week__plan_id=self.plan_id).update(target_weight=30)
        self.finish_today(weight=0)
        first = self.adjusted()["days"][0]["exercises"]
        self.assertEqual({item["target_weight"] for item in first}, {30.0})

    def test_recorded_weight_wins_over_the_planned_weight(self):
        PlannedExercise.objects.filter(workout_day__week__plan_id=self.plan_id).update(target_weight=30)
        self.finish_today(weight=20)
        first = self.adjusted()["days"][0]["exercises"]
        self.assertEqual({item["target_weight"] for item in first}, {20.0})

    def test_easy_week_increases_weight(self):
        self.finish_today(rpe=5, weight=40)
        item = self.adjusted()["days"][0]["exercises"][0]
        self.assertEqual((item["target_weight"], item["target_sets"], item["target_reps_max"]), (41.0, 3, 12))

    def test_easy_week_with_pain_keeps_weight(self):
        self.finish_today(rpe=5, pain_occurred=True, pain_area="KNEE")
        week = self.adjusted()
        self.assertIn("비슷한 강도를 유지", week["adjustment_reason"])
        weights = {item["target_weight"] for day in week["days"] for item in day["exercises"] if item["target_weight"]}
        self.assertEqual({float(weight) for weight in weights}, {20.0})

    def test_easy_week_without_weight_increases_reps(self):
        self.finish_today(rpe=4, weight=0)
        item = self.adjusted()["days"][0]["exercises"][0]
        self.assertEqual((item["target_weight"], item["target_reps_max"]), (None, 13))

    def test_hard_week_reduces_sets(self):
        self.finish_today(rpe=9)
        week = self.adjusted()
        self.assertEqual({item["target_sets"] for day in week["days"] for item in day["exercises"]}, {2})

    def test_recovery_week_explains_fewer_sets(self):
        # 오늘을 3주차 첫날로 옮긴다
        WorkoutPlan.objects.update(start_date=timezone.localdate() - timedelta(days=14))
        for day in WorkoutDay.objects.all():
            WorkoutDay.objects.filter(pk=day.pk).update(scheduled_date=day.scheduled_date - timedelta(days=14))
        self.finish_today()
        text = "4주차는 세트를 줄여 회복하는 주라서"
        for sets, expected in [(3, False), (2, True)]:
            with self.subTest(sets=sets):
                last = WorkoutPlan.objects.get().weeks.filter(week_number=4)
                last.update(adjustment_reason="")
                PlannedExercise.objects.filter(workout_day__week__in=last).update(target_sets=sets)
                self.adjusted()
                self.assertEqual(text in last.get().adjustment_reason, expected)

    def test_missed_days_lower_the_completion_rate(self):
        self.finish_today()
        # 오늘을 플랜 5일째로 만들면 셋째 날(오늘)은 아직 세지 않고, 둘째 날은 빠진 것으로 센다
        WorkoutPlan.objects.update(start_date=timezone.localdate() - timedelta(days=4))
        for day in WorkoutDay.objects.all():
            WorkoutDay.objects.filter(pk=day.pk).update(scheduled_date=day.scheduled_date - timedelta(days=4))
        self.assertIn("완료율은 50%", self.adjusted()["adjustment_reason"])

    def test_painful_exercise_is_replaced_in_every_day(self):
        self.finish_today(pain_occurred=True, pain_area="SHOULDER")
        week = self.adjusted()
        for day in week["days"]:
            ids = [item["exercise"]["id"] for item in day["exercises"]]
            self.assertNotIn(self.exercises[0].id, ids)
            self.assertEqual(ids[0], self.spare.id)
        self.assertIn("Lift 0", week["adjustment_reason"])

    def test_replaced_exercise_counts_only_when_done(self):
        self.finish_today()
        PlannedExercise.objects.filter(workout_day__scheduled_date=timezone.localdate(), order=1).update(
            exercise=self.spare, replaced_from=self.exercises[0]
        )
        self.assertIn("완료율은 67%", self.adjusted()["adjustment_reason"])
        prompt = self.generate_json.call_args.kwargs["messages"][1]["content"]
        self.assertIn(f'"replacement_history": [{{"from": {self.exercises[0].id}, "to": {self.spare.id}}}]', prompt)

    def test_very_unsatisfying_exercise_is_replaced(self):
        self.finish_today(satisfaction=0)
        ids = [item["exercise"]["id"] for item in self.adjusted()["days"][0]["exercises"]]
        self.assertNotIn(self.exercises[0].id, ids)


class AdjustAiTests(AdjustTestCase):
    def test_uses_ai_result_with_django_numbers(self):
        self.finish_today()
        self.set_ai(self.ai_week(exercises=[self.spare]))
        week = self.adjusted()
        self.assertEqual(week["days"][0]["exercises"][0]["exercise"]["id"], self.spare.id)
        self.assertIsNone(week["days"][0]["exercises"][0]["target_weight"])
        self.assertEqual(week["days"][0]["exercises"][1]["target_weight"], 20.0)
        self.assertTrue(week["adjustment_reason"].endswith("보조 운동을 바꿨습니다."))

    def test_prompt_has_a_summary_and_no_account_information(self):
        self.finish_today(satisfaction=1, note="비공개 메모")
        self.adjusted()
        prompt = self.generate_json.call_args.kwargs["messages"][1]["content"]
        summary = json.loads(prompt.split("[이번 주 요약]\n")[1].split("\n")[0])
        self.assertEqual((summary["completion_rate"], summary["average_rpe"]), (100, 7.0))
        self.assertEqual(len(summary["preferred_exercises"]), 3)
        self.assertEqual(summary["disliked_exercises"], [{"exercise_id": self.exercises[0].id, "average_rating": 1.0}])
        for private in (self.user.username, self.user.nickname, "비공개 메모"):
            self.assertNotIn(private, prompt)

    def test_bad_ai_results_fall_back_to_rules(self):
        self.finish_today(rpe=9)
        wrong_week, unknown = self.ai_week(sets=2), self.ai_week(sets=2)
        wrong_week["week"]["week_number"] = 3
        unknown["week"]["days"][0]["exercises"][0]["exercise_id"] = 999999
        not_reduced = self.ai_week(sets=3)
        for bad in (wrong_week, unknown, not_reduced):
            with self.subTest(bad["week"]["week_number"]):
                self.set_ai(bad, bad)
                week = self.adjusted()
                self.assertEqual({item["target_sets"] for day in week["days"] for item in day["exercises"]}, {2})
                self.assertNotIn("보조 운동을 바꿨습니다.", week["adjustment_reason"])
                WorkoutPlan.objects.get().weeks.update(adjustment_reason="")
                PlannedExercise.objects.filter(workout_day__week__week_number=2).update(target_sets=3)

    def test_painful_exercise_from_ai_is_rejected(self):
        self.finish_today(pain_occurred=True, pain_area="SHOULDER")
        self.set_ai(self.ai_week(), self.ai_week(exercises=[self.spare]))
        ids = [item["exercise"]["id"] for item in self.adjusted()["days"][0]["exercises"]]
        self.assertNotIn(self.exercises[0].id, ids)
        self.assertEqual(self.generate_json.call_count, 2)


class AdjustPermissionTests(AdjustTestCase):
    def test_needs_a_completed_workout(self):
        self.assertIn("완료한 운동이 없습니다", self.adjusted(400)["detail"])
        self.generate_json.assert_not_called()

    def test_only_once_and_other_weeks_stay(self):
        self.finish_today(rpe=9)
        self.adjusted()
        weeks = self.client.get("/api/plans/current/").data["weeks"]
        self.assertEqual([w["days"][0]["exercises"][0]["target_sets"] for w in weeks], [3, 2, 3, 3])
        self.assertIn("이미 조정", self.adjusted(400)["detail"])

    def test_last_week_has_no_next_week(self):
        self.finish_today()
        WorkoutPlan.objects.update(start_date=timezone.localdate() - timedelta(days=21))
        self.assertIn("다음 주가 없습니다", self.adjusted(400)["detail"])

    def test_other_user_and_archived_plan_get_404(self):
        self.finish_today()
        self.client.force_authenticate(create_user("other", "다른사람"))
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.client.force_authenticate(self.user)
        WorkoutPlan.objects.update(status="ARCHIVED")
        self.assertEqual(self.client.post(self.url).status_code, 404)


class HoldExerciseTests(RoutineTestCase):
    def test_hold_exercise_is_marked(self):
        plank = create_exercise("Plank", force="static", equipment="body only", primary_muscles=["abdominals"])
        create_profile(self.user)
        self.routine["weeks"][0]["days"][0]["exercises"][0]["exercise_id"] = plank.id
        items = self.client.post("/api/plans/generate/").data["weeks"][0]["days"][0]["exercises"]
        self.assertEqual([item["is_hold"] for item in items], [True, False, False, False])
        self.assertIn("|hold", self.generate_json.call_args.kwargs["messages"][1]["content"])
