<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { getDashboardSummary } from '@/api/dashboard'
import { getCurrentPlan, getTodayWorkout } from '@/api/workouts'
import ChartCanvas from '@/components/dashboard/ChartCanvas.vue'
import WorkoutCalendar from '@/components/dashboard/WorkoutCalendar.vue'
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
// 부위별 막대는 이만큼만 보이고 나머지는 위아래로 밀어서 본다
const MUSCLE_ROWS_VISIBLE = 8
const MUSCLE_ROW_HEIGHT = 34
const TODAY_LIST = 5 // 오늘의 운동 칸에 이름을 보여 줄 종목 수

const authStore = useAuthStore()
const period = ref('30d')
const summary = ref(null)
// 'loading' | 'workout' | 'rest'(쉬는 날) | 'no-plan' | 'error'
const todayStatus = ref('loading')
const today = ref(null)
const loading = ref(true)
const error = ref('')

const now = new Date()
const todayLabel = `${now.getMonth() + 1}월 ${now.getDate()}일 (${'일월화수목금토'[now.getDay()]})`

const shortDate = (text) => {
  const [, month, day] = text.split('-')
  return `${Number(month)}/${Number(day)}`
}
const num = (value) => (value === null || value === undefined ? '-' : Number(value).toLocaleString('ko-KR', { maximumFractionDigits: 1 }))
const kg = (value) => `${Number(value ?? 0).toLocaleString('ko-KR', { maximumFractionDigits: 1 })}kg`
const signed = (value, unit) => (value === null || value === undefined ? '' : `${value > 0 ? '+' : ''}${value}${unit}`)

const startLabel = computed(() => ({ COMPLETED: '결과 보기', IN_PROGRESS: '이어서 하기' })[today.value?.status] ?? '운동 시작')
const weekPercent = computed(() => {
  const { completed_sessions: done, planned_days: planned } = summary.value.this_week
  return planned ? Math.min(100, Math.round((done / planned) * 100)) : 0
})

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

const muscleRows = computed(() => summary.value.muscle_volume)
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
    <h1>{{ authStore.user ? `${authStore.user.nickname}님의 대시보드` : '대시보드' }}</h1>

    <!-- 위: 오늘 할 일과 이어 온 기록(기간과 상관없음) / 운동 달력 -->
    <div class="overview">
      <div class="side">
        <section class="today" aria-labelledby="today-title">
          <p class="today-top">
            <span id="today-title">오늘의 운동</span>
            <span>{{ todayLabel }}</span>
          </p>
          <p v-if="todayStatus === 'loading'" class="muted">불러오는 중...</p>
          <template v-else-if="todayStatus === 'error'">
            <p class="today-title">불러오지 못했어요</p>
            <RouterLink class="action" to="/workout/today">오늘의 운동 보기</RouterLink>
          </template>
          <template v-else-if="todayStatus === 'no-plan'">
            <p class="today-title">아직 플랜이 없어요</p>
            <p class="today-meta">프로필을 바탕으로 AI가 4주 루틴을 만들어 드려요.</p>
            <RouterLink class="action primary" to="/plans">플랜 만들기</RouterLink>
          </template>
          <template v-else-if="todayStatus === 'rest'">
            <p class="today-title">오늘은 쉬는 날</p>
            <p class="today-meta">다음 운동을 위해 충분히 쉬어 주세요.</p>
            <RouterLink class="action" to="/plans">플랜 보기</RouterLink>
          </template>
          <template v-else>
            <p class="today-title">{{ today.title }}</p>
            <p class="today-meta">{{ today.exercises.length }}종목, 약 {{ today.estimated_minutes }}분</p>
            <ol class="moves">
              <li v-for="item in today.exercises.slice(0, TODAY_LIST)" :key="item.id">
                <span class="order" aria-hidden="true">{{ item.order }}</span>
                <span class="move-name">{{ exerciseName(item.exercise) }}</span>
                <span class="sets">{{ item.target_sets }}세트</span>
              </li>
              <li v-if="today.exercises.length > TODAY_LIST" class="more">그 밖에 {{ today.exercises.length - TODAY_LIST }}종목</li>
            </ol>
            <RouterLink class="action primary" to="/workout/today">{{ startLabel }}</RouterLink>
          </template>
        </section>

        <template v-if="summary">
          <section class="stat">
            <h2>연속 운동</h2>
            <p class="big">{{ summary.streak.current }}<span class="unit">회</span></p>
            <p class="note">최고 기록 {{ summary.streak.best }}회. 쉬는 날은 빼고 셉니다.</p>
          </section>
          <section class="stat">
            <h2>이번 주</h2>
            <p class="big">{{ summary.this_week.completed_sessions }}<span class="unit">/ {{ summary.this_week.planned_days }}회</span></p>
            <div class="bar" aria-hidden="true"><span :style="{ width: `${weekPercent}%` }" /></div>
            <p class="note">계획한 {{ summary.this_week.planned_days }}번 중 {{ summary.this_week.completed_sessions }}번 했어요.</p>
          </section>
        </template>
      </div>

      <WorkoutCalendar />
    </div>

    <!-- 아래: 기간을 골라 보는 기록 분석 -->
    <section class="analysis" aria-labelledby="analysis-title">
      <div class="analysis-head">
        <h2 id="analysis-title">기록 분석</h2>
        <div class="segmented" role="group" aria-label="기간">
          <button
            v-for="(label, key) in PERIODS" :key="key" type="button"
            :class="{ on: period === key }" :aria-pressed="period === key" @click="period = key"
          >{{ label }}</button>
        </div>
      </div>

      <p v-if="loading && !summary" class="muted">기록을 불러오는 중...</p>
      <div v-else-if="error && !summary" class="panel">
        <p class="error" role="alert">{{ error }}</p>
        <button type="button" class="ghost" @click="loadSummary">다시 시도</button>
      </div>

      <template v-else-if="summary">
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <dl class="stats" :aria-busy="loading">
          <div>
            <dt>계획 완료율</dt>
            <dd class="value">{{ summary.completion_rate ?? '-' }}<span v-if="summary.completion_rate !== null">%</span></dd>
            <dd class="note">필수 종목 기준</dd>
          </div>
          <div>
            <dt>총 볼륨</dt>
            <dd class="value">{{ Number(summary.total_volume_kg).toLocaleString('ko-KR', { maximumFractionDigits: 1 }) }}<span>kg</span></dd>
            <dd class="note">중량 × 횟수의 합</dd>
          </div>
          <div>
            <dt>완료한 운동</dt>
            <dd class="value">{{ summary.completed_sessions }}<span>회</span></dd>
            <dd class="note">최근 {{ PERIODS[summary.period.key] }}</dd>
          </div>
        </dl>

        <div class="grid" :class="{ dim: loading }">
          <section class="panel">
            <div class="panel-head">
              <h3>운동 볼륨</h3>
              <p class="muted">날짜별로 완료한 세트의 중량 × 횟수 합</p>
            </div>
            <p v-if="!summary.volume_trend.length" class="empty">이 기간에 완료한 운동이 없어요.</p>
            <template v-else>
              <ChartCanvas type="bar" unit="kg" :bar-space="52" scroll-to-end label="날짜별 운동 볼륨 막대 차트" v-bind="volumeChart" />
              <details>
                <summary>표로 보기</summary>
                <div class="table-wrap">
                  <table class="grid-table">
                    <thead><tr><th>날짜</th><th class="num">볼륨 (kg)</th></tr></thead>
                    <tbody><tr v-for="item in summary.volume_trend" :key="item.date"><td>{{ item.date }}</td><td class="num">{{ num(item.volume_kg) }}</td></tr></tbody>
                  </table>
                </div>
              </details>
            </template>
          </section>

          <section class="panel">
            <div class="panel-head">
              <h3>예상 1RM</h3>
              <p class="muted">많이 한 종목 3개, 중량 × (1 + 횟수 / 30)</p>
            </div>
            <p v-if="!summary.one_rm.length" class="empty">중량을 기록한 운동이 없어요.</p>
            <template v-else>
              <ChartCanvas type="line" unit="kg" label="종목별 예상 1RM 추이 선 차트" v-bind="oneRmChart" />
              <ul class="bests">
                <li v-for="(item, index) in summary.one_rm" :key="item.exercise.id">
                  <span class="dot" :style="{ background: SERIES[index] }" />{{ exerciseName(item.exercise) }}
                  <strong>최고 {{ kg(item.best_kg) }}</strong>
                </li>
              </ul>
              <details>
                <summary>표로 보기</summary>
                <div class="table-wrap">
                  <table class="grid-table">
                    <thead><tr><th>종목</th><th>날짜</th><th class="num">예상 1RM (kg)</th></tr></thead>
                    <tbody>
                      <template v-for="(item, itemIndex) in summary.one_rm" :key="item.exercise.id">
                        <tr v-for="(point, index) in item.trend" :key="`${item.exercise.id}-${point.date}`" :class="{ cont: index > 0 }">
                          <th
                            v-if="index === 0" scope="rowgroup" class="group" :class="{ last: itemIndex === summary.one_rm.length - 1 }"
                            :rowspan="item.trend.length"
                          >{{ exerciseName(item.exercise) }}</th>
                          <td>{{ point.date }}</td><td class="num">{{ num(point.one_rm_kg) }}</td>
                        </tr>
                      </template>
                    </tbody>
                  </table>
                </div>
              </details>
            </template>
          </section>

          <section class="panel">
            <div class="panel-head">
              <h3>부위별 수행량</h3>
              <p class="muted">주동근 기준 볼륨, 많은 부위부터 {{ muscleRows.length }}곳</p>
            </div>
            <p v-if="!muscleRows.length" class="empty">이 기간에 완료한 운동이 없어요.</p>
            <template v-else>
              <ChartCanvas
                type="bar" unit="kg" horizontal hide-value-axis label="부위별 볼륨 가로 막대 차트" v-bind="muscleChart"
                :height="16 + muscleRows.length * MUSCLE_ROW_HEIGHT" :max-height="16 + MUSCLE_ROWS_VISIBLE * MUSCLE_ROW_HEIGHT"
              />
              <details>
                <summary>표로 보기</summary>
                <div class="table-wrap">
                  <table class="grid-table">
                    <thead><tr><th>부위</th><th class="num">볼륨 (kg)</th></tr></thead>
                    <tbody><tr v-for="item in muscleRows" :key="item.muscle"><td>{{ MUSCLES[item.muscle] ?? item.muscle }}</td><td class="num">{{ num(item.volume_kg) }}</td></tr></tbody>
                  </table>
                </div>
              </details>
            </template>
          </section>

          <section class="panel">
            <div class="panel-head row-head">
              <div>
                <h3>체성분 변화</h3>
                <p v-if="body.latest" class="muted">마지막 측정 {{ body.latest.measured_at }}<template v-if="body.change">, 이전 측정 대비</template></p>
              </div>
              <RouterLink class="ghost small" to="/body-compositions">인바디 기록</RouterLink>
            </div>
            <template v-if="!body.latest">
              <p class="empty">아직 체성분 기록이 없어요.</p>
              <RouterLink class="ghost" to="/body-compositions/upload">인바디 올리기</RouterLink>
            </template>
            <template v-else>
              <div class="body-grid">
                <div v-for="item in BODY_CHARTS" :key="item.field">
                  <p class="body-value">
                    <span>{{ item.title }}</span>
                    <strong>{{ body.latest[item.field] ?? '-' }}{{ body.latest[item.field] !== null ? item.unit : '' }}</strong>
                    <span v-if="body.change && body.change[item.field] !== null" class="change">{{ signed(body.change[item.field], item.unit) }}</span>
                  </p>
                  <ChartCanvas
                    v-if="bodyChart(item.field).rows.length > 1" type="line" :unit="item.unit" :height="110"
                    :label="`${item.title} 변화 선 차트`" :labels="bodyChart(item.field).labels" :datasets="bodyChart(item.field).datasets"
                  />
                </div>
              </div>
              <details>
                <summary>표로 보기</summary>
                <div class="table-wrap">
                  <table class="grid-table">
                    <thead><tr><th>측정일</th><th v-for="item in BODY_CHARTS" :key="item.field" class="num">{{ item.title }} ({{ item.unit }})</th></tr></thead>
                    <tbody>
                      <tr v-for="row in body.history" :key="row.measured_at">
                        <td>{{ row.measured_at }}</td>
                        <td v-for="item in BODY_CHARTS" :key="item.field" class="num">{{ num(row[item.field]) }}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </details>
            </template>
          </section>
        </div>
      </template>
    </section>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped src="@/styles/table.css"></style>
<style scoped>
p { margin: 0; }
h1 { margin: 0 0 20px; }
h2, h3 { color: #101828; }
.muted { color: #667085; font-size: 0.9rem; }
.note { color: #667085; font-size: 0.85rem; }

/* 위쪽: 왼쪽 300px(오늘·연속·이번 주) + 오른쪽 달력 */
/* 왼쪽 높이를 달력에 맞추고, 남는 높이는 오늘의 운동 칸이 쓴다 */
.overview { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 16px; margin-bottom: 36px; }
.side { display: grid; grid-template-rows: 1fr auto auto; gap: 12px; }

.today { display: flex; flex-direction: column; gap: 6px; padding: 20px; background: #f5f9ff; border: 1px solid #d1e9ff; border-radius: 16px; }
.today-top { display: flex; justify-content: space-between; gap: 8px; margin-bottom: 8px; color: #344054; font-size: 0.9rem; font-weight: 600; }
.today-top span:first-child { color: #175cd3; }
.today-title { color: #101828; font-size: 1.45rem; font-weight: 700; line-height: 1.25; }
.today-meta { margin-bottom: 14px; color: #475467; font-size: 0.92rem; }
.moves { display: grid; gap: 2px; margin: 0 0 20px; padding: 6px 0; list-style: none; background: #fff; border: 1px solid #d1e9ff; border-radius: 12px; }
.moves li { display: flex; align-items: center; gap: 10px; padding: 7px 14px; color: #344054; font-size: 0.92rem; }
.order { display: grid; place-items: center; flex: none; width: 22px; height: 22px; border-radius: 50%; background: #eff6ff; color: #175cd3; font-size: 0.78rem; font-weight: 700; }
.move-name { overflow: hidden; color: #101828; font-weight: 600; white-space: nowrap; text-overflow: ellipsis; }
.sets { margin-left: auto; flex: none; color: #667085; font-size: 0.85rem; }
.more { color: #667085; font-size: 0.85rem; }
.action {
  margin-top: auto; padding: 12px 16px; background: #fff; border: 1px solid #d0d5dd; border-radius: 12px;
  color: #344054; font-weight: 700; text-align: center; text-decoration: none;
}
.action:hover { background: #f9fafb; }
.action.primary { background: #175cd3; border-color: #175cd3; color: #fff; }
.action.primary:hover { background: #1849a9; }

.stat { display: grid; gap: 4px; padding: 16px 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
.stat h2 { color: #475467; font-size: 0.9rem; font-weight: 600; }
.big { color: #101828; font-size: 1.9rem; font-weight: 700; line-height: 1.2; }
.unit { margin-left: 4px; color: #475467; font-size: 1rem; font-weight: 600; }
.bar { height: 6px; margin: 4px 0 2px; overflow: hidden; background: #eff6ff; border-radius: 999px; }
.bar span { display: block; height: 100%; background: #175cd3; border-radius: inherit; }

/* 아래쪽: 기록 분석 */
/* 넓은 그래프가 칸을 밀어내지 않게 열 폭을 0부터 잡는다 (그래프 안에서만 옆으로 민다) */
.analysis { display: grid; grid-template-columns: minmax(0, 1fr); gap: 14px; }
.analysis-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; }
.analysis-head h2 { font-size: 1.35rem; }
.segmented { display: inline-flex; gap: 2px; padding: 3px; background: #f2f4f7; border-radius: 10px; }
.segmented button {
  padding: 6px 16px; background: none; border: 1px solid transparent; border-radius: 8px;
  color: #475467; font-size: 0.9rem; font-weight: 600;
}
.segmented button:hover { color: #101828; }
.segmented button.on { background: #fff; border-color: #d0d5dd; color: #175cd3; }

.stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 0; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
.stats div { display: grid; gap: 4px; padding: 16px 20px; }
.stats div + div { border-left: 1px solid #e4e7ec; }
.stats dt { color: #475467; font-size: 0.9rem; font-weight: 600; }
.stats dd { margin: 0; }
.stats .value { color: #101828; font-size: 1.6rem; font-weight: 700; line-height: 1.2; }
.stats .value span { margin-left: 3px; color: #475467; font-size: 0.95rem; font-weight: 600; }

.grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; transition: opacity 0.15s; }
.dim { opacity: 0.6; }
.panel { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; align-content: start; min-width: 0; padding: 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
.panel-head { display: grid; gap: 4px; }
.panel-head h3 { font-size: 1.1rem; }
.row-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.row-head > div { display: grid; gap: 4px; }
.ghost {
  justify-self: start; padding: 8px 14px; background: #fff; border: 1px solid #d0d5dd; border-radius: 8px;
  color: #344054; font-size: 0.9rem; font-weight: 600; text-decoration: none; white-space: nowrap;
}
.ghost:hover { background: #f9fafb; }
.ghost.small { padding: 6px 12px; font-size: 0.85rem; }
.empty { padding: 24px 0; color: #667085; text-align: center; }
.bests { display: grid; gap: 6px; margin: 0; padding: 0; list-style: none; color: #344054; font-size: 0.92rem; }
.bests li { display: flex; align-items: center; gap: 6px; }
.bests strong { margin-left: auto; color: #101828; }
.dot { width: 8px; height: 8px; border-radius: 50%; flex: none; }
.body-grid { display: grid; gap: 14px; }
.body-value { display: flex; align-items: baseline; gap: 8px; color: #475467; font-size: 0.92rem; }
.body-value strong { color: #101828; font-size: 1.05rem; }
.change { color: #667085; font-size: 0.85rem; }

details summary { width: fit-content; color: #475467; font-size: 0.88rem; font-weight: 600; cursor: pointer; }
details summary:hover, details[open] summary { color: #175cd3; }
/* 표 모양은 styles/table.css. 여기에는 대시보드 표에만 필요한 것 */
.table-wrap { margin-top: 10px; }
/* 1RM 표는 종목 칸을 여러 줄로 합친다. 둘째 줄부터는 날짜 칸이 첫 칸이어도 왼쪽 선을 남긴다 */
.grid-table .group { background: #fcfcfd; vertical-align: top; }
.grid-table .group.last { border-bottom: 0; }
.grid-table .cont > :first-child { border-left: 1px solid #eaecf0; }

.action:focus-visible, .ghost:focus-visible, .segmented button:focus-visible, details summary:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

@media (max-width: 820px) {
  .overview { grid-template-columns: 1fr; }
  .side { grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-rows: auto; }
  .today { grid-column: 1 / -1; }
  .grid { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 480px) {
  .stats { grid-template-columns: 1fr; }
  .stats div + div { border-left: 0; border-top: 1px solid #e4e7ec; }
  .big { font-size: 1.6rem; }
}
</style>
