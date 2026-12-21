<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { getDashboardSummary } from '@/api/dashboard'
import { getCurrentPlan, getTodayWorkout } from '@/api/workouts'
import ChartCanvas from '@/components/dashboard/ChartCanvas.vue'
import { useAuthStore } from '@/stores/auth'
import { MUSCLES, errorMessage, exerciseName } from '@/utils/labels'

// 기본 팔레트의 1~3번 (밝은 화면에서 색약 구분 검증됨). 색은 종목 순서가 아니라 자리를 따른다
const SERIES = ['#257de0', '#f47230', '#00b894']
const PERIODS = { '7d': '7일', '30d': '30일', '90d': '90일' }
const BODY_CHARTS = [
  { field: 'weight_kg', title: '체중', unit: 'kg' },
  { field: 'skeletal_muscle_mass_kg', title: '골격근량', unit: 'kg' },
  { field: 'body_fat_percentage', title: '체지방률', unit: '%' },
]

const authStore = useAuthStore()
const period = ref('30d')
const summary = ref(null)
// 'loading' | 'workout' | 'rest'(쉬는 날) | 'no-plan' | 'error'
const todayStatus = ref('loading')
const today = ref(null)
const loading = ref(true)
const error = ref('')

const shortDate = (text) => {
  const [, month, day] = text.split('-')
  return `${Number(month)}/${Number(day)}`
}
const kg = (value) => `${Number(value ?? 0).toLocaleString('ko-KR', { maximumFractionDigits: 1 })}kg`
const signed = (value, unit) => (value === null || value === undefined ? '' : `${value > 0 ? '+' : ''}${value}${unit}`)

const volumeChart = computed(() => ({
  labels: summary.value.volume_trend.map((item) => shortDate(item.date)),
  datasets: [{ label: '볼륨', data: summary.value.volume_trend.map((item) => item.volume_kg), color: SERIES[0] }],
}))

// 종목마다 날짜가 달라서 모든 날짜를 x축으로 모으고, 기록이 없는 날은 비워 둔다
const oneRmDates = computed(() => [...new Set(summary.value.one_rm.flatMap((item) => item.trend.map((p) => p.date)))].sort())
const oneRmChart = computed(() => ({
  labels: oneRmDates.value.map(shortDate),
  datasets: summary.value.one_rm.map((item, index) => {
    const byDate = Object.fromEntries(item.trend.map((p) => [p.date, p.one_rm_kg]))
    return { label: exerciseName(item.exercise), data: oneRmDates.value.map((date) => byDate[date] ?? null), color: SERIES[index] }
  }),
}))

const muscleRows = computed(() => summary.value.muscle_volume.slice(0, 8))
const muscleChart = computed(() => ({
  labels: muscleRows.value.map((item) => MUSCLES[item.muscle] ?? item.muscle),
  datasets: [{ label: '볼륨', data: muscleRows.value.map((item) => item.volume_kg), color: SERIES[0] }],
}))

const body = computed(() => summary.value.body_composition)
function bodyChart(field) {
  const rows = body.value.history.filter((row) => row[field] !== null)
  return {
    rows,
    labels: rows.map((row) => shortDate(row.measured_at)),
    datasets: [{ label: BODY_CHARTS.find((c) => c.field === field).title, data: rows.map((row) => row[field]), color: SERIES[0] }],
  }
}

async function loadSummary() {
  loading.value = true
  error.value = ''
  try {
    summary.value = (await getDashboardSummary(period.value)).data
  } catch (e) {
    error.value = errorMessage(e, '대시보드를 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

async function loadToday() {
  try {
    today.value = (await getTodayWorkout()).data.workout_day
    if (today.value) {
      todayStatus.value = 'workout'
      return
    }
    // 플랜이 없을 때와 쉬는 날 모두 workout_day가 null이라 현재 플랜으로 구분한다
    await getCurrentPlan()
    todayStatus.value = 'rest'
  } catch (e) {
    todayStatus.value = e.response?.status === 404 ? 'no-plan' : 'error'
  }
}

watch(period, loadSummary)
onMounted(() => {
  loadSummary()
  loadToday()
})
</script>

<template>
  <main>
    <div class="row between">
      <h1>{{ authStore.user ? `${authStore.user.nickname}님의 대시보드` : '대시보드' }}</h1>
      <div class="row" role="group" aria-label="기간">
        <button
          v-for="(label, key) in PERIODS" :key="key" type="button"
          :class="{ primary: period === key }" :aria-pressed="period === key" @click="period = key"
        >{{ label }}</button>
      </div>
    </div>

    <!-- 오늘의 운동 -->
    <section class="card today">
      <p v-if="todayStatus === 'loading'" class="muted">오늘의 운동을 불러오는 중...</p>
      <template v-else-if="todayStatus === 'error'">
        <p class="muted">오늘의 운동을 불러오지 못했어요.</p>
        <RouterLink class="button" to="/workout/today">오늘의 운동 보기</RouterLink>
      </template>
      <template v-else-if="todayStatus === 'no-plan'">
        <p>아직 운동 플랜이 없어요. 프로필을 바탕으로 AI가 4주 루틴을 만들어 드려요.</p>
        <RouterLink class="button primary" to="/plans">플랜 만들기</RouterLink>
      </template>
      <template v-else-if="todayStatus === 'rest'">
        <p><strong>오늘은 쉬는 날</strong>이에요. 다음 운동을 위해 충분히 쉬어 주세요.</p>
        <RouterLink class="button" to="/plans">플랜 보기</RouterLink>
      </template>
      <template v-else>
        <div>
          <p class="muted">오늘의 운동</p>
          <p><strong>{{ today.title }}</strong> · {{ today.estimated_minutes }}분 · {{ today.exercises.length }}종목</p>
        </div>
        <RouterLink class="button primary" to="/workout/today">{{ today.status === 'COMPLETED' ? '결과 보기' : '운동 시작' }}</RouterLink>
      </template>
    </section>

    <p v-if="loading && !summary">대시보드를 불러오는 중...</p>
    <section v-else-if="error && !summary" class="card">
      <p class="error" role="alert">{{ error }}</p>
      <button type="button" @click="loadSummary">다시 시도</button>
    </section>

    <template v-else-if="summary">
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <!-- 핵심 숫자 -->
      <section class="tiles" :aria-busy="loading">
        <div class="card tile">
          <p class="muted">연속 운동</p>
          <p class="big">{{ summary.streak.current }}회</p>
          <p class="muted">최고 {{ summary.streak.best }}회 · 쉬는 날은 빼고 셉니다</p>
        </div>
        <div class="card tile">
          <p class="muted">이번 주</p>
          <p class="big">{{ summary.this_week.completed_sessions }}<span class="unit">/{{ summary.this_week.planned_days }}회</span></p>
          <p class="muted">완료 / 계획</p>
        </div>
        <div class="card tile">
          <p class="muted">계획 완료율 ({{ PERIODS[summary.period.key] }})</p>
          <p class="big">{{ summary.completion_rate ?? '-' }}<span v-if="summary.completion_rate !== null" class="unit">%</span></p>
          <p class="muted">필수 종목 기준</p>
        </div>
        <div class="card tile">
          <p class="muted">총 볼륨 ({{ PERIODS[summary.period.key] }})</p>
          <p class="big">{{ kg(summary.total_volume_kg) }}</p>
          <p class="muted">완료한 운동 {{ summary.completed_sessions }}회</p>
        </div>
      </section>

      <div class="grid">
        <section class="card">
          <h2>운동 볼륨</h2>
          <p class="muted">완료한 세트의 중량 × 횟수 합</p>
          <p v-if="!summary.volume_trend.length" class="empty">이 기간에 완료한 운동이 없어요.</p>
          <template v-else>
            <ChartCanvas type="bar" unit="kg" label="날짜별 운동 볼륨 막대 차트" v-bind="volumeChart" />
            <details>
              <summary>표로 보기</summary>
              <table>
                <thead><tr><th>날짜</th><th>볼륨</th></tr></thead>
                <tbody><tr v-for="item in summary.volume_trend" :key="item.date"><td>{{ item.date }}</td><td>{{ kg(item.volume_kg) }}</td></tr></tbody>
              </table>
            </details>
          </template>
        </section>

        <section class="card">
          <h2>예상 1RM</h2>
          <p class="muted">많이 한 종목 3개 · 중량 × (1 + 횟수 / 30)</p>
          <p v-if="!summary.one_rm.length" class="empty">중량을 기록한 운동이 없어요.</p>
          <template v-else>
            <ChartCanvas type="line" unit="kg" label="종목별 예상 1RM 추이 선 차트" v-bind="oneRmChart" />
            <ul class="bests">
              <li v-for="(item, index) in summary.one_rm" :key="item.exercise.id">
                <span class="dot" :style="{ background: SERIES[index] }" />{{ exerciseName(item.exercise) }} 최고 <strong>{{ kg(item.best_kg) }}</strong>
              </li>
            </ul>
            <details>
              <summary>표로 보기</summary>
              <table>
                <thead><tr><th>종목</th><th>날짜</th><th>예상 1RM</th></tr></thead>
                <tbody>
                  <template v-for="item in summary.one_rm" :key="item.exercise.id">
                    <tr v-for="point in item.trend" :key="`${item.exercise.id}-${point.date}`">
                      <td>{{ exerciseName(item.exercise) }}</td><td>{{ point.date }}</td><td>{{ kg(point.one_rm_kg) }}</td>
                    </tr>
                  </template>
                </tbody>
              </table>
            </details>
          </template>
        </section>

        <section class="card">
          <h2>부위별 수행량</h2>
          <p class="muted">주동근 기준 볼륨 (상위 8개)</p>
          <p v-if="!muscleRows.length" class="empty">이 기간에 완료한 운동이 없어요.</p>
          <template v-else>
            <ChartCanvas type="bar" unit="kg" horizontal :height="40 + muscleRows.length * 32" label="부위별 볼륨 가로 막대 차트" v-bind="muscleChart" />
            <details>
              <summary>표로 보기</summary>
              <table>
                <thead><tr><th>부위</th><th>볼륨</th></tr></thead>
                <tbody><tr v-for="item in muscleRows" :key="item.muscle"><td>{{ MUSCLES[item.muscle] ?? item.muscle }}</td><td>{{ kg(item.volume_kg) }}</td></tr></tbody>
              </table>
            </details>
          </template>
        </section>

        <section class="card">
          <div class="row between">
            <h2>체성분 변화</h2>
            <RouterLink to="/body-compositions">인바디 기록</RouterLink>
          </div>
          <template v-if="!body.latest">
            <p class="empty">아직 체성분 기록이 없어요.</p>
            <RouterLink class="button" to="/body-compositions/upload">인바디 올리기</RouterLink>
          </template>
          <template v-else>
            <p class="muted">마지막 측정 {{ body.latest.measured_at }}<template v-if="body.change"> · 이전 측정 대비</template></p>
            <div class="body-grid">
              <div v-for="item in BODY_CHARTS" :key="item.field">
                <p>
                  {{ item.title }} <strong>{{ body.latest[item.field] ?? '-' }}{{ body.latest[item.field] !== null ? item.unit : '' }}</strong>
                  <span v-if="body.change && body.change[item.field] !== null" class="muted change">{{ signed(body.change[item.field], item.unit) }}</span>
                </p>
                <ChartCanvas
                  v-if="bodyChart(item.field).rows.length > 1" type="line" :unit="item.unit" :height="120"
                  :label="`${item.title} 변화 선 차트`" :labels="bodyChart(item.field).labels" :datasets="bodyChart(item.field).datasets"
                />
              </div>
            </div>
            <details>
              <summary>표로 보기</summary>
              <table>
                <thead><tr><th>측정일</th><th v-for="item in BODY_CHARTS" :key="item.field">{{ item.title }}</th></tr></thead>
                <tbody>
                  <tr v-for="row in body.history" :key="row.measured_at">
                    <td>{{ row.measured_at }}</td>
                    <td v-for="item in BODY_CHARTS" :key="item.field">{{ row[item.field] ?? '-' }}</td>
                  </tr>
                </tbody>
              </table>
            </details>
          </template>
        </section>
      </div>
    </template>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
p { margin: 0; }
.today { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 4px; }
.tile { display: grid; gap: 4px; margin-bottom: 12px; }
.big { font-size: 1.8rem; font-weight: 700; color: #101828; }
.unit { font-size: 1rem; font-weight: 600; color: #475467; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(380px, 1fr)); gap: 16px; }
.grid .card { display: grid; gap: 8px; align-content: start; margin-bottom: 0; }
.empty { padding: 24px 0; color: #667085; text-align: center; }
.bests { list-style: none; padding: 0; margin: 0; display: grid; gap: 4px; }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; vertical-align: middle; }
.body-grid { display: grid; gap: 12px; }
.change { margin-left: 6px; } /* 템플릿 공백은 컴파일 때 지워져 값과 증감이 붙어 보인다 */
details summary { cursor: pointer; color: #475467; }
table { width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 0.9rem; }
th, td { text-align: left; padding: 4px 8px; border-bottom: 1px solid #eaecf0; }
@media (max-width: 480px) { .grid { grid-template-columns: 1fr; } }
</style>
