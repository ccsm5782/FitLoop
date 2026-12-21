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
    @click.stop.prevent="toggle"
  >
    {{ props.liked ? '♥' : '♡' }} {{ props.count }}
  </button>
</template>

<style scoped>
/* 상세 화면의 grid 안에서 화면 너비만큼 늘어나지 않게 한다 */
.like { justify-self: start; border: 1px solid #d0d5dd; background: #fff; border-radius: 999px; padding: 4px 12px; cursor: pointer; }
.like.active { color: #d92d20; border-color: #fda29b; background: #fef3f2; }
.like:disabled { opacity: 0.6; cursor: default; }
</style>
