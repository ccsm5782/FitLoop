<script setup>
import { computed, ref } from 'vue'
import { mediaUrl } from '@/api/http'

const props = defineProps({
  src: { type: String, default: '' },
  alt: { type: String, default: '운동 자세 예시' },
  // '3 / 2'처럼 주면 그 비율의 틀에 사진을 꽉 맞춘다. 비우면 예전처럼 높이 240px
  ratio: { type: String, default: '' },
})
const failed = ref(false)
const url = computed(() => mediaUrl(props.src))
</script>

<template>
  <div class="image-box" :class="{ framed: ratio }" :style="ratio ? { aspectRatio: ratio } : null">
    <img v-if="url && !failed" :src="url" :alt="alt" loading="lazy" @error="failed = true" />
    <div v-else class="placeholder">운동 이미지 없음</div>
  </div>
</template>

<style scoped>
.image-box { width: 100%; min-height: 180px; display: grid; place-items: center; background: #f2f4f7; border-radius: 12px; overflow: hidden; }
img { width: 100%; height: 240px; object-fit: contain; }
.placeholder { color: #667085; }
.framed { min-height: 0; }
.framed img { height: 100%; }
</style>
