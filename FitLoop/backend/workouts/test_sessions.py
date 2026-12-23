"""운동 시작, 종목 기록, 완료, 완료 목록 테스트."""

from datetime import timedelta
from unittest.mock import patch

from django.utils import timezone
from rest_framework.test import APITestCase

from .models import ExerciseLog, ExercisePreference, PlannedExercise, PlanWeek, WorkoutDay, WorkoutPlan, WorkoutSession
from .test_routine import create_exercise, create_user

COMPLETED_URL = "/api/workout-sessions/completed/"


class SessionTestCase(APITestCase):
    def setUp(self):
        self.user = create_user()
        self.client.force_authenticate(self.user)
        self.squat, self.press = create_exercise("Squat"), create_exercise("Press")
        today = timezone.localdate()
        self.plan = WorkoutPlan.objects.create(
            user=self.user, title="플랜", goal="HEALTH", start_date=today, end_date=today + timedelta(days=27)
        )
        week = PlanWeek.objects.create(plan=self.plan, week_number=1)
        self.day, self.next_day = (
            WorkoutDay.objects.create(
                week=week, scheduled_date=today + timedelta(days=i), title=f"{i + 1}일차", estimated_minutes=60
            )
            for i in range(2)
        )
        self.planned = self.plan_exercise(self.day, self.squat, 1)

    def plan_exercise(self, day, exercise, order):
        return PlannedExercise.objects.create(
            workout_day=day, exercise=exercise, order=order, target_sets=3,
            target_reps_min=8, target_reps_max=12, rest_seconds=90,
        )

    def move(self, day, days_ago):
        day.scheduled_date = timezone.localdate() - timedelta(days=days_ago)
        day.save(update_fields=["scheduled_date"])
        return day

    def move_to_yesterday(self, day):
        """미래 날짜의 운동은 시작할 수 없으므로, 다른 날 운동이 필요한 테스트는 어제로 옮겨 둔다."""
        return self.move(day, 1)

    def start(self, day=None):
        return self.client.post(f"/api/workout-days/{(day or self.day).id}/start/")

    def log(self, session_id, **overrides):
        data = {
            "planned_exercise_id": self.planned.id, "satisfaction": 4, "rpe": 8,
            "sets": [
                {"set_number": 1, "weight_kg": 60, "reps": 10, "completed": True},
                {"set_number": 2, "weight_kg": 62.5, "reps": 8, "completed": True},
                {"set_number": 3, "weight_kg": 100, "reps": 10, "completed": False},
            ],
        }
        data.update(overrides)
        return self.client.post(f"/api/sessions/{session_id}/logs/", data, format="json")

    def complete(self, session_id, **data):
        return self.client.post(f"/api/sessions/{session_id}/complete/", data, format="json")


class SessionStartTests(SessionTestCase):
    def test_start_then_resume_same_session(self):
        first, again = self.start(), self.start()
        self.assertEqual((first.status_code, again.status_code), (201, 200))
        self.assertEqual(first.data["id"], again.data["id"])
        self.assertEqual(again.data["workout_day"]["status"], "IN_PROGRESS")
        self.assertEqual(again.data["workout_day"]["session_id"], first.data["id"])
        self.assertEqual(WorkoutSession.objects.count(), 1)

    def test_cannot_start_archived_plan(self):
        WorkoutPlan.objects.update(status="ARCHIVED")
        self.assertEqual(self.start().status_code, 400)

    def test_future_day_cannot_start(self):
        """Y-10: 오늘보다 뒤인 날은 시작할 수 없다."""
        res = self.start(self.next_day)
        self.assertEqual(res.status_code, 400)
        self.assertIn("아직 운동할 날이 아닙니다", res.data["detail"])
        self.assertFalse(WorkoutSession.objects.exists())

    def test_missed_day_can_start_within_two_days(self):
        for days_ago, status in ((3, 400), (2, 201)):  # 오늘은 쉬는 날이고 다음 운동은 내일
            self.move(self.day, days_ago)
            res = self.start()
            self.assertEqual(res.status_code, status, days_ago)
        self.move(self.day, 10)  # 시작해 둔 운동은 2일이 지나도 이어서 한다
        self.assertEqual(self.start().status_code, 200)

    def test_missed_day_cannot_start_on_a_workout_day(self):
        res = self.start(self.move_to_yesterday(self.next_day))  # 오늘 할 운동(self.day)이 있다
        self.assertEqual(res.status_code, 400)
        self.assertIn("오늘 할 운동이 있습니다", res.data["detail"])

    def test_only_one_missed_day_per_day(self):
        self.move(self.day, 2)
        self.move(self.next_day, 1)
        self.assertFalse(self.client.get("/api/workouts/today/").data["worked_today"])
        self.assertEqual(self.start().status_code, 201)
        self.assertTrue(self.client.get("/api/workouts/today/").data["worked_today"])
        res = self.start(self.next_day)
        self.assertEqual(res.status_code, 400)
        self.assertIn("오늘 이미 다른 운동을 시작했습니다", res.data["detail"])

    def test_other_user_gets_404(self):
        session_id = self.start().data["id"]
        self.client.force_authenticate(create_user("other", "다른사람"))
        self.assertEqual(self.start().status_code, 404)
        self.assertEqual(self.client.get(f"/api/sessions/{session_id}/").status_code, 404)
        self.assertEqual(self.log(session_id).status_code, 404)
        self.assertEqual(self.complete(session_id).status_code, 404)
        self.assertEqual(self.client.get(COMPLETED_URL).data, [])


class ExerciseLogTests(SessionTestCase):
    def setUp(self):
        super().setUp()
        self.session_id = self.start().data["id"]

    def test_log_is_saved(self):
        res = self.log(self.session_id, note="좋았음")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["completed_sets"], 2)
        self.assertEqual(res.data["sets"][1], {"set_number": 2, "weight_kg": 62.5, "reps": 8, "completed": True})
        detail = self.client.get(f"/api/sessions/{self.session_id}/").data
        self.assertEqual(detail["exercise_logs"][0]["planned_exercise_id"], self.planned.id)
        self.assertEqual(detail["total_volume_kg"], 60 * 10 + 62.5 * 8)

    def test_input_ranges(self):
        one_set = {"set_number": 1, "weight_kg": 60, "reps": 10, "completed": True}
        for satisfaction in (0, 5):
            self.assertEqual(self.log(self.session_id, satisfaction=satisfaction).status_code, 201)
        for field, bad in (
            ("satisfaction", 6), ("satisfaction", -1), ("rpe", 0), ("rpe", 11), ("sets", []),
            ("sets", [one_set, one_set]), ("sets", [{**one_set, "weight_kg": -1}]),
        ):
            res = self.log(self.session_id, **{field: bad})
            self.assertEqual(res.status_code, 400, (field, bad))
            self.assertIn(field, res.data)

    def test_pain_needs_area(self):
        res = self.log(self.session_id, pain_occurred=True)
        self.assertIn("pain_area", res.data)
        res = self.log(self.session_id, pain_occurred=True, pain_area="KNEE")
        self.assertEqual((res.data["pain_occurred"], res.data["pain_area"]), (True, "KNEE"))
        res = self.log(self.session_id, pain_occurred=False, pain_area="KNEE")
        self.assertIsNone(res.data["pain_area"])

    def test_exercise_of_another_day_is_rejected(self):
        other = self.plan_exercise(self.next_day, self.press, 1)
        res = self.log(self.session_id, planned_exercise_id=other.id)
        self.assertEqual(res.status_code, 400)
        self.assertIn("planned_exercise_id", res.data)

    def test_logging_again_overwrites_without_double_counting(self):
        self.log(self.session_id, satisfaction=2)
        self.log(self.session_id, satisfaction=5, sets=[{"set_number": 1, "weight_kg": 50, "reps": 5, "completed": True}])
        log = ExerciseLog.objects.get()
        self.assertEqual((log.satisfaction, log.sets.count()), (5, 1))
        preference = ExercisePreference.objects.get(user=self.user, exercise=self.squat)
        self.assertEqual((preference.rating_avg, preference.rating_count, preference.last_rating), (5, 1, 5))

    def test_preference_accumulates_over_sessions(self):
        self.log(self.session_id, satisfaction=5)
        self.complete(self.session_id)
        self.move(self.day, 2)  # 이틀 전에 한 운동으로 두고 다음 운동을 오늘 한다
        planned = self.plan_exercise(self.move(self.next_day, 0), self.squat, 1)
        self.log(self.start(self.next_day).data["id"], planned_exercise_id=planned.id, satisfaction=2)
        preference = ExercisePreference.objects.get(user=self.user, exercise=self.squat)
        self.assertEqual((preference.rating_avg, preference.rating_count, preference.last_rating), (3.5, 2, 2))

    def test_replacing_exercise_keeps_the_original_log(self):
        self.log(self.session_id, pain_occurred=True, pain_area="KNEE")
        PlannedExercise.objects.filter(pk=self.planned.pk).update(exercise=self.press, replaced_from=self.squat)
        self.assertEqual(self.log(self.session_id).status_code, 201)
        logs = ExerciseLog.objects.order_by("id")
        self.assertEqual([(l.exercise, l.pain_occurred) for l in logs], [(self.squat, True), (self.press, False)])
        self.assertEqual([l.planned_exercise for l in logs], [None, self.planned])


class SessionCompleteTests(SessionTestCase):
    def setUp(self):
        super().setUp()
        self.session_id = self.start().data["id"]

    def test_complete(self):
        self.log(self.session_id)
        res = self.complete(self.session_id, overall_rpe=8, pain_occurred=True, pain_area="KNEE", feedback_note="무릎")
        self.assertEqual(res.status_code, 200, res.data)
        session = res.data["session"]
        self.assertEqual((session["status"], session["overall_rpe"]), ("COMPLETED", 8))
        self.assertEqual(session["total_volume_kg"], 1100.0)
        self.assertIsNotNone(session["ended_at"])
        self.day.refresh_from_db()
        self.assertEqual(self.day.status, "COMPLETED")
        self.assertIsNotNone(self.day.completed_at)

    def test_attendance_result_is_returned(self):
        self.log(self.session_id)
        attendance = {"date": "2026-12-21", "created": True, "current_streak": 3}
        with patch("workouts.services.record_attendance", return_value=attendance) as record:
            res = self.complete(self.session_id)
        self.assertEqual(res.data["attendance"], attendance)
        record.assert_called_once_with(self.user, self.day)

    def test_needs_at_least_one_log(self):
        self.assertEqual(self.complete(self.session_id).status_code, 400)

    def test_finished_session_is_locked(self):
        self.log(self.session_id)
        self.complete(self.session_id)
        self.assertEqual(self.complete(self.session_id).status_code, 400)
        self.assertEqual(self.log(self.session_id).status_code, 400)
        self.assertEqual(self.start().status_code, 400)

    def test_completed_list(self):
        self.assertEqual(self.client.get(COMPLETED_URL).data, [])
        self.log(self.session_id)
        self.complete(self.session_id)
        item = self.client.get(COMPLETED_URL + "?unposted=true").data[0]
        self.assertEqual((item["id"], item["title"], item["is_posted"]), (self.session_id, "1일차", False))
        self.assertEqual(item["exercise_logs"][0]["completed_sets"], 2)
        with patch("workouts.selectors.posted_session_ids", return_value={self.session_id}):
            self.assertEqual(self.client.get(COMPLETED_URL + "?unposted=true").data, [])
            self.assertTrue(self.client.get(COMPLETED_URL).data[0]["is_posted"])

    def test_review_link_disappears_after_posting(self):
        self.log(self.session_id)
        self.complete(self.session_id)
        url = f"/api/sessions/{self.session_id}/"
        self.assertFalse(self.client.get(url).data["is_posted"])
        post = {"workout_session": self.session_id, "title": "후기", "content": "완료"}
        self.assertEqual(self.client.post("/api/community/posts/", post, format="json").status_code, 201)
        self.assertTrue(self.client.get(url).data["is_posted"])

    def test_hold_exercise_is_marked_in_logs(self):
        self.assertFalse(self.log(self.session_id).data["is_hold"])
        self.squat.force = "static"
        self.squat.save()
        self.assertTrue(self.log(self.session_id).data["is_hold"])
