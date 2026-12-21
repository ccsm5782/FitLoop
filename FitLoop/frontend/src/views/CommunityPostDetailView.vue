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
    <RouterLink to="/community" class="back">← 목록</RouterLink>
    <p v-if="loading" class="muted">불러오는 중...</p>
    <p v-if="error" class="error">{{ error }}</p>

    <article v-if="post">
      <header>
        <h1>{{ post.title }}</h1>
        <p class="muted">
          {{ post.author.nickname }} · {{ new Date(post.created_at).toLocaleString('ko-KR') }}
          <template v-if="post.updated_at !== post.created_at"> (수정됨)</template>
        </p>
        <div v-if="isAuthor" class="tools">
          <RouterLink :to="`/community/${post.id}/edit`">수정</RouterLink>
          <button type="button" class="link" @click="remove">삭제</button>
        </div>
      </header>

      <RoutineSnapshotCard :snapshot="post.routine_snapshot" />
      <p class="content">{{ post.content }}</p>

      <LikeButton
        :post-id="post.id"
        :liked="post.is_liked"
        :count="post.like_count"
        @change="({ liked, count }) => { post.is_liked = liked; post.like_count = count }"
      />

      <hr />
      <CommentSection
        :post-id="post.id"
        :current-user-id="authStore.user?.id ?? null"
        @count-change="(count) => { post.comment_count = count }"
      />
    </article>
  </main>
</template>

<style scoped>
main { max-width: 720px; margin: 32px auto; padding: 0 16px; }
article { display: grid; gap: 14px; }
h1 { margin: 8px 0 4px; }
.back { color: #475467; text-decoration: none; }
.tools { display: flex; gap: 10px; }
.link { border: none; background: none; color: #d92d20; cursor: pointer; padding: 0; font: inherit; }
.content { white-space: pre-line; line-height: 1.6; margin: 0; }
hr { border: none; border-top: 1px solid #e4e7ec; width: 100%; }
.muted { color: #667085; }
.error { color: #d92d20; white-space: pre-line; }
</style>
