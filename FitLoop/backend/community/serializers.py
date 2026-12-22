from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework import serializers

from attendance.services import current_streak
from workouts.models import WorkoutSession

from .models import Comment, CommunityPost
from .services import build_routine_snapshot, public_snapshot


class AuthorSerializer(serializers.ModelSerializer):
    """다른 사람에게 보이는 작성자. 로그인 아이디(username)는 비밀번호 대입에 쓰일 수 있어 보내지 않는다."""

    class Meta:
        model = get_user_model()
        fields = ("id", "nickname")
        read_only_fields = fields


class PostSerializer(serializers.ModelSerializer):
    """목록·상세·작성·수정 응답에 같은 모양을 쓴다."""

    author = AuthorSerializer(read_only=True)
    workout_session_id = serializers.IntegerField(read_only=True, allow_null=True)
    routine_snapshot = serializers.SerializerMethodField()
    like_count = serializers.IntegerField(read_only=True)
    comment_count = serializers.IntegerField(read_only=True)
    is_liked = serializers.BooleanField(read_only=True)
    author_streak = serializers.SerializerMethodField()

    class Meta:
        model = CommunityPost
        fields = (
            "id", "author", "workout_session_id", "title", "content",
            "show_set_details", "routine_snapshot",
            "like_count", "comment_count", "is_liked", "author_streak",
            "created_at", "updated_at",
        )

    def get_author_streak(self, obj):
        """피드의 "🔥 N회 연속" 배지 (명세서 5절 목업). 한 목록 안에서는 작성자마다 한 번만 계산한다."""
        cache = self.context.setdefault("author_streaks", {})
        if obj.author_id not in cache:
            cache[obj.author_id] = current_streak(obj.author)
        return cache[obj.author_id]

    def get_routine_snapshot(self, obj):
        return public_snapshot(obj.routine_snapshot, obj.show_set_details)


class PostCreateSerializer(serializers.ModelSerializer):
    workout_session = serializers.PrimaryKeyRelatedField(
        queryset=WorkoutSession.objects.select_related("workout_day"),
    )
    title = serializers.CharField(max_length=100)
    content = serializers.CharField(max_length=2000)

    class Meta:
        model = CommunityPost
        fields = ("workout_session", "title", "content", "show_set_details")

    def validate(self, attrs):
        session = attrs["workout_session"]
        user = self.context["request"].user

        # 다른 사람 세션인지, 미완료인지 구분하지 않고 같은 문구로 막는다
        if session.user_id != user.id or session.status != WorkoutSession.Status.COMPLETED:
            raise serializers.ValidationError("완료한 본인 운동만 공유할 수 있습니다.")
        if CommunityPost.objects.filter(workout_session=session).exists():
            raise serializers.ValidationError("이미 후기를 작성한 운동입니다.")
        return attrs

    def create(self, validated_data):
        session = validated_data["workout_session"]
        validated_data["routine_snapshot"] = build_routine_snapshot(session)
        validated_data["author"] = self.context["request"].user
        try:
            with transaction.atomic():
                return super().create(validated_data)
        except IntegrityError:
            # 동시에 두 번 눌렀을 때 OneToOne 제약에 걸린 경우
            raise serializers.ValidationError(
                {"non_field_errors": ["이미 후기를 작성한 운동입니다."]}
            )


class PostUpdateSerializer(serializers.ModelSerializer):
    """수정은 제목·본문·세트 공개 여부만. 공유한 운동과 snapshot은 바꾸지 않는다."""

    title = serializers.CharField(max_length=100, required=False)
    content = serializers.CharField(max_length=2000, required=False)

    class Meta:
        model = CommunityPost
        fields = ("title", "content", "show_set_details")


class CommentSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    post_id = serializers.IntegerField(read_only=True)
    content = serializers.CharField(max_length=500)

    class Meta:
        model = Comment
        fields = ("id", "post_id", "author", "content", "created_at", "updated_at")
