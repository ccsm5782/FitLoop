"""데모 데이터 명령 테스트."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.utils import timezone
from jsonschema import validate
from rest_framework.test import APITestCase

from ai.schemas import ROUTINE_RESPONSE_SCHEMA
from attendance.models import Attendance
from attendance.services import required_exercises_done
from exercises.models import Exercise

from .management.commands.seed_demo import DAYS, build_routine
from .services import day_offsets_by_week, find_routine_errors
from .test_routine import create_exercise, create_user

PASSWORD = "demo-check-2026"


class SeedDemoTests(APITestCase):
    def setUp(self):
        for external_id in {row[0] for _, rows in DAYS for row in rows}:
            create_exercise(external_id, force="static" if external_id == "Plank" else "push")

    def seed(self, *args, password=PASSWORD):
        call_command("seed_demo", f"--password={password}", *args, stdout=StringIO())

    def login(self, username):
        self.client.force_authenticate(get_user_model().objects.get(username=username))

    def test_routine_passes_the_same_checks_as_ai(self):
        routine = build_routine(Exercise.objects.in_bulk(field_name="external_id"))
        validate(routine, ROUTINE_RESPONSE_SCHEMA)
        ids = set(Exercise.objects.values_list("id", flat=True))
        self.assertEqual(find_routine_errors(routine, ids, day_offsets_by_week(3)), [])

    def test_demo_user_can_start_todays_workout(self):
        self.seed()
        self.assertTrue(self.client.login(username="demo_minsu", password=PASSWORD))
        self.login("demo_minsu")
        day = self.client.get("/api/workouts/today/").data["workout_day"]
        self.assertEqual((day["week_number"], day["status"], day["title"]), (3, "PLANNED", "하체 근력"))
        self.assertEqual(self.client.post(f"/api/workout-days/{day['id']}/start/").status_code, 201)

    def test_history_is_ready_for_posts_and_charts(self):
        self.seed()
        for username, sessions, bodies in (("demo_minsu", 5, 4), ("demo_jisu", 6, 2)):
            self.login(username)
            completed = self.client.get("/api/workout-sessions/completed/?unposted=true").data
            self.assertEqual(len(completed), sessions)
            self.assertTrue(all(item["total_volume_kg"] > 0 and item["ended_at"] for item in completed))
            self.assertEqual(len(self.client.get("/api/body-compositions/").data), bodies)
            attendances = Attendance.objects.filter(user__username=username).select_related("user", "workout_day")
            self.assertEqual({str(item.date) for item in attendances}, {item["workout_date"] for item in completed})
            for item in attendances:
                self.assertTrue(required_exercises_done(item.user, item.workout_day))
                self.assertEqual(timezone.localdate(item.achieved_at), item.date)

    def test_existing_demo_is_kept_without_reset(self):
        other = create_user()
        self.seed()
        with self.assertRaises(CommandError):
            self.seed()
        self.seed("--reset")
        self.assertEqual(get_user_model().objects.count(), 3)
        self.assertTrue(get_user_model().objects.filter(pk=other.pk).exists())

    def test_weak_password_and_missing_exercises(self):
        with self.assertRaises(CommandError):
            self.seed(password="1234")
        Exercise.objects.filter(external_id="Plank").delete()
        with self.assertRaisesMessage(CommandError, "Plank"):
            self.seed()
        self.assertFalse(get_user_model().objects.exists())
