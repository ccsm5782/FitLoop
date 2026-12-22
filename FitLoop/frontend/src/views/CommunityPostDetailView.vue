<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import { deletePost, errorMessage, getPost } from '@/api/community'
import CommentSection from '@/components/community/CommentSection.vue'
import LikeButton from '@/components/community/LikeButton.vue'
import RoutineSnapshotCard from '@/components/community/RoutineSnapshotCard.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const postId = computed(() => Number(route.params.id))
const post = ref(null)
const loading = ref(false)
const error = ref('')

const isAuthor = computed(() => post.value && post.value.author.id === authStore.user?.id)
// 글을 만들 때도 created_at과 updated_at이 아주 조금 다르다. 댓글처럼 1초 넘게 다를 때만 고친 글로 본다
const isEdited = computed(() => post.value && new Date(post.value.updated_at) - new Date(post.value.created_at) > 1000)
const createdAt = computed(() =>
  post.value
    ? new Date(post.value.created_at).toLocaleString('ko-KR', { month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' })
    : '',
)

async function load() {
  loading.value = true
  try {
    post.value = (await getPost(postId.value)).data
  } catch (e) {
    error.value = e.response?.status === 404
      ? '삭제되었거나 없는 게시물입니다.'
      : errorMessage(e, '게시물을 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

async function remove() {
  if (!confirm('후기를 삭제할까요? 좋아요와 댓글도 함께 삭제됩니다.')) return
  try {
    await deletePost(postId.value)
    router.replace('/community')
  } catch (e) {
    error.value = errorMessage(e, '삭제하지 못했습니다.')
  }
}

onMounted(() => {
  if (!authStore.user) authStore.fetchMe().catch(() => {})
  load()
})
</script>

<template>
  <main>
    <RouterLink to="/community" class="back">
      <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12 5l-5 5 5 5" /></svg>
      목록
    </RouterLink>

    <p v-if="loading" class="muted">불러오는 중...</p>
    <section v-if="error && !post" class="state">
      <p role="alert">{{ error }}</p>
      <RouterLink to="/community" class="btn">목록으로</RouterLink>
    </section>

    <template v-if="post">
      <article class="post">
        <header class="head">
          <span class="avatar" aria-hidden="true">{{ post.author.nickname.slice(0, 1) }}</span>
          <div class="who">
            <p class="meta">
              <strong>{{ post.author.nickname }}</strong>
              <span v-if="post.author_streak > 0" class="streak">🔥 {{ post.author_streak }}회 연속</span>
            </p>
            <p class="date">{{ createdAt }}<template v-if="isEdited"> · 수정됨</template></p>
          </div>
          <div v-if="isAuthor" class="tools">
            <RouterLink :to="`/community/${post.id}/edit`" class="btn small">수정</RouterLink>
            <button type="button" class="btn small danger" @click="remove">삭제</button>
          </div>
        </header>

        <h1>{{ post.title }}</h1>
        <p class="content">{{ post.content }}</p>

        <RoutineSnapshotCard :snapshot="post.routine_snapshot" />

        <footer class="foot">
          <LikeButton
            :post-id="post.id"
            :liked="post.is_liked"
            :count="post.like_count"
            @change="({ liked, count }) => { post.is_liked = liked; post.like_count = count }"
          />
          <span class="comment-count">댓글 {{ post.comment_count }}</span>
        </footer>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
      </article>

      <CommentSection
        :post-id="post.id"
        :current-user-id="authStore.user?.id ?? null"
        @count-change="(count) => { post.comment_count = count }"
      />
    </template>
  </main>
</template>

<style scoped>
main { max-width: 760px; margin: 32px auto; padding: 0 16px; word-break: keep-all; }
p { margin: 0; }

.back {
  display: inline-flex; align-items: center; gap: 4px; margin-bottom: 14px;
  color: #475467; font-weight: 600; text-decoration: none;
}
.back:hover { color: #175cd3; }
.back svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }

.btn {
  display: inline-flex; align-items: center; justify-content: center; height: 44px; padding: 0 18px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; color: #344054; font: inherit; font-weight: 600;
  text-decoration: none; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.small { height: 34px; padding: 0 12px; font-size: 0.88rem; }
.btn.danger { color: #b42318; }
.btn.danger:hover { background: #fef3f2; border-color: #fda29b; }
.btn:focus-visible, .back:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

.state {
  display: grid; justify-items: center; gap: 12px; padding: 40px 20px;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 16px; color: #b42318; text-align: center;
}

.post { display: grid; gap: 16px; padding: 24px; background: #fff; border: 1px solid #d0d5dd; border-radius: 16px; }
.head { display: flex; align-items: center; gap: 12px; }
.avatar {
  display: grid; flex-shrink: 0; place-items: center; width: 44px; height: 44px; border-radius: 50%;
  background: #d1e9ff; color: #175cd3; font-weight: 700;
}
.who { display: grid; flex: 1; gap: 2px; min-width: 0; }
.meta { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; color: #344054; }
.streak { padding: 1px 8px; border-radius: 999px; background: #fffaeb; color: #b54708; font-size: 0.8rem; font-weight: 600; }
.date { color: #667085; font-size: 0.88rem; }
.tools { display: flex; gap: 6px; }

h1 { margin: 4px 0 0; color: #101828; font-size: 1.6rem; line-height: 1.35; }
.content { color: #344054; font-size: 1.02rem; line-height: 1.75; white-space: pre-line; overflow-wrap: anywhere; }

.foot { display: flex; align-items: center; gap: 14px; padding-top: 16px; border-top: 1px solid #eaecf0; }
.comment-count { color: #667085; font-size: 0.92rem; font-weight: 600; }

.muted { color: #667085; }
.error { color: #b42318; white-space: pre-line; }

@media (max-width: 560px) {
  .post { padding: 18px; }
  h1 { font-size: 1.35rem; }
  .head { flex-wrap: wrap; }
  .tools { width: 100%; justify-content: flex-end; }
}
</style>
