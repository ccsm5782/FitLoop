<script setup>
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { errorMessage, getPosts } from '@/api/community'
import CommunityPostCard from '@/components/community/CommunityPostCard.vue'

const posts = ref([])
const page = ref(1)
const hasNext = ref(false)
const total = ref(0)
// 탭을 빠르게 바꾸면 늦게 온 이전 응답이 새 목록을 덮지 않도록 요청 번호를 센다
let requestId = 0
const mine = ref(false)
const loading = ref(false)
const error = ref('')

async function load(reset = true) {
  const current = ++requestId
  loading.value = true
  error.value = ''
  const nextPage = reset ? 1 : page.value + 1
  try {
    const params = { page: nextPage }
    if (mine.value) params.mine = true
    const { data } = await getPosts(params)
    if (current !== requestId) return
    if (reset) {
      posts.value = data.results
    } else {
      // 그사이 새 글이 올라오면 한 칸씩 밀려 이미 본 글이 다시 온다. 같은 글은 한 번만 보여 준다
      const shown = new Set(posts.value.map((item) => item.id))
      posts.value = [...posts.value, ...data.results.filter((item) => !shown.has(item.id))]
    }
    page.value = nextPage
    hasNext.value = Boolean(data.next)
    total.value = data.count
  } catch (e) {
    if (current !== requestId) return
    error.value = errorMessage(e, '게시물을 불러오지 못했습니다.')
  } finally {
    if (current === requestId) loading.value = false
  }
}

function loadMore() {
  load(false)
}

function switchTab(value) {
  if (mine.value === value) return
  mine.value = value
  load()
}

onMounted(load)
</script>

<template>
  <main>
    <header class="top">
      <div>
        <h1>운동 후기</h1>
        <p class="lead">완료한 운동을 나누고 서로 응원해요.</p>
      </div>
      <RouterLink to="/community/new" class="btn primary">후기 작성</RouterLink>
    </header>

    <div class="bar">
      <div class="segmented" role="group" aria-label="후기 범위">
        <button type="button" :class="{ on: !mine }" :aria-pressed="!mine" @click="switchTab(false)">전체</button>
        <button type="button" :class="{ on: mine }" :aria-pressed="mine" @click="switchTab(true)">내 후기</button>
      </div>
      <span v-if="total" class="count">후기 {{ total }}개</span>
    </div>

    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <section v-if="!loading && !error && !posts.length" class="empty">
      <h2>{{ mine ? '아직 쓴 후기가 없어요' : '아직 후기가 없어요' }}</h2>
      <p>운동을 완료하고 첫 후기를 남겨 보세요.</p>
      <RouterLink to="/community/new" class="btn">후기 작성</RouterLink>
    </section>

    <ul v-if="posts.length" class="feed" :class="{ dim: loading }">
      <li v-for="post in posts" :key="post.id">
        <CommunityPostCard :post="post" />
      </li>
    </ul>

    <p v-if="loading" class="muted loading">불러오는 중...</p>
    <button v-if="hasNext && !loading" type="button" class="btn more" @click="loadMore">
      더 보기 ({{ total - posts.length }}개 남음)
    </button>
  </main>
</template>

<style scoped>
main { max-width: 900px; margin: 32px auto; padding: 0 16px; word-break: keep-all; }
.top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 12px; margin-bottom: 20px; }
h1 { margin: 0 0 6px; }
.lead { margin: 0; color: #475467; }

.btn {
  display: inline-flex; align-items: center; justify-content: center; height: 44px; padding: 0 18px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; color: #344054; font: inherit; font-weight: 600;
  text-decoration: none; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:focus-visible, .segmented button:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

.bar { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 12px; }
.segmented { display: inline-flex; gap: 2px; padding: 3px; background: #f2f4f7; border-radius: 10px; }
.segmented button {
  padding: 6px 16px; background: none; border: 1px solid transparent; border-radius: 8px;
  color: #475467; font-size: 0.9rem; font-weight: 600;
}
.segmented button:hover { color: #101828; }
.segmented button.on { background: #fff; border-color: #d0d5dd; color: #175cd3; }
.count { color: #667085; font-size: 0.9rem; }

.feed { display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }
.feed.dim { opacity: 0.6; }

.empty {
  display: grid; justify-items: center; gap: 8px; padding: 40px 20px;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 16px; color: #667085; text-align: center;
}
.empty h2 { color: #101828; font-size: 1.15rem; }
.empty p { margin: 0 0 6px; }

.loading { margin: 14px 0 0; text-align: center; }
.more { width: 100%; margin-top: 14px; }
.muted { color: #667085; }
.error { margin: 0 0 12px; color: #b42318; white-space: pre-line; }
</style>
