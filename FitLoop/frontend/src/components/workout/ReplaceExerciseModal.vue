<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { getAlternatives, replaceExercise } from '@/api/replacements'
import ExerciseImage from '@/components/ExerciseImage.vue'
import { PAIN_AREAS, errorMessage, exerciseInfo, exerciseName } from '@/utils/labels'

const props = defineProps({
  planned: { type: Object, required: true },
  workoutDayId: { type: Number, required: true },
  // 통증을 기록한 운동이면 사유를 "통증"으로 미리 골라 둔다
  painArea: { type: String, default: null },
})
const emit = defineEmits(['close', 'replaced'])

const REASONS = { NO_EQUIPMENT: '기구가 없어요', PAIN: '통증이 있어요', PREFERENCE: '다른 운동을 하고 싶어요' }

const form = reactive({ reason: props.painArea ? 'PAIN' : 'NO_EQUIPMENT', pain_area: props.painArea })
const alternatives = ref([])
const selectedId = ref(null)
const loading = ref(false)
const saving = ref(false)
const error = ref('')

async function load() {
  selectedId.value = null
  error.value = ''
  if (form.reason === 'PAIN' && !form.pain_area) {
    alternatives.value = []
    return
  }
  loading.value = true
  try {
    const params = { reason: form.reason, workout_day_id: props.workoutDayId }
    if (form.reason === 'PAIN') params.pain_area = form.pain_area
    alternatives.value = (await getAlternatives(props.planned.exercise.id, params)).data
  } catch (e) {
    alternatives.value = []
    error.value = errorMessage(e, '대체 운동을 불러오지 못했습니다.')
  } finally {
    loading.value = false
  }
}

// 처음 하는 운동이면 AI가 중량을 정하는 동안 기다린다. 이때 창을 닫으면 바뀐 운동이 화면에 안 보이므로 닫지 못하게 한다
function close() {
  if (!saving.value) emit('close')
}

async function submit() {
  saving.value = true
  error.value = ''
  try {
    const response = await replaceExercise(props.workoutDayId, {
      planned_exercise_id: props.planned.id,
      to_exercise_id: selectedId.value,
      reason: form.reason,
      pain_area: form.reason === 'PAIN' ? form.pain_area : null,
    })
    emit('replaced', response.data)
  } catch (e) {
    error.value = errorMessage(e, '운동을 바꾸지 못했습니다.')
  } finally {
    saving.value = false
  }
}

watch(() => [form.reason, form.pain_area], load)
onMounted(load)
</script>

<template>
  <div class="backdrop" @click.self="close">
    <section class="modal" role="dialog" aria-modal="true" aria-labelledby="replace-title">
      <div class="modal-head">
        <div>
          <h2 id="replace-title">대체 운동 고르기</h2>
          <p class="current">지금 운동 <strong>{{ exerciseName(planned.exercise) }}</strong> · {{ exerciseInfo(planned.exercise) }}</p>
        </div>
        <button class="close" type="button" aria-label="닫기" :disabled="saving" @click="close">
          <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 5l10 10M15 5L5 15" /></svg>
        </button>
      </div>

      <div class="reasons" role="radiogroup" aria-label="바꾸는 이유">
        <label v-for="(label, value) in REASONS" :key="value" :class="{ on: form.reason === value }">
          <input v-model="form.reason" type="radio" name="reason" :value="value" :disabled="saving" />
          {{ label }}
        </label>
      </div>
      <template v-if="form.reason === 'PAIN'">
        <div class="areas" role="group" aria-label="통증 부위">
          <span class="areas-label">어디가 아픈가요?</span>
          <button
            v-for="(label, value) in PAIN_AREAS" :key="value" type="button" class="area"
            :class="{ on: form.pain_area === value }" :aria-pressed="form.pain_area === value" :disabled="saving"
            @click="form.pain_area = value"
          >{{ label }}</button>
        </div>
        <p class="pain-note">아픈 부위에 부담이 적은 운동을 골라 드려요. 통증이 계속되거나 심해지면 운동을 멈추고 전문가와 상담하세요.</p>
      </template>

      <p v-if="loading" class="empty">대체 운동을 찾고 있어요...</p>
      <p v-else-if="form.reason === 'PAIN' && !form.pain_area" class="empty">아픈 부위를 고르면 대체 운동을 보여 드려요.</p>
      <p v-else-if="!error && !alternatives.length" class="empty">조건에 맞는 대체 운동이 없어요. 다른 이유를 골라 보세요.</p>
      <ul v-else class="list">
        <li v-for="item in alternatives" :key="item.exercise.id">
          <label class="option" :class="{ selected: selectedId === item.exercise.id }">
            <input v-model="selectedId" type="radio" name="alternative" :value="item.exercise.id" :disabled="saving" />
            <ExerciseImage class="thumb" :src="item.exercise.image_urls[0]" :alt="`${exerciseName(item.exercise)} 자세`" ratio="3 / 2" />
            <span class="option-text">
              <strong>{{ exerciseName(item.exercise) }}</strong>
              <span>{{ exerciseInfo(item.exercise) }}</span>
            </span>
          </label>
        </li>
      </ul>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="modal-foot">
        <p class="foot-note">중량은 지난 기록이나 지금 플랜에 맞춰 바꿔요. 처음 하는 운동이면 AI가 세트와 중량을 정해요.</p>
        <div class="foot-buttons">
          <button class="btn" type="button" :disabled="saving" @click="close">취소</button>
          <button class="btn primary" type="button" :disabled="!selectedId || saving" @click="submit">
            {{ saving ? '중량 정하는 중...' : '이 운동으로 바꾸기' }}
          </button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
/* 위쪽 메뉴(z-index 20)보다 위에 띄운다 */
.backdrop { position: fixed; inset: 0; z-index: 30; display: grid; place-items: center; padding: 16px; background: rgb(16 24 40 / 0.45); }
.modal {
  display: grid; gap: 16px; width: min(640px, 100%); max-height: 90vh; box-sizing: border-box; overflow-y: auto; padding: 22px 24px;
  background: #fff; border-radius: 16px; box-shadow: 0 20px 40px rgb(16 24 40 / 0.18); word-break: keep-all;
}
.modal p { margin: 0; }
.modal-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.modal-head h2 { margin: 0; color: #101828; font-size: 1.25rem; }
.modal .current { margin-top: 6px; color: #667085; font-size: 0.9rem; }
.current strong { color: #344054; }
.close {
  flex: none; display: grid; place-items: center; width: 36px; height: 36px; padding: 0;
  background: #fff; border: 1px solid #e4e7ec; border-radius: 10px; color: #475467; cursor: pointer;
}
.close:hover:not(:disabled) { background: #f9fafb; }
.close:disabled { opacity: 0.5; cursor: default; }
.close svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; }

/* 바꾸는 이유: 회색 틀 안에서 하나 고르기 */
.reasons { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 2px; padding: 3px; background: #f2f4f7; border-radius: 10px; }
.reasons label {
  display: grid; place-items: center; min-height: 40px; padding: 4px 8px; box-sizing: border-box; border: 1px solid transparent; border-radius: 8px;
  color: #475467; font-size: 0.9rem; font-weight: 600; text-align: center; cursor: pointer;
}
.reasons label:hover { color: #101828; }
.reasons label.on { background: #fff; border-color: #d0d5dd; color: #101828; }
.reasons input { position: absolute; opacity: 0; pointer-events: none; }
.reasons label:has(input:focus-visible) { outline: 2px solid #175cd3; outline-offset: 2px; }

.areas { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; padding: 12px; background: #fef3f2; border-radius: 12px; }
.areas-label { width: 100%; margin-bottom: 2px; color: #b42318; font-size: 0.88rem; font-weight: 600; }
.area { padding: 6px 12px; background: #fff; border: 1px solid #fda29b; border-radius: 999px; color: #344054; font: inherit; font-size: 0.9rem; cursor: pointer; }
.area.on { background: #b42318; border-color: #b42318; color: #fff; font-weight: 600; }
.pain-note { color: #b42318; font-size: 0.88rem; line-height: 1.55; }

.empty { padding: 24px 12px; background: #f9fafb; border-radius: 12px; color: #667085; text-align: center; }
.list { display: grid; gap: 8px; margin: 0; padding: 0; list-style: none; }
.option {
  display: grid; grid-template-columns: 96px minmax(0, 1fr); gap: 14px; align-items: center; padding: 8px 14px 8px 8px;
  background: #fff; border: 1px solid #e4e7ec; border-radius: 12px; cursor: pointer;
}
.option:hover { border-color: #b2ddff; }
.option.selected { background: #f5f9ff; border-color: #175cd3; box-shadow: 0 0 0 3px #d1e9ff; }
.option input { position: absolute; opacity: 0; pointer-events: none; }
.option:has(input:focus-visible) { outline: 2px solid #175cd3; outline-offset: 2px; }
.thumb { border-radius: 8px; }
.option-text { display: grid; gap: 3px; min-width: 0; }
.option-text strong { color: #101828; }
.option-text span { color: #667085; font-size: 0.88rem; }
.error { color: #b42318; font-weight: 600; }

.modal-foot { display: grid; gap: 10px; }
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
.btn:focus-visible, .close:focus-visible, .area:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

@media (max-width: 480px) {
  .modal { padding: 18px 16px; }
  .reasons { grid-template-columns: 1fr; }
  .option { grid-template-columns: 76px minmax(0, 1fr); gap: 10px; }
  .foot-buttons .btn { flex: 1; padding: 0 8px; }
}
</style>
