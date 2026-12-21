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
})

// 차트 색과 글자색 (dataviz 기본 팔레트, 밝은 화면에서 검증된 1~3번)
const INK = '#475467'
const GRID = '#eaecf0'

const canvas = ref(null)
let chart = null

function format(value) {
  return `${Number(value).toLocaleString('ko-KR', { maximumFractionDigits: 1 })}${props.unit}`
}

function config() {
  const valueAxis = {
    beginAtZero: props.type === 'bar',
    grid: { color: GRID },
    border: { display: false },
    ticks: { color: INK, callback: (value) => format(value), maxTicksLimit: 5 },
  }
  const categoryAxis = { grid: { display: false }, ticks: { color: INK, maxRotation: 0, autoSkip: true } }
  return {
    type: props.type,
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
watch(() => [props.labels, props.datasets], render, { deep: true })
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
