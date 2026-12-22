<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getProfile, saveProfile } from '@/api/profile'
import { MUSCLE_OPTIONS, PAIN_AREA_OPTIONS, toMuscleValues, toPainAreaValues } from '@/utils/bodyParts'
import { errorMessage } from '@/utils/labels'

// 명세서 3절 면책 문구
const DISCLAIMER = 'FitLoop의 운동 추천은 일반적인 정보 제공을 위한 것이며 의료적 진단이나 처방을 대체하지 않습니다. 통증, 어지럼증 또는 이상 증상이 있으면 즉시 운동을 중단하고 의료 전문가와 상담하세요.'
const PAIN_NOTE_MAX = 300 // 백엔드 제한과 같다. AI에는 앞의 300자만 간다

const router = useRouter()
const saving = ref(false)
const error = ref('')
const form = reactive({
  birth_year: 2000, gender: 'OTHER', height_cm: 170, weight_kg: 65,
  goal: 'HEALTH', level: 'BEGINNER', days_per_week: 3,
  minutes_per_session: 60, location: 'GYM',
  focus_muscles: [], pain_areas: [], pain_note: '',
  disclaimer_agreed: false,
})
// 'loading' → 'new'(프로필 없음, 기본값으로 작성) | 'edit'(기존 값 불러옴) | 'failed'(불러오기 실패)
const status = ref('loading')
const agreedAt = ref('')

async function loadProfile() {
  try {
    const { data } = await getProfile()
    Object.assign(form, {
      birth_year: data.birth_year,
      gender: data.gender,
      height_cm: Number(data.height_cm), // API는 "72.4"처럼 문자열로 준다
      weight_kg: Number(data.weight_kg),
      goal: data.goal,
      level: data.level,
      days_per_week: data.days_per_week,
      minutes_per_session: data.minutes_per_session,
      location: data.location,
      focus_muscles: toMuscleValues(data.focus_muscles ?? []),
      pain_areas: toPainAreaValues(data.pain_areas ?? []),
      pain_note: (data.pain_note ?? '').slice(0, PAIN_NOTE_MAX),
      disclaimer_agreed: true, // 이미 동의한 사용자는 다시 체크하지 않아도 된다
    })
    agreedAt.value = data.disclaimer_agreed_at ? data.disclaimer_agreed_at.slice(0, 10) : ''
    status.value = 'edit'
  } catch (e) {
    if (e.response?.status === 404) {
      status.value = 'new'
    } else {
      // 기본값으로 저장해 기존 프로필을 덮어쓰지 않도록 저장을 막는다
      status.value = 'failed'
      error.value = '프로필을 불러오지 못했습니다. 새로고침해 주세요.'
    }
  }
}

onMounted(loadProfile)

async function submit() {
  saving.value = true; error.value = ''
  try {
    await saveProfile({ ...form })
    await router.push('/')
  } catch (e) {
    error.value = errorMessage(e, '프로필을 저장하지 못했습니다. 잠시 후 다시 시도해 주세요.')
  } finally { saving.value = false }
}
</script>

<template>
  <main>
    <h1>{{ status === 'edit' ? '운동 프로필 수정' : '운동 프로필' }}</h1>
    <p class="muted lead">입력한 내용으로 AI가 4주 루틴을 만들고, 통증이 있는 부위에 부담이 큰 동작은 미리 뺍니다.</p>
    <p v-if="status === 'loading'" class="muted">프로필을 불러오는 중...</p>
    <p v-else-if="status === 'failed'" class="error" role="alert">{{ error }}</p>
    <form v-else @submit.prevent="submit">
      <section class="card">
        <h2>기본 정보</h2>
        <div class="fields">
          <label>출생 연도 <input v-model.number="form.birth_year" type="number" min="1900" max="2100" required /></label>
          <label>성별
            <select v-model="form.gender"><option value="OTHER">미응답</option><option value="MALE">남성</option><option value="FEMALE">여성</option></select>
          </label>
          <label>키(cm) <input v-model.number="form.height_cm" type="number" min="50" max="250" step="0.1" required /></label>
          <label>체중(kg) <input v-model.number="form.weight_kg" type="number" min="20" max="400" step="0.1" required /></label>
        </div>
      </section>

      <section class="card">
        <h2>운동 계획</h2>
        <div class="fields">
          <label>목표
            <select v-model="form.goal"><option value="WEIGHT_LOSS">체중 감량</option><option value="HYPERTROPHY">근육 증가</option><option value="FITNESS">체력 향상</option><option value="HEALTH">건강 관리</option></select>
          </label>
          <label>운동 수준
            <select v-model="form.level"><option value="BEGINNER">초급</option><option value="INTERMEDIATE">중급</option><option value="ADVANCED">숙련</option></select>
          </label>
          <label>주당 운동일 <input v-model.number="form.days_per_week" type="number" min="1" max="7" required /></label>
          <label>회당 시간(분) <input v-model.number="form.minutes_per_session" type="number" min="20" max="180" step="5" required /></label>
          <label>장소
            <select v-model="form.location"><option value="GYM">헬스장</option><option value="HOME">집</option><option value="OUTDOOR">야외</option></select>
          </label>
        </div>
      </section>

      <fieldset class="card">
        <legend>집중 부위</legend>
        <p class="muted hint">더 키우고 싶은 부위를 여러 개 고를 수 있어요. 고르지 않으면 고르게 짭니다.</p>
        <div class="chips">
          <label v-for="option in MUSCLE_OPTIONS" :key="option.value" class="chip" :class="{ on: form.focus_muscles.includes(option.value) }">
            <input v-model="form.focus_muscles" type="checkbox" :value="option.value" />
            <span v-if="form.focus_muscles.includes(option.value)" aria-hidden="true">✓ </span>{{ option.label }}
          </label>
        </div>
      </fieldset>

      <fieldset class="card">
        <legend>통증·부상 부위</legend>
        <p class="muted hint">있을 때만 골라 주세요. 고른 부위에 부담이 큰 동작은 루틴과 대체 운동에서 뺍니다.</p>
        <div class="chips">
          <label v-for="option in PAIN_AREA_OPTIONS" :key="option.value" class="chip" :class="{ on: form.pain_areas.includes(option.value) }">
            <input v-model="form.pain_areas" type="checkbox" :value="option.value" />
            <span v-if="form.pain_areas.includes(option.value)" aria-hidden="true">✓ </span>{{ option.label }}
          </label>
        </div>
        <label class="note">통증 설명 (선택)
          <textarea
            v-model="form.pain_note" :maxlength="PAIN_NOTE_MAX" rows="3"
            placeholder="예: 계단을 내려갈 때 무릎이 가끔 시큰해요" aria-describedby="pain-note-count"
          />
          <span id="pain-note-count" class="muted count">{{ form.pain_note.length }} / {{ PAIN_NOTE_MAX }}</span>
        </label>
      </fieldset>

      <section class="card">
        <h2>면책 안내</h2>
        <p class="notice disclaimer">{{ DISCLAIMER }}</p>
        <p v-if="status === 'edit'" class="muted agreed">위 안내에 동의했습니다.<span v-if="agreedAt"> ({{ agreedAt }})</span></p>
        <label v-else class="agree"><input v-model="form.disclaimer_agreed" type="checkbox" required /> 위 안내를 읽고 동의합니다.</label>
      </section>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <button class="primary submit" :disabled="saving">{{ saving ? '저장 중...' : '프로필 저장' }}</button>
    </form>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { max-width: 720px; }
.lead { margin-top: -8px; }
form { display: grid; gap: 0; }
fieldset.card { margin-inline: 0; min-width: 0; }
/* legend는 기본으로 테두리 위에 걸리므로, 다른 카드의 제목처럼 안쪽에 둔다 */
legend { float: left; width: 100%; padding: 0; font-size: 1.5em; font-weight: 700; }
legend + .hint { clear: both; padding-top: 4px; }
h2 { font-size: 1.5em; }
.fields { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 12px; margin-top: 12px; }
label { display: grid; gap: 4px; }
.hint { margin: 4px 0 0; font-size: 0.9rem; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.chip { display: inline-flex; align-items: center; position: relative; padding: 6px 14px; border: 1px solid #d0d5dd; border-radius: 999px; background: #fff; cursor: pointer; user-select: none; }
.chip input { position: absolute; opacity: 0; pointer-events: none; }
.chip.on { background: #175cd3; border-color: #175cd3; color: #fff; }
.chip:focus-within { outline: 2px solid #84adff; outline-offset: 2px; }
.note { margin-top: 16px; }
.count { justify-self: end; font-size: 0.85rem; }
.disclaimer { margin: 12px 0; line-height: 1.6; }
.agree { grid-template-columns: auto 1fr; align-items: center; gap: 8px; }
.agreed { margin: 0; }
.submit { width: 100%; padding: 12px; }
</style>
