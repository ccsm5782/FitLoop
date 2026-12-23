<script setup>
// 목록의 한 줄: 작성자, 연속 운동, 날짜, 제목, 좋아요·댓글 수만 보여 주고 누르면 상세로 간다
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

const props = defineProps({
  post: { type: Object, required: true },
})

const initial = computed(() => props.post.author.nickname.slice(0, 1))
const date = computed(() =>
  new Date(props.post.created_at).toLocaleDateString('ko-KR', { month: 'long', day: 'numeric' }),
)
</script>

<template>
  <RouterLink :to="`/community/${props.post.id}`" class="row">
    <span class="avatar" aria-hidden="true">{{ initial }}</span>
    <span class="main">
      <span class="meta">
        <strong class="name">{{ props.post.author.nickname }}</strong>
        <!-- 명세서 5절 피드 목업의 연속 배지. 계획한 운동을 지킨 횟수라 "회"로 센다 (S-11) -->
        <span v-if="props.post.author_streak > 0" class="streak">🔥 {{ props.post.author_streak }}회 연속</span>
        <span class="date">{{ date }}</span>
      </span>
      <span class="title">{{ props.post.title }}</span>
    </span>
    <span class="counts">
      <span class="count" :class="{ liked: props.post.is_liked }" :aria-label="`좋아요 ${props.post.like_count}개`">
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M10 16.5s-6-3.6-6-8.1A3.4 3.4 0 0 1 10 6.3a3.4 3.4 0 0 1 6 2.1c0 4.5-6 8.1-6 8.1z" />
        </svg>
        {{ props.post.like_count }}
      </span>
      <span class="count" :aria-label="`댓글 ${props.post.comment_count}개`">
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h9A1.5 1.5 0 0 1 16 5.5v6a1.5 1.5 0 0 1-1.5 1.5H9l-3.5 3v-3h0A1.5 1.5 0 0 1 4 11.5z" />
        </svg>
        {{ props.post.comment_count }}
      </span>
    </span>
  </RouterLink>
</template>

<style scoped>
.row {
  display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; align-items: center; gap: 14px;
  padding: 16px 18px; background: #fff; border: 1px solid #d0d5dd; border-radius: 14px;
  color: inherit; text-decoration: none;
}
.row:hover { border-color: #84adff; background: #f5f9ff; }
.row:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

.avatar {
  display: grid; place-items: center; width: 40px; height: 40px; border-radius: 50%;
  background: #d1e9ff; color: #175cd3; font-weight: 700;
}
.main { display: grid; gap: 4px; min-width: 0; }
.meta { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; font-size: 0.88rem; }
.name { color: #344054; }
.streak { padding: 1px 8px; border-radius: 999px; background: #fffaeb; color: #b54708; font-size: 0.8rem; font-weight: 600; }
.date { color: #667085; }
.title {
  overflow: hidden; color: #101828; font-size: 1.05rem; font-weight: 700; line-height: 1.4;
  text-overflow: ellipsis; white-space: nowrap;
}

.counts { display: flex; gap: 12px; color: #667085; font-size: 0.9rem; font-weight: 600; }
.count { display: inline-flex; align-items: center; gap: 4px; }
.count svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linejoin: round; }
.count.liked { color: #d92d20; }
.count.liked svg { fill: currentColor; }

@media (max-width: 560px) {
  .row { grid-template-columns: 36px minmax(0, 1fr); align-items: start; gap: 12px; padding: 14px; }
  .avatar { width: 36px; height: 36px; }
  .counts { grid-column: 2; }
}
</style>
