from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from exercises.models import Exercise

from .models import ExerciseLog, PlannedExercise, PlanWeek, SetLog, WorkoutDay, WorkoutPlan, WorkoutSession
from .serializers import WorkoutDaySerializer


class WorkoutModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="minsu", nickname="민수", password="fitloop1234!"
        )
        self.exercise = Exercise.objects.create(external_id="Barbell_Squat", name_en="Barbell Squat")
        self.start = date(2026, 12, 21)
        self.plan = self.create_plan()
        self.week = PlanWeek.objects.create(plan=self.plan, week_number=1)
        self.day = WorkoutDay.objects.create(
            week=self.week, scheduled_date=self.start, title="하체 근력", estimated_minutes=60
        )
        self.planned = PlannedExercise.objects.create(
            workout_day=self.day, exercise=self.exercise, order=1, target_sets=4,
            target_reps_min=8, target_reps_max=10, rest_seconds=120,
        )
        self.session = WorkoutSession.objects.create(user=self.user, workout_day=self.day)

    def create_plan(self, **overrides):
        data = {
            "user": self.user, "title": "4주 근비대", "goal": "HYPERTROPHY",
            "start_date": self.start, "end_date": self.start + timedelta(days=27),
        }
        data.update(overrides)
        return WorkoutPlan.objects.create(**data)

    def create_log(self, **overrides):
        data = {
            "session": self.session, "planned_exercise": self.planned,
            "exercise": self.exercise, "satisfaction": 4,
        }
        data.update(overrides)
        return ExerciseLog.objects.create(**data)

    def assertRejectedByDb(self, func):
        with self.assertRaises(IntegrityError), transaction.atomic():
            func()

    def test_estimated_minutes_is_calculated_from_exercises(self):
        # 준비 5분 + 4세트 × (9회 × 4초 + 휴식 120초) + 이동 2분 = 17.4분. 저장된 60분은 쓰지 않는다
        self.assertEqual(WorkoutDaySerializer(self.day).data["estimated_minutes"], 15)
        plank = Exercise.objects.create(external_id="Plank", name_en="Plank", force="static")
        PlannedExercise.objects.create(
            workout_day=self.day, exercise=plank, order=2, target_sets=3,
            target_reps_min=30, target_reps_max=30, rest_seconds=60,
        )  # 30은 초라서 3세트 × (30초 + 60초) + 2분 = 6.5분이 더해진다
        self.assertEqual(WorkoutDaySerializer(self.day).data["estimated_minutes"], 25)

    def test_new_session_defaults(self):
        self.assertEqual(self.session.status, "IN_PROGRESS")
        self.assertIsNotNone(self.session.started_at)
        self.assertIsNone(self.session.ended_at)
        self.assertIsNone(self.session.pain_area)

    def test_session_can_be_read_down_to_sets(self):
        log = self.create_log()
        SetLog.objects.create(exercise_log=log, set_number=2, weight_kg="62.5", reps=8, completed=True)
        SetLog.objects.create(exercise_log=log, set_number=1, weight_kg="60", reps=10, completed=True)
        session = self.user.workout_sessions.get()
        sets = session.exercise_logs.get().sets.all()
        self.assertEqual([(s.set_number, float(s.weight_kg)) for s in sets], [(1, 60.0), (2, 62.5)])

    def test_only_one_active_plan_per_user(self):
        self.assertRejectedByDb(self.create_plan)
        WorkoutPlan.objects.filter(pk=self.plan.pk).update(status="ARCHIVED")
        self.create_plan()
        self.assertEqual(self.user.workout_plans.filter(status="ACTIVE").count(), 1)

    def test_duplicates_are_rejected(self):
        log = self.create_log()
        SetLog.objects.create(exercise_log=log, set_number=1, weight_kg=60, reps=10)
        self.assertRejectedByDb(lambda: PlanWeek.objects.create(plan=self.plan, week_number=1))
        self.assertRejectedByDb(self.create_log)
        self.assertRejectedByDb(
            lambda: SetLog.objects.create(exercise_log=log, set_number=1, weight_kg=60, reps=10)
        )

    def test_satisfaction_and_rpe_ranges(self):
        log = self.create_log(satisfaction=0, rpe=10)
        log.full_clean()
        for field, value in (("satisfaction", 6), ("rpe", 0), ("rpe", 11)):
            bad = ExerciseLog.objects.get(pk=log.pk)
            setattr(bad, field, value)
            with self.assertRaises(ValidationError) as ctx:
                bad.full_clean()
            self.assertIn(field, ctx.exception.message_dict)

    def test_log_survives_when_planned_exercise_is_deleted(self):
        log = self.create_log()
        self.planned.delete()
        log.refresh_from_db()
        self.assertIsNone(log.planned_exercise)
        self.assertEqual(log.exercise, self.exercise)

    def test_deleting_user_removes_workout_data(self):
        self.create_log()
        self.user.delete()
        self.assertFalse(WorkoutSession.objects.exists())
        self.assertFalse(WorkoutPlan.objects.exists())
        self.assertTrue(Exercise.objects.filter(pk=self.exercise.pk).exists())
