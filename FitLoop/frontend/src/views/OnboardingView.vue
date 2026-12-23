<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getProfile, saveProfile } from '@/api/profile'
import { shortDate } from '@/utils/bodyComposition'
import { MUSCLE_OPTIONS, PAIN_AREA_OPTIONS, toMuscleValues, toPainAreaValues } from '@/utils/bodyParts'
import { errorMessage } from '@/utils/labels'

// 명세서 3절 면책 문구
const DISCLAIMER = 'FitLoop의 운동 추천은 일반적인 정보 제공을 위한 것이며 의료적 진단이나 처방을 대체하지 않습니다. 통증, 어지럼증 또는 이상 증상이 있으면 즉시 운동을 중단하고 의료 전문가와 상담하세요.'
const PAIN_NOTE_MAX = 300 // 백엔드 제한과 같다. AI에는 앞의 300자만 간다
const THIS_YEAR = new Date().getFullYear() // 출생연도는 올해까지

// 버튼으로 고르는 값. 화면에 보이는 순서대로 둔다
const option = (value, label) => ({ value, label })
const GENDERS = [option('MALE', '남성'), option('FEMALE', '여성'), option('OTHER', '미응답')]
const GOALS = [option('WEIGHT_LOSS', '체중 감량'), option('HYPERTROPHY', '근육 증가'), option('FITNESS', '체력 향상'), option('HEALTH', '건강 관리')]
const LEVELS = [option('BEGINNER', '초급'), option('INTERMEDIATE', '중급'), option('ADVANCED', '고급')]
const LOCATIONS = [option('GYM', '헬스장'), option('HOME', '집'), option('OUTDOOR', '야외')]
const DAY_COUNTS = [1, 2, 3, 4, 5, 6, 7]
const WEEKDAYS = ['월', '화', '수', '목', '금', '토', '일'] // 0=월. 백엔드 date.weekday()와 같은 번호

const router = useRouter()
const saving = ref(false)
const error = ref('')
const form = reactive({
  birth_year: 2000, gender: 'OTHER', height_cm: 170, weight_kg: 65,
  goal: 'HEALTH', level: 'BEGINNER', days_per_week: 3, preferred_weekdays: [],
  minutes_per_session: 60, location: 'GYM',
  focus_muscles: [], pain_areas: [], pain_note: '',
  disclaimer_agreed: false,
})
// 'loading' → 'new'(프로필 없음, 기본값으로 작성) | 'edit'(기존 값 불러옴) | 'failed'(불러오기 실패)
const status = ref('loading')
const agreedAt = ref('')
const latestInbody = ref(null) // 가장 최근 체성분 기록의 키·체중

// 키·체중이 최근 인바디 값과 같으면 라벨 옆에 어느 날 측정값인지 보여 준다
function fromInbody(key) {
  const value = latestInbody.value?.[key]
  return value !== null && value !== undefined && Number(form[key]) === value
}
const inbodyDate = computed(() => (latestInbody.value ? shortDate(latestInbody.value.measured_at) : ''))

// 희망 요일은 비우거나(고르게 배치) 주당 운동일 수만큼 고른다
const picked = computed(() => [...form.preferred_weekdays].sort((a, b) => a - b))
const weekdaysReady = computed(() => !picked.value.length || picked.value.length === form.days_per_week)
const weekdayNote = computed(() => {
  const need = form.days_per_week
  const count = picked.value.length
  if (!count) return { tone: 'muted', text: '요일을 안 고르면 쉬는 날을 사이사이 넣어서 알아서 정해 드려요.' }
  if (count < need) return { tone: 'warn', text: `${need - count}개 더 골라 주세요.` }
  if (count > need) return { tone: 'warn', text: `주 ${need}일이라 ${count - need}개는 빼 주세요.` }
  return { tone: 'ok', text: `새 플랜부터 ${picked.value.map((day) => WEEKDAYS[day]).join('·')}에 운동하도록 짜 드려요.` }
})
// 다 골랐으면 나머지 요일은 잠가서 더 고를 수 없게 한다
const lockWeekday = (day) => !form.preferred_weekdays.includes(day) && form.preferred_weekdays.length >= form.days_per_week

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
      preferred_weekdays: data.preferred_weekdays ?? [],
      minutes_per_session: data.minutes_per_session,
      location: data.location,
      focus_muscles: toMuscleValues(data.focus_muscles ?? []),
      pain_areas: toPainAreaValues(data.pain_areas ?? []),
      pain_note: (data.pain_note ?? '').slice(0, PAIN_NOTE_MAX),
      disclaimer_agreed: true, // 이미 동의한 사용자는 다시 체크하지 않아도 된다
    })
    latestInbody.value = data.latest_inbody ?? null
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
  error.value = ''
  if (!weekdaysReady.value) { error.value = `희망 요일을 ${form.days_per_week}개 골라 주세요.`; return }
  saving.value = true
  try {
    await saveProfile({ ...form, preferred_weekdays: picked.value })
    await router.push('/')
  } catch (e) {
    error.value = errorMessage(e, '프로필을 저장하지 못했습니다. 잠시 후 다시 시도해 주세요.')
  } finally { saving.value = false }
}
</script>

<template>
  <main>
    <h1>{{ status === 'edit' ? '운동 프로필 수정' : '운동 프로필' }}</h1>
    <p class="lead">입력한 정보로 AI가 4주 루틴을 짜 드려요. 아픈 곳이 있으면 그 부위에 무리가 가는 동작은 뺄게요.</p>
    <p v-if="status === 'loading'" class="muted">프로필을 불러오는 중...</p>
    <p v-else-if="status === 'failed'" class="error" role="alert">{{ error }}</p>
    <form v-else class="form" @submit.prevent="submit">
      <section class="panel">
        <h2>기본 정보</h2>
        <p class="hint">인바디를 기록하면 키와 체중이 자동으로 바뀌어요. 직접 고쳐도 괜찮아요.</p>
        <div class="grid four">
          <label class="field">
            <span class="field-label">출생 연도</span>
            <span class="input-unit">
              <input v-model.number="form.birth_year" type="number" inputmode="numeric" min="1900" :max="THIS_YEAR" required />
              <span class="unit">년</span>
            </span>
          </label>
          <div class="field">
            <span id="gender-label" class="field-label">성별</span>
            <div class="segmented" role="radiogroup" aria-labelledby="gender-label">
              <label v-for="item in GENDERS" :key="item.value" class="seg" :class="{ on: form.gender === item.value }">
                <input v-model="form.gender" class="sr-only" type="radio" name="gender" :value="item.value" />{{ item.label }}
              </label>
            </div>
          </div>
          <label class="field">
            <span class="field-label">키<span v-if="fromInbody('height_cm')" class="from">인바디 {{ inbodyDate }}</span></span>
            <span class="input-unit">
              <input v-model.number="form.height_cm" type="number" inputmode="decimal" min="50" max="250" step="0.1" required />
              <span class="unit">cm</span>
            </span>
          </label>
          <label class="field">
            <span class="field-label">체중<span v-if="fromInbody('weight_kg')" class="from">인바디 {{ inbodyDate }}</span></span>
            <span class="input-unit">
              <input v-model.number="form.weight_kg" type="number" inputmode="decimal" min="20" max="400" step="0.1" required />
              <span class="unit">kg</span>
            </span>
          </label>
        </div>
      </section>

      <section class="panel">
        <h2>운동 계획</h2>
        <div class="grid two">
          <div class="field">
            <span id="goal-label" class="field-label">목표</span>
            <div class="segmented" role="radiogroup" aria-labelledby="goal-label">
              <label v-for="item in GOALS" :key="item.value" class="seg" :class="{ on: form.goal === item.value }">
                <input v-model="form.goal" class="sr-only" type="radio" name="goal" :value="item.value" />{{ item.label }}
              </label>
            </div>
          </div>
          <div class="field">
            <span id="level-label" class="field-label">운동 수준</span>
            <div class="segmented" role="radiogroup" aria-labelledby="level-label">
              <label v-for="item in LEVELS" :key="item.value" class="seg" :class="{ on: form.level === item.value }">
                <input v-model="form.level" class="sr-only" type="radio" name="level" :value="item.value" />{{ item.label }}
              </label>
            </div>
          </div>
          <div class="field">
            <span id="location-label" class="field-label">장소</span>
            <div class="segmented" role="radiogroup" aria-labelledby="location-label">
              <label v-for="item in LOCATIONS" :key="item.value" class="seg" :class="{ on: form.location === item.value }">
                <input v-model="form.location" class="sr-only" type="radio" name="location" :value="item.value" />{{ item.label }}
              </label>
            </div>
          </div>
          <label class="field">
            <span class="field-label">회당 시간</span>
            <span class="input-unit">
              <input v-model.number="form.minutes_per_session" type="number" inputmode="numeric" min="20" max="180" step="5" required />
              <span class="unit">분</span>
            </span>
          </label>
        </div>

        <div class="grid two schedule">
          <div class="field">
            <span id="days-label" class="field-label">주당 운동일</span>
            <div class="segmented" role="radiogroup" aria-labelledby="days-label">
              <label v-for="count in DAY_COUNTS" :key="count" class="seg" :class="{ on: form.days_per_week === count }">
                <input v-model="form.days_per_week" class="sr-only" type="radio" name="days" :value="count" />{{ count }}일
              </label>
            </div>
          </div>
          <div class="field">
            <span id="weekday-label" class="field-label">
              희망 요일 <span class="optional">선택</span>
              <span class="count" :class="{ full: picked.length === form.days_per_week }">{{ picked.length }} / {{ form.days_per_week }}</span>
            </span>
            <div class="weekdays" role="group" aria-labelledby="weekday-label" aria-describedby="weekday-note">
              <label
                v-for="(name, day) in WEEKDAYS" :key="name" class="weekday"
                :class="{ on: form.preferred_weekdays.includes(day), locked: lockWeekday(day) }"
              >
                <input v-model="form.preferred_weekdays" class="sr-only" type="checkbox" :value="day" :disabled="lockWeekday(day)" />{{ name }}
              </label>
            </div>
            <p id="weekday-note" class="weekday-note" :class="weekdayNote.tone">{{ weekdayNote.text }}</p>
          </div>
        </div>
      </section>

      <fieldset class="panel">
        <legend class="sr-only">집중 부위</legend>
        <h2 aria-hidden="true">집중 부위 <span class="optional">선택</span></h2>
        <p class="hint">특히 키우고 싶은 부위가 있으면 골라 주세요. 여러 개 골라도 되고, 안 고르면 전신을 골고루 운동해요.</p>
        <div class="chips">
          <label v-for="item in MUSCLE_OPTIONS" :key="item.value" class="chip" :class="{ on: form.focus_muscles.includes(item.value) }">
            <input v-model="form.focus_muscles" class="sr-only" type="checkbox" :value="item.value" />{{ item.label }}
          </label>
        </div>
      </fieldset>

      <fieldset class="panel">
        <legend class="sr-only">통증·부상 부위</legend>
        <h2 aria-hidden="true">통증·부상 부위 <span class="optional">선택</span></h2>
        <p class="hint">아픈 곳이 있을 때만 골라 주세요. 그 부위에 무리가 가는 동작은 루틴과 대체 운동에서 빼 드릴게요.</p>
        <div class="chips">
          <label v-for="item in PAIN_AREA_OPTIONS" :key="item.value" class="chip pain" :class="{ on: form.pain_areas.includes(item.value) }">
            <input v-model="form.pain_areas" class="sr-only" type="checkbox" :value="item.value" />{{ item.label }}
          </label>
        </div>
        <label class="field note">
          <span class="field-label">통증 설명 <span class="optional">선택</span></span>
          <textarea
            v-model="form.pain_note" :maxlength="PAIN_NOTE_MAX" rows="3"
            placeholder="예: 계단을 내려갈 때 무릎이 가끔 시큰해요" aria-describedby="pain-note-count"
          />
          <span id="pain-note-count" class="length">{{ form.pain_note.length }} / {{ PAIN_NOTE_MAX }}</span>
        </label>
      </fieldset>

      <section class="panel">
        <h2>면책 안내</h2>
        <p class="disclaimer">{{ DISCLAIMER }}</p>
        <p v-if="status === 'edit'" class="agreed">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12.5l4 4 8-9" /></svg>
          안내에 동의했어요.<span v-if="agreedAt" class="muted"> ({{ agreedAt }})</span>
        </p>
        <label v-else class="agree"><input v-model="form.disclaimer_agreed" type="checkbox" required /> 위 안내를 읽고 동의합니다.</label>
      </section>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="actions">
        <button class="btn primary" type="submit" :disabled="saving">{{ saving ? '저장 중...' : '프로필 저장' }}</button>
      </div>
    </form>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { word-break: keep-all; } /* 한글이 낱자로 끊기지 않게 */
h1 { margin-bottom: 6px; }
.lead { margin: 0 0 20px; color: #475467; }

.form { display: grid; gap: 16px; }
.panel { display: grid; gap: 14px; align-content: start; margin: 0; padding: 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; min-width: 0; }
.panel h2 { display: flex; align-items: center; gap: 8px; color: #101828; font-size: 1.1rem; }
.hint { margin: -8px 0 0; color: #667085; font-size: 0.88rem; }
.optional { padding: 2px 8px; border-radius: 999px; background: #f2f4f7; color: #475467; font-size: 0.75rem; font-weight: 600; }

.grid { display: grid; gap: 16px; }
.grid.four { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.grid.two { grid-template-columns: repeat(2, minmax(0, 1fr)); }
/* 운동 요일은 선 아래에 따로 묶는다 */
.schedule { padding-top: 16px; border-top: 1px solid #f2f4f7; }
.field { display: grid; gap: 6px; align-content: start; min-width: 0; }
.field-label { display: flex; align-items: center; gap: 6px; min-height: 22px; color: #344054; font-size: 0.9rem; font-weight: 600; }
/* 프로필 값이 최근 인바디 측정값과 같을 때 */
.from { padding: 1px 7px; border-radius: 6px; background: #eff6ff; color: #175cd3; font-size: 0.72rem; font-weight: 700; }

/* 숫자 칸 오른쪽에 단위를 붙인다 (체성분 입력 화면과 같은 모양) */
.input-unit { display: flex; align-items: center; height: 44px; box-sizing: border-box; background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; }
.input-unit:focus-within, textarea:focus { border-color: #175cd3; box-shadow: 0 0 0 3px #d1e9ff; outline: none; }
.input-unit input {
  flex: 1; width: 0; min-width: 0; padding: 0 12px; background: none; border: 0; border-radius: 10px;
  color: #101828; font: inherit; font-size: 1.02rem; font-weight: 600; outline: none; -moz-appearance: textfield;
}
.input-unit input::-webkit-outer-spin-button, .input-unit input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
.unit { padding-right: 12px; color: #667085; font-size: 0.9rem; }

/* 하나만 고르는 값: 회색 틀 안에서 고른 칸만 흰색 */
.segmented { display: flex; gap: 2px; height: 44px; box-sizing: border-box; padding: 3px; background: #f2f4f7; border-radius: 10px; }
.seg {
  flex: 1; display: flex; align-items: center; justify-content: center; min-width: 0; padding: 0 6px;
  border: 1px solid transparent; border-radius: 8px; color: #475467; font-size: 0.9rem; font-weight: 600;
  white-space: nowrap; cursor: pointer; user-select: none;
}
.seg:hover { color: #101828; }
.seg.on { background: #fff; border-color: #d0d5dd; color: #175cd3; box-shadow: 0 1px 2px rgba(16, 24, 40, 0.06); }
.seg:has(input:focus-visible), .weekday:has(input:focus-visible), .chip:has(input:focus-visible) { outline: 2px solid #175cd3; outline-offset: 2px; }

/* 희망 요일: 달력처럼 동그라미 7개 */
.count { margin-left: auto; color: #667085; font-size: 0.82rem; font-variant-numeric: tabular-nums; }
.count.full { color: #175cd3; }
.weekdays { display: flex; justify-content: space-between; gap: 6px; }
.weekday {
  display: grid; place-items: center; width: 44px; height: 44px; box-sizing: border-box;
  border: 1px solid #d0d5dd; border-radius: 50%; background: #fff; color: #344054; font-weight: 600;
  cursor: pointer; user-select: none;
}
.weekday:hover { border-color: #84adff; }
.weekday.on { background: #175cd3; border-color: #175cd3; color: #fff; }
.weekday.locked { background: #f9fafb; border-color: #eaecf0; color: #98a2b3; cursor: not-allowed; }
.weekday-note { margin: 2px 0 0; font-size: 0.85rem; }
.weekday-note.muted { color: #667085; }
.weekday-note.warn { color: #b54708; }
.weekday-note.ok { color: #175cd3; font-weight: 600; }

/* 여러 개 고르는 부위 */
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip {
  display: inline-flex; align-items: center; padding: 7px 14px; border: 1px solid #d0d5dd; border-radius: 999px;
  background: #fff; color: #344054; font-size: 0.9rem; font-weight: 600; cursor: pointer; user-select: none;
}
.chip:hover { border-color: #84adff; }
.chip.on { background: #eff6ff; border-color: #84adff; color: #175cd3; }
.chip.on::before { content: '✓'; margin-right: 6px; }
.chip.pain.on { background: #fef3f2; border-color: #fda29b; color: #b42318; }
.chip.pain:hover { border-color: #fda29b; }

.note { margin-top: 2px; }
textarea {
  padding: 10px 12px; border: 1px solid #d0d5dd; border-radius: 10px; color: #101828;
  font: inherit; line-height: 1.5; resize: vertical;
}
textarea::placeholder { color: #98a2b3; }
.length { justify-self: end; color: #667085; font-size: 0.82rem; font-variant-numeric: tabular-nums; }

.disclaimer { margin: 0; padding: 14px 16px; background: #f9fafb; border-radius: 10px; color: #475467; font-size: 0.92rem; line-height: 1.65; }
.agreed { display: flex; align-items: center; gap: 8px; margin: 0; color: #344054; font-weight: 600; }
.agreed svg { width: 22px; height: 22px; padding: 3px; box-sizing: border-box; background: #ecfdf3; border-radius: 50%; fill: none; stroke: #067647; stroke-width: 2.6; stroke-linecap: round; stroke-linejoin: round; }
.agreed .muted { font-weight: 400; }
.agree { display: flex; align-items: center; gap: 8px; color: #344054; font-weight: 600; cursor: pointer; }
.agree input { width: 18px; height: 18px; margin: 0; padding: 0; accent-color: #175cd3; }

.error { margin: 0; }
.actions { display: flex; justify-content: flex-end; }
.btn {
  display: inline-flex; align-items: center; justify-content: center; min-width: 160px; padding: 12px 20px;
  border: 1px solid #175cd3; border-radius: 10px; background: #175cd3; color: #fff; font: inherit; font-weight: 600; cursor: pointer;
}
.btn:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

@media (max-width: 760px) {
  .grid.four { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .grid.two { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 480px) {
  .panel { padding: 16px; }
  .grid.four { grid-template-columns: minmax(0, 1fr); }
  .weekday { width: 40px; height: 40px; }
  .actions .btn { flex: 1; }
}
</style>
