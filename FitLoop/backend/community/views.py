from django.db import IntegrityError
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Comment, CommunityPost, PostLike
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    CommentSerializer,
    PostCreateSerializer,
    PostSerializer,
    PostUpdateSerializer,
)


class CommunityPagination(PageNumberPagination):
    page_size = 10


def annotated_posts(user):
    """like_count, comment_count, is_liked를 한 번의 쿼리로 붙인다."""
    return (
        CommunityPost.objects
        .select_related("author")
        .annotate(
            like_count=Count("likes", distinct=True),
            comment_count=Count("comments", distinct=True),
            is_liked=Exists(PostLike.objects.filter(post=OuterRef("pk"), user=user)),
        )
        .order_by("-created_at", "-id")
    )


def post_response(post_id, user, status_code=status.HTTP_200_OK):
    post = annotated_posts(user).get(pk=post_id)
    return Response(PostSerializer(post).data, status=status_code)


class PostListCreateView(generics.ListCreateAPIView):
    """GET 목록(최신순, 10개씩) / POST 후기 작성. ?mine=true면 내 글만."""

    pagination_class = CommunityPagination

    def get_queryset(self):
        queryset = annotated_posts(self.request.user)
        if self.request.query_params.get("mine") == "true":
            queryset = queryset.filter(author=self.request.user)
        return queryset

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PostCreateSerializer
        return PostSerializer

    def create(self, request, *args, **kwargs):
        serializer = PostCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return post_response(post.id, request.user, status.HTTP_201_CREATED)


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET 상세 / PATCH 수정 / DELETE 삭제 (좋아요·댓글도 함께 삭제)."""

    permission_classes = [IsAuthenticated, IsAuthorOrReadOnly]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return annotated_posts(self.request.user)

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return PostUpdateSerializer
        return PostSerializer

    def update(self, request, *args, **kwargs):
        post = self.get_object()
        serializer = PostUpdateSerializer(post, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return post_response(post.id, request.user)


class PostLikeView(APIView):
    """PUT 좋아요 등록 / DELETE 좋아요 취소. 여러 번 보내도 결과가 같다."""

    def put(self, request, pk):
        post = get_object_or_404(CommunityPost, pk=pk)
        try:
            PostLike.objects.get_or_create(user=request.user, post=post)
        except IntegrityError:
            pass  # 동시에 두 번 눌러 이미 생성된 경우
        return self._result(post)

    def delete(self, request, pk):
        post = get_object_or_404(CommunityPost, pk=pk)
        PostLike.objects.filter(user=request.user, post=post).delete()
        return self._result(post)

    def _result(self, post):
        return Response({
            "post_id": post.id,
            "is_liked": post.likes.filter(user=self.request.user).exists(),
            "like_count": post.likes.count(),
        })


class CommentListCreateView(generics.ListCreateAPIView):
    """GET 댓글 목록(오래된 순, 배열) / POST 댓글 작성."""

    serializer_class = CommentSerializer
    pagination_class = None

    def get_post(self):
        return get_object_or_404(CommunityPost, pk=self.kwargs["pk"])

    def get_queryset(self):
        return Comment.objects.filter(post=self.get_post()).select_related("author")

    def perform_create(self, serializer):
        serializer.save(post=self.get_post(), author=self.request.user)


class CommentDetailView(generics.UpdateAPIView, generics.DestroyAPIView):
    """PATCH 댓글 수정 / DELETE 댓글 삭제. 작성자만 가능."""

    serializer_class = CommentSerializer
    queryset = Comment.objects.select_related("author")
    permission_classes = [IsAuthenticated, IsAuthorOrReadOnly]
    http_method_names = ["patch", "delete", "options"]
