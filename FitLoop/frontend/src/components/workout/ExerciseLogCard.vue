<script setup>
import { reactive, ref } from 'vue'
import { saveExerciseLog } from '@/api/workouts'
import ExerciseImageGallery from '@/components/workout/ExerciseImageGallery.vue'
import { PAIN_AREAS, SATISFACTION, errorMessage, exerciseInfo, exerciseName, targetText } from '@/utils/labels'

const props = defineProps({
  sessionId: { type: Number, required: true },
  planned: { type: Object, required: true },
  log: { type: Object, default: null },
  readonly: { type: Boolean, default: false },
})
const emit = defineEmits(['saved'])

const saving = ref(false)
const error = ref('')

const newSet = (number, weight) => ({
  set_number: number, weight_kg: weight, reps: props.planned.target_reps_max, completed: false,
})
const form = reactive({
  satisfaction: props.log?.satisfaction ?? null,
  rpe: props.log?.rpe ?? null,
  pain_occurred: props.log?.pain_occurred ?? false,
  pain_area: props.log?.pain_area ?? null,
  note: props.log?.note ?? '',
  sets: props.log
    ? props.log.sets.map((item) => ({ ...item }))
    : Array.from({ length: props.planned.target_sets }, (_, i) => newSet(i + 1, props.planned.target_weight ?? 0)),
})

// 중량을 바꾸면 아직 하지 않은 뒤 세트에도 같은 값을 넣어준다
function copyWeight(index) {
  form.sets.slice(index + 1).forEach((item) => {
    if (!item.completed) item.weight_kg = form.sets[index].weight_kg
  })
}
function addSet() {
  form.sets.push(newSet(form.sets.length + 1, form.sets.at(-1)?.weight_kg ?? 0))
}

async function save() {
  error.value = ''
  if (form.satisfaction === null) {
    error.value = '만족도를 선택해 주세요.'
    return
  }
  saving.value = true
  try {
    const response = await saveExerciseLog(props.sessionId, {
      ...form,
      pain_area: form.pain_occurred ? form.pain_area : null,
      planned_exercise_id: props.planned.id,
    })
    emit('saved', response.data)
  } catch (e) {
    error.value = errorMessage(e, '기록을 저장하지 못했습니다.')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="card">
    <div class="row between">
      <h2>{{ planned.order }}. {{ exerciseName(planned.exercise) }}</h2>
      <span class="badge" :class="{ done: log }">{{ log ? '기록 완료' : planned.is_required ? '필수' : '선택' }}</span>
    </div>
    <p class="muted">
      {{ exerciseInfo(planned.exercise) }} · 목표 {{ targetText(planned) }} · 휴식 {{ planned.rest_seconds }}초
    </p>
    <p v-if="planned.replaced_from" class="muted">{{ exerciseName(planned.replaced_from) }}에서 교체한 운동</p>
    <p v-if="planned.notes">{{ planned.notes }}</p>
    <ExerciseImageGallery :exercise="planned.exercise" />

    <!-- 대체 운동 버튼·모달이 들어갈 자리 -->
    <div v-if="!readonly && $slots.actions" class="row"><slot name="actions" /></div>

    <form @submit.prevent="save">
      <fieldset :disabled="readonly || saving">
        <table>
          <thead><tr><th>세트</th><th>중량(kg)</th><th>{{ planned.is_hold ? '시간(초)' : '횟수' }}</th><th>완료</th></tr></thead>
          <tbody>
            <tr v-for="(item, index) in form.sets" :key="item.set_number">
              <td>{{ item.set_number }}</td>
              <td><input v-model.number="item.weight_kg" type="number" min="0" max="1000" step="0.25" required :aria-label="`${item.set_number}세트 중량`" @change="copyWeight(index)" /></td>
              <td><input v-model.number="item.reps" type="number" min="0" max="1000" required :aria-label="`${item.set_number}세트 ${planned.is_hold ? '시간' : '횟수'}`" /></td>
              <td><input v-model="item.completed" type="checkbox" :aria-label="`${item.set_number}세트 완료`" /></td>
            </tr>
          </tbody>
        </table>
        <div v-if="!readonly" class="row">
          <button type="button" @click="addSet">세트 추가</button>
          <button type="button" :disabled="form.sets.length < 2" @click="form.sets.pop()">마지막 세트 삭제</button>
        </div>

        <div class="row" role="group" aria-label="만족도">
          <span>만족도</span>
          <button
            v-for="(label, score) in SATISFACTION" :key="score" type="button" class="score"
            :class="{ selected: form.satisfaction === score }" :aria-pressed="form.satisfaction === score"
            :title="label" @click="form.satisfaction = score"
          >{{ score }}</button>
          <span class="muted">{{ form.satisfaction === null ? '0~5점' : SATISFACTION[form.satisfaction] }}</span>
        </div>

        <label class="row">체감 강도(RPE)
          <select v-model="form.rpe">
            <option :value="null">선택 안 함</option>
            <option v-for="value in 10" :key="value" :value="value">{{ value }}</option>
          </select>
        </label>

        <label class="row"><input v-model="form.pain_occurred" type="checkbox" /> 통증이 있었어요</label>
        <template v-if="form.pain_occurred">
          <label class="row">통증 부위
            <select v-model="form.pain_area" required>
              <option :value="null" disabled>선택</option>
              <option v-for="(label, value) in PAIN_AREAS" :key="value" :value="value">{{ label }}</option>
            </select>
          </label>
          <p class="notice">이 운동은 바로 중단하고 다른 운동으로 바꿔 주세요. 통증이 계속되면 의료 전문가와 상담하세요.</p>
        </template>

        <label class="note">메모 <input v-model="form.note" maxlength="500" /></label>
        <button v-if="!readonly" class="primary" type="submit">{{ saving ? '저장 중...' : log ? '기록 수정' : '종목 기록 저장' }}</button>
      </fieldset>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </form>
  </section>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
fieldset { border: 0; padding: 0; margin: 12px 0 0; display: grid; gap: 12px; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 6px; text-align: center; border-bottom: 1px solid #eee; }
td input[type='number'] { width: 90px; max-width: 100%; box-sizing: border-box; }
.score { min-width: 40px; }
.score.selected { background: #175cd3; border-color: #175cd3; color: #fff; }
.note { display: grid; gap: 4px; }
</style>
