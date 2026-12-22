<script setup>
import { computed, onMounted, ref } from 'vue'
import { deleteBodyComposition, getBodyCompositions } from '@/api/bodyMetrics'
import SegmentRadar from '@/components/body/SegmentRadar.vue'
import ChartCanvas from '@/components/dashboard/ChartCanvas.vue'
import { METRICS, formatChange, formatValue, shortDate } from '@/utils/bodyComposition'
import { errorMessage } from '@/utils/labels'

const LINE_COLOR = '#257de0'

const records = ref([]) // 측정일 오름차순
const loading = ref(true)
const error = ref('')
const deleteError = ref('')
const deletingId = ref(null)
const selectedKey = ref('weight_kg')
const newestFirst = computed(() => [...records.value].reverse())

// 항목마다 값이 있는 기록만 모은다. 점수나 부위별 분석은 없는 기록도 있다.
const rowsWith = (key) => records.value.filter((item) => item[key] !== null && item[key] !== undefined)

// 화살표 색: 좋아지면 초록, 나빠지면 빨강, 좋고 나쁨이 없는 항목(체중·BMI)은 회색
function tone(metric, diff) {
  if (Number(diff.toFixed(metric.digits)) === 0) return 'same'
  if (!metric.better) return 'neutral'
  return (diff > 0) === (metric.better === 'up') ? 'good' : 'bad'
}

const cards = computed(() => METRICS.map((metric) => {
  const rows = rowsWith(metric.key)
  const latest = rows.at(-1)
  const previous = rows.at(-2)
  if (!latest) return { ...metric, value: '-', change: '', tone: 'none', note: '기록 없음' }
  const value = formatValue(latest[metric.key], metric.unit, metric.digits)
  // 최근 측정에 이 항목이 없으면 어느 날 값인지 알려 준다
  const when = latest.measured_at === records.value.at(-1).measured_at ? '' : `${shortDate(latest.measured_at)} 측정값`
  if (!previous) return { ...metric, value, when, change: '', tone: 'none', note: '비교할 이전 기록이 없어요' }
  const diff = latest[metric.key] - previous[metric.key]
  const result = tone(metric, diff)
  return { ...metric, value, when, change: formatChange(diff, metric.unit, metric.digits), tone: result, note: '' }
}))

const selected = computed(() => METRICS.find((metric) => metric.key === selectedKey.value))
const chartRows = computed(() => rowsWith(selectedKey.value))
const chart = computed(() => ({
  labels: chartRows.value.map((item) => shortDate(item.measured_at)),
  datasets: [{ label: selected.value.label, data: chartRows.value.map((item) => item[selectedKey.value]), color: LINE_COLOR }],
}))
// 처음 기록부터 지금까지 얼마나 바뀌었는지. 색은 위 카드와 같은 규칙(tone)
const sinceFirst = computed(() => {
  const rows = chartRows.value
  if (rows.length < 2) return null
  const metric = selected.value
  const diff = rows.at(-1)[metric.key] - rows[0][metric.key]
  return { date: shortDate(rows[0].measured_at), change: formatChange(diff, metric.unit, metric.digits), tone: tone(metric, diff) }
})

// 부위별 분석이 있는 마지막 기록과 그 앞 기록
const segmentRows = computed(() => rowsWith('segmental_muscle'))

async function load() {
  loading.value = true; error.value = ''
  try {
    records.value = (await getBodyCompositions()).data
    if (rowsWith('inbody_score').length) selectedKey.value = 'inbody_score'
  } catch (e) { error.value = errorMessage(e, '체성분 기록을 불러오지 못했습니다.') }
  finally { loading.value = false }
}

async function remove(item) {
  if (!window.confirm(`${item.measured_at} 측정 기록을 삭제할까요?\n삭제한 기록은 되돌릴 수 없어요.`)) return
  deletingId.value = item.id; deleteError.value = ''
  try {
    await deleteBodyComposition(item.id)
    records.value = records.value.filter((record) => record.id !== item.id)
  } catch (e) {
    // 이미 지워진 기록이면 목록에서만 뺀다
    if (e.response?.status === 404) records.value = records.value.filter((record) => record.id !== item.id)
    else deleteError.value = errorMessage(e, '기록을 삭제하지 못했습니다.')
  } finally { deletingId.value = null }
}
onMounted(load)
</script>

<template>
  <main>
    <h1>체성분 기록</h1>
    <div class="row actions">
      <RouterLink class="button primary" to="/body-compositions/upload">인바디 이미지로 추가</RouterLink>
      <RouterLink class="button" to="/body-compositions/confirm">직접 입력</RouterLink>
    </div>
    <p v-if="loading">불러오는 중...</p>
    <section v-else-if="error" class="card">
      <p class="error" role="alert">{{ error }}</p>
      <button type="button" @click="load">다시 시도</button>
    </section>
    <p v-else-if="!records.length" class="card">아직 기록이 없어요. 인바디 결과지를 올리면 숫자를 읽어 드립니다.</p>
    <template v-else>
      <section class="card">
        <div class="row between">
          <h2>이전 측정과 비교</h2>
          <span class="muted">최근 측정 {{ newestFirst[0].measured_at }}</span>
        </div>
        <p class="muted hint">항목을 누르면 아래 그래프가 바뀌어요.</p>
        <div class="metrics" role="group" aria-label="그래프로 볼 항목">
          <button
            v-for="card in cards" :key="card.key" type="button" class="metric"
            :class="{ selected: card.key === selectedKey }" :aria-pressed="card.key === selectedKey"
            @click="selectedKey = card.key"
          >
            <span class="muted label">{{ card.label }}</span>
            <strong>{{ card.value }}</strong>
            <span v-if="card.change" class="change" :class="card.tone">{{ card.change }}</span>
            <span v-if="card.note" class="muted note">{{ card.note }}</span>
            <span v-if="card.when" class="muted note">{{ card.when }}</span>
          </button>
        </div>
        <div class="row between chart-head">
          <h3>{{ selected.label }} 변화</h3>
          <span v-if="sinceFirst" class="muted since">
            처음({{ sinceFirst.date }}) 대비 <span class="change" :class="sinceFirst.tone">{{ sinceFirst.change }}</span>
          </span>
        </div>
        <ChartCanvas
          v-if="chartRows.length" type="line" point-labels :height="240"
          :labels="chart.labels" :datasets="chart.datasets" :unit="selected.unit"
          :label="`${selected.label} 변화 그래프. 아래 표에 같은 숫자가 있습니다.`"
        />
        <p v-else class="muted">{{ selected.label }} 기록이 아직 없어요. 결과지를 올리거나 직접 입력하면 그래프가 생겨요.</p>
      </section>

      <section class="card">
        <h2>부위별 근육 분석</h2>
        <p class="muted hint">안쪽부터 표준이하, 표준, 표준이상이에요.</p>
        <SegmentRadar v-if="segmentRows.length" :current="segmentRows.at(-1)" :previous="segmentRows.at(-2) ?? null" />
        <p v-else class="muted">부위별 근육 분석이 있는 기록이 아직 없어요. 결과지를 올리거나 직접 입력하면 몸통·팔·다리 등급을 보여 드려요.</p>
      </section>

      <section class="card">
        <h2>전체 기록</h2>
        <p v-if="deleteError" class="error" role="alert">{{ deleteError }}</p>
        <div class="table-wrap">
          <table class="grid-table">
            <thead>
              <tr>
                <th scope="col">측정일</th>
                <th v-for="metric in METRICS" :key="metric.key" scope="col" class="num">{{ metric.unit && metric.unit !== '점' ? `${metric.label}(${metric.unit})` : metric.label }}</th>
                <th scope="col" class="center">입력</th>
                <th scope="col"><span class="sr-only">삭제</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in newestFirst" :key="item.id">
                <td>{{ item.measured_at }}</td>
                <td v-for="metric in METRICS" :key="metric.key" class="num">{{ formatValue(item[metric.key], '', metric.digits) }}</td>
                <td class="center">{{ item.source === 'IMAGE' ? '이미지' : '직접' }}</td>
                <td class="center">
                  <button
                    type="button" class="delete" :disabled="deletingId === item.id"
                    :aria-label="`${item.measured_at} 기록 삭제`" @click="remove(item)"
                  >{{ deletingId === item.id ? '삭제 중...' : '삭제' }}</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped src="@/styles/table.css"></style>
<style scoped>
.actions { margin-bottom: 16px; }
.hint { margin: 4px 0 12px; font-size: 0.9rem; }
.metrics { display: grid; grid-template-columns: repeat(auto-fill, minmax(128px, 1fr)); gap: 8px; }
.metric { display: grid; gap: 2px; align-content: start; padding: 12px; text-align: left; border: 1px solid #e4e7ec; border-radius: 10px; }
.metric.selected { border: 2px solid #175cd3; padding: 11px; background: #f5f9ff; }
.metric .label { font-size: 0.85rem; }
.metric strong { font-size: 1.35rem; }
.metric .note { font-size: 0.8rem; }
.change { font-weight: 600; font-size: 0.9rem; color: #475467; }
.change.good { color: #067647; }
.change.bad { color: #b42318; }
.chart-head { margin: 20px 0 4px; }
.since .change { margin-left: 2px; }
.table-wrap { margin-top: 12px; } /* 표 모양은 styles/table.css */
.delete { padding: 4px 10px; font-size: 0.85rem; color: #b42318; border-color: #fda29b; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
</style>
