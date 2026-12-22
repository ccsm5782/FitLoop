<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { getExercise } from '@/api/exercises'
import ExerciseImage from '@/components/ExerciseImage.vue'
import { EQUIPMENT, MUSCLES, errorMessage, exerciseName } from '@/utils/labels'

const LEVELS = { beginner: '초급', intermediate: '중급', expert: '고급' }

const route = useRoute()
const exercise = ref(null)
const error = ref('')
const images = computed(() => exercise.value?.image_urls.slice(0, 2) ?? [])
const muscleText = (muscles = []) => muscles.map((muscle) => MUSCLES[muscle] ?? muscle).join(', ')

onMounted(async () => {
  try {
    exercise.value = (await getExercise(route.params.id)).data
  } catch (e) {
    error.value = e.response?.status === 404
      ? '없는 운동이거나 더 이상 제공하지 않는 운동입니다.'
      : errorMessage(e, '운동 정보를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.')
  }
})
</script>

<template>
  <main>
    <RouterLink to="/exercises" class="back">← 운동 목록</RouterLink>
    <template v-if="exercise">
      <h1>{{ exerciseName(exercise) }}</h1>
      <p v-if="exercise.name_ko" class="muted name-en">{{ exercise.name_en }}</p>

      <section class="images">
        <ExerciseImage
          v-for="(src, index) in images" :key="src" :src="src"
          :alt="`${exerciseName(exercise)} ${index === 0 ? '시작' : '끝'} 자세`"
        />
        <!-- 사진이 없는 운동도 자리를 비워 두지 않는다 (명세서 Must 4) -->
        <ExerciseImage v-if="!images.length" class="wide" />
      </section>

      <dl class="facts card">
        <div><dt>주동근</dt><dd>{{ muscleText(exercise.primary_muscles) || '-' }}</dd></div>
        <div><dt>보조근</dt><dd>{{ muscleText(exercise.secondary_muscles) || '없음' }}</dd></div>
        <div><dt>기구</dt><dd>{{ EQUIPMENT[exercise.equipment] ?? exercise.equipment ?? '-' }}</dd></div>
        <div><dt>난이도</dt><dd>{{ LEVELS[exercise.level] ?? exercise.level ?? '-' }}</dd></div>
      </dl>

      <p class="notice">사진은 운동 동작을 이해하기 위한 참고 자료입니다. 통증이나 이상 증상이 느껴지면 즉시 운동을 중단하세요.</p>

      <section v-if="exercise.instructions?.length" class="instructions">
        <h2>동작 설명</h2>
        <p class="muted small">운동 데이터(free-exercise-db)의 원문 설명입니다.</p>
        <ol><li v-for="text in exercise.instructions" :key="text">{{ text }}</li></ol>
      </section>
    </template>
    <p v-else-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else class="muted">불러오는 중...</p>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
.back { display: inline-block; margin-bottom: 8px; color: #475467; }
h1 { margin-bottom: 0; }
.name-en { margin: 4px 0 16px; }
.images { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin: 16px 0; }
.images .wide { grid-column: 1 / -1; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 0 0 16px; }
.facts dt { color: #667085; font-size: 0.85rem; }
.facts dd { margin: 2px 0 0; font-weight: 600; }
.instructions { margin-top: 20px; }
.small { font-size: 0.85rem; margin: 4px 0 0; }
li { margin-bottom: 8px; line-height: 1.6; }
</style>
