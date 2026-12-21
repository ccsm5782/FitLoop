<script setup>
import { computed, ref } from 'vue'
import { mediaUrl } from '@/api/http'

const props = defineProps({
  src: { type: String, default: '' },
  alt: { type: String, default: '운동 자세 예시' },
})
const failed = ref(false)
const url = computed(() => mediaUrl(props.src))
</script>

<template>
  <div class="image-box">
    <img v-if="url && !failed" :src="url" :alt="alt" loading="lazy" @error="failed = true" />
    <div v-else class="placeholder">운동 이미지 없음</div>
  </div>
</template>

<style scoped>
.image-box { width: 100%; min-height: 180px; display: grid; place-items: center; background: #f2f4f7; border-radius: 12px; overflow: hidden; }
img { width: 100%; height: 240px; object-fit: contain; }
.placeholder { color: #667085; }
</style>
