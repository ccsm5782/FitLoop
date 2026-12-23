"""프로필을 다른 기록에 맞춰 바꾸는 로직."""

from bodymetrics.models import BodyComposition

from .models import UserProfile


def sync_body_from_inbody(record):
    """새 체성분 기록이 가장 최근 측정이면 프로필 체중을 그 값으로 바꾼다. 키를 읽었으면 키도 바꾼다.

    지난 날짜의 기록을 나중에 넣으면 바꾸지 않는다. 프로필에서 직접 고친 값은 다음 기록까지 그대로 둔다.
    프로필이 바뀌었으면 True를 돌려준다.
    """
    profile = UserProfile.objects.filter(user_id=record.user_id).first()
    if profile is None:
        return False
    if BodyComposition.objects.filter(user_id=record.user_id, measured_at__gt=record.measured_at).exists():
        return False
    profile.weight_kg = record.weight_kg
    fields = ["weight_kg", "updated_at"]
    if record.height_cm is not None:
        profile.height_cm = record.height_cm
        fields.append("height_cm")
    profile.save(update_fields=fields)
    return True
