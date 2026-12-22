<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { getExercises } from '@/api/exercises'
import ExerciseImage from '@/components/ExerciseImage.vue'
import { EQUIPMENT_OPTIONS, MUSCLE_OPTIONS } from '@/utils/bodyParts'
import { EQUIPMENT, MUSCLES, errorMessage, exerciseName } from '@/utils/labels'

const EMPTY = { search: '', muscle: '', equipment: '' }
const filters = reactive({ ...EMPTY })
const applied = ref({ ...EMPTY }) // 마지막으로 불러온 조건. 위쪽 조건 표시에 쓴다
const exercises = ref([])
const count = ref(0)
const page = ref(1)
const hasNext = ref(false)
const loading = ref(false)
const loadingMore = ref(false)
const error = ref('')
let requestId = 0 // 필터를 빨리 바꿔도 마지막 요청의 결과만 보여 준다

// 지금 걸린 조건. 눌러서 하나씩 뺄 수 있다
const chips = computed(() => [
  applied.value.search && { key: 'search', label: `"${applied.value.search}"` },
  applied.value.muscle && { key: 'muscle', label: MUSCLES[applied.value.muscle] ?? applied.value.muscle },
  applied.value.equipment && { key: 'equipment', label: EQUIPMENT[applied.value.equipment] ?? applied.value.equipment },
].filter(Boolean))

async function load(more = false) {
  const id = ++requestId
  const nextPage = more ? page.value + 1 : 1
  if (more) loadingMore.value = true
  else loading.value = true
  error.value = ''
  const condition = Object.fromEntries(Object.entries(filters).map(([key, value]) => [key, value.trim()]))
  try {
    const params = { page: nextPage }
    for (const [key, value] of Object.entries(condition)) if (value) params[key] = value
    const { data } = await getExercises(params)
    if (id !== requestId) return
    const seen = new Set(exercises.value.map((item) => item.id))
    exercises.value = more ? [...exercises.value, ...data.results.filter((item) => !seen.has(item.id))] : data.results
    count.value = data.count
    page.value = nextPage
    hasNext.value = Boolean(data.next)
    applied.value = condition
  } catch (e) {
    if (id === requestId) error.value = errorMessage(e, '운동 목록을 불러오지 못했습니다.')
  } finally {
    if (id === requestId) { loading.value = false; loadingMore.value = false }
  }
}

function removeChip(key) {
  filters[key] = ''
  load()
}

function reset() {
  Object.assign(filters, EMPTY)
  load()
}

const muscleNames = (item) => item.primary_muscles.map((muscle) => MUSCLES[muscle] ?? muscle)

onMounted(load)
</script>

<template>
  <main>
    <h1>운동 찾기</h1>
    <p class="lead">이름으로 찾거나 부위와 기구로 좁혀 보세요. 운동을 누르면 자세 사진과 설명이 나와요.</p>

    <form class="search" role="search" @submit.prevent="load()">
      <label class="query">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" /><path d="m16 16 4 4" /></svg>
        <input v-model="filters.search" type="search" placeholder="운동 이름 (예: 스쿼트, squat)" aria-label="운동 이름 검색" />
      </label>
      <label class="select">
        <span class="sr-only">주동근</span>
        <select v-model="filters.muscle" @change="load()">
          <option value="">모든 부위</option>
          <option v-for="option in MUSCLE_OPTIONS" :key="option.value" :value="option.value">{{ option.label }}</option>
        </select>
      </label>
      <label class="select">
        <span class="sr-only">기구</span>
        <select v-model="filters.equipment" @change="load()">
          <option value="">모든 기구</option>
          <option v-for="option in EQUIPMENT_OPTIONS" :key="option.value" :value="option.value">{{ option.label }}</option>
        </select>
      </label>
      <button class="btn primary" type="submit">검색</button>
    </form>

    <div class="summary" aria-live="polite">
      <p v-if="!loading && !error" class="count"><strong>{{ count.toLocaleString() }}</strong>개 운동</p>
      <ul v-if="chips.length" class="chips" aria-label="적용한 조건">
        <li v-for="chip in chips" :key="chip.key">
          <button type="button" class="chip" :aria-label="`${chip.label} 조건 빼기`" @click="removeChip(chip.key)">
            {{ chip.label }}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m7 7 10 10M17 7 7 17" /></svg>
          </button>
        </li>
      </ul>
      <button v-if="chips.length" type="button" class="clear" @click="reset">조건 지우기</button>
    </div>

    <p v-if="error" class="state error" role="alert">{{ error }}</p>
    <p v-else-if="loading" class="state">불러오는 중...</p>
    <div v-else-if="!exercises.length" class="state empty">
      <p>조건에 맞는 운동이 없어요.</p>
      <button type="button" class="btn" @click="reset">조건 지우기</button>
    </div>

    <ul v-if="!loading && exercises.length" class="grid">
      <li v-for="item in exercises" :key="item.id">
        <RouterLink :to="`/exercises/${item.id}`" class="item">
          <ExerciseImage class="thumb" :src="item.image_urls[0]" :alt="`${exerciseName(item)} 자세 예시`" ratio="3 / 2" />
          <div class="body">
            <h2>{{ exerciseName(item) }}</h2>
            <p v-if="item.name_ko" class="name-en">{{ item.name_en }}</p>
            <p class="tags">
              <span v-for="name in muscleNames(item)" :key="name" class="tag muscle">{{ name }}</span>
              <span class="tag">{{ EQUIPMENT[item.equipment] ?? item.equipment ?? '기구 정보 없음' }}</span>
            </p>
          </div>
        </RouterLink>
      </li>
    </ul>

    <div v-if="hasNext && !loading" class="more">
      <button type="button" class="btn" :disabled="loadingMore" @click="load(true)">
        {{ loadingMore ? '불러오는 중...' : '더 보기' }}
      </button>
      <span class="shown">{{ exercises.length }} / {{ count.toLocaleString() }}</span>
    </div>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { word-break: keep-all; }
h1 { margin-bottom: 6px; }
.lead { margin: 0 0 20px; color: #475467; }

/* 검색줄: 이름 | 부위 | 기구 | 검색 */
.search { display: grid; grid-template-columns: minmax(0, 2fr) repeat(2, minmax(0, 1fr)) auto; gap: 8px; }
.query, .select { position: relative; display: flex; align-items: center; height: 44px; box-sizing: border-box; background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; }
.query:focus-within, .select:focus-within { border-color: #175cd3; box-shadow: 0 0 0 3px #d1e9ff; }
.query svg { flex: none; width: 18px; height: 18px; margin-left: 12px; fill: none; stroke: #667085; stroke-width: 2; stroke-linecap: round; }
.query input { flex: 1; width: 0; min-width: 0; height: 100%; padding: 0 12px 0 8px; background: none; border: 0; color: #101828; font: inherit; outline: none; }
.query input::placeholder { color: #98a2b3; }
/* 기본 화살표 대신 같은 모양의 화살표를 그린다 */
.select::after { content: ''; position: absolute; right: 14px; top: 50%; width: 7px; height: 7px; margin-top: -5px; border: solid #667085; border-width: 0 2px 2px 0; transform: rotate(45deg); pointer-events: none; }
.select select { width: 100%; height: 100%; padding: 0 36px 0 12px; background: none; border: 0; border-radius: 10px; color: #101828; font: inherit; appearance: none; cursor: pointer; outline: none; }

.btn {
  display: inline-flex; align-items: center; justify-content: center; min-width: 88px; height: 44px; padding: 0 18px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; color: #344054; font: inherit; font-weight: 600; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn:focus-visible, .chip:focus-visible, .clear:focus-visible, .item:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

/* 결과 수와 적용한 조건 */
.summary { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 10px; min-height: 32px; margin: 16px 0 12px; }
.count { margin: 0; color: #475467; }
.count strong { color: #101828; font-variant-numeric: tabular-nums; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0; padding: 0; list-style: none; }
.chip {
  display: inline-flex; align-items: center; gap: 4px; padding: 4px 8px 4px 12px; background: #eff6ff; border: 1px solid #b2ddff;
  border-radius: 999px; color: #175cd3; font-size: 0.85rem; font-weight: 600; cursor: pointer;
}
.chip svg { width: 14px; height: 14px; fill: none; stroke: currentColor; stroke-width: 2.4; stroke-linecap: round; }
.chip:hover { background: #d1e9ff; }
.clear { padding: 0; background: none; border: 0; color: #667085; font-size: 0.85rem; text-decoration: underline; cursor: pointer; }
.clear:hover { color: #344054; }

.state { margin: 0; padding: 40px 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; color: #667085; text-align: center; }
.state.error { color: #b42318; }
.empty { display: grid; justify-items: center; gap: 12px; }
.empty p { margin: 0; color: #344054; }

/* 운동 카드: 사진 3:2, 아래에 이름과 부위·기구 */
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 14px; margin: 0; padding: 0; list-style: none; }
.grid li { display: flex; min-width: 0; }
.item {
  flex: 1; display: flex; flex-direction: column; overflow: hidden; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px;
  color: inherit; text-decoration: none; transition: border-color 0.15s, box-shadow 0.15s;
}
.item:hover { border-color: #84adff; box-shadow: 0 4px 12px rgba(16, 24, 40, 0.08); }
.item .thumb { border-radius: 0; border-bottom: 1px solid #f2f4f7; }
.body { flex: 1; display: flex; flex-direction: column; gap: 4px; padding: 12px 14px 14px; }
.body h2 { color: #101828; font-size: 1rem; line-height: 1.35; }
.name-en { margin: 0; color: #667085; font-size: 0.82rem; }
/* 이름 길이가 달라도 한 줄의 태그 위치를 맞춘다 */
.tags { display: flex; flex-wrap: wrap; gap: 4px; margin: auto 0 0; padding-top: 6px; }
.tag { padding: 2px 8px; border-radius: 6px; background: #f2f4f7; color: #475467; font-size: 0.78rem; font-weight: 600; }
.tag.muscle { background: #eff6ff; color: #175cd3; }

.more { display: grid; justify-items: center; gap: 6px; margin-top: 24px; }
.more .btn { min-width: 200px; }
.shown { color: #667085; font-size: 0.82rem; font-variant-numeric: tabular-nums; }

.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

@media (prefers-reduced-motion: reduce) { .item { transition: none; } }
@media (max-width: 640px) {
  .search { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .query { grid-column: 1 / -1; }
  .search .btn { grid-column: 1 / -1; }
  .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .body { padding: 10px 12px 12px; }
}
</style>
