<script setup>
import { onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { getExercises } from '@/api/exercises'
import ExerciseImage from '@/components/ExerciseImage.vue'
import { EQUIPMENT_OPTIONS, MUSCLE_OPTIONS } from '@/utils/bodyParts'
import { errorMessage, exerciseInfo, exerciseName } from '@/utils/labels'

const filters = reactive({ search: '', muscle: '', equipment: '' })
const exercises = ref([])
const count = ref(0)
const page = ref(1)
const hasNext = ref(false)
const loading = ref(false)
const loadingMore = ref(false)
const error = ref('')
let requestId = 0 // 필터를 빨리 바꿔도 마지막 요청의 결과만 보여 준다

async function load(more = false) {
  const id = ++requestId
  const nextPage = more ? page.value + 1 : 1
  if (more) loadingMore.value = true
  else loading.value = true
  error.value = ''
  try {
    const params = { page: nextPage }
    for (const [key, value] of Object.entries(filters)) {
      if (value.trim()) params[key] = value.trim()
    }
    const { data } = await getExercises(params)
    if (id !== requestId) return
    const seen = new Set(exercises.value.map((item) => item.id))
    exercises.value = more ? [...exercises.value, ...data.results.filter((item) => !seen.has(item.id))] : data.results
    count.value = data.count
    page.value = nextPage
    hasNext.value = Boolean(data.next)
  } catch (e) {
    if (id === requestId) error.value = errorMessage(e, '운동 목록을 불러오지 못했습니다.')
  } finally {
    if (id === requestId) { loading.value = false; loadingMore.value = false }
  }
}

function reset() {
  Object.assign(filters, { search: '', muscle: '', equipment: '' })
  load()
}

onMounted(load)
</script>

<template>
  <main>
    <h1>운동 찾기</h1>
    <form class="filters" role="search" @submit.prevent="load()">
      <input v-model="filters.search" type="search" placeholder="운동 이름 (예: 스쿼트, squat)" aria-label="운동 이름 검색" />
      <select v-model="filters.muscle" aria-label="주동근" @change="load()">
        <option value="">모든 부위</option>
        <option v-for="option in MUSCLE_OPTIONS" :key="option.value" :value="option.value">{{ option.label }}</option>
      </select>
      <select v-model="filters.equipment" aria-label="기구" @change="load()">
        <option value="">모든 기구</option>
        <option v-for="option in EQUIPMENT_OPTIONS" :key="option.value" :value="option.value">{{ option.label }}</option>
      </select>
      <button class="primary">검색</button>
    </form>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else-if="loading" class="muted">불러오는 중...</p>
    <template v-else>
      <p class="muted count" aria-live="polite">{{ count.toLocaleString() }}개 중 {{ exercises.length }}개</p>
      <p v-if="!exercises.length" class="muted">
        조건에 맞는 운동이 없어요. <button type="button" class="link" @click="reset">조건 지우기</button>
      </p>
    </template>

    <section class="grid">
      <RouterLink v-for="item in exercises" :key="item.id" :to="`/exercises/${item.id}`" class="item">
        <ExerciseImage :src="item.image_urls[0]" :alt="`${exerciseName(item)} 자세 예시`" />
        <h2>{{ exerciseName(item) }}</h2>
        <p class="muted">{{ exerciseInfo(item) }}</p>
      </RouterLink>
    </section>

    <button v-if="hasNext && !loading" type="button" class="more" :disabled="loadingMore" @click="load(true)">
      {{ loadingMore ? '불러오는 중...' : '더 보기' }}
    </button>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { max-width: 1100px; }
.filters { display: grid; grid-template-columns: minmax(180px, 2fr) repeat(2, minmax(120px, 1fr)) auto; gap: 8px; margin-bottom: 12px; }
@media (max-width: 640px) { .filters { grid-template-columns: 1fr 1fr; } .filters input { grid-column: 1 / -1; } }
.count { margin: 0 0 12px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; }
.item { color: inherit; text-decoration: none; border: 1px solid #ddd; padding: 12px; border-radius: 12px; }
.item:hover { border-color: #84adff; }
.item h2 { font-size: 1.05rem; margin-top: 10px; }
.item p { margin: 4px 0 0; font-size: 0.9rem; }
.link { border: none; background: none; padding: 0; color: #175cd3; text-decoration: underline; }
.more { display: block; width: 100%; margin-top: 20px; }
</style>
