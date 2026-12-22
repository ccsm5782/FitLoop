<script setup>
import { onBeforeUnmount, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { saveBodyComposition } from '@/api/bodyMetrics'
import { useBodyMetricsStore } from '@/stores/bodyMetrics'
import { LEVELS, SEGMENTS } from '@/utils/bodyComposition'
import { errorMessage, todayText } from '@/utils/labels'

const FIELDS = [
  ['weight_kg', '체중 (kg)'], ['skeletal_muscle_mass_kg', '골격근량 (kg)'], ['body_fat_mass_kg', '체지방량 (kg)'],
  ['body_fat_percentage', '체지방률 (%)'], ['bmi', 'BMI'],
]

const router = useRouter()
const store = useBodyMetricsStore()
const draft = store.draft // 이미지 분석 결과. 없으면 직접 입력
const today = todayText()
const saving = ref(false)
const error = ref('')
const form = reactive({
  measured_at: draft ? draft.measured_at ?? '' : today,
  ...Object.fromEntries(FIELDS.map(([field]) => [field, draft?.[field] ?? ''])),
  inbody_score: draft?.inbody_score ?? '',
})
// 부위별 근육 분석. 결과지에 없으면 비워 두고 저장해도 된다
const segments = reactive(Object.fromEntries(SEGMENTS.map(({ key }) => {
  const item = draft?.segmental_muscle?.[key]
  return [key, { kg: item?.kg ?? '', level: item?.level ?? '' }]
})))
const blank = (value) => (value === '' ? null : value)

async function save() {
  saving.value = true; error.value = ''
  try {
    await saveBodyComposition({
      measured_at: form.measured_at,
      // 비운 칸은 0이 아니라 null로 보낸다
      ...Object.fromEntries(FIELDS.map(([field]) => [field, blank(form[field])])),
      inbody_score: blank(form.inbody_score),
      segmental_muscle: Object.fromEntries(
        SEGMENTS.map(({ key }) => [key, { kg: blank(segments[key].kg), level: segments[key].level || null }]),
      ),
      source: draft ? 'IMAGE' : 'MANUAL',
      extraction_confidence: draft?.confidence ?? null,
    })
    await router.push('/body-compositions')
  } catch (e) { error.value = errorMessage(e, '저장하지 못했습니다.') }
  finally { saving.value = false }
}
onBeforeUnmount(() => store.clearDraft())
</script>

<template>
  <main>
    <h1>{{ draft ? '분석 결과 확인' : '체성분 직접 입력' }}</h1>
    <section v-if="draft" class="notice">
      <p>AI가 읽은 값입니다. <strong>결과지와 비교해서 틀린 숫자를 고친 뒤</strong> 저장해 주세요. 못 읽은 항목은 비어 있습니다.</p>
      <p>판독 확신도 {{ Math.round(draft.confidence * 100) }}%</p>
      <ul v-if="draft.warnings.length"><li v-for="text in draft.warnings" :key="text">{{ text }}</li></ul>
    </section>
    <form class="card" @submit.prevent="save">
      <label>측정 날짜 <input v-model="form.measured_at" type="date" :max="today" required /></label>
      <label v-for="[field, label] in FIELDS" :key="field">{{ label }}
        <input v-model.number="form[field]" type="number" step="0.1" min="0" :required="field === 'weight_kg'" />
      </label>
      <label>인바디 점수 (점)
        <input v-model.number="form.inbody_score" type="number" step="1" min="0" max="120" />
      </label>
      <fieldset>
        <legend>부위별 근육 분석 (선택)</legend>
        <p class="muted hint">결과지의 부위별 근육량(kg)과 표준이하·표준·표준이상 중 표시된 칸을 옮겨 주세요. 없으면 비워 두세요.</p>
        <div v-for="{ key, label } in SEGMENTS" :key="key" class="segment">
          <span>{{ label }}</span>
          <input v-model.number="segments[key].kg" type="number" step="0.1" min="0" placeholder="kg" :aria-label="`${label} 근육량 (kg)`" />
          <select v-model="segments[key].level" :aria-label="`${label} 등급`">
            <option value="">등급 없음</option>
            <option v-for="level in LEVELS" :key="level.value" :value="level.value">{{ level.label }}</option>
          </select>
        </div>
      </fieldset>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="row">
        <button class="primary" type="submit" :disabled="saving">{{ saving ? '저장 중...' : '확인하고 저장' }}</button>
        <RouterLink class="button" to="/body-compositions">취소</RouterLink>
      </div>
    </form>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
form { display: grid; gap: 12px; margin-top: 16px; }
label { display: grid; gap: 4px; }
fieldset { display: grid; gap: 8px; margin: 0; padding: 0; border: 0; }
legend { padding: 0; font-weight: 600; }
.hint { margin: 0; font-size: 0.9rem; }
.segment { display: grid; grid-template-columns: 5em 1fr 1fr; gap: 8px; align-items: center; }
</style>
