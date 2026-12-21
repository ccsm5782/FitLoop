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
  <div class="backdrop" @click.self="emit('close')">
    <section class="modal card" role="dialog" aria-modal="true" aria-labelledby="replace-title">
      <div class="row between">
        <h2 id="replace-title">대체 운동 고르기</h2>
        <button type="button" aria-label="닫기" @click="emit('close')">닫기</button>
      </div>
      <p class="muted">지금 운동: <strong>{{ exerciseName(planned.exercise) }}</strong> · {{ exerciseInfo(planned.exercise) }}</p>

      <div class="row">
        <label v-for="(label, value) in REASONS" :key="value" class="row">
          <input v-model="form.reason" type="radio" name="reason" :value="value" /> {{ label }}
        </label>
      </div>
      <label v-if="form.reason === 'PAIN'" class="row">통증 부위
        <select v-model="form.pain_area">
          <option :value="null" disabled>선택</option>
          <option v-for="(label, value) in PAIN_AREAS" :key="value" :value="value">{{ label }}</option>
        </select>
      </label>
      <p v-if="form.reason === 'PAIN'" class="notice">
        아픈 부위에 부담이 적은 운동을 골라 드려요. 통증이 계속되거나 심해지면 운동을 멈추고 전문가와 상담하세요.
      </p>

      <p v-if="loading" class="muted">대체 운동을 찾는 중...</p>
      <p v-else-if="form.reason === 'PAIN' && !form.pain_area" class="muted">통증 부위를 고르면 대체 운동을 보여 드려요.</p>
      <p v-else-if="!error && !alternatives.length" class="muted">조건에 맞는 대체 운동이 없습니다. 다른 사유를 골라 보세요.</p>
      <ul v-else class="list">
        <li v-for="item in alternatives" :key="item.exercise.id">
          <label class="option" :class="{ selected: selectedId === item.exercise.id }">
            <input v-model="selectedId" type="radio" name="alternative" :value="item.exercise.id" />
            <ExerciseImage class="thumb" :src="item.exercise.image_urls[0]" :alt="`${exerciseName(item.exercise)} 자세`" />
            <span>
              <strong>{{ exerciseName(item.exercise) }}</strong><br />
              <span class="muted">{{ exerciseInfo(item.exercise) }}</span>
            </span>
          </label>
        </li>
      </ul>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="row">
        <button class="primary" type="button" :disabled="!selectedId || saving" @click="submit">
          {{ saving ? '바꾸는 중...' : '이 운동으로 바꾸기' }}
        </button>
        <button type="button" @click="emit('close')">취소</button>
      </div>
    </section>
  </div>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
.backdrop { position: fixed; inset: 0; background: rgb(0 0 0 / 0.4); display: grid; place-items: center; padding: 16px; z-index: 10; }
.modal { background: #fff; width: min(640px, 100%); max-height: 90vh; overflow-y: auto; display: grid; gap: 12px; margin: 0; }
.list { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; }
.option { display: grid; grid-template-columns: auto 96px 1fr; gap: 12px; align-items: center; padding: 8px; border: 1px solid #ddd; border-radius: 10px; cursor: pointer; }
.option.selected { border-color: #175cd3; background: #eff8ff; }
.option .thumb { min-height: 72px; }
.option .thumb :deep(img) { height: 72px; }
</style>
