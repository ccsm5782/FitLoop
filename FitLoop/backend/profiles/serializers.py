from django.utils import timezone
from rest_framework import serializers

from .models import UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    nickname = serializers.CharField(source="user.nickname", read_only=True)
    disclaimer_agreed = serializers.BooleanField(write_only=True, required=False)

    class Meta:
        model = UserProfile
        fields = (
            "username", "nickname", "birth_year", "gender", "height_cm",
            "weight_kg", "goal", "level", "days_per_week",
            "minutes_per_session", "location", "focus_muscles",
            "pain_areas", "pain_note", "disclaimer_agreed",
            "disclaimer_agreed_at",
        )
        read_only_fields = ("disclaimer_agreed_at",)

    def validate(self, attrs):
        if self.instance is None and not attrs.pop("disclaimer_agreed", False):
            raise serializers.ValidationError({"disclaimer_agreed": "면책 안내에 동의해야 합니다."})
        attrs.pop("disclaimer_agreed", None)
        return attrs

    def create(self, validated_data):
        return UserProfile.objects.create(
            user=self.context["request"].user,
            disclaimer_agreed_at=timezone.now(),
            **validated_data,
        )

    def validate_focus_muscles(self, value):
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise serializers.ValidationError("문자열 배열이어야 합니다.")
        return value

    def validate_pain_areas(self, value):
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise serializers.ValidationError("문자열 배열이어야 합니다.")
        return value
