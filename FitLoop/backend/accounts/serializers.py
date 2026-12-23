from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.validators import UniqueValidator


User = get_user_model()


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        min_length=8,
    )
    password_confirm = serializers.CharField(
        write_only=True,
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "nickname",
            "password",
            "password_confirm",
        )
        read_only_fields = ("id",)
        extra_kwargs = {
            "username": {"validators": [
                User.username_validator,
                UniqueValidator(User.objects.all(), message="이미 쓰고 있는 아이디예요."),
            ]},
            "nickname": {"validators": [
                UniqueValidator(User.objects.all(), message="이미 쓰고 있는 닉네임이에요."),
            ]},
        }

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "비밀번호가 일치하지 않습니다."}
            )

        # settings.AUTH_PASSWORD_VALIDATORS 적용 (너무 흔함, 숫자만, 아이디와 비슷함 등)
        candidate = User(username=attrs.get("username"), nickname=attrs.get("nickname"))
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")

        return User.objects.create_user(
            username=validated_data["username"],
            nickname=validated_data["nickname"],
            password=validated_data["password"],
        )


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "nickname",
        )
        read_only_fields = fields
