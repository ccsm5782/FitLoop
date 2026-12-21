from django.templatetags.static import static

from workouts.selectors import is_hold


def _image_url(exercise):
    """ExerciseSummary와 같은 '/static/exercises/...' 형식. 이미지가 없으면 None."""
    if not exercise.image_paths:
        return None
    return static(f"exercises/{exercise.image_paths[0].lstrip('/')}")


def build_routine_snapshot(session):
    """게시 시점의 운동 기록을 JSON으로 고정한다.

    - 볼륨과 완료 세트 수는 completed=True 세트만 센다 (CONVENTIONS 7절).
    - weight_kg는 Decimal이라 float로 바꿔 저장한다.
    - 세트별 상세(sets)는 항상 저장하고, 공개 여부는 응답에서 show_set_details로 거른다.
    """
    day = session.workout_day
    logs = (
        session.exercise_logs
        .select_related("exercise")
        .prefetch_related("sets")
        .order_by("id")
    )

    exercises = []
    total_volume = 0.0
    total_completed_sets = 0

    for log in logs:
        completed = [s for s in log.sets.all() if s.completed]
        volume = sum(float(s.weight_kg) * s.reps for s in completed)
        total_volume += volume
        total_completed_sets += len(completed)

        exercises.append({
            "exercise_id": log.exercise_id,
            "name_en": log.exercise.name_en,
            "name_ko": log.exercise.name_ko or "",  # CONVENTIONS: 없으면 빈 문자열
            "image_url": _image_url(log.exercise),
            # 플랭크처럼 버티는 운동이면 sets의 reps는 횟수가 아니라 초
            "is_hold": is_hold(log.exercise),
            "completed_sets": len(completed),
            "volume_kg": round(volume, 1),
            "sets": [
                {
                    "set_number": s.set_number,
                    "weight_kg": float(s.weight_kg),
                    "reps": s.reps,
                }
                for s in completed
            ],
        })

    duration_minutes = None
    if session.ended_at and session.started_at:
        duration_minutes = int((session.ended_at - session.started_at).total_seconds() // 60)

    return {
        "session_id": session.id,
        "workout_date": day.scheduled_date.isoformat(),
        "title": day.title,
        "duration_minutes": duration_minutes,
        "exercise_count": len(exercises),
        "completed_sets": total_completed_sets,
        "total_volume_kg": round(total_volume, 1),
        "exercises": exercises,
    }


def public_snapshot(snapshot, show_set_details):
    """응답용 사본. 세트 상세를 숨길 때는 sets를 null로 둔다 (키는 유지)."""
    if show_set_details:
        return snapshot
    result = dict(snapshot)
    result["exercises"] = [
        {**exercise, "sets": None} for exercise in snapshot.get("exercises", [])
    ]
    return result
