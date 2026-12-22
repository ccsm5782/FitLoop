"""대시보드 집계 테스트. 계산 규칙(명세서 15절)과 데모 데이터로 만든 실제 모양의 기록을 함께 확인한다."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase

from bodymetrics.models import BodyComposition
from workouts.management.commands.seed_demo import DAYS
from workouts.models import ExerciseLog, PlannedExercise, PlanWeek, SetLog, WorkoutDay, WorkoutPlan, WorkoutSession
from workouts.test_routine import create_exercise, create_user
from workouts.test_sessions import SessionTestCase

from .services import calendar, epley

URL = "/api/dashboard/summary/"


class SummaryCalculationTests(SessionTestCase):
    def finish_with_sets(self, sets):
        session_id = self.start().data["id"]
        res = self.log(session_id, sets=sets, planned_exercise_id=self.planned.id)
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(self.complete(session_id).status_code, 200)
        return session_id

    def test_empty_user(self):
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 200)
        data = res.data
        self.assertEqual((data["total_volume_kg"], data["completed_sessions"], data["completion_rate"]), (0, 0, None))
        self.assertEqual((data["volume_trend"], data["one_rm"], data["muscle_volume"]), ([], [], []))
        self.assertEqual(data["body_composition"], {"history": [], "latest": None, "change": None})
        self.assertEqual(data["streak"], {"current": 0, "best": 0})

    def test_volume_and_one_rm_use_completed_sets_only(self):
        self.finish_with_sets([
            {"set_number": 1, "weight_kg": 60, "reps": 10, "completed": True},
            {"set_number": 2, "weight_kg": 100, "reps": 10, "completed": False},  # 안 한 세트는 빼야 함
        ])
        data = self.client.get(URL).data
        today = timezone.localdate().isoformat()
        self.assertEqual(data["total_volume_kg"], 600.0)
        self.assertEqual(data["volume_trend"], [{"date": today, "volume_kg": 600.0}])
        self.assertEqual(data["one_rm"][0]["best_kg"], round(epley(60, 10), 1))  # 80.0
        self.assertEqual(data["one_rm"][0]["trend"], [{"date": today, "one_rm_kg": 80.0}])
        self.assertEqual(data["muscle_volume"], [{"muscle": "chest", "volume_kg": 600.0}])
        self.assertEqual((data["completed_sessions"], data["completion_rate"]), (1, 100))
        self.assertEqual(data["this_week"]["completed_sessions"], 1)
        self.assertEqual(data["streak"]["current"], 1)

    def test_hold_exercise_not_in_one_rm(self):
        plank = create_exercise("Plank", force="static", primary_muscles=["abdominals"])
        PlannedExercise.objects.filter(pk=self.planned.pk).update(exercise=plank)
        self.finish_with_sets([{"set_number": 1, "weight_kg": 10, "reps": 45, "completed": True}])
        self.assertEqual(self.client.get(URL).data["one_rm"], [])

    def test_completion_rate_counts_required_exercises(self):
        self.plan_exercise(self.day, self.press, 2)  # 필수인데 하지 않음
        self.finish_with_sets([{"set_number": 1, "weight_kg": 60, "reps": 10, "completed": True}])
        self.assertEqual(self.client.get(URL).data["completion_rate"], 50)

    def test_body_composition_change(self):
        today = timezone.localdate()
        for days_ago, weight, fat in ((14, "74.1", "21.9"), (2, "73.0", None)):
            BodyComposition.objects.create(
                user=self.user, measured_at=today - timedelta(days=days_ago),
                weight_kg=Decimal(weight), body_fat_percentage=fat and Decimal(fat),
            )
        body = self.client.get(URL).data["body_composition"]
        self.assertEqual([row["weight_kg"] for row in body["history"]], [74.1, 73.0])
        self.assertEqual(body["latest"]["weight_kg"], 73.0)
        self.assertEqual(body["change"]["weight_kg"], -1.1)
        self.assertIsNone(body["change"]["body_fat_percentage"])  # 한쪽이 비면 증감도 비운다

    def test_period_validation_and_auth(self):
        self.assertEqual(self.client.get(URL, {"period": "7d"}).data["period"]["key"], "7d")
        self.assertEqual(self.client.get(URL, {"period": "1y"}).status_code, 400)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(URL).status_code, 401)

    def test_other_users_records_not_included(self):
        self.finish_with_sets([{"set_number": 1, "weight_kg": 60, "reps": 10, "completed": True}])
        self.client.force_authenticate(get_user_model().objects.create_user(username="jisu", nickname="지수", password="x-1234-check"))
        self.assertEqual(self.client.get(URL).data["completed_sessions"], 0)


class DemoDataSummaryTests(APITestCase):
    """seed_demo로 만든 기록(월·수·금, 3주)으로 대시보드가 채워지는지 본다."""

    def setUp(self):
        for external_id in {row[0] for _, rows in DAYS for row in rows}:
            create_exercise(external_id, force="static" if external_id == "Plank" else "push")
        call_command("seed_demo", "--password=demo-check-2026", stdout=StringIO())
        self.client.force_authenticate(get_user_model().objects.get(username="demo_minsu"))

    def test_demo_dashboard_is_filled(self):
        data = self.client.get(URL).data
        self.assertGreater(data["completed_sessions"], 0)
        self.assertGreater(data["total_volume_kg"], 0)
        self.assertEqual(len(data["one_rm"]), 3)
        self.assertGreater(len(data["body_composition"]["history"]), 1)
        self.assertIsNotNone(data["body_composition"]["change"])
        # 월·수·금 계획을 지켰으면 쉬는 날이 있어도 연속 운동일이 1보다 크다 (S-11)
        self.assertGreater(data["streak"]["best"], 1)
        self.assertTrue(0 < data["completion_rate"] <= 100)


CALENDAR_URL = "/api/dashboard/calendar/"


class CalendarTests(APITestCase):
    """12/16(수)을 오늘로 두고 12월 달력의 날짜별 상태를 확인한다."""

    TODAY = date(2026, 12, 16)

    def setUp(self):
        self.user = create_user()
        self.client.force_authenticate(self.user)
        self.squat = create_exercise("Squat")
        self.plan = self.make_plan(self.user, date(2026, 12, 7))
        self.week = self.plan.weeks.get()

    def make_plan(self, user, start, status=WorkoutPlan.Status.ACTIVE):
        plan = WorkoutPlan.objects.create(
            user=user, title="플랜", goal="HEALTH", start_date=start, end_date=start + timedelta(days=27), status=status
        )
        PlanWeek.objects.create(plan=plan, week_number=1)
        return plan

    def day(self, scheduled, title="하체", week=None):
        return WorkoutDay.objects.create(week=week or self.week, scheduled_date=scheduled, title=title, estimated_minutes=60)

    def finish(self, day, ended, sets=((60, 10, True),)):
        session = WorkoutSession.objects.create(
            user=self.user, workout_day=day, status=WorkoutSession.Status.COMPLETED,
            ended_at=timezone.make_aware(datetime.combine(ended, time(19, 0))),
        )
        log = ExerciseLog.objects.create(session=session, exercise=self.squat, satisfaction=4)
        for number, (weight, reps, completed) in enumerate(sets, start=1):
            SetLog.objects.create(exercise_log=log, set_number=number, weight_kg=weight, reps=reps, completed=completed)
        return session

    def states(self, **kwargs):
        data = calendar(self.user, date(2026, 12, 1), today=self.TODAY, **kwargs)
        return {row["date"]: row["state"] for row in data["days"]}

    def test_each_state(self):
        done = self.day(date(2026, 12, 7))
        self.finish(done, date(2026, 12, 7), sets=((60, 10, True), (100, 10, False)))  # 안 한 세트는 볼륨에서 뺀다
        self.day(date(2026, 12, 9))  # 하지 않음
        late = self.day(date(2026, 12, 11), title="등")
        self.finish(late, date(2026, 12, 12))  # 계획이 없던 12일에 11일 운동을 했다
        self.day(self.TODAY)  # 오늘, 아직 안 함
        self.day(date(2026, 12, 18))

        data = calendar(self.user, date(2026, 12, 1), today=self.TODAY)
        self.assertEqual((data["month"], data["today"]), ("2026-12", "2026-12-16"))
        rows = {row["date"]: row for row in data["days"]}
        self.assertEqual(
            {key: row["state"] for key, row in rows.items()},
            {
                "2026-12-07": "done", "2026-12-09": "missed", "2026-12-11": "moved",
                "2026-12-12": "done", "2026-12-16": "planned", "2026-12-18": "planned",
            },
        )
        self.assertEqual(rows["2026-12-07"]["sessions"][0]["volume_kg"], 600.0)
        self.assertEqual(rows["2026-12-11"]["workout_day"]["done_on"], "2026-12-12")
        self.assertIsNone(rows["2026-12-12"]["workout_day"])  # 쉬는 날에 한 운동
        self.assertEqual(rows["2026-12-12"]["sessions"][0]["title"], "등")
        self.assertIsNone(rows["2026-12-09"]["workout_day"]["done_on"])

    def test_only_this_month_and_active_plan_dates(self):
        self.day(date(2026, 11, 30))
        self.day(date(2027, 1, 2))
        # 다시 만들기 전 플랜: 지금 플랜 시작(12/7) 전 날짜만 남는다
        old = self.make_plan(self.user, date(2026, 11, 23), status=WorkoutPlan.Status.ARCHIVED).weeks.get()
        self.day(date(2026, 12, 2), week=old)
        self.day(date(2026, 12, 9), title="예전 계획", week=old)
        self.day(date(2026, 12, 9))
        rows = calendar(self.user, date(2026, 12, 1), today=self.TODAY)["days"]
        self.assertEqual([(row["date"], row["workout_day"]["title"]) for row in rows], [("2026-12-02", "하체"), ("2026-12-09", "하체")])

    def test_plan_period_tells_rest_day_from_no_plan(self):
        data = calendar(self.user, date(2026, 12, 1), today=self.TODAY)
        self.assertEqual(data["plan"], {"start_date": "2026-12-07", "end_date": "2027-01-03"})
        # 보관된 플랜만 있으면 지금 플랜이 없는 것이다
        self.plan.status = WorkoutPlan.Status.ARCHIVED
        self.plan.save(update_fields=["status"])
        self.assertIsNone(calendar(self.user, date(2026, 12, 1), today=self.TODAY)["plan"])

    def test_other_users_records_not_included(self):
        other = create_user(username="jisu", nickname="지수")
        week = self.make_plan(other, date(2026, 12, 7)).weeks.get()
        self.day(date(2026, 12, 9), week=week)
        self.assertEqual(self.states(), {})

    def test_month_param_and_auth(self):
        res = self.client.get(CALENDAR_URL)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["month"], timezone.localdate().strftime("%Y-%m"))
        self.assertEqual(self.client.get(CALENDAR_URL, {"month": "2026-11"}).data["month"], "2026-11")
        for value in ("2026-13", "12-2026", "abc", "1999-12"):
            self.assertEqual(self.client.get(CALENDAR_URL, {"month": value}).status_code, 400, value)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(CALENDAR_URL).status_code, 401)
