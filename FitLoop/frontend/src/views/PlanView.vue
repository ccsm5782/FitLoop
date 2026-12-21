<script setup>
import { computed, onMounted, ref } from 'vue'
import { adjustNextWeek, generatePlan, getCurrentPlan } from '@/api/workouts'
import { dateLabel, dayStatus, errorMessage, exerciseName, targetText, todayText } from '@/utils/labels'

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
const today = todayText()

const week = computed(() => plan.value?.weeks.find((item) => item.week_number === selectedWeek.value))
// 이번 주에 완료한 운동이 있으면 그 기록으로 다음 주를 한 번 조정할 수 있다
const canAdjust = computed(() => {
  const next = plan.value.weeks.find((item) => item.week_number === currentWeek.value + 1)
  const thisWeek = plan.value.weeks.find((item) => item.week_number === currentWeek.value)
  return Boolean(next) && !next.adjustment_reason && thisWeek.days.some((day) => day.status === 'COMPLETED')
})
const needsProfile = computed(() => error.value.includes('프로필'))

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
onMounted(load)
</script>

<template>
  <main>
    <h1>4주 운동 플랜</h1>
    <p v-if="loading">불러오는 중...</p>
    <section v-else-if="generating" class="card" role="status">
      <h2>AI가 4주 루틴을 만들고 있어요</h2>
      <p class="muted">프로필에 맞는 운동을 고르는 중입니다. 1분 정도 걸릴 수 있으니 화면을 닫지 마세요.</p>
    </section>
    <template v-else>
      <section v-if="error" class="card">
        <p class="error" role="alert">{{ error }}</p>
        <RouterLink v-if="needsProfile" class="button primary" to="/onboarding">프로필 작성하기</RouterLink>
        <button v-else type="button" @click="loadFailed ? load() : generate()">다시 시도</button>
      </section>

      <section v-if="!plan && !error" class="card">
        <h2>아직 플랜이 없어요</h2>
        <p class="muted">프로필의 목표, 수준, 일정, 통증 부위를 반영해 AI가 4주 루틴을 만들어 드립니다.</p>
        <button class="primary" type="button" @click="generate">AI로 4주 플랜 만들기</button>
      </section>

      <template v-if="plan">
        <section class="card">
          <div class="row between">
            <h2>{{ plan.title }}</h2>
            <button v-if="!confirming" type="button" @click="confirming = true">새로 만들기</button>
          </div>
          <p class="muted">{{ dateLabel(plan.start_date) }} ~ {{ dateLabel(plan.end_date) }}</p>
          <div v-if="confirming" class="notice confirm">
            <p>새 플랜을 만들면 지금 플랜은 보관되고 오늘부터 다시 시작합니다. 운동 기록은 그대로 남습니다.</p>
            <div class="row">
              <button class="primary" type="button" @click="generate">새 플랜 만들기</button>
              <button type="button" @click="confirming = false">취소</button>
            </div>
          </div>
          <RouterLink class="button primary" to="/workout/today">오늘의 운동 보기</RouterLink>
        </section>

        <section v-if="canAdjust" class="card">
          <h3>이번 주 기록으로 다음 주 조정하기</h3>
          <p class="muted">완료율, 강도(RPE), 만족도, 통증을 반영해 AI가 {{ currentWeek + 1 }}주차를 고칩니다. 한 번만 할 수 있으니 이번 주 운동을 마친 뒤에 눌러 주세요.</p>
          <button type="button" :disabled="adjusting" @click="adjust">{{ adjusting ? 'AI가 조정하는 중...' : `${currentWeek + 1}주차 조정하기` }}</button>
          <p v-if="adjustError" class="error" role="alert">{{ adjustError }}</p>
        </section>

        <div class="row tabs" role="group" aria-label="주차 선택">
          <button
            v-for="item in plan.weeks" :key="item.id" type="button"
            :class="{ primary: item.week_number === selectedWeek }" :aria-pressed="item.week_number === selectedWeek"
            @click="selectedWeek = item.week_number"
          >{{ item.week_number }}주차</button>
        </div>
        <p><strong>{{ week.focus }}</strong></p>
        <p v-if="week.adjustment_reason" class="notice">조정한 이유: {{ week.adjustment_reason }}</p>
        <section v-for="day in week.days" :key="day.id" class="card">
          <div class="row between">
            <h3>{{ dateLabel(day.scheduled_date) }} · {{ day.title }}</h3>
            <span class="badge" :class="{ done: day.status === 'COMPLETED', now: day.scheduled_date === today }">{{ dayStatus(day) }}</span>
          </div>
          <p class="muted">예상 {{ day.estimated_minutes }}분</p>
          <ul>
            <li v-for="item in day.exercises" :key="item.id">
              <RouterLink :to="`/exercises/${item.exercise.id}`">{{ exerciseName(item.exercise) }}</RouterLink>
              {{ targetText(item) }}
            </li>
          </ul>
          <RouterLink v-if="day.session_id" :to="`/workout/sessions/${day.session_id}`">{{ day.status === 'COMPLETED' ? '운동 기록 보기' : '이어서 하기' }}</RouterLink>
        </section>
      </template>
    </template>
    <p class="notice">FitLoop의 운동 추천은 일반적인 정보 제공을 위한 것이며 의료적 진단이나 처방을 대체하지 않습니다. 통증, 어지럼증 또는 이상 증상이 있으면 즉시 운동을 중단하고 의료 전문가와 상담하세요.</p>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
.tabs { margin-bottom: 12px; }
.confirm { margin-bottom: 12px; }
li { margin-bottom: 4px; }
</style>
