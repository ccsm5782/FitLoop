"""이번 주 기록으로 다음 주 계획을 조정한다 (명세서 13절).

집계, 강도 방향, 목표 중량은 Django가 정하고 AI에는 요약만 보내 운동 구성을 맡긴다.
AI가 실패하면 같은 규칙으로 직접 조정한다.
"""

import json
import logging
import math
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from ai.exceptions import GMSError
from ai.prompts import build_adjust_messages
from ai.schemas import ADJUST_RESPONSE_SCHEMA
from profiles.models import UserProfile

from .models import ExerciseLog, ExercisePreference, PlannedExercise, PlanWeek, WorkoutDay, WorkoutSession
from .selectors import is_risky, normalize_pain_areas, select_candidates
from .services import WEEKS, build_planned_exercises, candidate_lines, find_week_errors, request_valid_json

logger = logging.getLogger(__name__)

ADJUST_TIMEOUT_SECONDS = 45
INTENSITY_TEXT = {
    "REDUCE": "다음 주는 세트 수를 줄입니다",
    "KEEP": "다음 주도 비슷한 강도를 유지합니다",
    "INCREASE": "다음 주는 강도를 조금 올립니다",
}


def adjust_next_week(user, plan):
    """다음 주 계획을 바꾸고 이유를 남긴다. plan은 get_current_plan()으로 불러온 플랜."""
    today = timezone.localdate()
    number = (today - plan.start_date).days // 7 + 1
    weeks = {week.week_number: week for week in plan.weeks.all()}
    this_week, next_week = weeks.get(number), weeks.get(number + 1)
    if this_week is None or next_week is None:
        raise ValidationError({"detail": "조정할 다음 주가 없습니다."})
    if next_week.adjustment_reason:
        raise ValidationError({"detail": "다음 주는 이미 조정했습니다."})
    days = list(next_week.days.all())
    if any(day.status != WorkoutDay.Status.PLANNED for day in days):
        raise ValidationError({"detail": "이미 시작한 운동이 있어 다음 주를 조정할 수 없습니다."})
    profile = UserProfile.objects.filter(user=user).first()
    if profile is None:
        raise ValidationError({"detail": "프로필을 먼저 작성해 주세요."})

    summary = summarize_week(user, this_week, today)
    if summary is None:
        raise ValidationError({"detail": "이번 주에 완료한 운동이 없습니다. 운동을 완료한 뒤 조정해 주세요."})

    intensity = decide_intensity(summary["completion_rate"], summary["average_rpe"], bool(summary["pain_areas"]))
    exclude_ids = {log.exercise_id for log in summary["pain_logs"]} | set(
        # 평균 0점대는 매우 불만족이라 다음 주에서 뺀다
        ExercisePreference.objects.filter(user=user, rating_count__gt=0, rating_avg__lt=1)
        .values_list("exercise_id", flat=True)
    )
    candidates = select_candidates(profile, summary["pain_areas"], exclude_ids)
    pain_areas = normalize_pain_areas([*profile.pain_areas, *summary["pain_areas"]])
    allowed = {exercise.id: exercise for exercise in candidates}
    for day in days:
        for planned in day.planned_exercises.all():
            # 원래 계획에 있던 운동은 후보에 없어도 문제가 없으면 계속 쓸 수 있다
            if planned.exercise_id not in exclude_ids and not is_risky(planned.exercise, pain_areas):
                allowed[planned.exercise_id] = planned.exercise
    if not allowed:
        raise ValidationError({"detail": "조건에 맞는 운동이 없습니다. 운동 데이터를 먼저 가져왔는지 확인해 주세요."})

    weights = next_weights(summary["logs"], intensity)
    ai_reason = ""
    try:
        result = request_adjustment(user, plan, next_week, summary, intensity, allowed)
        week, ai_reason = result["week"], result["adjustment_reason"].strip()[:200]
    except GMSError as exc:
        logger.warning("다음 주 조정 AI 실패, 규칙으로 조정 %s", type(exc).__name__)
        week = adjust_by_rules(plan, next_week, allowed, intensity, weights)
    reasons = [describe_result(summary, intensity), describe_recovery(this_week, next_week, week), ai_reason]
    save_adjusted_week(plan, next_week, week, weights, " ".join(text for text in reasons if text))


# ----------------------------------------------------------------------
# 이번 주 집계
# ----------------------------------------------------------------------


def summarize_week(user, week, today):
    """이번 주에 지나간 운동일의 기록을 집계한다. 완료한 운동이 없으면 None."""
    # 오늘 운동은 아직 할 수 있으므로 완료했을 때만 센다
    days = [
        day for day in week.days.all()
        if day.scheduled_date < today or day.status == WorkoutDay.Status.COMPLETED
    ]
    sessions = WorkoutSession.objects.filter(
        user=user, workout_day__in=days, status=WorkoutSession.Status.COMPLETED
    )
    if not sessions:
        return None
    logs = list(
        ExerciseLog.objects.filter(session__in=sessions).select_related("exercise").prefetch_related("sets")
    )
    # 운동을 교체하면 계획 id는 그대로이므로, 지금 계획의 운동을 했는지까지 확인한다
    required = {
        (planned.id, planned.exercise_id)
        for day in days for planned in day.planned_exercises.all() if planned.is_required
    }
    done = required & {
        (log.planned_exercise_id, log.exercise_id) for log in logs if any(item.completed for item in log.sets.all())
    }
    rpes = [log.rpe for log in logs if log.rpe] or [item.overall_rpe for item in sessions if item.overall_rpe]
    pain_logs = [log for log in logs if log.pain_occurred]
    return {
        "completion_rate": round(len(done) / len(required) * 100) if required else 100,
        "average_rpe": round(sum(rpes) / len(rpes), 1) if rpes else None,
        "logs": logs,
        "pain_logs": pain_logs,
        "pain_areas": sorted({item.pain_area for item in [*pain_logs, *sessions] if item.pain_area}),
        "replacements": [
            {"from": planned.replaced_from_id, "to": planned.exercise_id}
            for day in days for planned in day.planned_exercises.all() if planned.replaced_from_id
        ],
    }


def decide_intensity(completion_rate, average_rpe, had_pain=False):
    """명세서 13절의 주간 강도 표. 통증이 있던 주에는 운동이 쉬웠어도 강도를 올리지 않는다."""
    if completion_rate < 60 or (average_rpe is not None and average_rpe >= 9):
        return "REDUCE"
    if not had_pain and completion_rate >= 80 and average_rpe is not None and average_rpe <= 5:
        return "INCREASE"
    return "KEEP"


def next_weights(logs, intensity):
    """이번 주에 완료한 가장 무거운 세트를 다음 주 목표 중량으로 쓴다. 올릴 때는 2.5%, 0.5kg 단위."""
    weights = {}
    for log in logs:
        best = max((item.weight_kg for item in log.sets.all() if item.completed), default=0)
        if best > 0:
            weights[log.exercise_id] = max(best, weights.get(log.exercise_id, 0))
    if intensity == "INCREASE":
        half = Decimal("0.5")
        weights = {
            # 가벼운 중량이 반올림 때문에 내려가지 않게 한다
            key: max(value, (value * Decimal("1.025") / half).quantize(Decimal(1), ROUND_HALF_UP) * half)
            for key, value in weights.items()
        }
    return weights


def describe_result(summary, intensity):
    """집계 결과를 설명하는 문장. 숫자가 틀리지 않도록 AI가 아니라 여기서 만든다."""
    rpe = "" if summary["average_rpe"] is None else f", 평균 RPE는 {summary['average_rpe']}"
    text = f"이번 주 완료율은 {summary['completion_rate']}%{rpe}입니다. {INTENSITY_TEXT[intensity]}."
    names = sorted({log.exercise.name_ko or log.exercise.name_en for log in summary["pain_logs"]})
    if names:
        text += f" 통증이 있었던 운동({', '.join(names)})은 뺐습니다."
    return text


def describe_recovery(this_week, next_week, adjusted):
    """마지막 주는 처음부터 세트를 줄인 회복 주다. 강도를 유지해도 세트가 적어지는 이유를 알려 준다."""
    this_sets = planned_sets(this_week)
    new_sets = sum(item["sets"] for day in adjusted["days"] for item in day["exercises"])
    if next_week.week_number != WEEKS or planned_sets(next_week) >= this_sets or new_sets >= this_sets:
        return ""
    return f"{WEEKS}주차는 세트를 줄여 회복하는 주라서 이번 주보다 세트가 적습니다."


def planned_sets(week):
    return sum(planned.target_sets for day in week.days.all() for planned in day.planned_exercises.all())


# ----------------------------------------------------------------------
# AI 조정
# ----------------------------------------------------------------------


def request_adjustment(user, plan, week, summary, intensity, allowed):
    offsets = [(day.scheduled_date - plan.start_date).days for day in week.days.all()]
    base_sets = planned_sets(week)
    min_sets, max_sets = sets_range(base_sets, intensity)
    context = {
        "summary": json.dumps(
            {
                "completion_rate": summary["completion_rate"],
                "average_rpe": summary["average_rpe"],
                "pain_exercises": sorted({log.exercise_id for log in summary["pain_logs"]}),
                "pain_areas": summary["pain_areas"],
                **get_preferences(user),
                "replacement_history": summary["replacements"],
            },
            ensure_ascii=False,
        ),
        "base_sets": base_sets,
        "min_sets": min_sets,
        "max_sets": max_sets,
        "week": json.dumps(week_as_dict(plan, week), ensure_ascii=False),
        "removed": "\n".join(sorted({
            f"{planned.exercise_id}|{planned.exercise.name_en}|{planned.exercise.primary_muscles[0]}"
            for day in week.days.all() for planned in day.planned_exercises.all()
            if planned.exercise_id not in allowed
        })) or "없음",
        "candidates": candidate_lines(allowed.values()),
    }

    def find_errors(result):
        new_week = result["week"]
        if new_week["week_number"] != week.week_number:
            return [f"week_number는 {week.week_number}이어야 한다. 받은 값: {new_week['week_number']}"]
        errors = find_week_errors(new_week, set(allowed), offsets)
        sets = sum(item["sets"] for day in new_week["days"] for item in day["exercises"])
        if not min_sets <= sets <= max_sets:
            errors.append(f"전체 세트 수는 {min_sets}~{max_sets}세트여야 한다. 받은 값: {sets}세트")
        return errors

    return request_valid_json(
        build_adjust_messages(context), ADJUST_RESPONSE_SCHEMA, find_errors, ADJUST_TIMEOUT_SECONDS
    )


def sets_range(base_sets, intensity):
    """강도 방향에 맞는 일주일 전체 세트 수의 (최소, 최대)."""
    if intensity == "REDUCE":
        return math.ceil(base_sets * 0.6), base_sets - 1
    lowest = base_sets if intensity == "INCREASE" else math.floor(base_sets * 0.9)
    return lowest, math.ceil(base_sets * 1.1)


def get_preferences(user):
    """선호, 비선호 운동을 각각 최대 5개만 고른다."""
    rated = ExercisePreference.objects.filter(user=user, rating_count__gt=0)
    groups = {
        "preferred_exercises": rated.filter(rating_avg__gte=4).order_by("-rating_avg", "-rating_count")[:5],
        "disliked_exercises": rated.filter(rating_avg__lt=2.5).order_by("rating_avg", "-rating_count")[:5],
    }
    return {
        name: [{"exercise_id": item.exercise_id, "average_rating": round(item.rating_avg, 1)} for item in items]
        for name, items in groups.items()
    }


def week_as_dict(plan, week):
    """저장된 한 주를 AI 응답과 같은 구조로 바꾼다."""
    return {
        "week_number": week.week_number,
        "focus": week.focus,
        "days": [
            {
                "day_offset": (day.scheduled_date - plan.start_date).days,
                "title": day.title,
                "estimated_minutes": day.estimated_minutes,
                "exercises": [
                    {
                        "exercise_id": planned.exercise_id,
                        "sets": planned.target_sets,
                        "reps_min": planned.target_reps_min,
                        "reps_max": planned.target_reps_max,
                        "rest_seconds": planned.rest_seconds,
                        "note": planned.notes,
                    }
                    for planned in day.planned_exercises.all()
                ],
            }
            for day in week.days.all()
        ],
    }


# ----------------------------------------------------------------------
# 규칙 기반 조정 (AI 실패 시)
# ----------------------------------------------------------------------


def adjust_by_rules(plan, week, allowed, intensity, weights):
    """기존 다음 주 계획을 복사해서 쓸 수 없는 운동만 바꾸고 강도를 조절한다."""
    result = week_as_dict(plan, week)
    muscles = {
        planned.exercise_id: planned.exercise.primary_muscles
        for day in week.days.all() for planned in day.planned_exercises.all()
    }
    for day in result["days"]:
        used = {item["exercise_id"] for item in day["exercises"]}
        exercises = []
        for item in day["exercises"]:
            if item["exercise_id"] not in allowed:
                substitute = find_substitute(muscles[item["exercise_id"]], allowed, used)
                if substitute is None:
                    continue
                used.add(substitute)
                item.update(exercise_id=substitute, note="")
            if intensity == "REDUCE":
                item["sets"] = max(item["sets"] - 1, 1)
            elif intensity == "INCREASE" and item["exercise_id"] not in weights:
                # 중량을 올릴 수 없는 운동은 횟수를 늘린다
                item["reps_max"] += 1
            exercises.append(item)
        if not exercises:
            # 바꿀 운동이 하나도 없으면 쓸 수 있는 아무 운동이라도 남긴다
            exercises = [{**day["exercises"][0], "exercise_id": next(iter(allowed)), "note": ""}]
        day["exercises"] = exercises
    return result


def find_substitute(primary_muscles, allowed, used):
    """같은 주동근 후보 중 첫 번째. 후보는 널리 쓰는 운동 순서로 정렬되어 있다."""
    for exercise in allowed.values():
        if exercise.id not in used and set(exercise.primary_muscles) & set(primary_muscles):
            return exercise.id
    return None


# ----------------------------------------------------------------------
# 저장
# ----------------------------------------------------------------------


@transaction.atomic
def save_adjusted_week(plan, week, data, weights, reason):
    # 버튼을 두 번 눌러도 한 번만 조정한다
    updated = PlanWeek.objects.filter(pk=week.pk, adjustment_reason="").update(
        focus=data["focus"].strip()[:200], adjustment_reason=reason
    )
    if not updated:
        raise ValidationError({"detail": "다음 주는 이미 조정했습니다."})
    days = {day.scheduled_date: day for day in week.days.all()}
    # 이번 주에 하지 않은 운동은 원래 계획의 중량(처음 루틴에서 AI가 체성분을 보고 정한 값)을 이어 쓴다
    previous = {
        planned.exercise_id: planned.target_weight
        for planned in PlannedExercise.objects.filter(workout_day__week=week, target_weight__isnull=False)
    }
    weights = {**previous, **weights}
    PlannedExercise.objects.filter(workout_day__week=week).delete()
    planned = []
    for day_data in data["days"]:
        day = days[plan.start_date + timedelta(days=day_data["day_offset"])]
        day.title = day_data["title"].strip()[:100] or day.title
        day.estimated_minutes = day_data["estimated_minutes"]
        day.save(update_fields=["title", "estimated_minutes"])
        planned += build_planned_exercises(day, day_data["exercises"], weights)
    PlannedExercise.objects.bulk_create(planned)
