<script setup>
import ExerciseImage from '@/components/ExerciseImage.vue'

// routine_snapshot 또는 완료 세션 목록 항목을 같은 모양으로 그린다
const props = defineProps({
  snapshot: { type: Object, required: true },
  compact: { type: Boolean, default: false },
})

function exerciseName(exercise) {
  return exercise.name_ko || exercise.name_en
}

function formatKg(value) {
  return Number(value ?? 0).toLocaleString('ko-KR', { maximumFractionDigits: 1 })
}
</script>

<template>
  <div class="snapshot">
    <div class="head">
      <strong>{{ props.snapshot.title }}</strong>
      <span class="muted">{{ props.snapshot.workout_date }}</span>
    </div>
    <p class="stats">
      {{ props.snapshot.exercise_count }}종목 · {{ props.snapshot.completed_sets }}세트 ·
      총 볼륨 {{ formatKg(props.snapshot.total_volume_kg) }}kg
      <template v-if="props.snapshot.duration_minutes"> · {{ props.snapshot.duration_minutes }}분</template>
    </p>

    <ul class="exercises">
      <li v-for="exercise in props.snapshot.exercises" :key="exercise.exercise_id">
        <div v-if="!compact" class="thumb">
          <ExerciseImage :src="exercise.image_url" :alt="`${exerciseName(exercise)} 자세 예시`" />
        </div>
        <div class="info">
          <span class="name">{{ exerciseName(exercise) }}</span>
          <span class="muted">{{ exercise.completed_sets }}세트</span>
          <div v-if="!compact && exercise.sets" class="sets">
            <span v-for="set in exercise.sets" :key="set.set_number" class="chip">
              <template v-if="exercise.is_hold">{{ set.set_number }}세트 {{ set.reps }}초</template>
              <template v-else>{{ set.set_number }}세트 {{ formatKg(set.weight_kg) }}kg × {{ set.reps }}</template>
            </span>
          </div>
        </div>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.snapshot { background: #f8fafc; border: 1px solid #e4e7ec; border-radius: 12px; padding: 12px 14px; }
.head { display: flex; justify-content: space-between; gap: 8px; }
.stats { margin: 6px 0 10px; font-size: 14px; color: #344054; }
.muted { color: #667085; font-size: 13px; }
.exercises { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.exercises li { display: flex; gap: 10px; align-items: center; }
.thumb { width: 72px; flex-shrink: 0; }
.thumb :deep(.image-box) { min-height: 72px; }
.thumb :deep(img) { height: 72px; }
.thumb :deep(.placeholder) { font-size: 11px; text-align: center; }
.info { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; }
.name { font-weight: 600; }
.sets { width: 100%; display: flex; flex-wrap: wrap; gap: 4px; }
.chip { font-size: 12px; background: #fff; border: 1px solid #d0d5dd; border-radius: 999px; padding: 2px 8px; }
</style>
