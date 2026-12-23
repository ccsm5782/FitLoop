<script setup>
// 한 달 운동 달력: 계획한 날, 운동한 날, 하지 않은 날을 한눈에 보고 날짜를 누르면 아래에 자세히 보여 준다
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { getDashboardCalendar } from '@/api/dashboard'
import { errorMessage } from '@/utils/labels'
import { MAX_SHIFT_DAYS, daysBetween } from '@/utils/schedule'

const WEEKDAYS = ['월', '화', '수', '목', '금', '토', '일']
// 범례 순서이기도 하다. moved는 그 달에 있을 때만 범례에 보인다
const STATES = { done: '수행', planned: '예정', missed: '안 함', moved: '다른 날 수행' }

const data = ref(null)
const loading = ref(true)
const error = ref('')
const selected = ref(null) // 'YYYY-MM-DD'

const pad = (number) => String(number).padStart(2, '0')
const parts = (text) => text.split('-').map(Number)
function dateLabel(text) {
  const [year, month, day] = parts(text)
  return `${month}월 ${day}일 (${'일월화수목금토'[new Date(year, month - 1, day).getDay()]})`
}
const kg = (value) => `${Number(value).toLocaleString('ko-KR', { maximumFractionDigits: 1 })}kg`

async function load(month) {
  loading.value = true
  error.value = ''
  try {
    data.value = (await getDashboardCalendar(month)).data
    const { today, month: shown, days } = data.value
    // 이번 달이면 오늘을, 다른 달이면 기록이 있는 첫날을 골라 둔다
    selected.value = today.startsWith(shown) ? today : (days[0]?.date ?? null)
  } catch (e) {
    error.value = errorMessage(e, '달력을 불러오지 못했어요.')
  } finally {
    loading.value = false
  }
}
load()

const title = computed(() => {
  const [year, month] = parts(data.value.month)
  return `${year}년 ${month}월`
})
const isThisMonth = computed(() => data.value?.today.startsWith(data.value.month))

function shift(delta) {
  const [year, month] = parts(data.value.month)
  const next = new Date(year, month - 1 + delta, 1)
  load(`${next.getFullYear()}-${pad(next.getMonth() + 1)}`)
}

const byDate = computed(() => Object.fromEntries((data.value?.days ?? []).map((day) => [day.date, day])))

// 월요일부터 시작하는 칸. 1일 앞은 빈칸으로 채운다
const cells = computed(() => {
  if (!data.value) return []
  const [year, month] = parts(data.value.month)
  const lead = (new Date(year, month - 1, 1).getDay() + 6) % 7
  const count = new Date(year, month, 0).getDate()
  return [
    ...Array.from({ length: lead }, (_, index) => ({ key: `blank-${index}` })),
    ...Array.from({ length: count }, (_, index) => {
      const date = `${data.value.month}-${pad(index + 1)}`
      return { key: date, date, day: index + 1, info: byDate.value[date] ?? null }
    }),
  ]
})

// 그날 칸 아래에 적을 운동 이름: 한 운동이 있으면 그것, 없으면 계획
const cellTitle = (info) => info.sessions[0]?.title ?? info.workout_day?.title ?? ''

const counts = computed(() => {
  const result = { done: 0, planned: 0, missed: 0, moved: 0 }
  for (const day of data.value?.days ?? []) result[day.state] += 1
  return result
})
const legend = computed(() => Object.entries(STATES).filter(([key]) => key !== 'moved' || counts.value.moved))

function cellLabel(cell) {
  const { info } = cell
  const name = cellTitle(info)
  const today = cell.date === data.value.today ? '오늘, ' : ''
  return `${dateLabel(cell.date)}, ${today}${name}, ${STATES[info.state]}`
}

const detail = computed(() => (selected.value ? byDate.value[selected.value] ?? null : null))
// 그날 한 운동이 그날 계획과 다르면(밀린 운동을 한 날) 그날 계획도 따로 알려 준다
const pendingPlan = computed(() => {
  const info = detail.value
  if (!info?.workout_day || info.state !== 'done') return null
  return info.sessions.some((item) => item.workout_day_id === info.workout_day.id) ? null : info.workout_day
})
const isToday = computed(() => selected.value === data.value?.today)
// 아직 할 수 있는 지난 운동(시작해 뒀거나 2일 안)이면 플랜 화면으로 안내한다. 보관된 플랜의 운동은 할 수 없다
const canDoLate = computed(() => {
  const { plan, today } = data.value ?? {}
  if (!plan || !detail.value?.workout_day || selected.value < plan.start_date) return false
  return detail.value.workout_day.status === 'IN_PROGRESS' || daysBetween(selected.value, today) <= MAX_SHIFT_DAYS
})
</script>

<template>
  <section class="calendar" aria-labelledby="calendar-title" :aria-busy="loading">
    <div class="head">
      <h2 id="calendar-title">운동 달력</h2>
      <div v-if="data" class="nav">
        <!-- 화살표 자리가 바뀌지 않게 왼쪽에 둔다 -->
        <button v-if="!isThisMonth" type="button" class="this-month" :disabled="loading" @click="load()">이번 달</button>
        <button type="button" class="icon" aria-label="이전 달" :disabled="loading" @click="shift(-1)">
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12 5l-5 5 5 5" /></svg>
        </button>
        <p class="month" aria-live="polite">{{ title }}</p>
        <button type="button" class="icon" aria-label="다음 달" :disabled="loading" @click="shift(1)">
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M8 5l5 5-5 5" /></svg>
        </button>
      </div>
    </div>

    <p v-if="!data && loading" class="muted">달력을 불러오는 중...</p>
    <div v-else-if="!data" class="failed">
      <p class="error" role="alert">{{ error }}</p>
      <button type="button" @click="load()">다시 시도</button>
    </div>

    <template v-else>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="grid" :class="{ dim: loading }">
        <span v-for="name in WEEKDAYS" :key="name" class="weekday" aria-hidden="true">{{ name }}</span>
        <template v-for="cell in cells" :key="cell.key">
          <span v-if="!cell.date" />
          <button
            v-else-if="cell.info" type="button" class="cell"
            :class="[cell.info.state, { today: cell.date === data.today, selected: cell.date === selected }]"
            :aria-label="cellLabel(cell)" :aria-pressed="cell.date === selected" @click="selected = cell.date"
          >
            <span class="num">{{ cell.day }}</span>
            <span class="name">{{ cellTitle(cell.info) }}</span>
          </button>
          <span v-else class="cell rest" :class="{ today: cell.date === data.today }">
            <span class="num">{{ cell.day }}</span>
          </span>
        </template>
      </div>

      <ul class="legend">
        <li v-for="[key, name] in legend" :key="key">
          <span class="swatch" :class="key" aria-hidden="true" /><span>{{ name }} <strong>{{ counts[key] }}</strong>일</span>
        </li>
      </ul>

      <div class="detail" aria-live="polite">
        <template v-if="detail">
          <p class="detail-head">
            <strong>{{ dateLabel(detail.date) }}</strong>
            <span class="tag" :class="detail.state">{{ detail.state === 'planned' && detail.workout_day.status === 'IN_PROGRESS' ? '진행 중' : STATES[detail.state] }}</span>
          </p>
          <template v-if="detail.state === 'done'">
            <p v-for="item in detail.sessions" :key="item.id" class="line">
              <span><strong>{{ item.title }}</strong> 볼륨 {{ kg(item.volume_kg) }}</span>
              <RouterLink class="link" :to="`/workout/sessions/${item.id}`">기록 보기</RouterLink>
            </p>
            <p v-if="pendingPlan" class="line muted">
              이날 계획한 {{ pendingPlan.title }}은 {{ pendingPlan.done_on ? `${dateLabel(pendingPlan.done_on)}에 했어요.` : '아직 하지 않았어요.' }}
            </p>
          </template>
          <p v-else-if="detail.state === 'planned'" class="line">
            <span><strong>{{ detail.workout_day.title }}</strong> {{ isToday ? '오늘 할 운동이에요.' : '할 예정이에요.' }}</span>
            <RouterLink class="link" :to="isToday ? '/workout/today' : '/plans'">{{ isToday ? '오늘의 운동' : '플랜 보기' }}</RouterLink>
          </p>
          <p v-else-if="detail.state === 'moved'" class="line">
            <span><strong>{{ detail.workout_day.title }}</strong> 계획을 {{ dateLabel(detail.workout_day.done_on) }}에 했어요.</span>
          </p>
          <p v-else class="line">
            <span><strong>{{ detail.workout_day.title }}</strong> 계획을 하지 않았어요.</span>
            <RouterLink v-if="canDoLate" class="link" to="/plans">플랜 보기</RouterLink>
          </p>
        </template>
        <!-- 기록이 없는 날: 플랜이 없거나 끝났으면 쉬는 날이 아니라 플랜을 만들라고 안내한다 -->
        <p v-else-if="selected && !data.plan" class="line">
          <span class="muted">아직 플랜이 없어서 운동할 날이 없어요.</span>
          <RouterLink class="link" to="/plans">플랜 만들기</RouterLink>
        </p>
        <p v-else-if="selected && selected > data.plan.end_date" class="line">
          <span class="muted">{{ dateLabel(data.plan.end_date) }}에 플랜이 끝났어요.</span>
          <RouterLink class="link" to="/plans">새 플랜 만들기</RouterLink>
        </p>
        <p v-else-if="selected" class="line muted">{{ dateLabel(selected) }}은 쉬는 날이에요.</p>
        <p v-else class="line muted">이 달에는 계획이나 운동 기록이 없어요.</p>
      </div>
    </template>
  </section>
</template>

<style scoped>
p { margin: 0; }
.calendar { display: grid; gap: 14px; align-content: start; padding: 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
.head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; }
h2 { margin: 0; color: #101828; font-size: 1.15rem; }
.nav { display: flex; align-items: center; gap: 6px; }
.month { min-width: 92px; color: #101828; font-weight: 700; text-align: center; }
.icon, .this-month {
  display: grid; place-items: center; height: 32px; padding: 0; background: #fff;
  border: 1px solid #d0d5dd; border-radius: 8px; color: #344054; cursor: pointer;
}
.icon { width: 32px; }
.icon svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.this-month { padding: 0 10px; font: inherit; font-size: 0.85rem; font-weight: 600; }
.icon:hover, .this-month:hover { background: #f9fafb; }
.icon:disabled, .this-month:disabled { opacity: 0.5; cursor: default; }

.grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 4px; transition: opacity 0.15s; }
.dim { opacity: 0.55; }
.weekday { padding-bottom: 4px; color: #667085; font-size: 0.8rem; font-weight: 600; text-align: center; }

.cell {
  display: flex; flex-direction: column; align-items: center; gap: 4px; min-width: 0; min-height: 62px;
  padding: 6px 2px; background: none; border: 1px solid transparent; border-radius: 10px; font: inherit; color: inherit;
}
button.cell { cursor: pointer; }
button.cell:hover { background: #f9fafb; }
.cell.selected { background: #eff6ff; border-color: #b2ddff; }
.num {
  display: grid; place-items: center; width: 30px; height: 30px; border-radius: 50%;
  color: #344054; font-size: 0.9rem; font-weight: 600; box-sizing: border-box;
}
.rest .num { color: #98a2b3; font-weight: 500; }
.name { max-width: 100%; overflow: hidden; color: #475467; font-size: 0.7rem; white-space: nowrap; text-overflow: ellipsis; }

/* 상태: 수행은 채운 원, 예정은 점선 원, 안 함은 빨간 원에 줄 긋기, 다른 날 수행은 회색 원 */
.done .num { background: #175cd3; color: #fff; }
.done .name { color: #175cd3; font-weight: 600; }
.planned .num { background: #fff; border: 1.5px dashed #84adff; color: #175cd3; }
.missed .num { background: #fef3f2; border: 1px solid #fecdca; color: #b42318; text-decoration: line-through; }
.missed .name { color: #b42318; }
.moved .num { background: #f2f4f7; border: 1px solid #e4e7ec; color: #475467; }
.moved .name { color: #667085; }
/* 오늘: 원 바깥에 파란 고리 */
.today .num { box-shadow: 0 0 0 2px #fff, 0 0 0 4px #175cd3; }

.legend { display: flex; flex-wrap: wrap; gap: 6px 16px; margin: 0; padding: 12px 0 0; border-top: 1px solid #f2f4f7; list-style: none; color: #475467; font-size: 0.85rem; }
.legend li { display: inline-flex; align-items: center; gap: 6px; }
.legend strong { color: #101828; }
.swatch { width: 12px; height: 12px; border-radius: 50%; box-sizing: border-box; }
.swatch.done { background: #175cd3; }
.swatch.planned { border: 1.5px dashed #84adff; }
.swatch.missed { background: #fef3f2; border: 1px solid #f97066; }
.swatch.moved { background: #f2f4f7; border: 1px solid #d0d5dd; }

.detail { display: grid; gap: 8px; min-height: 72px; align-content: start; padding: 14px 16px; background: #f9fafb; border-radius: 12px; }
.detail-head { display: flex; align-items: center; gap: 8px; color: #101828; }
.tag { padding: 2px 8px; border-radius: 999px; font-size: 0.78rem; font-weight: 700; }
.tag.done { background: #175cd3; color: #fff; }
.tag.planned { background: #eff6ff; color: #175cd3; }
.tag.missed { background: #fef3f2; color: #b42318; }
.tag.moved { background: #f2f4f7; color: #475467; }
.line { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px 12px; color: #344054; font-size: 0.92rem; }
.line strong { color: #101828; }
.link { color: #175cd3; font-size: 0.88rem; font-weight: 600; text-decoration: none; white-space: nowrap; }
.link:hover { text-decoration: underline; }
.muted { color: #667085; }
.error { color: #b42318; }
.failed { display: grid; gap: 10px; justify-items: start; }
.failed button { padding: 8px 14px; background: #fff; border: 1px solid #d0d5dd; border-radius: 8px; font: inherit; cursor: pointer; }

button:focus-visible, .link:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

@media (max-width: 480px) {
  .calendar { padding: 16px 12px; }
  .cell { min-height: 46px; padding: 4px 0; }
  .name { display: none; }
  .num { width: 28px; height: 28px; font-size: 0.85rem; }
}
</style>
