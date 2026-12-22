<script setup>
// 부위별 근육 분석을 사람 모양 위의 오각형 그래프로 보여 준다.
// 안쪽 칸부터 표준이하, 표준, 표준이상이고, 이전 기록은 점선으로 겹쳐 그린다.
import { computed } from 'vue'
import { LEVEL_BY_VALUE, LEVELS, SEGMENTS, formatChange, formatValue, shortDate } from '@/utils/bodyComposition'

const props = defineProps({
  current: { type: Object, required: true }, // 체성분 기록 하나 (segmental_muscle이 있는 것)
  previous: { type: Object, default: null },
})

const CURRENT = '#257de0'
const PREVIOUS = '#98a2b3'
const CENTER = { x: 170, y: 165 }
const RADIUS = 112

// 오각형은 시계 방향으로 이어야 하므로 방향 순서로 정렬해 둔다
const AROUND = [...SEGMENTS].sort((a, b) => a.angle - b.angle)
function point(degree, radius) {
  const angle = (degree * Math.PI) / 180
  return { x: CENTER.x + radius * Math.cos(angle), y: CENTER.y + radius * Math.sin(angle) }
}
const polygon = (points) => points.map(({ x, y }) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ')
const levelRadius = (level) => (RADIUS * LEVEL_BY_VALUE[level].step) / LEVELS.length

const rings = LEVELS.map((level) => {
  const radius = (RADIUS * level.step) / LEVELS.length
  // 칸 이름은 축이 없는 아래쪽 가운데(두 다리 사이 변)에 적는다
  return { ...level, points: polygon(AROUND.map(({ angle }) => point(angle, radius))), bottom: CENTER.y + radius * Math.cos(Math.PI / 5) }
})
const axes = AROUND.map((segment) => {
  const end = point(segment.angle, RADIUS)
  const text = point(segment.angle, RADIUS + 18)
  const anchor = Math.abs(text.x - CENTER.x) < 1 ? 'middle' : text.x > CENTER.x ? 'start' : 'end'
  return { ...segment, end, text: { x: text.x, y: text.y + (text.y > CENTER.y ? 10 : 4) }, anchor }
})

// 등급이 있는 부위만 꼭짓점으로 쓴다
function shape(record) {
  const parts = record?.segmental_muscle
  if (!parts) return null
  const points = AROUND.map(({ key, label, angle }) => {
    const item = parts[key]
    return item?.level ? { key, label, ...item, ...point(angle, levelRadius(item.level)) } : null
  }).filter(Boolean)
  return points.length ? { points, path: polygon(points) } : null
}
const now = computed(() => shape(props.current))
const before = computed(() => shape(props.previous))

const describe = (item) => (item ? [LEVEL_BY_VALUE[item.level]?.label ?? '등급 없음', formatValue(item.kg, 'kg')].join(' · ') : '기록 없음')

const rows = computed(() => SEGMENTS.map(({ key, label }) => {
  const item = props.current.segmental_muscle?.[key] ?? {}
  const old = props.previous?.segmental_muscle?.[key] ?? null
  const diff = item.kg != null && old?.kg != null ? item.kg - old.kg : null
  const levelChanged = old?.level && item.level && old.level !== item.level
  // 근육량은 늘면 초록(▲), 줄면 빨강(▼)으로 구분한다
  const rounded = diff === null ? 0 : Number(diff.toFixed(1))
  return {
    key, label, item,
    level: LEVEL_BY_VALUE[item.level] ?? null,
    change: formatChange(diff, 'kg', 1),
    direction: rounded > 0 ? 'up' : rounded < 0 ? 'down' : 'same',
    levelChange: levelChanged ? `${LEVEL_BY_VALUE[old.level].label} → ${LEVEL_BY_VALUE[item.level].label}` : '',
    title: `${label}: ${describe(item)}${old ? ` (이전 ${describe(old)})` : ''}`,
  }
}))
const missing = computed(() => rows.value.filter((row) => !row.level).map((row) => row.label))
const summary = computed(() => `부위별 근육 등급. ${rows.value.map((row) => `${row.label} ${row.level?.label ?? '등급 없음'}`).join(', ')}`)
</script>

<template>
  <div class="segment-radar">
    <div class="figure">
      <ul class="legend">
        <li><span class="swatch now" />최근 {{ shortDate(current.measured_at) }}</li>
        <li v-if="before"><span class="swatch before" />이전 {{ shortDate(previous.measured_at) }}</li>
      </ul>
      <svg viewBox="0 0 340 312" role="img" :aria-label="summary">
        <!-- 사람 모양 배경 -->
        <g class="body" aria-hidden="true">
          <circle cx="170" cy="66" r="17" />
          <path d="M147 92 Q170 85 193 92 L199 150 Q197 182 191 198 L149 198 Q143 182 141 150 Z" />
          <line x1="147" y1="100" x2="112" y2="186" />
          <line x1="193" y1="100" x2="228" y2="186" />
          <line class="leg" x1="160" y1="194" x2="152" y2="284" />
          <line class="leg" x1="180" y1="194" x2="188" y2="284" />
        </g>
        <g class="grid" aria-hidden="true">
          <polygon v-for="ring in rings" :key="ring.value" :points="ring.points" />
          <line v-for="axis in axes" :key="axis.key" :x1="CENTER.x" :y1="CENTER.y" :x2="axis.end.x" :y2="axis.end.y" />
          <text v-for="ring in rings" :key="`${ring.value}-text`" class="ring" :x="CENTER.x" :y="ring.bottom - 4" text-anchor="middle">{{ ring.label }}</text>
          <text v-for="axis in axes" :key="`${axis.key}-text`" class="axis" :x="axis.text.x" :y="axis.text.y" :text-anchor="axis.anchor">{{ axis.label }}</text>
        </g>
        <g v-if="before" class="before">
          <polygon :points="before.path" />
          <circle v-for="item in before.points" :key="item.key" :cx="item.x" :cy="item.y" r="4" />
        </g>
        <g v-if="now" class="now">
          <polygon :points="now.path" />
          <g v-for="item in now.points" :key="item.key">
            <circle :cx="item.x" :cy="item.y" r="5" />
            <!-- 마우스를 올리면 부위 이름과 값이 보인다. 점보다 넓게 잡는다 -->
            <circle class="hit" :cx="item.x" :cy="item.y" r="13"><title>{{ rows.find((row) => row.key === item.key).title }}</title></circle>
          </g>
        </g>
      </svg>
      <p v-if="missing.length" class="muted small">등급이 없는 부위({{ missing.join(', ') }})는 그래프에서 뺐어요.</p>
    </div>
    <div class="table-wrap">
    <table class="grid-table">
      <caption class="sr-only">부위별 근육량과 등급</caption>
      <thead>
        <tr><th scope="col">부위</th><th scope="col">등급</th><th scope="col" class="num">근육량</th><th scope="col" class="num">이전 대비</th></tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.key">
          <th scope="row">{{ row.label }}</th>
          <td><span class="badge" :class="row.level?.value.toLowerCase()">{{ row.level?.label ?? '-' }}</span></td>
          <td class="num">{{ formatValue(row.item.kg, 'kg') }}</td>
          <td class="num">
            <span class="change" :class="row.direction">{{ row.change || '-' }}</span>
            <span v-if="row.levelChange" class="muted small level-change">{{ row.levelChange }}</span>
          </td>
        </tr>
      </tbody>
    </table>
    </div>
  </div>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped src="@/styles/table.css"></style>
<style scoped>
.segment-radar { display: grid; grid-template-columns: minmax(0, 340px) minmax(0, 1fr); gap: 16px; align-items: center; }
@media (max-width: 640px) { .segment-radar { grid-template-columns: 1fr; } }
svg { display: block; width: 100%; height: auto; }
.legend { display: flex; gap: 16px; margin: 0 0 4px; padding: 0; list-style: none; font-size: 0.9rem; color: #475467; }
.legend li { display: flex; align-items: center; gap: 6px; }
.swatch { width: 18px; height: 0; border-top: 2px solid v-bind(CURRENT); }
.swatch.before { border-top: 2px dashed v-bind(PREVIOUS); }
.body { fill: #eef0f3; stroke: #eef0f3; stroke-linecap: round; }
.body line { stroke-width: 16px; }
.body line.leg { stroke-width: 20px; }
.grid polygon { fill: none; stroke: #d0d5dd; stroke-width: 1px; }
.grid line { stroke: #eaecf0; stroke-width: 1px; }
.ring { font-size: 10px; fill: #667085; }
.axis { font-size: 13px; font-weight: 600; fill: #344054; }
.before polygon { fill: none; stroke: v-bind(PREVIOUS); stroke-width: 2px; stroke-dasharray: 5 4; }
.before circle { fill: #fff; stroke: v-bind(PREVIOUS); stroke-width: 2px; }
.now polygon { fill: v-bind(CURRENT); fill-opacity: 0.16; stroke: v-bind(CURRENT); stroke-width: 2px; stroke-linejoin: round; }
.now circle { fill: v-bind(CURRENT); stroke: #fff; stroke-width: 2px; }
.now circle.hit { fill: transparent; stroke: none; cursor: help; }
/* 표 모양은 styles/table.css */
.change { font-weight: 700; }
.change.up { color: #067647; }
.change.down { color: #b42318; }
.change.same { color: #667085; }
.badge.under { background: #fef0c7; color: #93370d; }
.badge.over { background: #d1e9ff; color: #175cd3; }
.small { font-size: 0.85rem; }
.level-change { display: block; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
</style>
