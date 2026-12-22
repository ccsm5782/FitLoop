<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { getExercise } from '@/api/exercises'
import ExerciseImage from '@/components/ExerciseImage.vue'
import { EQUIPMENT, MUSCLES, errorMessage, exerciseName } from '@/utils/labels'

// free-exercise-db 값의 한글 이름. 설명은 처음 보는 사람도 알 수 있게 짧게 붙인다
const LEVELS = { beginner: { label: '초급', step: 1 }, intermediate: { label: '중급', step: 2 }, expert: { label: '고급', step: 3 } }
const CATEGORIES = {
  strength: '근력', stretching: '스트레칭', plyometrics: '플라이오메트릭', powerlifting: '파워리프팅',
  cardio: '유산소', 'olympic weightlifting': '역도', strongman: '스트롱맨',
}
const MECHANICS = { compound: ['복합 운동', '여러 관절을 함께 써요'], isolation: ['고립 운동', '한 부위에 집중해요'] }
const FORCES = { push: ['밀기', '몸에서 밀어내는 힘'], pull: ['당기기', '몸 쪽으로 당기는 힘'], static: ['버티기', '자세를 유지하는 힘'] }
const STEPS = ['시작 자세', '끝 자세']

const route = useRoute()
const exercise = ref(null)
const error = ref('')
const images = computed(() => exercise.value?.image_urls.slice(0, 2) ?? [])
const muscleNames = (muscles = []) => muscles.map((muscle) => MUSCLES[muscle] ?? muscle)
const level = computed(() => LEVELS[exercise.value?.level] ?? null)
// 아래 칸: [이름, 값, 설명]
const facts = computed(() => {
  const item = exercise.value
  const mechanic = MECHANICS[item.mechanic]
  const force = FORCES[item.force]
  return [
    ['기구', EQUIPMENT[item.equipment] ?? item.equipment ?? '-', ''],
    ['종류', CATEGORIES[item.category] ?? item.category ?? '-', ''],
    ['동작 방식', mechanic?.[0] ?? '-', mechanic?.[1] ?? ''],
    ['힘 방향', force?.[0] ?? '-', force?.[1] ?? ''],
  ]
})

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
    <RouterLink to="/exercises" class="back">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6" /></svg>운동 목록
    </RouterLink>

    <template v-if="exercise">
      <header class="head">
        <h1>{{ exerciseName(exercise) }}</h1>
        <p v-if="exercise.name_ko" class="name-en">{{ exercise.name_en }}</p>
      </header>

      <section class="images" aria-label="자세 사진">
        <figure v-for="(src, index) in images" :key="src">
          <ExerciseImage :src="src" :alt="`${exerciseName(exercise)} ${STEPS[index]}`" ratio="3 / 2" />
          <figcaption>{{ STEPS[index] }}</figcaption>
        </figure>
        <!-- 사진이 없는 운동도 자리를 비워 두지 않는다 (명세서 Must 4) -->
        <figure v-if="!images.length" class="wide"><ExerciseImage ratio="3 / 1" /></figure>
      </section>

      <section class="info" aria-label="운동 정보">
        <dl class="muscles">
          <div class="group">
            <dt>주동근 <span class="sub">가장 많이 쓰는 근육</span></dt>
            <dd class="tags">
              <span v-for="name in muscleNames(exercise.primary_muscles)" :key="name" class="tag muscle">{{ name }}</span>
              <span v-if="!exercise.primary_muscles?.length" class="none">-</span>
            </dd>
          </div>
          <div class="group">
            <dt>보조근 <span class="sub">함께 쓰는 근육</span></dt>
            <dd class="tags">
              <span v-for="name in muscleNames(exercise.secondary_muscles)" :key="name" class="tag">{{ name }}</span>
              <span v-if="!exercise.secondary_muscles?.length" class="none">없음</span>
            </dd>
          </div>
        </dl>
        <dl class="facts">
          <div class="fact">
            <dt>난이도</dt>
            <dd>
              <!-- 초급 1칸, 중급 2칸, 고급 3칸 -->
              <span v-if="level" class="meter" aria-hidden="true"><i v-for="n in 3" :key="n" :class="{ on: n <= level.step }" /></span>
              {{ level?.label ?? exercise.level ?? '-' }}
            </dd>
          </div>
          <div v-for="[label, value, note] in facts" :key="label" class="fact">
            <dt>{{ label }}</dt>
            <dd>{{ value }}<small v-if="note">{{ note }}</small></dd>
          </div>
        </dl>
      </section>

      <p class="notice" role="note">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 8v5M12 16.5v.01" /></svg>
        사진은 동작을 이해하기 위한 참고 자료예요. 통증이나 이상한 느낌이 들면 바로 운동을 멈추세요.
      </p>

      <section v-if="exercise.instructions?.length" class="panel instructions">
        <h2>동작 설명</h2>
        <p class="source">운동 데이터(free-exercise-db)에 있는 영어 원문 그대로예요.</p>
        <ol>
          <li v-for="(text, index) in exercise.instructions" :key="text">
            <span class="num" aria-hidden="true">{{ index + 1 }}</span><p lang="en">{{ text }}</p>
          </li>
        </ol>
      </section>
    </template>
    <p v-else-if="error" class="state error" role="alert">{{ error }}</p>
    <p v-else class="state">불러오는 중...</p>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { word-break: keep-all; }
.back {
  display: inline-flex; align-items: center; gap: 2px; margin-bottom: 14px; padding: 6px 12px 6px 6px;
  border: 1px solid #e4e7ec; border-radius: 999px; background: #fff; color: #475467; font-size: 0.9rem; font-weight: 600; text-decoration: none;
}
.back:hover { border-color: #d0d5dd; color: #101828; }
.back:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }
.back svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }

.head { margin-bottom: 16px; }
h1 { margin: 0; }
.name-en { margin: 4px 0 0; color: #667085; }

.images { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-bottom: 16px; }
figure { display: grid; gap: 8px; margin: 0; padding: 8px 8px 10px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
figure.wide { grid-column: 1 / -1; padding: 8px; }
figcaption { padding: 2px 0; color: #101828; font-size: 1.02rem; font-weight: 700; text-align: center; }

/* 위: 주동근 | 보조근, 아래: 난이도 | 기구 | 종류 | 동작 방식 | 힘 방향 */
.info { margin-bottom: 12px; overflow: hidden; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
.muscles { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); margin: 0; }
.group { display: grid; gap: 10px; align-content: start; padding: 18px 20px; }
.group + .group { border-left: 1px solid #f2f4f7; }
.group dt { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 8px; color: #101828; font-weight: 700; }
.sub { color: #667085; font-size: 0.8rem; font-weight: 400; }
.tags { display: flex; flex-wrap: wrap; gap: 6px; margin: 0; }
.tag { padding: 4px 10px; border-radius: 8px; background: #f2f4f7; color: #344054; font-size: 0.9rem; font-weight: 600; }
.tag.muscle { background: #eff6ff; color: #175cd3; }
.none { color: #667085; }

.facts { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); margin: 0; background: #f9fafb; border-top: 1px solid #eaecf0; }
.fact { display: grid; gap: 4px; align-content: start; padding: 14px 16px; }
.fact + .fact { border-left: 1px solid #eaecf0; }
.fact dt { color: #667085; font-size: 0.82rem; }
.fact dd { display: grid; gap: 2px; margin: 0; color: #101828; font-weight: 700; }
.fact dd:has(.meter) { display: flex; align-items: center; gap: 8px; }
.fact small { color: #667085; font-size: 0.78rem; font-weight: 400; line-height: 1.4; }
.meter { display: inline-flex; align-items: flex-end; gap: 2px; height: 14px; }
.meter i { width: 5px; border-radius: 2px; background: #d0d5dd; }
.meter i:nth-child(1) { height: 6px; }
.meter i:nth-child(2) { height: 10px; }
.meter i:nth-child(3) { height: 14px; }
.meter i.on { background: #175cd3; }

.notice { display: flex; align-items: flex-start; gap: 8px; margin: 0 0 16px; padding: 12px 14px; background: #fffaeb; border: 1px solid #fedf89; border-radius: 12px; color: #93370d; font-size: 0.9rem; line-height: 1.55; }
.notice svg { flex: none; width: 18px; height: 18px; margin-top: 1px; fill: none; stroke: #b54708; stroke-width: 2; stroke-linecap: round; }

.panel { padding: 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
.instructions h2 { color: #101828; font-size: 1.1rem; }
.source { margin: 4px 0 14px; color: #667085; font-size: 0.85rem; }
/* 단계 번호는 본문과 같은 크기의 파란 숫자로, 단계 사이는 얇은 선으로 나눈다 */
ol { margin: 0; padding: 0; list-style: none; }
li { display: grid; grid-template-columns: 24px minmax(0, 1fr); align-items: baseline; gap: 8px; padding: 12px 0; border-top: 1px solid #f2f4f7; }
li:first-child { padding-top: 0; border-top: 0; }
li:last-child { padding-bottom: 0; }
.num { color: #175cd3; font-weight: 700; font-variant-numeric: tabular-nums; }
li p { margin: 0; color: #344054; line-height: 1.65; word-break: normal; }

.state { margin: 0; padding: 40px 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; color: #667085; text-align: center; }
.state.error { color: #b42318; }

@media (max-width: 760px) {
  .facts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .fact + .fact { border-left: 0; }
  .fact:nth-child(even) { border-left: 1px solid #eaecf0; }
  .fact:nth-child(n + 3) { border-top: 1px solid #eaecf0; }
  .fact:last-child:nth-child(odd) { grid-column: 1 / -1; }
}
@media (max-width: 560px) {
  .muscles { grid-template-columns: minmax(0, 1fr); }
  .group + .group { border-left: 0; border-top: 1px solid #f2f4f7; }
}
@media (max-width: 480px) {
  .images { grid-template-columns: minmax(0, 1fr); }
  .panel { padding: 16px; }
}
</style>
