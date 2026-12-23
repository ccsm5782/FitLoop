<script setup>
import { ref, useId } from 'vue'
import ExerciseImage from '@/components/ExerciseImage.vue'

// routine_snapshot 또는 완료 세션 목록 항목을 같은 모양으로 그린다 (상세 화면, 후기 작성 미리보기)
// 접으면 운동 이름, 날짜, 종목·세트 수, 총 볼륨만 보이고 펼치면 종목별 내역이 나온다
const props = defineProps({
  snapshot: { type: Object, required: true },
  startOpen: { type: Boolean, default: false }, // 작성 미리보기는 세트 공개 여부를 바로 보도록 펼쳐서 시작
})
const open = ref(props.startOpen)
const detailId = useId()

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
  <section class="snapshot" :class="{ open }" aria-label="이날 한 운동">
    <button type="button" class="summary" :aria-expanded="open" :aria-controls="detailId" @click="open = !open">
      <span class="summary-text">
        <span class="head">
          <strong class="title">{{ props.snapshot.title }}</strong>
          <span class="date">{{ formatDate(props.snapshot.workout_date) }}</span>
        </span>
        <span class="stats">
          <span>{{ props.snapshot.exercise_count }}종목</span>
          <span>{{ props.snapshot.completed_sets }}세트</span>
          <span>총 볼륨 {{ formatKg(props.snapshot.total_volume_kg) }}kg</span>
        </span>
      </span>
      <span class="toggle" aria-hidden="true">
        {{ open ? '접기' : '내역 보기' }}
        <svg viewBox="0 0 20 20" width="16" height="16"><path d="M5 7.5 10 12.5 15 7.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" /></svg>
      </span>
    </button>

    <!-- 접혀 있을 때는 읽기·탐색 순서에서도 빠지도록 inert -->
    <div :id="detailId" class="detail" :inert="!open || null">
      <div class="detail-inner">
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
      </div>
    </div>
  </section>
</template>

<style scoped>
.snapshot { background: #f5f9ff; border: 1px solid #d1e9ff; border-radius: 14px; overflow: hidden; }

/* 머리 전체가 접기·펼치기 버튼 */
.summary {
  display: flex; align-items: center; gap: 12px; width: 100%; padding: 14px 16px;
  background: none; border: 0; border-radius: 0; color: inherit; font: inherit; text-align: left; cursor: pointer;
}
.summary:hover { background: #eef4ff; }
.summary:focus-visible { outline: 2px solid #175cd3; outline-offset: -2px; border-radius: 14px; }
.summary-text { display: grid; gap: 8px; flex: 1; min-width: 0; }
.head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; }
.title { color: #101828; font-size: 1.02rem; }
.date { color: #475467; font-size: 0.88rem; }

.stats { display: flex; flex-wrap: wrap; gap: 6px; }
.stats span {
  padding: 3px 10px; background: #fff; border: 1px solid #d1e9ff; border-radius: 999px;
  color: #175cd3; font-size: 0.82rem; font-weight: 600;
}

.toggle {
  display: inline-flex; flex-shrink: 0; align-items: center; gap: 2px; padding: 5px 8px 5px 10px;
  background: #fff; border: 1px solid #d1e9ff; border-radius: 999px; color: #175cd3; font-size: 0.82rem; font-weight: 600;
}
.toggle svg { transition: transform 0.2s ease; }
.open .toggle svg { transform: rotate(180deg); }

/* 높이를 몰라도 부드럽게 열리도록 grid 행 높이를 0fr → 1fr로 */
.detail { display: grid; grid-template-rows: 0fr; transition: grid-template-rows 0.2s ease; }
.open .detail { grid-template-rows: 1fr; }
.detail-inner { min-height: 0; overflow: hidden; }
.detail-inner > .exercises { margin: 0 16px 16px; }
@media (prefers-reduced-motion: reduce) {
  .detail, .toggle svg { transition: none; }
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
