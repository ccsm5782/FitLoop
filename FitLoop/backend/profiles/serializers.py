from django.utils import timezone
from rest_framework import serializers

from bodymetrics.models import BodyComposition
from workouts.models import PainArea
from workouts.selectors import PAIN_AREA_KO, normalize_muscles

from .models import UserProfile

# free-exercise-db의 근육 이름 17개. 집중 부위는 이 안에서만 고른다.
MUSCLES = {
    "abdominals", "abductors", "adductors", "biceps", "calves", "chest", "forearms", "glutes",
    "hamstrings", "lats", "lower back", "middle back", "neck", "quadriceps", "shoulders", "traps", "triceps",
}
# AI 프롬프트에는 앞의 300자만 들어간다
PAIN_NOTE_MAX_LENGTH = 300


def _string_list(value):
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise serializers.ValidationError("문자열 배열이어야 합니다.")
    return [item.strip() for item in value if item.strip()]


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    nickname = serializers.CharField(source="user.nickname", read_only=True)
    disclaimer_agreed = serializers.BooleanField(write_only=True, required=False)
    latest_inbody = serializers.SerializerMethodField()
    pain_note = serializers.CharField(
        max_length=PAIN_NOTE_MAX_LENGTH, allow_blank=True, required=False,
        error_messages={"max_length": f"통증 설명은 {PAIN_NOTE_MAX_LENGTH}자까지 쓸 수 있습니다."},
    )

    class Meta:
        model = UserProfile
        fields = (
            "username", "nickname", "birth_year", "gender", "height_cm",
            "weight_kg", "goal", "level", "days_per_week", "preferred_weekdays",
            "minutes_per_session", "location", "focus_muscles",
            "pain_areas", "pain_note", "disclaimer_agreed",
            "disclaimer_agreed_at", "latest_inbody",
        )
        read_only_fields = ("disclaimer_agreed_at",)

    def validate(self, attrs):
        if self.instance is None and not attrs.pop("disclaimer_agreed", False):
            raise serializers.ValidationError({"disclaimer_agreed": "면책 안내에 동의해야 합니다."})
        attrs.pop("disclaimer_agreed", None)

        days = attrs.get("days_per_week", getattr(self.instance, "days_per_week", None))
        if "preferred_weekdays" in attrs:
            weekdays = attrs["preferred_weekdays"]
            if weekdays and len(weekdays) != days:
                raise serializers.ValidationError(
                    {"preferred_weekdays": f"주 {days}일에 맞게 요일을 {days}개 골라 주세요."}
                )
        elif self.instance is not None and len(self.instance.preferred_weekdays or []) not in (0, days):
            # 운동일 수만 바꾸면 예전 요일 수가 맞지 않으므로 비워서 고르게 나누게 한다
            attrs["preferred_weekdays"] = []
        return attrs

    def create(self, validated_data):
        return UserProfile.objects.create(
            user=self.context["request"].user,
            disclaimer_agreed_at=timezone.now(),
            **validated_data,
        )

    def validate_birth_year(self, value):
        if value > timezone.localdate().year:
            raise serializers.ValidationError("출생연도는 올해보다 뒤일 수 없습니다.")
        return value

    def validate_focus_muscles(self, value):
        """'lower_back'처럼 적어도 'lower back'으로 맞추고, 모르는 부위는 거절한다."""
        muscles = []
        for muscle in normalize_muscles(_string_list(value)):
            if muscle not in MUSCLES:
                raise serializers.ValidationError(f"알 수 없는 집중 부위입니다: {muscle}")
            if muscle not in muscles:
                muscles.append(muscle)
        return muscles

    def validate_preferred_weekdays(self, value):
        """0(월)~6(일) 숫자 배열. 겹치면 하나만 남기고 월요일부터 정렬한다."""
        if not isinstance(value, list) or not all(
            isinstance(day, int) and not isinstance(day, bool) and 0 <= day <= 6 for day in value
        ):
            raise serializers.ValidationError("요일은 0(월)부터 6(일)까지 숫자로 보내 주세요.")
        return sorted(set(value))

    def get_latest_inbody(self, profile):
        """가장 최근 체성분 기록의 체중과 키. 화면에서 프로필 값이 인바디에서 왔는지 보여 줄 때 쓴다."""
        record = BodyComposition.objects.filter(user_id=profile.user_id).order_by("-measured_at", "-id").first()
        if record is None:
            return None
        return {
            "measured_at": record.measured_at.isoformat(),
            "weight_kg": float(record.weight_kg),
            "height_cm": None if record.height_cm is None else float(record.height_cm),
        }

    def validate_pain_areas(self, value):
        """'무릎'이나 'knee'로 적어도 'KNEE' 코드로 저장하고, 모르는 부위는 거절한다."""
        codes = []
        for text in _string_list(value):
            code = PAIN_AREA_KO.get(text, text.upper().replace(" ", "_"))
            if code not in PainArea.values:
                raise serializers.ValidationError(f"알 수 없는 통증 부위입니다: {text}")
            if code not in codes:
                codes.append(str(code))
        return codes
