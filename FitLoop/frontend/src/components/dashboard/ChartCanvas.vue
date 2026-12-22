<script setup>
// Chart.js를 감싼 작은 컴포넌트. 데이터가 바뀌면 차트를 다시 그린다.
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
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
})

// 차트 색과 글자색 (dataviz 기본 팔레트, 밝은 화면에서 검증된 1~3번)
const INK = '#475467'
const GRID = '#eaecf0'

const canvas = ref(null)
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

function config() {
  const valueAxis = {
    beginAtZero: props.type === 'bar',
    grid: { color: GRID },
    border: { display: false },
    ticks: { color: INK, callback: (value) => format(value), maxTicksLimit: 5 },
  }
  const categoryAxis = {
    grid: { display: false },
    ticks: { color: INK, maxRotation: 0, autoSkip: true },
    offset: props.pointLabels, // 양 끝 점의 값이 축 글자와 겹치지 않게 안쪽으로 들인다
  }
  return {
    type: props.type,
    plugins: props.pointLabels ? [pointLabelPlugin] : [],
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
      // 맨 위 점과 양 끝 점의 글자가 잘리지 않게 여백을 둔다
      layout: { padding: props.pointLabels ? { top: 22 } : 0 },
      interaction: { mode: props.horizontal ? 'nearest' : 'index', intersect: false },
      plugins: {
        // 계열이 둘 이상일 때만 범례를 보여 준다
        legend: {
          display: props.datasets.length > 1,
          position: 'top',
          align: 'start',
          labels: { color: INK, usePointStyle: true, boxWidth: 8, boxHeight: 8 },
        },
        tooltip: {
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

function render() {
  chart?.destroy()
  chart = new Chart(canvas.value, config())
}

onMounted(render)
watch(() => [props.labels, props.datasets, props.unit], render, { deep: true })
onBeforeUnmount(() => chart?.destroy())
</script>

<template>
  <div class="chart" :style="{ height: `${height}px` }">
    <canvas ref="canvas" role="img" :aria-label="label" />
  </div>
</template>

<style scoped>
.chart { position: relative; width: 100%; }
</style>
