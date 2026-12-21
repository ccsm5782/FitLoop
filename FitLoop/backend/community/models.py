from django.conf import settings
from django.db import models


class CommunityPost(models.Model):
    """완료한 운동(WorkoutSession) 하나에 대한 후기.

    - User 1:N CommunityPost (author)
    - WorkoutSession 1:1 CommunityPost (같은 운동으로 후기를 두 번 쓰지 않는다)
    - User M:N CommunityPost through PostLike (좋아요)
    """

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="community_posts",
    )
    # 세션이 삭제돼도 후기는 남는다. 게시 당시 루틴은 routine_snapshot에 보존된다.
    workout_session = models.OneToOneField(
        "workouts.WorkoutSession",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="community_post",
    )
    title = models.CharField(max_length=100)
    content = models.TextField(max_length=2000)
    routine_snapshot = models.JSONField(default=dict)
    # False면 응답에서 세트별 중량·횟수를 숨긴다 (종목·완료 세트 수·총 볼륨은 항상 공개)
    show_set_details = models.BooleanField(default=False)
    like_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="PostLike",
        related_name="liked_posts",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title


class PostLike(models.Model):
    """User M:N CommunityPost 중간 모델."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="post_likes",
    )
    post = models.ForeignKey(
        CommunityPost,
        on_delete=models.CASCADE,
        related_name="likes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "post"], name="unique_post_like"),
        ]

    def __str__(self):
        return f"{self.user} ♥ {self.post}"


class Comment(models.Model):
    """CommunityPost 1:N Comment (대댓글 없음)."""

    post = models.ForeignKey(
        CommunityPost,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="community_comments",
    )
    content = models.TextField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return self.content[:20]
