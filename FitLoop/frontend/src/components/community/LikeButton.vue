<script setup>
import { ref } from 'vue'

import { likePost, unlikePost } from '@/api/community'

const props = defineProps({
  postId: { type: Number, required: true },
  liked: { type: Boolean, default: false },
  count: { type: Number, default: 0 },
})
const emit = defineEmits(['change'])

const pending = ref(false)

async function toggle() {
  if (pending.value) return // 연속 클릭 방지
  pending.value = true
  try {
    const request = props.liked ? unlikePost : likePost
    const { data } = await request(props.postId)
    emit('change', { liked: data.is_liked, count: data.like_count })
  } catch {
    // 실패하면 서버 상태를 유지한다 (화면 값 변경 없음)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <button
    type="button"
    class="like"
    :class="{ active: props.liked }"
    :disabled="pending"
    :aria-pressed="props.liked"
    :aria-label="`좋아요 ${props.count}개`"
    @click.stop.prevent="toggle"
  >
    <svg viewBox="0 0 20 20" aria-hidden="true">
      <path d="M10 16.5s-6-3.6-6-8.1A3.4 3.4 0 0 1 10 6.3a3.4 3.4 0 0 1 6 2.1c0 4.5-6 8.1-6 8.1z" />
    </svg>
    좋아요 {{ props.count }}
  </button>
</template>

<style scoped>
/* 상세 화면의 grid 안에서 화면 너비만큼 늘어나지 않게 한다 */
.like {
  justify-self: start; display: inline-flex; align-items: center; gap: 6px; height: 38px; padding: 0 14px;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 999px; color: #344054; font: inherit; font-size: 0.92rem; font-weight: 600;
  cursor: pointer;
}
.like:hover { background: #f9fafb; }
.like svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linejoin: round; }
.like.active { background: #fef3f2; border-color: #fda29b; color: #d92d20; }
.like.active svg { fill: currentColor; }
.like:disabled { opacity: 0.6; cursor: default; }
.like:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }
</style>
