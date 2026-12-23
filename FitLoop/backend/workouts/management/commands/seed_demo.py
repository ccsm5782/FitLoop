"""발표와 화면 확인에 쓰는 데모 데이터를 만든다. AI는 호출하지 않는다.

데모 사용자 2명에게 프로필, 3주차에 들어선 4주 플랜, 지난 2주의 운동·출석 기록, 체성분 기록을 넣는다.
오늘은 항상 운동하는 날이 되도록 날짜를 실행한 날 기준으로 잡는다.
"""

from datetime import datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from attendance.models import Attendance
from bodymetrics.models import BodyComposition
from exercises.models import Exercise
from profiles.models import UserProfile
from workouts.models import WorkoutDay, WorkoutSession
from workouts.selectors import is_hold
from workouts.services import save_exercise_log, save_routine

# 플랜 시작일. 14일 전에 시작해서 오늘이 3주차 첫 운동일이 된다.
STARTED_DAYS_AGO = 14
DAY_OFFSETS = (0, 2, 4)

# (운동일 제목, [(external_id, 세트, 최소 횟수, 최대 횟수, 첫 주 중량)])
DAYS = (
    ("하체 근력", [
        ("Barbell_Squat", 4, 8, 10, 50), ("Leg_Press", 3, 10, 12, 90),
        ("Lying_Leg_Curls", 3, 10, 12, 30), ("Standing_Calf_Raises", 3, 12, 15, 40),
    ]),
    ("가슴·삼두", [
        ("Dumbbell_Bench_Press", 4, 8, 10, 16), ("Machine_Bench_Press", 3, 10, 12, 35),
        ("Triceps_Pushdown", 3, 10, 12, 20), ("Plank", 3, 30, 45, 0),
    ]),
    ("등·이두", [
        ("Wide-Grip_Lat_Pulldown", 4, 8, 10, 40), ("Seated_Cable_Rows", 3, 10, 12, 35),
        ("Dumbbell_Bicep_Curl", 3, 10, 12, 8), ("Plank", 3, 30, 45, 0),
    ]),
)
WEEK_FOCUS = ("기본 동작 적응", "볼륨 조금 늘리기", "중량 올리기", "세트를 줄이고 회복")
WEEKLY_INCREASE_KG = 2.5
U, N, O = "UNDER", "NORMAL", "OVER"  # 부위별 근육 등급: 표준이하, 표준, 표준이상


def segments(*items):
    """(kg, 등급) 다섯 개를 몸통, 왼팔, 오른팔, 왼다리, 오른다리 순서로 받는다."""
    keys = ("trunk", "left_arm", "right_arm", "left_leg", "right_leg")
    return {key: {"kg": kg, "level": level} for key, (kg, level) in zip(keys, items)}


USERS = (
    {
        "username": "demo_minsu", "nickname": "데모민수",
        "profile": {
            "birth_year": 2000, "gender": "MALE", "height_cm": 175, "weight_kg": 72.6, "goal": "HYPERTROPHY",
            "level": "BEGINNER", "focus_muscles": ["quadriceps", "chest"], "pain_areas": ["KNEE"],
            "pain_note": "계단을 내려갈 때 무릎이 가끔 시큰함",
        },
        "scale": 1, "missed": {4},  # 2주차 둘째 날은 쉬어서 완료율이 100%가 되지 않게 한다
        # (며칠 전, 체중, 골격근량, 체지방량, 체지방률, BMI, 인바디 점수, 부위별 근육)
        "body": [
            (56, 74.8, 31.9, 16.8, 22.5, 24.4, 71, segments((23.9, N), (3.0, U), (3.1, U), (8.8, N), (8.9, N))),
            (42, 74.1, 32.3, 15.7, 21.2, 24.2, 73, segments((24.2, N), (3.1, U), (3.2, N), (8.9, N), (9.0, N))),
            (28, 73.4, 32.8, 14.6, 19.9, 24.0, 75, segments((24.6, N), (3.3, N), (3.4, N), (9.1, N), (9.2, N))),
            (14, 72.6, 33.2, 13.7, 18.9, 23.7, 77, segments((25.0, O), (3.4, N), (3.5, N), (9.2, N), (9.3, N))),
        ],
    },
    {
        "username": "demo_jisu", "nickname": "데모지수",
        "profile": {
            "birth_year": 1998, "gender": "FEMALE", "height_cm": 163, "weight_kg": 57.4, "goal": "FITNESS",
            "level": "BEGINNER", "focus_muscles": ["glutes"], "pain_areas": [], "pain_note": "",
        },
        "scale": 0.5, "missed": set(),
        "body": [
            (30, 58.3, 21.0, 16.9, 29.0, 21.9, 68, segments((18.6, N), (1.9, U), (2.0, U), (6.8, N), (6.9, N))),
            (9, 57.4, 21.4, 15.8, 27.5, 21.6, 70, segments((18.9, N), (2.0, U), (2.1, N), (7.0, N), (7.1, N))),
        ],
    },
)


class Command(BaseCommand):
    help = "데모 사용자 2명과 2주치 운동·체성분 기록을 만듭니다."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="두 데모 계정에 쓸 비밀번호")
        parser.add_argument("--reset", action="store_true", help="이미 있는 데모 계정과 그 기록을 지우고 다시 만듭니다.")

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            validate_password(options["password"])
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc

        exercises = Exercise.objects.in_bulk(
            {row[0] for _, rows in DAYS for row in rows}, field_name="external_id"
        )
        missing = {row[0] for _, rows in DAYS for row in rows} - exercises.keys()
        if missing:
            raise CommandError(f"운동 데이터가 없습니다. import_exercises를 먼저 실행하세요: {', '.join(sorted(missing))}")

        demo_users = get_user_model().objects.filter(username__in=[item["username"] for item in USERS])
        if options["reset"]:
            demo_users.delete()
        elif demo_users.exists():
            raise CommandError("데모 계정이 이미 있습니다. 기록을 지우고 다시 만들려면 --reset을 붙이세요.")

        for data in USERS:
            user = self.create_user(data, options["password"])
            sessions = self.create_history(user, data, exercises)
            self.stdout.write(f"{user.username}: 완료한 운동과 출석 {sessions}회, 체성분 {len(data['body'])}건")
        self.stdout.write(self.style.SUCCESS("데모 데이터를 만들었습니다."))

    def create_user(self, data, password):
        user = get_user_model().objects.create_user(
            username=data["username"], nickname=data["nickname"], password=password
        )
        UserProfile.objects.create(
            user=user, days_per_week=len(DAY_OFFSETS), minutes_per_session=60, location="GYM",
            disclaimer_agreed_at=timezone.now(), **data["profile"],
        )
        today = timezone.localdate()
        BodyComposition.objects.bulk_create(
            BodyComposition(
                user=user, measured_at=today - timedelta(days=ago), height_cm=data["profile"]["height_cm"],
                weight_kg=weight, skeletal_muscle_mass_kg=muscle,
                body_fat_mass_kg=fat, body_fat_percentage=percentage, bmi=bmi, inbody_score=score,
                segmental_muscle=parts,
            )
            for ago, weight, muscle, fat, percentage, bmi, score, parts in data["body"]
        )
        return user

    def create_history(self, user, data, exercises):
        """플랜을 만들고 어제까지의 운동일을 완료 처리한다. 완료한 횟수를 돌려준다."""
        today = timezone.localdate()
        plan = save_routine(
            user, user.profile, build_routine(exercises, data["scale"]),
            start_date=today - timedelta(days=STARTED_DAYS_AGO),
        )
        base_weights = {exercises[row[0]].id: row[4] * data["scale"] for _, rows in DAYS for row in rows}
        past_days = WorkoutDay.objects.filter(week__plan=plan, scheduled_date__lt=today).select_related("week")
        count = 0
        for index, day in enumerate(past_days):
            if index not in data["missed"]:
                self.create_session(user, day, index, base_weights)
                count += 1
        return count

    def create_session(self, user, day, index, base_weights):
        started_at = timezone.make_aware(datetime.combine(day.scheduled_date, time(18, 30)))
        session = WorkoutSession.objects.create(user=user, workout_day=day, started_at=started_at)
        for planned in day.planned_exercises.select_related("exercise"):
            weight = base_weights[planned.exercise_id]
            if weight:
                weight += WEEKLY_INCREASE_KG * (day.week.week_number - 1)
            # 마지막 세트는 힘이 빠져 목표보다 적게 한 것으로 기록한다
            reps = [planned.target_reps_max] * (planned.target_sets - 1) + [planned.target_reps_min]
            save_exercise_log(
                session, planned,
                sets=[
                    {"set_number": number, "weight_kg": weight, "reps": value, "completed": True}
                    for number, value in enumerate(reps, start=1)
                ],
                satisfaction=3 if is_hold(planned.exercise) else 4 + (planned.order == 1),
                rpe=8 if planned.order == 1 else 7, pain_occurred=False, pain_area=None, note="",
            )
        ended_at = started_at + timedelta(minutes=55 + index * 2)
        WorkoutSession.objects.filter(pk=session.pk).update(
            status=WorkoutSession.Status.COMPLETED, ended_at=ended_at, overall_rpe=7
        )
        WorkoutDay.objects.filter(pk=day.pk).update(status=WorkoutDay.Status.COMPLETED, completed_at=ended_at)
        # record_attendance는 오늘 날짜로 기록하므로 지난 출석은 직접 만든다. achieved_at은 만든 뒤에만 바꿀 수 있다.
        attendance = Attendance.objects.create(user=user, date=day.scheduled_date, workout_day=day)
        Attendance.objects.filter(pk=attendance.pk).update(achieved_at=ended_at)


def build_routine(exercises, scale=1):
    """AI 응답(ai/routine_response.schema.json)과 같은 구조의 4주 루틴. 중량은 주마다 2.5kg씩 올린다."""
    return {
        "title": "초급 근력 4주 루틴",
        "weeks": [
            {
                "week_number": week,
                "focus": focus,
                "days": [
                    {
                        "day_offset": (week - 1) * 7 + offset,
                        "title": title,
                        "estimated_minutes": 60,
                        "exercises": [
                            {
                                "exercise_id": exercises[external_id].id,
                                "sets": sets - (week == 4),
                                "reps_min": reps_min,
                                "reps_max": reps_max,
                                "weight_kg": weight * scale + WEEKLY_INCREASE_KG * (week - 1) if weight else None,
                                "rest_seconds": 120 if order == 0 else 60,
                            }
                            for order, (external_id, sets, reps_min, reps_max, weight) in enumerate(rows)
                        ],
                    }
                    for offset, (title, rows) in zip(DAY_OFFSETS, DAYS)
                ],
            }
            for week, focus in enumerate(WEEK_FOCUS, start=1)
        ],
    }
