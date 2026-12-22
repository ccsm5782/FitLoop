<script setup>
import ExerciseImage from '@/components/ExerciseImage.vue'
import { exerciseName } from '@/utils/labels'

defineProps({
  exercise: { type: Object, required: true },
})
const captions = ['시작 자세', '종료 자세']
// 운동 사진은 대부분 가로 3:2라서 틀을 같은 비율로 맞춰 위아래 빈칸을 없앤다
const RATIO = '3 / 2'
</script>

<template>
  <div class="gallery">
    <!-- 사진이 없으면 ExerciseImage가 대체 그림을 보여준다 -->
    <ExerciseImage v-if="!exercise.image_urls.length" :ratio="RATIO" />
    <figure v-for="(src, index) in exercise.image_urls.slice(0, 2)" :key="src">
      <ExerciseImage :src="src" :alt="`${exerciseName(exercise)} ${captions[index]}`" :ratio="RATIO" />
      <figcaption>{{ captions[index] }}</figcaption>
    </figure>
  </div>
</template>

<style scoped>
.gallery { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
figure { margin: 0; display: grid; gap: 6px; }
figcaption { text-align: center; color: #475467; font-size: 0.8rem; font-weight: 500; }
</style>
