<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { adjustNextWeek, generatePlan, getCurrentPlan, startWorkout } from '@/api/workouts'
import { dateLabel, dayStatus, errorMessage, exerciseName, targetText, todayText } from '@/utils/labels'
import { MAX_SHIFT_DAYS, addDays } from '@/utils/schedule'

const router = useRouter()
const plan = ref(null)
const loading = ref(true)
const loadFailed = ref(false)
const generating = ref(false)
const confirming = ref(false)
const error = ref('')
const currentWeek = ref(1)
const selectedWeek = ref(1)
const adjusting = ref(false)
const adjustError = ref('')
// 놓친 운동을 시작하는 중인 날과, 시작하지 못한 날의 안내 (김유민)
const startingId = ref(null)
const startError = ref({ id: null, text: '' })
const today = todayText()

const week = computed(() => plan.value?.weeks.find((item) => item.week_number === selectedWeek.value))
// 이번 주에 완료한 운동이 있으면 그 기록으로 다음 주를 한 번 조정할 수 있다
const canAdjust = computed(() => {
  const next = plan.value.weeks.find((item) => item.week_number === currentWeek.value + 1)
  const thisWeek = plan.value.weeks.find((item) => item.week_number === currentWeek.value)
  return Boolean(next) && !next.adjustment_reason && thisWeek.days.some((day) => day.status === 'COMPLETED')
})
const needsProfile = computed(() => error.value.includes('프로필'))

// 위쪽 요약: 완료한 운동 수와 남은 날
const allDays = computed(() => plan.value?.weeks.flatMap((item) => item.days) ?? [])
const doneCount = computed(() => allDays.value.filter((day) => day.status === 'COMPLETED').length)
const donePercent = computed(() => (allDays.value.length ? Math.round((doneCount.value / allDays.value.length) * 100) : 0))
const daysLeft = computed(() => Math.max(Math.round((new Date(plan.value.end_date) - new Date(today)) / 86400000) + 1, 0))
const weekDone = (item) => item.days.filter((day) => day.status === 'COMPLETED').length

// 상태 글자(dayStatus)와 같은 기준으로 색을 고른다
const TONES = { COMPLETED: 'done', IN_PROGRESS: 'progress', SKIPPED: 'skip' }
function tone(day) {
  if (TONES[day.status]) return TONES[day.status]
  if (day.scheduled_date === today) return 'today'
  return day.scheduled_date < today ? 'missed' : 'planned'
}

// 날짜 칸: "12월", "22", "화"
const dateParts = (text) => ({
  month: `${Number(text.slice(5, 7))}월`,
  day: Number(text.slice(8, 10)),
  weekday: new Date(`${text}T00:00:00`).toLocaleDateString('ko-KR', { weekday: 'short' }),
})
// 무게는 따로 보여 주므로 세트와 횟수만
const setsText = (item) => targetText({ ...item, target_weight: null })

function show(data) {
  plan.value = data
  const days = Math.floor((new Date(today) - new Date(data.start_date)) / 86400000)
  currentWeek.value = Math.min(Math.max(Math.floor(days / 7) + 1, 1), 4)
  selectedWeek.value = currentWeek.value
}

async function load() {
  loading.value = true; error.value = ''; loadFailed.value = false
  try { show((await getCurrentPlan()).data) }
  catch (e) {
    // 404는 아직 플랜이 없다는 뜻이라 오류로 보여주지 않는다
    if (e.response?.status !== 404) {
      loadFailed.value = true
      error.value = errorMessage(e, '플랜을 불러오지 못했습니다.')
    }
  } finally { loading.value = false }
}

async function generate() {
  confirming.value = false; generating.value = true; error.value = ''
  try { show((await generatePlan()).data) }
  catch (e) { error.value = errorMessage(e, '플랜을 만들지 못했습니다. 잠시 후 다시 시도해 주세요.') }
  finally { generating.value = false }
}

async function adjust() {
  adjusting.value = true; adjustError.value = ''
  try {
    show((await adjustNextWeek(plan.value.id)).data)
    selectedWeek.value = currentWeek.value + 1
  } catch (e) { adjustError.value = errorMessage(e, '다음 주를 조정하지 못했습니다. 잠시 후 다시 시도해 주세요.') }
  finally { adjusting.value = false }
}

// 놓친 운동을 할 수 있는 가장 가까운 날: 계획한 날부터 2일 안의 쉬는 날. 없으면 null (김유민)
const plannedDates = computed(() => new Set(allDays.value.map((day) => day.scheduled_date)))
function makeUpDate(day) {
  for (let n = 1; n <= MAX_SHIFT_DAYS; n += 1) {
    const date = addDays(day.scheduled_date, n)
    if (date >= today && !plannedDates.value.has(date)) return date
  }
  return null
}
async function startMissed(day) {
  startingId.value = day.id; startError.value = { id: null, text: '' }
  try { await router.push(`/workout/sessions/${(await startWorkout(day.id)).data.id}`) }
  catch (e) { startError.value = { id: day.id, text: errorMessage(e, '운동을 시작하지 못했습니다.') } }
  finally { startingId.value = null }
}
onMounted(load)
</script>

<template>
  <main>
    <h1>4주 운동 플랜</h1>

    <p v-if="loading" class="state">플랜을 불러오는 중이에요...</p>

    <section v-else-if="generating" class="state working" role="status">
      <span class="spinner" aria-hidden="true"></span>
      <h2>AI가 4주 루틴을 짜고 있어요</h2>
      <p>프로필에 맞는 운동을 고르는 중이에요. 1분 정도 걸릴 수 있으니 화면을 닫지 마세요.</p>
    </section>

    <template v-else>
      <section v-if="error" class="state error">
        <p role="alert">{{ error }}</p>
        <RouterLink v-if="needsProfile" class="btn primary" to="/onboarding">프로필 작성하기</RouterLink>
        <button v-else class="btn" type="button" @click="loadFailed ? load() : generate()">다시 시도</button>
      </section>

      <section v-if="!plan && !error" class="state empty">
        <h2>아직 플랜이 없어요</h2>
        <p>프로필의 목표, 수준, 운동 요일, 통증 부위를 보고 AI가 4주 루틴을 짜 드려요.</p>
        <button class="btn primary" type="button" @click="generate">AI로 4주 플랜 만들기</button>
      </section>

      <template v-if="plan">
        <!-- 플랜 요약 -->
        <section class="overview">
          <div class="overview-head">
            <div>
              <p class="period">{{ dateLabel(plan.start_date) }} ~ {{ dateLabel(plan.end_date) }}</p>
              <h2>{{ plan.title }}</h2>
            </div>
            <div class="actions">
              <button v-if="!confirming" class="btn" type="button" @click="confirming = true">새로 만들기</button>
              <RouterLink class="btn primary" to="/workout/today">오늘의 운동</RouterLink>
            </div>
          </div>

          <div v-if="confirming" class="confirm" role="group" aria-label="새 플랜 만들기 확인">
            <p>새 플랜을 만들면 지금 플랜은 보관되고 오늘부터 다시 시작해요. 운동 기록은 그대로 남아요.</p>
            <div class="confirm-actions">
              <button class="btn" type="button" @click="confirming = false">취소</button>
              <button class="btn primary" type="button" @click="generate">새 플랜 만들기</button>
            </div>
          </div>

          <dl class="stats">
            <div>
              <dt>이번 주</dt>
              <dd>{{ currentWeek }}<span>주차</span><small>/ 4주</small></dd>
            </div>
            <div>
              <dt>완료한 운동</dt>
              <dd>{{ doneCount }}<small>/ {{ allDays.length }}회</small></dd>
              <span class="bar" aria-hidden="true"><span :style="{ width: `${donePercent}%` }"></span></span>
            </div>
            <div>
              <dt>남은 기간</dt>
              <dd v-if="daysLeft">{{ daysLeft }}<span>일</span></dd>
              <dd v-else>끝<small>새 플랜을 만들어 보세요</small></dd>
            </div>
          </dl>
        </section>

        <!-- 다음 주 조정 -->
        <section v-if="canAdjust" class="adjust">
          <div class="adjust-text">
            <h2>이번 주 기록으로 {{ currentWeek + 1 }}주차 조정하기</h2>
            <p>완료율, 강도(RPE), 만족도, 통증을 보고 AI가 {{ currentWeek + 1 }}주차를 다시 짜요. 한 번만 할 수 있으니 이번 주 운동을 다 하고 눌러 주세요.</p>
            <p v-if="adjustError" class="adjust-error" role="alert">{{ adjustError }}</p>
          </div>
          <button class="btn primary" type="button" :disabled="adjusting" @click="adjust">
            {{ adjusting ? 'AI가 조정하는 중...' : `${currentWeek + 1}주차 조정하기` }}
          </button>
        </section>

        <!-- 주차 고르기 -->
        <div class="weeks" role="group" aria-label="주차 선택">
          <button
            v-for="item in plan.weeks" :key="item.id" type="button" class="week"
            :class="{ on: item.week_number === selectedWeek }" :aria-pressed="item.week_number === selectedWeek"
            @click="selectedWeek = item.week_number"
          >
            <span class="week-name">
              {{ item.week_number }}주차
              <span v-if="item.week_number === currentWeek" class="this-week">이번 주</span>
            </span>
            <span class="week-focus">{{ item.focus }}</span>
            <span class="week-progress">
              <span class="dots" aria-hidden="true">
                <span v-for="day in item.days" :key="day.id" class="dot" :class="tone(day)"></span>
              </span>
              {{ weekDone(item) }}/{{ item.days.length }} 완료
            </span>
          </button>
        </div>

        <div class="week-head">
          <h2>{{ week.week_number }}주차 <span>{{ week.focus }}</span></h2>
        </div>
        <p v-if="week.adjustment_reason" class="reason">
          <strong>AI가 조정한 이유</strong>
          {{ week.adjustment_reason }}
        </p>

        <!-- 날짜별 운동 -->
        <ol class="days">
          <li v-for="day in week.days" :key="day.id" class="day" :class="tone(day)">
            <div class="date" :aria-label="dateLabel(day.scheduled_date)">
              <span class="date-month">{{ dateParts(day.scheduled_date).month }}</span>
              <span class="date-day">{{ dateParts(day.scheduled_date).day }}</span>
              <span class="date-weekday">{{ dateParts(day.scheduled_date).weekday }}</span>
            </div>
            <div class="day-body">
              <div class="day-head">
                <div>
                  <h3>{{ day.title }}</h3>
                  <p class="day-meta">운동 {{ day.exercises.length }}개 · 예상 {{ day.estimated_minutes }}분</p>
                </div>
                <span class="status" :class="tone(day)">{{ dayStatus(day) }}</span>
              </div>
              <ul class="exercises">
                <li v-for="item in day.exercises" :key="item.id">
                  <span class="exercise-name">
                    <RouterLink :to="`/exercises/${item.exercise.id}`">{{ exerciseName(item.exercise) }}</RouterLink>
                    <span v-if="!item.is_required" class="optional">선택</span>
                  </span>
                  <span class="target">
                    {{ setsText(item) }}
                    <span v-if="item.target_weight" class="weight">{{ item.target_weight }}kg</span>
                  </span>
                </li>
              </ul>
              <div v-if="day.session_id" class="day-foot">
                <RouterLink class="btn small" :class="{ primary: day.status !== 'COMPLETED' }" :to="`/workout/sessions/${day.session_id}`">
                  {{ day.status === 'COMPLETED' ? '운동 기록 보기' : '이어서 하기' }}
                </RouterLink>
              </div>
              <div v-else-if="tone(day) === 'missed' && makeUpDate(day)" class="day-foot">
                <p v-if="startError.id === day.id" class="start-error" role="alert">{{ startError.text }}</p>
                <p v-if="makeUpDate(day) !== today" class="make-up">{{ dateLabel(makeUpDate(day)) }} 쉬는 날에 할 수 있어요.</p>
                <button v-else class="btn small" type="button" :disabled="startingId !== null" @click="startMissed(day)">
                  {{ startingId === day.id ? '준비 중...' : '지금 하기' }}
                </button>
              </div>
            </div>
          </li>
        </ol>
      </template>
    </template>

    <p class="notice" role="note">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 8v5M12 16.5v.01" /></svg>
      FitLoop의 운동 추천은 일반적인 정보예요. 의료적 진단이나 처방을 대신하지 않아요. 통증, 어지럼증 같은 이상 증상이 있으면 바로 운동을 멈추고 의료 전문가와 상담하세요.
    </p>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { word-break: keep-all; }
h1 { margin-bottom: 20px; }

.btn {
  display: inline-flex; align-items: center; justify-content: center; min-width: 88px; height: 44px; padding: 0 18px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; color: #344054; font: inherit; font-weight: 600; text-decoration: none; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn.small { min-width: 0; height: 36px; padding: 0 14px; font-size: 0.9rem; }
.btn:focus-visible, .week:focus-visible, .exercise-name a:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

/* 불러오기·만드는 중·오류·플랜 없음 */
.state {
  display: grid; justify-items: center; gap: 10px; margin: 0 0 16px; padding: 40px 20px;
  background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; color: #667085; text-align: center;
}
.state h2 { color: #101828; font-size: 1.2rem; }
.state p { margin: 0; }
.state.error { color: #b42318; }
.state.empty .btn { margin-top: 6px; }
.working { background: #f5f9ff; border-color: #d1e9ff; }
.spinner { width: 28px; height: 28px; border: 3px solid #d1e9ff; border-top-color: #175cd3; border-radius: 50%; animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .spinner { animation: none; } }

/* 플랜 요약 */
.overview {
  display: grid; gap: 20px; margin-bottom: 16px; padding: 22px 24px 24px;
  background: #f5f9ff; border: 1px solid #d1e9ff; border-radius: 16px;
}
.overview-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 16px; }
.period { margin: 0 0 8px; color: #344054; font-weight: 500; }
.overview h2 { color: #101828; font-size: 1.7rem; line-height: 1.25; }
.actions { display: flex; gap: 8px; }
.confirm {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; padding: 14px 16px;
  background: #fffaeb; border: 1px solid #fedf89; border-radius: 12px; color: #93370d;
}
.confirm p { flex: 1 1 320px; margin: 0; line-height: 1.55; }
.confirm-actions { display: flex; gap: 8px; }
.stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 0; background: #fff; border: 1px solid #d1e9ff; border-radius: 12px; }
.stats > div { display: grid; align-content: start; gap: 4px; padding: 14px 20px; }
.stats > div + div { border-left: 1px solid #e4e7ec; }
.stats dt { color: #475467; font-size: 0.9rem; font-weight: 500; }
.stats dd { display: flex; flex-wrap: wrap; align-items: baseline; margin: 0; color: #101828; font-size: 1.5rem; font-weight: 700; line-height: 1.2; }
.stats dd span { margin-left: 3px; color: #475467; font-size: 0.95rem; font-weight: 600; }
.stats dd small { margin-left: 5px; color: #667085; font-size: 0.9rem; font-weight: 500; }
.bar { display: block; height: 6px; margin-top: 6px; background: #e4e7ec; border-radius: 999px; overflow: hidden; }
.bar span { display: block; height: 100%; background: #175cd3; border-radius: 999px; }

/* 다음 주 조정 */
.adjust {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; margin-bottom: 16px; padding: 18px 20px;
  background: #fff; border: 1px solid #e4e7ec; border-left: 4px solid #175cd3; border-radius: 16px;
}
.adjust-text { flex: 1 1 360px; display: grid; gap: 6px; }
.adjust h2 { color: #101828; font-size: 1.05rem; }
.adjust p { margin: 0; color: #475467; font-size: 0.92rem; line-height: 1.55; }
.adjust .adjust-error { color: #b42318; }

/* 주차 고르기 */
.weeks { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin: 28px 0 24px; }
.week {
  display: grid; gap: 6px; padding: 12px 14px; text-align: left;
  background: #fff; border: 1px solid #e4e7ec; border-radius: 12px; color: #344054; font: inherit; cursor: pointer;
}
.week:hover { border-color: #b2ddff; }
.week.on { background: #f5f9ff; border-color: #175cd3; box-shadow: 0 0 0 3px #d1e9ff; }
.week-name { display: flex; align-items: center; gap: 6px; color: #101828; font-weight: 700; }
.this-week { padding: 1px 7px; background: #d1e9ff; border-radius: 999px; color: #175cd3; font-size: 0.75rem; font-weight: 700; }
.week-focus { overflow: hidden; color: #475467; font-size: 0.88rem; text-overflow: ellipsis; white-space: nowrap; }
.week-progress { display: flex; align-items: center; gap: 8px; color: #667085; font-size: 0.82rem; }
.dots { display: flex; gap: 4px; }
.dot { width: 8px; height: 8px; box-sizing: border-box; border-radius: 50%; background: #e4e7ec; }
.dot.done { background: #175cd3; }
.dot.progress { background: #84adff; }
.dot.today { background: #fff; border: 2px solid #175cd3; }
.dot.missed { background: #fec84b; }

/* 고른 주 */
.week-head { margin-bottom: 12px; }
.week-head h2 { color: #101828; font-size: 1.25rem; }
.week-head h2 span { margin-left: 6px; color: #475467; font-size: 1rem; font-weight: 500; }
.reason { display: grid; gap: 4px; margin: 0 0 12px; padding: 12px 14px; background: #eff6ff; border: 1px solid #b2ddff; border-radius: 12px; color: #344054; line-height: 1.55; }
.reason strong { color: #175cd3; font-size: 0.85rem; }

/* 날짜별 운동 */
.days { display: grid; gap: 12px; margin: 0; padding: 0; list-style: none; }
.day {
  display: grid; grid-template-columns: 64px minmax(0, 1fr); gap: 18px; padding: 18px 20px;
  background: #fff; border: 1px solid #e4e7ec; border-radius: 16px;
}
.day.today, .day.progress { border-color: #84adff; }
.date {
  align-self: start; display: grid; justify-items: center; gap: 1px; padding: 8px 0 9px;
  background: #f2f4f7; border-radius: 12px; color: #475467; line-height: 1.15;
}
.date-month, .date-weekday { font-size: 0.78rem; font-weight: 600; }
.date-day { color: #101828; font-size: 1.45rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.day.done .date { background: #eff6ff; color: #175cd3; }
.day.done .date-day { color: #175cd3; }
.day.today .date, .day.progress .date { background: #175cd3; color: #fff; }
.day.today .date-day, .day.progress .date-day { color: #fff; }

.day-body { display: grid; gap: 12px; min-width: 0; }
.day-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.day-head h3 { color: #101828; font-size: 1.15rem; }
.day-meta { margin: 4px 0 0; color: #667085; font-size: 0.9rem; }
.status { flex: none; padding: 3px 10px; border: 1px solid transparent; border-radius: 999px; font-size: 0.82rem; font-weight: 600; white-space: nowrap; }
.status.planned, .status.skip { background: #f2f4f7; color: #475467; }
.status.done { background: #ecfdf3; border-color: #abefc6; color: #067647; }
.status.progress { background: #eff6ff; border-color: #b2ddff; color: #175cd3; }
.status.today { background: #175cd3; color: #fff; }
.status.missed { background: #fffaeb; border-color: #fedf89; color: #b54708; }

.exercises { display: grid; margin: 0; padding: 0; list-style: none; border-top: 1px solid #f2f4f7; }
.exercises li { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid #f2f4f7; }
.exercises li:last-child { border-bottom: 0; padding-bottom: 0; }
.exercise-name { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; min-width: 0; }
.exercise-name a { color: #101828; font-weight: 600; text-decoration: none; }
.exercise-name a:hover { color: #175cd3; text-decoration: underline; }
.optional { padding: 1px 7px; border: 1px dashed #84adff; border-radius: 999px; color: #175cd3; font-size: 0.75rem; font-weight: 600; }
.target { display: flex; align-items: center; gap: 6px; flex: none; color: #344054; font-size: 0.92rem; font-variant-numeric: tabular-nums; white-space: nowrap; }
.weight { padding: 1px 7px; background: #f2f4f7; border-radius: 6px; color: #344054; font-size: 0.82rem; font-weight: 600; }
.day-foot { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: 6px 12px; }
.start-error { margin: 0; color: #b42318; font-size: 0.9rem; }
.make-up { margin: 0; color: #667085; font-size: 0.9rem; }

.notice {
  display: flex; align-items: flex-start; gap: 8px; margin: 24px 0 0; padding: 12px 14px;
  background: #fffaeb; border: 1px solid #fedf89; border-radius: 12px; color: #93370d; font-size: 0.9rem; line-height: 1.55;
}
.notice svg { flex: none; width: 18px; height: 18px; margin-top: 1px; fill: none; stroke: #b54708; stroke-width: 2; stroke-linecap: round; }

@media (max-width: 640px) {
  .overview { padding: 18px 16px; }
  .overview h2 { font-size: 1.45rem; }
  .actions { width: 100%; }
  .actions .btn { flex: 1; }
  .stats > div { padding: 12px; }
  .stats dd { font-size: 1.25rem; }
  .weeks { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .adjust .btn { width: 100%; }
}
@media (max-width: 480px) {
  .day { grid-template-columns: 52px minmax(0, 1fr); gap: 12px; padding: 16px 14px; }
  .date-day { font-size: 1.25rem; }
  .exercises li { flex-direction: column; align-items: flex-start; gap: 4px; }
  .stats dd small { flex-basis: 100%; margin-left: 0; }
}
</style>
