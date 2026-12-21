"""출석 인정 조건과 연속 운동일 계산 테스트. 운동 완료 API를 실제로 거쳐서 확인한다."""

from datetime import timedelta

from django.utils import timezone

from workouts.models import PlannedExercise
from workouts.test_routine import create_user
from workouts.test_sessions import SessionTestCase

from .models import Attendance
from .services import best_streak, current_streak

NOT_DONE_SETS = [{"set_number": 1, "weight_kg": 60, "reps": 10, "completed": False}]


class RecordAttendanceTests(SessionTestCase):
    def finish(self, day=None, **log):
        session_id = self.start(day).data["id"]
        self.log(session_id, **log)
        res = self.complete(session_id)
        self.assertEqual(res.status_code, 200, res.data)
        return res.data["attendance"]

    def test_required_done_creates_attendance(self):
        attendance = self.finish()
        today = timezone.localdate()
        self.assertEqual(attendance, {"date": today.isoformat(), "created": True, "current_streak": 1})
        self.assertEqual(Attendance.objects.get().workout_day, self.day)

    def test_no_completed_set_is_not_attendance(self):
        attendance = self.finish(sets=NOT_DONE_SETS)
        self.assertEqual((attendance["created"], attendance["current_streak"]), (False, 0))
        self.assertFalse(Attendance.objects.exists())

    def test_missing_required_exercise_is_not_attendance(self):
        self.plan_exercise(self.day, self.press, 2)  # 필수인데 기록하지 않음
        self.assertFalse(self.finish()["created"])

    def test_optional_exercise_can_be_skipped(self):
        optional = self.plan_exercise(self.day, self.press, 2)
        PlannedExercise.objects.filter(pk=optional.pk).update(is_required=False)
        self.assertTrue(self.finish()["created"])

    def test_log_before_replacement_does_not_count(self):
        session_id = self.start().data["id"]
        self.log(session_id)  # 스쿼트를 기록한 뒤
        PlannedExercise.objects.filter(pk=self.planned.pk).update(exercise=self.press, replaced_from=self.squat)
        res = self.complete(session_id)  # 바꾼 운동(프레스)은 하지 않고 완료
        self.assertFalse(res.data["attendance"]["created"])

    def test_same_day_counts_once(self):
        self.finish()
        self.plan_exercise(self.next_day, self.squat, 1)
        planned = self.next_day.planned_exercises.get()
        attendance = self.finish(self.next_day, planned_exercise_id=planned.id)
        self.assertEqual((attendance["created"], attendance["current_streak"]), (False, 1))
        self.assertEqual(Attendance.objects.count(), 1)


class StreakTests(SessionTestCase):
    def attend(self, *days_ago):
        today = timezone.localdate()
        for n in days_ago:
            Attendance.objects.create(user=self.user, date=today - timedelta(days=n))

    def test_counts_from_today(self):
        self.attend(0, 1, 2, 4)
        self.assertEqual(current_streak(self.user), 3)

    def test_counts_from_yesterday_if_not_today(self):
        self.attend(1, 2)
        self.assertEqual(current_streak(self.user), 2)

    def test_gap_ends_streak(self):
        self.attend(2, 3)
        self.assertEqual(current_streak(self.user), 0)

    def test_other_user_not_counted(self):
        Attendance.objects.create(user=create_user("jisu", "지수"), date=timezone.localdate())
        self.assertEqual(current_streak(self.user), 0)

    def test_best_streak(self):
        self.attend(0, 5, 6, 7, 10)
        self.assertEqual(best_streak(self.user), 3)
        self.assertEqual(best_streak(create_user("jisu", "지수")), 0)
