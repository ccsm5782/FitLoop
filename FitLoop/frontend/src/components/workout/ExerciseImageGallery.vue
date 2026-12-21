<script setup>
import ExerciseImage from '@/components/ExerciseImage.vue'
import { exerciseName } from '@/utils/labels'

defineProps({
  exercise: { type: Object, required: true },
})
const captions = ['시작 자세', '종료 자세']
</script>

<template>
  <div class="gallery">
    <!-- 사진이 없으면 ExerciseImage가 대체 그림을 보여준다 -->
    <ExerciseImage v-if="!exercise.image_urls.length" />
    <figure v-for="(src, index) in exercise.image_urls.slice(0, 2)" :key="src">
      <ExerciseImage :src="src" :alt="`${exerciseName(exercise)} ${captions[index]}`" />
      <figcaption>{{ captions[index] }}</figcaption>
    </figure>
  </div>
</template>

<style scoped>
.gallery { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }
figure { margin: 0; }
figcaption { text-align: center; color: #667085; font-size: 0.85rem; margin-top: 4px; }
</style>
