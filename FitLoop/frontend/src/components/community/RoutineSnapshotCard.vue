<script setup>
import ExerciseImage from '@/components/ExerciseImage.vue'

// routine_snapshot 또는 완료 세션 목록 항목을 같은 모양으로 그린다 (상세 화면, 후기 작성 미리보기)
const props = defineProps({
  snapshot: { type: Object, required: true },
})

function exerciseName(exercise) {
  return exercise.name_ko || exercise.name_en
}

function formatKg(value) {
  return Number(value ?? 0).toLocaleString('ko-KR', { maximumFractionDigits: 1 })
}

function formatDate(text) {
  if (!text) return ''
  const [year, month, day] = text.split('-').map(Number)
  return `${month}월 ${day}일 (${'일월화수목금토'[new Date(year, month - 1, day).getDay()]})`
}
</script>

<template>
  <section class="snapshot" aria-label="이날 한 운동">
    <div class="head">
      <strong class="title">{{ props.snapshot.title }}</strong>
      <span class="date">{{ formatDate(props.snapshot.workout_date) }}</span>
    </div>
    <ul class="stats">
      <li>{{ props.snapshot.exercise_count }}종목</li>
      <li>{{ props.snapshot.completed_sets }}세트</li>
      <li>총 볼륨 {{ formatKg(props.snapshot.total_volume_kg) }}kg</li>
      <li v-if="props.snapshot.duration_minutes">{{ props.snapshot.duration_minutes }}분</li>
    </ul>

    <ul class="exercises">
      <li v-for="exercise in props.snapshot.exercises" :key="exercise.exercise_id">
        <div class="thumb">
          <ExerciseImage :src="exercise.image_url" :alt="`${exerciseName(exercise)} 자세 예시`" />
        </div>
        <div class="info">
          <p class="name-row">
            <span class="name">{{ exerciseName(exercise) }}</span>
            <span class="sets-count">{{ exercise.completed_sets }}세트</span>
          </p>
          <div v-if="exercise.sets" class="sets">
            <span v-for="set in exercise.sets" :key="set.set_number" class="chip">
              <template v-if="exercise.is_hold">{{ set.set_number }}세트 {{ set.reps }}초</template>
              <template v-else>{{ set.set_number }}세트 {{ formatKg(set.weight_kg) }}kg × {{ set.reps }}</template>
            </span>
          </div>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.snapshot { display: grid; gap: 12px; padding: 16px 18px; background: #f5f9ff; border: 1px solid #d1e9ff; border-radius: 14px; }
.head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 4px 12px; }
.title { color: #101828; font-size: 1.02rem; }
.date { color: #475467; font-size: 0.88rem; }

.stats { display: flex; flex-wrap: wrap; gap: 6px; margin: 0; padding: 0; list-style: none; }
.stats li {
  padding: 3px 10px; background: #fff; border: 1px solid #d1e9ff; border-radius: 999px;
  color: #175cd3; font-size: 0.82rem; font-weight: 600;
}

.exercises { display: grid; margin: 0; padding: 0; list-style: none; background: #fff; border: 1px solid #e4e7ec; border-radius: 12px; }
.exercises li { display: flex; align-items: center; gap: 12px; padding: 10px 12px; }
.exercises li + li { border-top: 1px solid #eaecf0; }
.thumb { flex-shrink: 0; width: 56px; overflow: hidden; border-radius: 8px; }
.thumb :deep(.image-box) { min-height: 56px; }
.thumb :deep(img) { height: 56px; object-fit: cover; }
.thumb :deep(.placeholder) { font-size: 11px; text-align: center; }
.info { display: grid; gap: 6px; min-width: 0; }
.name-row { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 8px; margin: 0; }
.name { color: #101828; font-weight: 600; }
.sets-count { color: #667085; font-size: 0.88rem; }
.sets { display: flex; flex-wrap: wrap; gap: 4px; }
.chip { padding: 2px 8px; background: #f9fafb; border: 1px solid #e4e7ec; border-radius: 999px; color: #344054; font-size: 0.78rem; }
</style>
