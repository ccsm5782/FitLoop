from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from exercises.models import Exercise
from workouts.models import (
    ExerciseLog, PlanWeek, SetLog, WorkoutDay, WorkoutPlan, WorkoutSession,
)

from .models import Comment, CommunityPost, PostLike

User = get_user_model()
POSTS = "/api/community/posts/"


class CommunityTestBase(APITestCase):
    def setUp(self):
        self.me = User.objects.create_user(username="yumin", nickname="유민", password="Fitloop1234!")
        self.other = User.objects.create_user(username="seongmin", nickname="성민", password="Fitloop1234!")
        self.squat = Exercise.objects.create(
            external_id="Barbell_Squat", name_en="Barbell Squat", name_ko="바벨 스쿼트",
            image_paths=["Barbell_Squat/0.jpg", "Barbell_Squat/1.jpg"],
        )
        self.press = Exercise.objects.create(external_id="Leg_Press", name_en="Leg Press")
        self.session = self.make_session(self.me)
        self.client.force_authenticate(self.me)

    def make_session(self, user, status="COMPLETED", day_offset=0):
        plan, _ = WorkoutPlan.objects.get_or_create(
            user=user, status="ACTIVE",
            defaults={"title": "4주 근비대", "goal": "HYPERTROPHY",
                      "start_date": date(2026, 12, 14), "end_date": date(2027, 1, 10)},
        )
        week, _ = PlanWeek.objects.get_or_create(plan=plan, week_number=1)
        day = WorkoutDay.objects.create(
            week=week, scheduled_date=date(2026, 12, 16) + timedelta(days=day_offset),
            title="하체 근력", estimated_minutes=60,
        )
        started = timezone.now() - timedelta(minutes=65)
        session = WorkoutSession.objects.create(
            user=user, workout_day=day, status=status, started_at=started,
            ended_at=started + timedelta(minutes=65) if status == "COMPLETED" else None,
        )
        log = ExerciseLog.objects.create(session=session, exercise=self.squat, satisfaction=5)
        SetLog.objects.create(exercise_log=log, set_number=1, weight_kg=Decimal("60.00"), reps=10, completed=True)
        SetLog.objects.create(exercise_log=log, set_number=2, weight_kg=Decimal("62.50"), reps=8, completed=True)
        log2 = ExerciseLog.objects.create(session=session, exercise=self.press, satisfaction=3)
        SetLog.objects.create(exercise_log=log2, set_number=1, weight_kg=Decimal("100"), reps=12, completed=True)
        SetLog.objects.create(exercise_log=log2, set_number=2, weight_kg=Decimal("100"), reps=10, completed=False)
        return session

    def create_post(self, **overrides):
        data = {"workout_session": self.session.id, "title": "하체 후기", "content": "힘들었지만 완료"}
        data.update(overrides)
        return self.client.post(POSTS, data, format="json")


class PostCreateTests(CommunityTestBase):
    def test_create_post_builds_snapshot_with_completed_sets_only(self):
        res = self.create_post(show_set_details=True)
        self.assertEqual(res.status_code, 201, res.data)
        snap = res.data["routine_snapshot"]
        self.assertEqual(snap["title"], "하체 근력")
        self.assertEqual(snap["workout_date"], "2026-12-16")
        self.assertEqual(snap["duration_minutes"], 65)
        self.assertEqual(snap["exercise_count"], 2)
        self.assertEqual(snap["completed_sets"], 3)  # 미완료 세트 제외
        self.assertEqual(snap["total_volume_kg"], 60 * 10 + 62.5 * 8 + 100 * 12)
        squat = snap["exercises"][0]
        self.assertEqual(squat["name_ko"], "바벨 스쿼트")
        self.assertEqual(squat["image_url"], "/static/exercises/Barbell_Squat/0.jpg")
        self.assertIsInstance(squat["sets"][1]["weight_kg"], float)
        self.assertIsNone(snap["exercises"][1]["image_url"])
        self.assertEqual(res.data["author"]["nickname"], "유민")
        self.assertEqual(res.data["like_count"], 0)
        self.assertFalse(res.data["is_liked"])

    def test_set_details_hidden_by_default(self):
        res = self.create_post()
        self.assertFalse(res.data["show_set_details"])
        for exercise in res.data["routine_snapshot"]["exercises"]:
            self.assertIn("sets", exercise)
            self.assertIsNone(exercise["sets"])
            self.assertIn("completed_sets", exercise)

    def test_cannot_post_in_progress_session(self):
        session = self.make_session(self.me, status="IN_PROGRESS", day_offset=1)
        res = self.create_post(workout_session=session.id)
        self.assertEqual(res.status_code, 400)
        self.assertIn("non_field_errors", res.data)

    def test_cannot_post_other_users_session(self):
        session = self.make_session(self.other, day_offset=2)
        res = self.create_post(workout_session=session.id)
        self.assertEqual(res.status_code, 400)

    def test_one_post_per_session(self):
        self.assertEqual(self.create_post().status_code, 201)
        res = self.create_post(title="두 번째")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(CommunityPost.objects.count(), 1)

    def test_blank_title_rejected(self):
        res = self.create_post(title="   ")
        self.assertEqual(res.status_code, 400)
        self.assertIn("title", res.data)

    def test_posted_session_leaves_unposted_list(self):
        url = "/api/workout-sessions/completed/"
        self.assertEqual([s["id"] for s in self.client.get(url, {"unposted": "true"}).data], [self.session.id])
        self.create_post()
        self.assertEqual(self.client.get(url, {"unposted": "true"}).data, [])
        self.assertTrue(self.client.get(url).data[0]["is_posted"])

    def test_hold_exercise_marked(self):
        plank = Exercise.objects.create(external_id="Plank", name_en="Plank", force="static")
        log = ExerciseLog.objects.create(session=self.session, exercise=plank, satisfaction=4)
        SetLog.objects.create(exercise_log=log, set_number=1, weight_kg=Decimal("0"), reps=45, completed=True)
        exercises = self.create_post(show_set_details=True).data["routine_snapshot"]["exercises"]
        self.assertEqual([e["is_hold"] for e in exercises], [False, False, True])
        self.assertEqual(exercises[1]["name_ko"], "")

    def test_requires_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(POSTS).status_code, 401)


class PostReadUpdateDeleteTests(CommunityTestBase):
    def setUp(self):
        super().setUp()
        self.post_id = self.create_post().data["id"]

    def test_list_is_paginated_with_counts(self):
        PostLike.objects.create(user=self.other, post_id=self.post_id)
        Comment.objects.create(post_id=self.post_id, author=self.other, content="멋져요")
        res = self.client.get(POSTS)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 1)
        item = res.data["results"][0]
        self.assertEqual(item["like_count"], 1)
        self.assertEqual(item["comment_count"], 1)
        self.assertFalse(item["is_liked"])

    def test_author_has_no_login_id(self):
        # 로그인 아이디는 비밀번호 대입에 쓰일 수 있어 다른 사람에게 보내지 않는다
        Comment.objects.create(post_id=self.post_id, author=self.me, content="멋져요")
        self.client.force_authenticate(self.other)
        authors = [
            self.client.get(POSTS).data["results"][0]["author"],
            self.client.get(f"{POSTS}{self.post_id}/").data["author"],
            self.client.get(f"{POSTS}{self.post_id}/comments/").data[0]["author"],
        ]
        for author in authors:
            self.assertEqual(author, {"id": self.me.id, "nickname": "유민"})

    def test_author_streak_is_counted_once_per_author(self):
        CommunityPost.objects.create(author=self.me, title="두 번째", content="완료")
        CommunityPost.objects.create(author=self.other, title="성민 후기", content="완료")
        with patch("community.serializers.current_streak", side_effect=lambda user: 3 if user == self.me else 0) as streak:
            res = self.client.get(POSTS)
        self.assertEqual({item["author"]["nickname"]: item["author_streak"] for item in res.data["results"]}, {"유민": 3, "성민": 0})
        self.assertEqual(streak.call_count, 2)  # 글은 3개, 작성자는 2명

    def test_mine_filter(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(POSTS, {"mine": "true"}).data["count"], 0)
        self.assertEqual(self.client.get(POSTS).data["count"], 1)

    def test_author_can_update(self):
        res = self.client.patch(f"{POSTS}{self.post_id}/", {"title": "수정됨", "show_set_details": True}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["title"], "수정됨")
        self.assertIsNotNone(res.data["routine_snapshot"]["exercises"][0]["sets"])

    def test_other_user_cannot_update_or_delete(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(f"{POSTS}{self.post_id}/", {"title": "x"}, format="json").status_code, 403)
        self.assertEqual(self.client.delete(f"{POSTS}{self.post_id}/").status_code, 403)

    def test_put_not_allowed_on_post(self):
        res = self.client.put(f"{POSTS}{self.post_id}/", {"title": "x", "content": "y"}, format="json")
        self.assertEqual(res.status_code, 405)

    def test_delete_removes_likes_and_comments(self):
        PostLike.objects.create(user=self.other, post_id=self.post_id)
        Comment.objects.create(post_id=self.post_id, author=self.other, content="굿")
        self.assertEqual(self.client.delete(f"{POSTS}{self.post_id}/").status_code, 204)
        self.assertFalse(PostLike.objects.exists())
        self.assertFalse(Comment.objects.exists())

    def test_post_survives_session_deletion(self):
        self.session.delete()
        res = self.client.get(f"{POSTS}{self.post_id}/")
        self.assertEqual(res.status_code, 200)
        self.assertIsNone(res.data["workout_session_id"])
        self.assertEqual(res.data["routine_snapshot"]["title"], "하체 근력")


class LikeTests(CommunityTestBase):
    def setUp(self):
        super().setUp()
        self.url = f"{POSTS}{self.create_post().data['id']}/like/"

    def test_like_is_idempotent(self):
        self.client.force_authenticate(self.other)
        self.client.put(self.url)
        res = self.client.put(self.url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data, {"post_id": res.data["post_id"], "is_liked": True, "like_count": 1})
        self.assertEqual(PostLike.objects.count(), 1)

    def test_unlike(self):
        self.client.put(self.url)
        res = self.client.delete(self.url)
        self.assertFalse(res.data["is_liked"])
        self.assertEqual(res.data["like_count"], 0)
        # 좋아요하지 않은 상태에서 취소해도 오류 없음
        self.assertEqual(self.client.delete(self.url).status_code, 200)

    def test_like_missing_post_404(self):
        self.assertEqual(self.client.put(f"{POSTS}9999/like/").status_code, 404)


class CommentTests(CommunityTestBase):
    def setUp(self):
        super().setUp()
        self.post_id = self.create_post().data["id"]
        self.url = f"{POSTS}{self.post_id}/comments/"

    def test_create_and_list(self):
        self.client.force_authenticate(self.other)
        res = self.client.post(self.url, {"content": "고생하셨어요"}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["author"]["nickname"], "성민")
        listed = self.client.get(self.url)
        self.assertIsInstance(listed.data, list)
        self.assertEqual(len(listed.data), 1)

    def test_comment_length_limit(self):
        res = self.client.post(self.url, {"content": "가" * 501}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_only_author_can_edit_or_delete(self):
        comment_id = self.client.post(self.url, {"content": "내 댓글"}, format="json").data["id"]
        detail = f"/api/community/comments/{comment_id}/"
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.delete(detail).status_code, 403)
        self.client.force_authenticate(self.me)
        res = self.client.patch(detail, {"content": "수정한 댓글"}, format="json")
        self.assertEqual(res.data["content"], "수정한 댓글")
        self.assertEqual(self.client.delete(detail).status_code, 204)


class PaginationTests(CommunityTestBase):
    """(Should) 게시물 목록은 20개씩 나뉘고, 페이지마다 is_liked가 보는 사람 기준으로 맞아야 한다."""

    def setUp(self):
        super().setUp()
        # 오래된 글부터 만든다 → 목록에서는 마지막에 만든 글이 맨 위
        self.posts = [
            CommunityPost.objects.create(author=self.other, title=f"후기 {n}", content="완료")
            for n in range(23)
        ]
        self.oldest, self.newest = self.posts[0], self.posts[-1]
        PostLike.objects.create(user=self.me, post=self.oldest)  # 2쪽에 있는 글
        PostLike.objects.create(user=self.other, post=self.newest)  # 1쪽, 남이 누른 좋아요

    def test_pages_split_by_20(self):
        first = self.client.get(POSTS).data
        self.assertEqual((first["count"], len(first["results"])), (23, 20))
        self.assertIsNone(first["previous"])
        self.assertIn("page=2", first["next"])
        second = self.client.get(POSTS, {"page": 2}).data
        self.assertEqual(len(second["results"]), 3)
        self.assertIsNone(second["next"])
        # 두 쪽을 합치면 빠짐도 겹침도 없다
        ids = [item["id"] for item in first["results"] + second["results"]]
        self.assertEqual(ids, [post.id for post in reversed(self.posts)])

    def test_is_liked_is_per_viewer_on_every_page(self):
        first = self.client.get(POSTS).data["results"]
        second = self.client.get(POSTS, {"page": 2}).data["results"]
        newest = next(item for item in first if item["id"] == self.newest.id)
        oldest = next(item for item in second if item["id"] == self.oldest.id)
        self.assertEqual((newest["is_liked"], newest["like_count"]), (False, 1))
        self.assertEqual((oldest["is_liked"], oldest["like_count"]), (True, 1))
        self.client.force_authenticate(self.other)
        first = self.client.get(POSTS).data["results"]
        self.assertTrue(next(item for item in first if item["id"] == self.newest.id)["is_liked"])

    def test_page_out_of_range_is_404(self):
        self.assertEqual(self.client.get(POSTS, {"page": 3}).status_code, 404)

    def test_mine_filter_paginates_too(self):
        res = self.client.get(POSTS, {"mine": "true"}).data
        self.assertEqual((res["count"], res["results"]), (0, []))


class CommentEditTests(CommunityTestBase):
    """(Should) 댓글 수정."""

    def setUp(self):
        super().setUp()
        post_id = self.create_post().data["id"]
        self.comment = Comment.objects.create(post_id=post_id, author=self.me, content="처음 댓글")
        self.detail = f"/api/community/comments/{self.comment.id}/"

    def test_author_edits_and_updated_at_changes(self):
        # 만들자마자 고치면 Windows 시계 해상도 때문에 두 시각이 같을 수 있어, 작성 시각을 1분 앞으로 옮겨 둔다
        earlier = timezone.now() - timedelta(minutes=1)
        Comment.objects.filter(pk=self.comment.pk).update(created_at=earlier, updated_at=earlier)
        res = self.client.patch(self.detail, {"content": "고친 댓글"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["content"], "고친 댓글")
        self.assertGreater(res.data["updated_at"], res.data["created_at"])

    def test_other_user_cannot_edit(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(self.detail, {"content": "남이 고침"}, format="json").status_code, 403)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.content, "처음 댓글")

    def test_blank_or_too_long_rejected(self):
        self.assertEqual(self.client.patch(self.detail, {"content": "  "}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(self.detail, {"content": "가" * 501}, format="json").status_code, 400)

    def test_cannot_move_comment_to_other_post(self):
        other_post = CommunityPost.objects.create(author=self.other, title="다른 글", content="x")
        self.client.patch(self.detail, {"content": "고침", "post_id": other_post.id}, format="json")
        self.comment.refresh_from_db()
        self.assertNotEqual(self.comment.post_id, other_post.id)

    def test_put_not_allowed(self):
        self.assertEqual(self.client.put(self.detail, {"content": "x"}, format="json").status_code, 405)
