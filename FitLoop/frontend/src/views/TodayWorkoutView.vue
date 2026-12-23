<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { moveToToday } from '@/api/replacements'
import { getCurrentPlan, getTodayWorkout, startWorkout } from '@/api/workouts'
import ExerciseImageGallery from '@/components/workout/ExerciseImageGallery.vue'
import { EQUIPMENT, MUSCLES, dateLabel, errorMessage, exerciseName, todayText } from '@/utils/labels'
import { MAX_SHIFT_DAYS, daysBetween } from '@/utils/schedule'

const router = useRouter()
const day = ref(null)
const plan = ref(null)
const workedToday = ref(false) // 쉬는 날에 놓친 운동을 이미 했는지
const loading = ref(true)
const starting = ref(false)
const moving = ref(false)
const movedFrom = ref(null) // 다른 날 운동을 오늘로 당겼으면 원래 날짜
const error = ref('')
const today = todayText()

const nextDay = computed(() =>
  plan.value?.weeks.flatMap((week) => week.days).find((item) => item.scheduled_date > today),
)
// 쉬는 날에는 이번 주의 다음 운동을 2일 안에서 오늘로 당겨서 할 수 있다 (서버도 같은 조건을 확인한다)
const weekOf = (text) => Math.floor(daysBetween(plan.value.start_date, text) / 7) + 1
const canPull = computed(() =>
  Boolean(nextDay.value) && nextDay.value.status === 'PLANNED' && !workedToday.value
  && weekOf(nextDay.value.scheduled_date) === weekOf(today) && daysBetween(today, nextDay.value.scheduled_date) <= MAX_SHIFT_DAYS,
)
const totalSets = computed(() => day.value?.exercises.reduce((sum, item) => sum + item.target_sets, 0) ?? 0)

// 플랭크처럼 버티는 운동은 횟수 대신 초
function reps(item) {
  const { target_reps_min: min, target_reps_max: max } = item
  return `${min === max ? min : `${min}~${max}`}${item.is_hold ? '초' : '회'}`
}
// 120초 → 2분, 90초 → 1분 30초
function restText(seconds) {
  if (seconds < 60) return `${seconds}초`
  const minutes = Math.floor(seconds / 60)
  return seconds % 60 ? `${minutes}분 ${seconds % 60}초` : `${minutes}분`
}
function tags(exercise) {
  const muscles = exercise.primary_muscles.map((muscle) => MUSCLES[muscle] ?? muscle)
  const equipment = exercise.equipment ? EQUIPMENT[exercise.equipment] ?? exercise.equipment : null
  return equipment ? [...muscles, equipment] : muscles
}

async function load() {
  loading.value = true; error.value = ''
  try {
    const { data } = await getTodayWorkout()
    day.value = data.workout_day
    workedToday.value = data.worked_today
    // 쉬는 날인지, 플랜이 아예 없는지 구분한다
    if (!day.value) plan.value = (await getCurrentPlan()).data
  } catch (e) {
    if (e.response?.status !== 404) error.value = errorMessage(e, '오늘의 운동을 불러오지 못했습니다.')
  } finally { loading.value = false }
}

async function start() {
  starting.value = true; error.value = ''
  try { await router.push(`/workout/sessions/${(await startWorkout(day.value.id)).data.id}`) }
  catch (e) { error.value = errorMessage(e, '운동을 시작하지 못했습니다.') }
  finally { starting.value = false }
}
async function pull() {
  const next = nextDay.value
  const when = dateLabel(next.scheduled_date)
  if (!confirm(`${when} ${next.title} 운동을 오늘로 옮길까요? ${when}은 쉬는 날이 돼요.`)) return
  moving.value = true; error.value = ''
  try {
    const { data } = await moveToToday(next.id)
    day.value = data.workout_day
    movedFrom.value = data.moved_from
  } catch (e) { error.value = errorMessage(e, '운동을 오늘로 옮기지 못했습니다.') }
  finally { moving.value = false }
}
onMounted(load)
</script>

<template>
  <main>
    <h1>오늘의 운동</h1>
    <p v-if="loading">불러오는 중...</p>
    <section v-if="error" class="card">
      <p class="error" role="alert">{{ error }}</p>
      <button type="button" @click="load">다시 시도</button>
    </section>
    <template v-if="!loading && day">
      <p v-if="movedFrom" class="moved" role="status">{{ dateLabel(movedFrom) }} 운동을 오늘로 옮겼어요. 그날은 쉬는 날이 돼요.</p>
      <section class="today">
        <div class="today-head">
          <div>
            <p class="when">{{ dateLabel(day.scheduled_date) }} <span class="badge week">{{ day.week_number }}주차</span></p>
            <h2>{{ day.title }}</h2>
          </div>
          <RouterLink v-if="day.status === 'COMPLETED'" class="button start" :to="`/workout/sessions/${day.session_id}`">기록 보기</RouterLink>
          <button v-else class="primary start" type="button" :disabled="starting" @click="start">
            {{ starting ? '준비 중...' : day.status === 'IN_PROGRESS' ? '이어서 하기' : '운동 시작' }}
          </button>
        </div>
        <dl class="stats">
          <div><dt>종목</dt><dd>{{ day.exercises.length }}<span>개</span></dd></div>
          <div><dt>전체 세트</dt><dd>{{ totalSets }}<span>세트</span></dd></div>
          <div><dt>예상 시간</dt><dd>{{ day.estimated_minutes }}<span>분</span></dd></div>
        </dl>
        <p v-if="day.status === 'COMPLETED'" class="done">✓ 오늘 운동을 마쳤어요.</p>
      </section>

      <!-- 순서대로 하는 운동이라 번호와 이어진 선으로 흐름을 보여 준다 -->
      <ol class="steps">
        <li v-for="item in day.exercises" :key="item.id" class="step" :class="{ optional: !item.is_required }">
          <span class="marker" aria-hidden="true">{{ item.order }}</span>
          <article class="exercise">
            <ExerciseImageGallery :key="item.exercise.id" :exercise="item.exercise" />
            <div class="info">
              <h3>{{ exerciseName(item.exercise) }} <span v-if="!item.is_required" class="badge">선택</span></h3>
              <ul class="tags" aria-label="주로 쓰는 근육과 기구">
                <li v-for="tag in tags(item.exercise)" :key="tag">{{ tag }}</li>
              </ul>
              <p class="target">
                <strong>{{ item.target_sets }}세트 × {{ reps(item) }}</strong>
                <span v-if="item.target_weight" class="weight">{{ item.target_weight }}kg</span>
              </p>
              <p class="rest">세트 사이 휴식 {{ restText(item.rest_seconds) }}</p>
              <p v-if="item.notes" class="note">{{ item.notes }}</p>
              <RouterLink class="guide" :to="`/exercises/${item.exercise.id}`">
                <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 5.5C8.6 4.4 6.6 4 3.5 4v11c3.1 0 5.1.4 6.5 1.5 1.4-1.1 3.4-1.5 6.5-1.5V4c-3.1 0-5.1.4-6.5 1.5Zm0 0v11" /></svg>
                자세 설명 보기
              </RouterLink>
            </div>
          </article>
        </li>
      </ol>
      <p class="notice">사진은 운동 동작을 이해하기 위한 참고 자료입니다. 통증이나 이상 증상이 느껴지면 즉시 운동을 중단하세요.</p>
    </template>
    <section v-else-if="!loading && !error" class="card empty">
      <template v-if="plan">
        <h2>오늘은 쉬는 날이에요</h2>
        <p v-if="nextDay" class="muted">다음 운동은 {{ dateLabel(nextDay.scheduled_date) }} {{ nextDay.title }}입니다.</p>
        <p v-else class="muted">예정된 운동이 더 없습니다. 새 플랜을 만들어 보세요.</p>
        <p v-if="canPull" class="pull-note">컨디션이 좋으면 이 운동을 오늘 미리 할 수 있어요. 오늘로 옮기면 {{ dateLabel(nextDay.scheduled_date) }}은 쉬는 날이 돼요.</p>
        <div class="rest-actions">
          <button v-if="canPull" class="primary" type="button" :disabled="moving" @click="pull">{{ moving ? '옮기는 중...' : '오늘 하기' }}</button>
          <RouterLink class="button" to="/plans">플랜 보기</RouterLink>
        </div>
      </template>
      <template v-else>
        <h2>아직 플랜이 없어요</h2>
        <p class="muted">프로필에 맞춰 AI가 4주 루틴을 짜 드려요.</p>
        <RouterLink class="button primary" to="/plans">4주 플랜 만들러 가기</RouterLink>
      </template>
    </section>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
/* 운동 카드가 사진과 설명에 꼭 맞도록 다른 화면(900px)보다 조금 좁게 쓴다 */
main { max-width: 870px; }
h1 { margin-bottom: 20px; }

/* 오늘 운동 요약: 날짜 → 제목·버튼 → 숫자 세 칸 */
.today {
  display: grid; gap: 20px; margin-bottom: 28px; padding: 22px 24px 24px;
  background: #f5f9ff; border: 1px solid #d1e9ff; border-radius: 16px;
}
.today-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 16px; }
.when { display: flex; align-items: center; gap: 8px; margin: 0 0 8px; color: #344054; font-size: 1rem; font-weight: 500; }
.week { background: #d1e9ff; color: #175cd3; font-size: 0.85rem; font-weight: 700; }
.today h2 { font-size: 1.9rem; line-height: 1.2; color: #101828; }
.start { min-width: 168px; padding: 14px 28px; font-size: 1.05rem; font-weight: 700; text-align: center; border-radius: 12px; }
.stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 0; background: #fff; border: 1px solid #d1e9ff; border-radius: 12px; }
.stats div { display: grid; gap: 4px; padding: 14px 20px; }
.stats div + div { border-left: 1px solid #e4e7ec; }
.stats dt { color: #475467; font-size: 0.9rem; font-weight: 500; }
.stats dd { margin: 0; color: #101828; font-size: 1.5rem; font-weight: 700; line-height: 1.2; }
.stats dd span { margin-left: 3px; color: #475467; font-size: 0.95rem; font-weight: 600; }
.done { margin: 0; color: #067647; font-weight: 600; }

/* 운동 순서 */
.steps { display: grid; gap: 16px; margin: 0; padding: 0; list-style: none; }
.step { position: relative; display: grid; grid-template-columns: 36px minmax(0, 1fr); gap: 14px; }
/* 다음 번호까지 잇는 선 */
.step:not(:last-child)::before {
  content: ''; position: absolute; left: 17px; top: 52px; bottom: -32px; width: 2px; background: #d1e9ff;
}
.marker {
  position: relative; z-index: 1; align-self: start; display: grid; place-items: center;
  width: 36px; height: 36px; margin-top: 16px; border-radius: 50%;
  background: #175cd3; color: #fff; font-weight: 700;
}
.optional .marker { background: #fff; color: #175cd3; border: 2px dashed #84adff; }

.exercise {
  display: grid; grid-template-columns: minmax(0, 1fr) 170px; gap: 78px; align-items: center;
  padding: 16px; background: #fff; border: 1px solid #e4e7ec; border-radius: 14px;
}
.info { display: grid; gap: 10px; }
.info h3 { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 1.2rem; color: #101828; }
.info p { margin: 0; }
.tags { display: flex; flex-wrap: wrap; gap: 6px; margin: 0; padding: 0; list-style: none; }
.tags li { padding: 3px 10px; border-radius: 999px; background: #f2f4f7; color: #344054; font-size: 0.8rem; }
.target { display: flex; flex-wrap: wrap; align-items: baseline; gap: 8px; }
.target strong { font-size: 1.15rem; color: #101828; }
.weight { padding: 2px 8px; border-radius: 6px; background: #f2f4f7; color: #344054; font-size: 0.85rem; font-weight: 600; }
.rest { color: #667085; font-size: 0.9rem; }
.note { padding-left: 10px; border-left: 3px solid #d0d5dd; color: #475467; font-size: 0.9rem; }
.guide {
  justify-self: start; display: inline-flex; align-items: center; gap: 6px; margin-top: 2px; padding: 8px 14px;
  background: #eff6ff; border: 1px solid #b2ddff; border-radius: 8px;
  color: #175cd3; font-size: 0.9rem; font-weight: 600; text-decoration: none;
}
.guide:hover { background: #d1e9ff; }
.guide:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }
.guide svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linejoin: round; }

.notice { margin-top: 24px; }
.empty { display: grid; gap: 10px; justify-items: start; padding: 24px; }
.empty p { margin: 0; }
/* 쉬는 날에 다음 운동을 오늘로 당기기 */
.pull-note, .moved { padding: 10px 14px; background: #f5f9ff; border: 1px solid #d1e9ff; border-radius: 10px; color: #344054; font-size: 0.92rem; }
.moved { margin: 0 0 16px; color: #175cd3; font-weight: 600; }
.rest-actions { display: flex; flex-wrap: wrap; gap: 8px; }

@media (max-width: 760px) {
  .exercise { grid-template-columns: 1fr; gap: 14px; }
}
@media (max-width: 480px) {
  .step { grid-template-columns: 28px minmax(0, 1fr); gap: 8px; }
  .marker { width: 28px; height: 28px; font-size: 0.9rem; }
  .step:not(:last-child)::before { left: 13px; top: 44px; }
  .today { padding: 18px 16px; }
  .today h2 { font-size: 1.6rem; }
  .start { width: 100%; }
  .stats div { padding: 12px; }
  .stats dd { font-size: 1.3rem; }
}
</style>
