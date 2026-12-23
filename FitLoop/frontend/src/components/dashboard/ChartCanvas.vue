<script setup>
// Chart.js를 감싼 작은 컴포넌트. 데이터가 바뀌면 차트를 다시 그린다.
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  BarController, BarElement, CategoryScale, Chart, Filler, Legend, LinearScale,
  LineController, LineElement, PointElement, Tooltip,
} from 'chart.js'

Chart.register(
  BarController, BarElement, CategoryScale, Filler, Legend, LinearScale,
  LineController, LineElement, PointElement, Tooltip,
)

const props = defineProps({
  type: { type: String, required: true }, // 'line' | 'bar'
  labels: { type: Array, required: true },
  datasets: { type: Array, required: true },
  unit: { type: String, default: '' },
  horizontal: { type: Boolean, default: false },
  height: { type: Number, default: 220 },
  label: { type: String, required: true }, // 화면 낭독기용 설명
  pointLabels: { type: Boolean, default: false }, // 선 그래프 점 위에 값을 적는다
  // 세로 막대: 막대 하나에 줄 폭(px). 막대가 많아 칸을 넘으면 옆으로 밀어서 본다 (0이면 칸에 맞춰 줄인다)
  barSpace: { type: Number, default: 0 },
  scrollToEnd: { type: Boolean, default: false }, // 옆으로 밀 때 처음에는 가장 최근(오른쪽 끝)을 보여 준다
  // 가로 막대: 보이는 높이(px). height가 더 크면 위아래로 밀어서 본다 (0이면 끝까지 보여 준다)
  maxHeight: { type: Number, default: 0 },
  // 값 축(눈금)을 숨긴다. 값은 막대에 마우스를 올렸을 때만 보인다 (위아래로 밀어도 눈금이 사라지는 일이 없다)
  hideValueAxis: { type: Boolean, default: false },
})

// 차트 색과 글자색 (dataviz 기본 팔레트, 밝은 화면에서 검증된 1~3번)
const INK = '#475467'
const GRID = '#eaecf0'

const canvas = ref(null)
const scroller = ref(null)
const overflowX = ref(false)
const overflowY = ref(false)
const axisTicks = ref([]) // 옆으로 밀어도 남겨 둘 값 축 글자
const axisWidth = ref(0)
let chart = null

function format(value) {
  return `${Number(value).toLocaleString('ko-KR', { maximumFractionDigits: 1 })}${props.unit}`
}

// 점이 많으면 글자가 겹치므로 처음, 끝, 가장 큰 값, 가장 작은 값에만 적는다
const ALL_LABELS_UP_TO = 8
function labelIndexes(values) {
  const filled = values.map((value, index) => [value, index]).filter(([value]) => value !== null && value !== undefined)
  if (filled.length <= ALL_LABELS_UP_TO) return new Set(filled.map(([, index]) => index))
  const sorted = [...filled].sort((a, b) => a[0] - b[0])
  return new Set([filled[0][1], filled.at(-1)[1], sorted[0][1], sorted.at(-1)[1]])
}

const pointLabelPlugin = {
  id: 'fitloopPointLabels',
  afterDatasetsDraw(chart) {
    const { ctx } = chart
    chart.data.datasets.forEach((dataset, datasetIndex) => {
      const meta = chart.getDatasetMeta(datasetIndex)
      if (meta.hidden) return
      const shown = labelIndexes(dataset.data)
      ctx.save()
      ctx.fillStyle = INK
      ctx.font = `600 12px ${Chart.defaults.font.family}`
      ctx.textAlign = 'center'
      ctx.textBaseline = 'bottom'
      meta.data.forEach((point, index) => {
        if (shown.has(index)) ctx.fillText(format(dataset.data[index]), point.x, point.y - 8)
      })
      ctx.restore()
    })
  },
}

// 차트를 다시 그릴 때마다 값 축 위치를 읽어 와서, 옆으로 밀 때 고정해 둘 글자를 맞춘다
const axisSyncPlugin = {
  id: 'fitloopAxisSync',
  afterUpdate(chart) {
    if (!props.barSpace || props.horizontal) return
    const scale = chart.scales.y
    axisWidth.value = chart.chartArea.left
    axisTicks.value = scale.ticks.map((tick) => ({ label: format(tick.value), top: scale.getPixelForValue(tick.value) }))
    nextTick(measure)
  },
}

function config() {
  const values = props.datasets.flatMap((item) => item.data).filter((value) => value !== null && value !== undefined)
  const valueAxis = {
    display: !props.hideValueAxis,
    // 눈금이 없으면 가장 긴 막대가 칸 끝까지 닿게 한다
    max: props.hideValueAxis && values.length ? Math.max(...values) : undefined,
    beginAtZero: props.type === 'bar',
    grid: { color: GRID },
    border: { display: false },
    ticks: { color: INK, callback: (value) => format(value), maxTicksLimit: 5 },
  }
  const categoryAxis = {
    grid: { display: false },
    ticks: { color: INK, maxRotation: 0, autoSkip: !props.barSpace },
    // 막대는 양 끝 막대가 잘리지 않게, 점 글자는 축 글자와 겹치지 않게 안쪽으로 들인다
    offset: props.type === 'bar' || props.pointLabels,
  }
  const plugins = [axisSyncPlugin]
  if (props.pointLabels) plugins.push(pointLabelPlugin)
  return {
    type: props.type,
    plugins,
    data: {
      labels: props.labels,
      datasets: props.datasets.map((item) => ({
        borderColor: item.color,
        backgroundColor: item.color,
        borderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
        pointBackgroundColor: item.color,
        pointBorderColor: '#fff',
        pointBorderWidth: 2,
        borderRadius: 4,
        maxBarThickness: 28,
        spanGaps: true,
        tension: 0.25,
        ...item,
      })),
    },
    options: {
      indexAxis: props.horizontal ? 'y' : 'x',
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      // 맨 위 점의 글자와 가로 막대의 둥근 끝이 잘리지 않게 여백을 둔다
      layout: { padding: { top: props.pointLabels ? 22 : 0, right: props.hideValueAxis ? 8 : 0 } },
      // 막대 위가 아니라 그 줄(가로 막대) 또는 그 날짜(세로 막대·선)에 마우스만 올려도 값이 뜬다
      interaction: { mode: 'index', axis: props.horizontal ? 'y' : 'x', intersect: false },
      plugins: {
        // 계열이 둘 이상일 때만 범례를 보여 준다
        legend: {
          display: props.datasets.length > 1,
          position: 'top',
          align: 'start',
          labels: { color: INK, usePointStyle: true, boxWidth: 8, boxHeight: 8 },
        },
        // 값 상자: FitLoop 카드처럼 흰 바탕, 회색 테두리, 둥근 모서리
        tooltip: {
          backgroundColor: '#fff',
          borderColor: '#d0d5dd',
          borderWidth: 1,
          cornerRadius: 8,
          padding: 10,
          titleColor: '#101828',
          titleFont: { weight: '700' },
          bodyColor: '#344054',
          displayColors: props.datasets.length > 1,
          usePointStyle: true,
          boxPadding: 4,
          callbacks: {
            label: (context) => {
              const value = props.horizontal ? context.parsed.x : context.parsed.y
              return `${context.dataset.label}: ${format(value)}`
            },
          },
        },
      },
      scales: props.horizontal ? { x: valueAxis, y: categoryAxis } : { x: categoryAxis, y: valueAxis },
    },
  }
}

const hintText = computed(() => {
  if (overflowX.value) return '옆으로 밀어서 다른 날짜도 볼 수 있어요.'
  return overflowY.value ? '위아래로 밀어서 나머지도 볼 수 있어요.' : ''
})

// 막대가 많으면 차트를 칸보다 넓게 그린다 (값 축 자리 64px 포함)
const minWidth = computed(() => (props.barSpace && !props.horizontal ? props.labels.length * props.barSpace + 64 : 0))

function measure() {
  const el = scroller.value
  if (!el) return
  overflowX.value = el.scrollWidth > el.clientWidth + 1
  overflowY.value = el.scrollHeight > el.clientHeight + 1
}

function render() {
  chart?.destroy()
  chart = new Chart(canvas.value, config())
  nextTick(() => {
    measure()
    if (props.scrollToEnd && scroller.value) scroller.value.scrollLeft = scroller.value.scrollWidth
  })
}

// 마우스로 끌어서 밀기 (터치는 브라우저가 알아서 밀어 준다)
let drag = null
const dragging = ref(false)
function startDrag(event) {
  if (event.pointerType !== 'mouse' || event.button !== 0 || !(overflowX.value || overflowY.value)) return
  drag = { x: event.clientX, y: event.clientY, left: scroller.value.scrollLeft, top: scroller.value.scrollTop }
  dragging.value = true
  scroller.value.setPointerCapture(event.pointerId)
}
function moveDrag(event) {
  if (!drag) return
  scroller.value.scrollLeft = drag.left - (event.clientX - drag.x)
  scroller.value.scrollTop = drag.top - (event.clientY - drag.y)
}
function endDrag() {
  drag = null
  dragging.value = false
}

let observer = null
onMounted(() => {
  render()
  observer = new ResizeObserver(measure)
  observer.observe(scroller.value)
})
watch(() => [props.labels, props.datasets, props.unit], render, { deep: true })
onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.destroy()
})
</script>

<template>
  <div class="frame">
    <div
      ref="scroller" class="scroller" :class="{ 'can-drag': overflowX || overflowY, dragging }"
      :style="maxHeight ? { maxHeight: `${maxHeight}px` } : null"
      @pointerdown="startDrag" @pointermove="moveDrag" @pointerup="endDrag" @pointercancel="endDrag"
    >
      <div class="chart" :style="{ height: `${height}px`, minWidth: minWidth ? `${minWidth}px` : null }">
        <canvas ref="canvas" role="img" :aria-label="label" />
      </div>
    </div>
    <!-- 옆으로 밀어도 값 축 글자는 왼쪽에 남긴다 -->
    <div v-if="overflowX && axisTicks.length" class="y-axis" :style="{ width: `${axisWidth}px`, height: `${height}px` }" aria-hidden="true">
      <span v-for="tick in axisTicks" :key="tick.label" :style="{ top: `${tick.top}px` }">{{ tick.label }}</span>
    </div>
    <p v-if="hintText" class="hint">{{ hintText }}</p>
  </div>
</template>

<style scoped>
.frame { position: relative; width: 100%; }
.scroller { overflow: auto; overscroll-behavior-x: contain; scrollbar-width: thin; scrollbar-color: #d0d5dd transparent; }
.can-drag { cursor: grab; }
.dragging { cursor: grabbing; user-select: none; }
.chart { position: relative; width: 100%; }
.y-axis { position: absolute; top: 0; left: 0; background: linear-gradient(90deg, #fff 85%, rgba(255, 255, 255, 0)); pointer-events: none; }
.y-axis span {
  position: absolute; right: 10px; transform: translateY(-50%);
  color: #475467; font: 12px 'Helvetica Neue', 'Helvetica', 'Arial', sans-serif; white-space: nowrap;
}
.hint { margin: 6px 0 0; color: #667085; font-size: 0.8rem; text-align: right; }
</style>
