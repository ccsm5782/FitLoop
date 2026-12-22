<script setup>
import { onBeforeUnmount, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { saveBodyComposition } from '@/api/bodyMetrics'
import { useBodyMetricsStore } from '@/stores/bodyMetrics'
import { LEVELS, METRICS, SEGMENTS } from '@/utils/bodyComposition'
import { errorMessage, todayText } from '@/utils/labels'

// 주요 수치 6칸 (체성분 기록 화면의 카드와 같은 순서). 체중만 꼭 적는다
const FIELDS = METRICS.map((metric) => ({
  ...metric,
  step: metric.digits ? 0.1 : 1,
  max: metric.key === 'inbody_score' ? 120 : null,
  required: metric.key === 'weight_kg',
}))

const router = useRouter()
const store = useBodyMetricsStore()
const draft = store.draft // 이미지 분석 결과. 없으면 직접 입력
const today = todayText()
const saving = ref(false)
const error = ref('')
const form = reactive({
  measured_at: draft ? draft.measured_at ?? '' : today,
  height_cm: draft?.height_cm ?? '', // 결과지 머리글의 신장
  ...Object.fromEntries(FIELDS.map(({ key }) => [key, draft?.[key] ?? ''])),
})
// 부위별 근육 분석. 결과지에 없으면 비워 두고 저장해도 된다
const segments = reactive(Object.fromEntries(SEGMENTS.map(({ key }) => {
  const item = draft?.segmental_muscle?.[key]
  return [key, { kg: item?.kg ?? '', level: item?.level ?? '' }]
})))
const blank = (value) => (value === '' ? null : value)
// 등급 버튼은 같은 것을 다시 누르면 선택을 푼다
const toggleLevel = (key, value) => { segments[key].level = segments[key].level === value ? '' : value }

async function save() {
  saving.value = true; error.value = ''
  try {
    await saveBodyComposition({
      measured_at: form.measured_at,
      height_cm: blank(form.height_cm),
      // 비운 칸은 0이 아니라 null로 보낸다
      ...Object.fromEntries(FIELDS.map(({ key }) => [key, blank(form[key])])),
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
    <p class="lead">{{ draft ? '결과지와 비교해 보고 틀린 숫자만 고쳐 주세요. 키와 체중은 프로필에도 반영돼요.' : '인바디 결과지의 숫자를 옮겨 적어 주세요. 체중만 적어도 저장할 수 있어요. 키와 체중은 프로필에도 반영돼요.' }}</p>

    <section v-if="draft" class="ai-note">
      <div class="ai-head">
        <p>AI가 읽은 값입니다. <strong>결과지와 비교해서 틀린 숫자를 고친 뒤</strong> 저장해 주세요. 못 읽은 항목은 비어 있습니다.</p>
        <span class="confidence">판독 확신도 {{ Math.round(draft.confidence * 100) }}%</span>
      </div>
      <ul v-if="draft.warnings.length" class="warnings"><li v-for="text in draft.warnings" :key="text">{{ text }}</li></ul>
    </section>

    <form class="form" @submit.prevent="save">
      <section class="panel">
        <div class="panel-head">
          <h2>주요 수치</h2>
          <!-- 결과지 머리글(측정일, 신장)과 같은 자리 -->
          <div class="head-fields">
            <label class="date">
              <span>측정 날짜</span>
              <input v-model="form.measured_at" type="date" :max="today" required />
            </label>
            <label class="date">
              <span>키</span>
              <span class="input-unit height">
                <input v-model.number="form.height_cm" type="number" inputmode="decimal" step="0.1" min="50" max="250" placeholder="-" />
                <span class="unit">cm</span>
              </span>
            </label>
          </div>
        </div>
        <div class="fields">
          <label v-for="field in FIELDS" :key="field.key" class="field">
            <span class="field-label">{{ field.label }}<em v-if="field.required">필수</em></span>
            <span class="input-unit">
              <input
                v-model.number="form[field.key]" type="number" inputmode="decimal"
                :step="field.step" min="0" :max="field.max" :required="field.required" placeholder="-"
              />
              <span v-if="field.unit" class="unit">{{ field.unit }}</span>
            </span>
          </label>
        </div>
      </section>

      <fieldset class="panel">
        <legend class="sr-only">부위별 근육 분석</legend>
        <div class="panel-head">
          <h2>부위별 근육 분석 <span class="optional">선택</span></h2>
        </div>
        <p class="hint">결과지의 부위별 근육량(kg)과 표준이하·표준·표준이상 중 표시된 칸을 옮겨 주세요. 없으면 비워 두세요.</p>
        <div class="segments">
          <div v-for="{ key, label } in SEGMENTS" :key="key" class="segment">
            <span class="segment-name">{{ label }}</span>
            <span class="input-unit">
              <input
                v-model.number="segments[key].kg" type="number" inputmode="decimal" step="0.1" min="0" placeholder="-"
                :aria-label="`${label} 근육량 (kg)`"
              />
              <span class="unit">kg</span>
            </span>
            <div class="levels" role="group" :aria-label="`${label} 등급`">
              <button
                v-for="level in LEVELS" :key="level.value" type="button" :class="[level.value.toLowerCase(), { on: segments[key].level === level.value }]"
                :aria-pressed="segments[key].level === level.value" @click="toggleLevel(key, level.value)"
              >{{ level.label }}</button>
            </div>
          </div>
        </div>
      </fieldset>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="actions">
        <RouterLink class="btn" to="/body-compositions">취소</RouterLink>
        <button class="btn primary" type="submit" :disabled="saving">{{ saving ? '저장 중...' : '확인하고 저장' }}</button>
      </div>
    </form>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { word-break: keep-all; } /* 한글이 낱자로 끊기지 않게 */
h1 { margin-bottom: 6px; }
.lead { margin: 0 0 20px; color: #475467; }

.ai-note { display: grid; gap: 10px; margin-bottom: 16px; padding: 16px 18px; background: #f5f9ff; border: 1px solid #d1e9ff; border-radius: 14px; }
.ai-head { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 10px 16px; }
.ai-head p { flex: 1 1 360px; margin: 0; color: #344054; line-height: 1.55; }
.confidence { padding: 4px 12px; border-radius: 999px; background: #d1e9ff; color: #175cd3; font-size: 0.85rem; font-weight: 700; white-space: nowrap; }
.warnings { display: grid; gap: 4px; margin: 0; padding: 10px 14px 10px 30px; background: #fffaeb; border-radius: 10px; color: #b54708; font-size: 0.9rem; }

.form { display: grid; gap: 16px; }
.panel { display: grid; gap: 16px; margin: 0; padding: 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; min-width: 0; }
.panel-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; }
.panel-head h2 { display: flex; align-items: center; gap: 8px; color: #101828; font-size: 1.1rem; }
.optional { padding: 2px 8px; border-radius: 999px; background: #f2f4f7; color: #475467; font-size: 0.75rem; font-weight: 600; }
.hint { margin: -6px 0 0; color: #667085; font-size: 0.88rem; }

.date { display: flex; align-items: center; gap: 10px; color: #475467; font-size: 0.9rem; font-weight: 600; }
.head-fields { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 18px; }
.date > input { padding: 8px 12px; border: 1px solid #d0d5dd; border-radius: 10px; color: #101828; font: inherit; }
.height { width: 112px; }
.input-unit.height input { padding: 8px 10px; font-size: 1rem; }

/* 6칸을 3 × 2로 */
.fields { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px 16px; }
.field { display: grid; gap: 6px; }
.field-label { display: flex; align-items: center; gap: 6px; color: #344054; font-size: 0.9rem; font-weight: 600; }
.field-label em { padding: 1px 6px; border-radius: 6px; background: #eff6ff; color: #175cd3; font-size: 0.72rem; font-style: normal; font-weight: 700; }

/* 숫자 칸 오른쪽에 단위를 붙인다 */
.input-unit { display: flex; align-items: center; background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; }
.input-unit:focus-within, .date > input:focus { border-color: #175cd3; box-shadow: 0 0 0 3px #d1e9ff; outline: none; }
.input-unit input {
  flex: 1; width: 0; min-width: 0; padding: 10px 12px; background: none; border: 0; border-radius: 10px;
  color: #101828; font: inherit; font-size: 1.05rem; font-weight: 600; outline: none; -moz-appearance: textfield;
}
.input-unit input::-webkit-outer-spin-button, .input-unit input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
.input-unit input::placeholder { color: #98a2b3; font-weight: 400; }
.unit { padding-right: 12px; color: #667085; font-size: 0.9rem; }

/* 부위: 이름 | 근육량 | 등급 버튼 */
.segments { display: grid; }
.segment { display: grid; grid-template-columns: 72px 160px minmax(0, 1fr); gap: 14px; align-items: center; padding: 10px 0; border-top: 1px solid #f2f4f7; }
.segment:first-child { border-top: 0; padding-top: 0; }
.segment-name { color: #101828; font-weight: 600; }
.levels { display: flex; gap: 2px; padding: 3px; background: #f2f4f7; border-radius: 10px; }
.levels button {
  flex: 1; padding: 7px 14px; background: none; border: 1px solid transparent; border-radius: 8px;
  color: #475467; font-size: 0.88rem; font-weight: 600;
}
.levels button:hover { color: #101828; }
/* 선택한 등급: 체성분 기록 화면의 등급 배지와 같은 색 */
.levels button.on { background: #fff; border-color: #d0d5dd; color: #344054; }
.levels button.under.on { background: #fef0c7; border-color: #fedf89; color: #93370d; }
.levels button.over.on { background: #d1e9ff; border-color: #b2ddff; color: #175cd3; }

.error { margin: 0; }
.actions { display: flex; justify-content: flex-end; gap: 8px; }
.btn {
  display: inline-flex; align-items: center; justify-content: center; min-width: 96px; padding: 11px 18px;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px;
  color: #344054; font: inherit; font-weight: 600; text-decoration: none; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { min-width: 140px; background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn:focus-visible, .levels button:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

@media (max-width: 760px) {
  .fields { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .segment { grid-template-columns: 64px minmax(0, 1fr); }
  .levels { grid-column: 1 / -1; }
}
@media (max-width: 480px) {
  .panel { padding: 16px; }
  .actions .btn { flex: 1; }
}
</style>
