<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { errorMessage, getPosts } from '@/api/community'
import CommunityPostCard from '@/components/community/CommunityPostCard.vue'

const posts = ref([])
const page = ref(1)
const hasNext = ref(false)
const mine = ref(false)
const loading = ref(false)
const error = ref('')

async function load(reset = true) {
  loading.value = true
  error.value = ''
  if (reset) page.value = 1
  try {
    const params = { page: page.value }
    if (mine.value) params.mine = true
    const { data } = await getPosts(params)
    posts.value = reset ? data.results : [...posts.value, ...data.results]
    hasNext.value = Boolean(data.next)
  } catch (e) {
    error.value = errorMessage(e, '게시물을 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

function loadMore() {
  page.value += 1
  load(false)
}

function onLikeChange(postId, { liked, count }) {
  const post = posts.value.find((item) => item.id === postId)
  if (post) {
    post.is_liked = liked
    post.like_count = count
  }
}

onMounted(load)
</script>

<template>
  <main>
    <div class="top">
      <h1>운동 후기</h1>
      <RouterLink to="/community/new" class="primary">후기 작성</RouterLink>
    </div>

    <div class="tabs">
      <button :class="{ active: !mine }" @click="mine = false; load()">전체</button>
      <button :class="{ active: mine }" @click="mine = true; load()">내 후기</button>
    </div>

    <p v-if="error" class="error">{{ error }}</p>
    <p v-if="!loading && !error && !posts.length" class="muted">
      아직 후기가 없습니다. 운동을 완료하고 첫 후기를 남겨 보세요.
    </p>

    <section class="feed">
      <CommunityPostCard
        v-for="post in posts"
        :key="post.id"
        :post="post"
        @like-change="onLikeChange"
      />
    </section>

    <p v-if="loading" class="muted">불러오는 중...</p>
    <button v-if="hasNext && !loading" class="more" @click="loadMore">더 보기</button>
  </main>
</template>

<style scoped>
main { max-width: 720px; margin: 32px auto; padding: 0 16px; }
.top { display: flex; justify-content: space-between; align-items: center; }
.primary { background: #1d4ed8; color: #fff; padding: 8px 14px; border-radius: 8px; text-decoration: none; }
.tabs { display: flex; gap: 8px; margin: 12px 0 16px; }
.tabs button { border: 1px solid #d0d5dd; background: #fff; padding: 6px 12px; border-radius: 999px; cursor: pointer; }
.tabs .active { background: #101828; color: #fff; border-color: #101828; }
.feed { display: grid; gap: 16px; }
.more { width: 100%; margin-top: 16px; padding: 10px; }
.muted { color: #667085; }
.error { color: #d92d20; white-space: pre-line; }
</style>
