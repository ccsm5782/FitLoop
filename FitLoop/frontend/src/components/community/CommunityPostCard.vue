<script setup>
import { RouterLink } from 'vue-router'

import LikeButton from './LikeButton.vue'
import RoutineSnapshotCard from './RoutineSnapshotCard.vue'

const props = defineProps({
  post: { type: Object, required: true },
})
const emit = defineEmits(['like-change'])

function formatDate(value) {
  return new Date(value).toLocaleDateString('ko-KR', { month: 'long', day: 'numeric' })
}
</script>

<template>
  <article class="card">
    <header class="meta">
      <strong>{{ props.post.author.nickname }}</strong>
      <span class="muted">{{ formatDate(props.post.created_at) }}</span>
    </header>

    <RouterLink :to="`/community/${props.post.id}`" class="body">
      <h2>{{ props.post.title }}</h2>
      <RoutineSnapshotCard :snapshot="props.post.routine_snapshot" compact />
      <p class="content">{{ props.post.content }}</p>
    </RouterLink>

    <footer class="actions">
      <LikeButton
        :post-id="props.post.id"
        :liked="props.post.is_liked"
        :count="props.post.like_count"
        @change="emit('like-change', props.post.id, $event)"
      />
      <RouterLink :to="`/community/${props.post.id}`" class="muted">
        댓글 {{ props.post.comment_count }}
      </RouterLink>
    </footer>
  </article>
</template>

<style scoped>
.card { border: 1px solid #e4e7ec; border-radius: 14px; padding: 16px; background: #fff; display: grid; gap: 10px; }
.meta { display: flex; gap: 8px; align-items: baseline; }
.body { color: inherit; text-decoration: none; display: grid; gap: 10px; }
h2 { margin: 0; font-size: 18px; }
.content { margin: 0; white-space: pre-line; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.actions { display: flex; gap: 12px; align-items: center; }
.muted { color: #667085; font-size: 14px; text-decoration: none; }
</style>
