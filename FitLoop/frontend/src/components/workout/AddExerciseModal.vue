<script setup>
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { addExercise, getAddableExercises } from '@/api/replacements'
import ExerciseImage from '@/components/ExerciseImage.vue'
import { MUSCLE_OPTIONS } from '@/utils/bodyParts'
import { PAIN_AREAS, errorMessage, exerciseInfo, exerciseName } from '@/utils/labels'

const props = defineProps({
  workoutDayId: { type: Number, required: true },
})
const emit = defineEmits(['close', 'added'])

const filters = reactive({ search: '', muscle: '' })
const items = ref([])
const page = ref(1)
const hasNext = ref(false)
const loading = ref(false)
const selectedId = ref(null)
const saving = ref(false)
const error = ref('')

// 통증 부위 경고. 막지는 않고 알려만 준다
const painText = (item) => item.pain_areas.map((area) => PAIN_AREAS[area] ?? area).join('·')
// AI가 중량을 정하는 동안 창을 닫으면 추가된 운동이 화면에 안 보이므로 닫지 못하게 한다
function close() {
  if (!saving.value) emit('close')
}

async function load(more = false) {
  error.value = ''
  loading.value = true
  if (!more) selectedId.value = null
  try {
    const params = { page: more ? page.value + 1 : 1 }
    if (filters.search.trim()) params.search = filters.search.trim()
    if (filters.muscle) params.muscle = filters.muscle
    const { data } = await getAddableExercises(props.workoutDayId, params)
    items.value = more ? [...items.value, ...data.results] : data.results
    page.value = params.page
    hasNext.value = Boolean(data.next)
  } catch (e) {
    if (!more) items.value = []
    error.value = errorMessage(e, '운동 목록을 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

// 글자를 칠 때마다 부르지 않고 잠깐 멈췄을 때 찾는다
let timer = null
function onSearch() {
  clearTimeout(timer)
  timer = setTimeout(() => load(), 300)
}

async function submit() {
  saving.value = true
  error.value = ''
  try {
    const response = await addExercise(props.workoutDayId, selectedId.value)
    emit('added', response.data)
  } catch (e) {
    error.value = errorMessage(e, '운동을 추가하지 못했습니다.')
  } finally {
    saving.value = false
  }
}

onMounted(() => load())
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div class="backdrop" @click.self="close">
    <section class="modal" role="dialog" aria-modal="true" aria-labelledby="add-title">
      <div class="modal-head">
        <div>
          <h2 id="add-title">운동 추가</h2>
          <p class="lead">오늘 목록 맨 뒤에 선택 운동으로 들어가요.</p>
        </div>
        <button class="close" type="button" aria-label="닫기" :disabled="saving" @click="close">
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 5l10 10M15 5L5 15" /></svg>
        </button>
      </div>

      <div class="filters">
        <label class="search">
          <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="9" cy="9" r="5.5" /><path d="M13 13l4 4" /></svg>
          <input v-model="filters.search" type="search" placeholder="운동 이름으로 찾기" aria-label="운동 이름" @input="onSearch" />
        </label>
        <select v-model="filters.muscle" aria-label="주로 쓰는 부위" @change="load()">
          <option value="">모든 부위</option>
          <option v-for="option in MUSCLE_OPTIONS" :key="option.value" :value="option.value">{{ option.label }}</option>
        </select>
      </div>

      <p v-if="loading && !items.length" class="empty">운동을 찾고 있어요...</p>
      <p v-else-if="!error && !items.length" class="empty">찾는 운동이 없어요. 다른 이름이나 부위로 찾아보세요.</p>
      <ul v-else class="list">
        <li v-for="item in items" :key="item.id">
          <label class="option" :class="{ selected: selectedId === item.id, disabled: item.in_day }">
            <input v-model="selectedId" type="radio" name="add-exercise" :value="item.id" :disabled="item.in_day" />
            <ExerciseImage class="thumb" :src="item.image_urls[0]" :alt="`${exerciseName(item)} 자세`" ratio="3 / 2" />
            <span class="option-text">
              <strong>{{ exerciseName(item) }}</strong>
              <span class="info">{{ exerciseInfo(item) }}</span>
              <span v-if="item.in_day || item.pain_areas.length" class="tags">
                <span v-if="item.in_day" class="tag">오늘 목록에 있어요</span>
                <span v-if="item.pain_areas.length" class="tag pain">{{ painText(item) }}에 부담될 수 있어요</span>
              </span>
            </span>
          </label>
        </li>
      </ul>
      <button v-if="hasNext" class="more" type="button" :disabled="loading" @click="load(true)">
        {{ loading ? '불러오는 중...' : '더 보기' }}
      </button>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="modal-foot">
        <p class="foot-note">세트·횟수·중량은 지난 기록대로 채워요. 처음 하는 운동이면 AI가 체성분을 보고 정해요.</p>
        <div class="foot-buttons">
          <button class="btn" type="button" :disabled="saving" @click="close">취소</button>
          <button class="btn primary" type="button" :disabled="!selectedId || saving" @click="submit">
            {{ saving ? '중량 정하는 중...' : '이 운동 추가' }}
          </button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
/* 위쪽 메뉴(z-index 20)보다 위에 띄운다. 검색 결과 수가 바뀌어도 검색 칸이 움직이지 않게 위쪽에 붙인다 */
.backdrop {
  position: fixed; inset: 0; z-index: 30; display: grid; justify-items: center; align-items: start; padding: 5vh 16px 16px;
  background: rgb(16 24 40 / 0.45);
}
.modal {
  display: grid; gap: 16px; width: min(640px, 100%); max-height: 90vh; box-sizing: border-box; overflow-y: auto; padding: 22px 24px;
  background: #fff; border-radius: 16px; box-shadow: 0 20px 40px rgb(16 24 40 / 0.18); word-break: keep-all;
}
.modal p { margin: 0; }
.modal-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.modal-head h2 { margin: 0; color: #101828; font-size: 1.25rem; }
.modal .lead { margin-top: 6px; color: #667085; font-size: 0.9rem; }
.close {
  flex: none; display: grid; place-items: center; width: 36px; height: 36px; padding: 0;
  background: #fff; border: 1px solid #e4e7ec; border-radius: 10px; color: #475467; cursor: pointer;
}
.close:hover:not(:disabled) { background: #f9fafb; }
.close:disabled { opacity: 0.5; cursor: default; }
.close svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; }

.filters { display: grid; grid-template-columns: minmax(0, 1fr) 150px; gap: 8px; }
.search {
  display: flex; align-items: center; gap: 8px; height: 44px; padding: 0 12px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px;
}
.search:focus-within { border-color: #84adff; box-shadow: 0 0 0 3px #d1e9ff; }
.search svg { flex: none; width: 18px; height: 18px; fill: none; stroke: #667085; stroke-width: 1.7; stroke-linecap: round; }
.search input { flex: 1; min-width: 0; height: 100%; padding: 0; background: none; border: 0; color: #101828; font: inherit; outline: none; }
.search input::placeholder { color: #98a2b3; }
.filters select {
  height: 44px; padding: 0 10px; box-sizing: border-box; background: #fff; border: 1px solid #d0d5dd; border-radius: 10px;
  color: #344054; font: inherit; cursor: pointer;
}
.filters select:focus { border-color: #84adff; box-shadow: 0 0 0 3px #d1e9ff; outline: none; }

.empty { padding: 24px 12px; background: #f9fafb; border-radius: 12px; color: #667085; text-align: center; }
.list { display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; }
.option {
  display: grid; grid-template-columns: 96px minmax(0, 1fr); gap: 14px; align-items: center; padding: 8px 14px 8px 8px;
  background: #fff; border: 1px solid #e4e7ec; border-radius: 12px; cursor: pointer;
}
.option:hover:not(.disabled) { border-color: #b2ddff; }
.option.selected { background: #f5f9ff; border-color: #175cd3; box-shadow: 0 0 0 3px #d1e9ff; }
.option.disabled { background: #f9fafb; cursor: default; }
.option.disabled .thumb { opacity: 0.6; }
.option input { position: absolute; opacity: 0; pointer-events: none; }
.option:has(input:focus-visible) { outline: 2px solid #175cd3; outline-offset: 2px; }
.thumb { border-radius: 8px; }
.option-text { display: grid; gap: 3px; min-width: 0; }
.option-text strong { color: #101828; }
.info { color: #667085; font-size: 0.88rem; }
.tags { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 2px; }
.tag { padding: 1px 8px; background: #f2f4f7; border-radius: 999px; color: #475467; font-size: 0.8rem; font-weight: 600; }
.tag.pain { background: #fef3f2; color: #b42318; }
.more {
  justify-self: center; height: 36px; padding: 0 18px; background: #fff; border: 1px solid #d0d5dd; border-radius: 8px;
  color: #344054; font: inherit; font-size: 0.9rem; font-weight: 600; cursor: pointer;
}
.more:hover:not(:disabled) { background: #f9fafb; }
.error { color: #b42318; font-weight: 600; }

.modal-foot { display: grid; gap: 10px; padding-top: 14px; border-top: 1px solid #eaecf0; }
.foot-note { color: #667085; font-size: 0.85rem; line-height: 1.5; }
.foot-buttons { display: flex; justify-content: flex-end; gap: 8px; }
.btn {
  display: inline-flex; align-items: center; justify-content: center; min-width: 88px; height: 44px; padding: 0 18px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; color: #344054; font: inherit; font-weight: 600; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn:focus-visible, .close:focus-visible, .more:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

@media (max-width: 480px) {
  .modal { padding: 18px 16px; }
  .filters { grid-template-columns: 1fr; }
  .option { grid-template-columns: 76px minmax(0, 1fr); gap: 10px; }
  .foot-buttons .btn { flex: 1; }
}
</style>
