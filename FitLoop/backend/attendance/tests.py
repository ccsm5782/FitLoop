"""출석 인정 조건과 연속 운동일 계산 테스트. 운동 완료 API를 실제로 거쳐서 확인한다."""

from datetime import timedelta

from django.utils import timezone

from workouts.models import PlannedExercise, PlanWeek, WorkoutDay, WorkoutPlan, WorkoutSession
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

    def test_missed_workout_on_rest_day_counts(self):
        self.move_to_yesterday(self.day)  # 어제 놓친 운동을 쉬는 날인 오늘 한다
        attendance = self.finish()
        self.assertEqual((attendance["created"], attendance["current_streak"]), (True, 1))

    def test_same_day_counts_once(self):
        self.finish()
        # 어제 시작만 해 둔 운동을 오늘 이어서 마친다
        self.plan_exercise(self.move_to_yesterday(self.next_day), self.squat, 1)
        WorkoutDay.objects.filter(pk=self.next_day.pk).update(status=WorkoutDay.Status.IN_PROGRESS)
        WorkoutSession.objects.create(user=self.user, workout_day=self.next_day)
        planned = self.next_day.planned_exercises.get()
        attendance = self.finish(self.next_day, planned_exercise_id=planned.id)
        self.assertEqual((attendance["created"], attendance["current_streak"]), (False, 1))
        self.assertEqual(Attendance.objects.count(), 1)


class StreakTests(SessionTestCase):
    """연속 운동일은 운동하기로 한 날만 센다. 쉬는 날은 건너뛴다 (S-11)."""

    def setUp(self):
        super().setUp()
        self.today = timezone.localdate()
        self.week = self.day.week
        # 월·수·금처럼 이틀 간격 계획: 6, 4, 2일 전과 오늘(self.day)
        self.days = {n: self.plan_day(n) for n in (6, 4, 2)}
        self.days[0] = self.day

    def plan_day(self, days_ago, week=None):
        return WorkoutDay.objects.create(
            week=week or self.week, scheduled_date=self.today - timedelta(days=days_ago),
            title=f"{days_ago}일 전", estimated_minutes=60,
        )

    def attend(self, *days_ago, late_by=0):
        for n in days_ago:
            Attendance.objects.create(
                user=self.user, date=self.today - timedelta(days=n - late_by), workout_day=self.days[n]
            )

    def test_rest_days_do_not_break_streak(self):
        self.attend(6, 4, 2)
        self.assertEqual(current_streak(self.user), 3)  # 오늘은 아직 안 했을 뿐 끊기지 않음
        self.attend(0)
        self.assertEqual(current_streak(self.user), 4)

    def test_missed_planned_day_breaks_streak(self):
        self.attend(6, 2, 0)
        self.assertEqual(current_streak(self.user), 2)
        self.assertEqual(best_streak(self.user), 2)

    def test_missed_most_recent_planned_day_is_zero(self):
        self.attend(6, 4)
        self.assertEqual(current_streak(self.user), 0)
        self.assertEqual(best_streak(self.user), 2)

    def test_late_completion_still_counts(self):
        self.attend(6, 4)
        self.attend(2, late_by=1)  # 2일 전 계획을 어제 함
        self.assertEqual(current_streak(self.user), 3)

    def test_archived_plan_after_new_plan_start_is_ignored(self):
        self.attend(6, 4, 2)
        old = WorkoutPlan.objects.create(
            user=self.user, title="예전 플랜", goal="HEALTH", status=WorkoutPlan.Status.ARCHIVED,
            start_date=self.today - timedelta(days=30), end_date=self.today + timedelta(days=5),
        )
        old_week = PlanWeek.objects.create(plan=old, week_number=1)
        self.plan_day(1, old_week)  # 지금 플랜 시작 전이라 세는 날 (안 함)
        self.assertEqual(current_streak(self.user), 0)
        self.plan.start_date = self.today - timedelta(days=6)
        self.plan.save()
        self.assertEqual(current_streak(self.user), 3)  # 새 플랜 기간과 겹치면 무시

    def test_other_user_not_counted(self):
        other = create_user("jisu", "지수")
        Attendance.objects.create(user=other, date=self.today, workout_day=self.day)
        self.assertEqual(current_streak(self.user), 0)
        self.assertEqual(best_streak(other), 0)  # 다른 사람 플랜의 날이라 세지 않음
