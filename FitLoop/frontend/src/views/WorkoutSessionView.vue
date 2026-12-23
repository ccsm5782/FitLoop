<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { removeAddedExercise } from '@/api/replacements'
import { completeSession, getSession } from '@/api/workouts'
import AddExerciseModal from '@/components/workout/AddExerciseModal.vue'
import ExerciseLogCard from '@/components/workout/ExerciseLogCard.vue'
import PainField from '@/components/workout/PainField.vue'
import ReplaceExerciseModal from '@/components/workout/ReplaceExerciseModal.vue'
import ScorePicker, { RPE_LABELS } from '@/components/workout/ScorePicker.vue'
import { PAIN_AREAS, dateLabel, errorMessage, exerciseName } from '@/utils/labels'

const route = useRoute()
const session = ref(null)
const attendance = ref(null)
const loading = ref(true)
const completing = ref(false)
const loadError = ref('')
// 없는 기록(404)이면 다시 시도해도 같으므로 "오늘의 운동" 링크를 보여 준다 (Y-10)
const notFound = ref(false)
const error = ref('')
const form = reactive({ overall_rpe: null, pain_occurred: false, pain_area: null, feedback_note: '' })
// 대체 운동 모달을 연 계획 운동 (김유민)
const replacing = ref(null)
// 운동 추가 창과 직접 추가한 운동 빼기 (김유민)
const adding = ref(false)
const removingId = ref(null)
const listError = ref('')

const finished = computed(() => session.value?.status === 'COMPLETED')
const day = computed(() => session.value?.workout_day)
const exercises = computed(() => session.value?.workout_day.exercises ?? [])
// 운동을 교체해도 계획 id는 그대로라서, 지금 운동의 기록인지까지 확인한다
const logFor = (planned) => session.value.exercise_logs.find(
  (log) => log.planned_exercise_id === planned.id && log.exercise.id === planned.exercise.id,
) ?? null
// 기록한 뒤 다른 운동으로 교체한 종목 (통증 기록 등)
const replacedLogs = computed(() => {
  const current = exercises.value.map(logFor)
  return session.value.exercise_logs.filter((log) => !current.includes(log))
})
// 출석 기준과 같이 완료한 세트가 있어야 한 것으로 센다
const isDone = (planned) => Boolean(logFor(planned)?.completed_sets)
const doneCount = computed(() => exercises.value.filter(isDone).length)
const donePercent = computed(() => (exercises.value.length ? Math.round((doneCount.value / exercises.value.length) * 100) : 0))
const requiredLeft = computed(() => exercises.value.filter((item) => item.is_required && !isDone(item)).length)
// 필수 운동을 다 하지 않아 오늘 출석이 기록되지 않은 경우. 어제까지의 연속 기록은 남아 있을 수 있다.
const missedAttendance = computed(() => attendance.value && !attendance.value.created
  && (requiredLeft.value > 0 || !attendance.value.current_streak))

async function load() {
  loadError.value = ''
  notFound.value = false
  try { session.value = (await getSession(route.params.id)).data }
  catch (e) {
    notFound.value = e.response?.status === 404
    loadError.value = errorMessage(e, '운동 기록을 불러오지 못했습니다.')
  }
  finally { loading.value = false }
}

function onSaved(log) {
  const logs = session.value.exercise_logs
  const index = logs.findIndex((item) => item.id === log.id)
  if (index >= 0) logs[index] = log
  else logs.push(log)
}

async function complete() {
  error.value = ''
  if (form.overall_rpe === null) {
    error.value = '오늘 전체 강도를 골라 주세요.'
    return
  }
  if (form.pain_occurred && !form.pain_area) {
    error.value = '통증 부위를 골라 주세요.'
    return
  }
  completing.value = true
  try {
    const response = await completeSession(session.value.id, {
      ...form, pain_area: form.pain_occurred ? form.pain_area : null,
    })
    attendance.value = response.data.attendance
    await load()
    window.scrollTo({ top: 0 })
  } catch (e) { error.value = errorMessage(e, '운동을 완료하지 못했습니다.') }
  finally { completing.value = false }
}

async function onReplaced() {
  replacing.value = null
  await load()
}

// 추가한 운동 카드로 내려가서 바로 기록할 수 있게 한다
async function onAdded(planned) {
  adding.value = false
  listError.value = ''
  await load()
  await nextTick()
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  document.getElementById(`planned-${planned.id}`)?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' })
}

async function removeAdded(item) {
  removingId.value = item.id
  listError.value = ''
  try {
    await removeAddedExercise(day.value.id, item.id)
    await load()
  } catch (e) { listError.value = errorMessage(e, '운동을 빼지 못했습니다.') }
  finally { removingId.value = null }
}
onMounted(load)
</script>

<template>
  <main>
    <p v-if="loading" class="state">운동 기록을 불러오는 중이에요...</p>
    <section v-else-if="loadError" class="state error">
      <p role="alert">{{ loadError }}</p>
      <RouterLink v-if="notFound" class="btn primary" to="/workout/today">오늘의 운동</RouterLink>
      <button v-else class="btn" type="button" @click="load">다시 시도</button>
    </section>
    <template v-else>
      <!-- 오늘 운동 요약. 끝나면 결과를 보여 준다 -->
      <section class="head" :class="{ finished }">
        <p class="when">{{ dateLabel(day.scheduled_date) }} <span class="week">{{ day.week_number }}주차</span></p>
        <h1>{{ day.title }}</h1>

        <template v-if="finished">
          <p class="done-title" role="status">✓ 운동을 마쳤어요</p>
          <dl class="stats">
            <div><dt>총 볼륨</dt><dd>{{ session.total_volume_kg.toLocaleString() }}<span>kg</span></dd></div>
            <div><dt>기록한 종목</dt><dd>{{ session.exercise_logs.length }}<span>개</span></dd></div>
            <div><dt>전체 강도</dt><dd>{{ session.overall_rpe ?? '-' }}<span v-if="session.overall_rpe">/ 10</span></dd></div>
          </dl>
          <p v-if="attendance?.current_streak" class="streak">계획한 운동을 {{ attendance.current_streak }}회 연속으로 지켰어요.</p>
          <p v-if="missedAttendance" class="hint">필수 운동을 모두 마친 날만 출석으로 기록돼요.</p>
          <div class="head-actions">
            <!-- 후기는 운동 하나에 한 번만 쓸 수 있다 -->
            <RouterLink v-if="!session.is_posted" class="btn primary" :to="`/community/new?session=${session.id}`">후기 쓰기</RouterLink>
            <RouterLink class="btn" to="/plans">플랜으로 돌아가기</RouterLink>
          </div>
        </template>

        <div v-else class="progress">
          <div class="progress-text">
            <span><strong>{{ doneCount }}</strong> / {{ exercises.length }}종목 기록</span>
            <span v-if="requiredLeft" class="left">필수 {{ requiredLeft }}개 남음</span>
            <span v-else class="left ok">필수 운동을 모두 기록했어요</span>
          </div>
          <span class="bar" aria-hidden="true"><span :style="{ width: `${donePercent}%` }"></span></span>
          <p class="hint">한 종목을 마칠 때마다 저장해 주세요. 다 하면 맨 아래에서 운동을 완료해요.</p>
        </div>
      </section>

      <p class="notice" role="note">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 8v5M12 16.5v.01" /></svg>
        사진은 동작을 이해하기 위한 참고 자료예요. 통증이나 이상한 느낌이 들면 바로 운동을 멈추세요.
      </p>

      <div class="logs">
        <ExerciseLogCard
          v-for="item in exercises" :id="`planned-${item.id}`" :key="`${item.id}-${item.exercise.id}`"
          :session-id="session.id" :planned="item" :log="logFor(item)" :readonly="finished" @saved="onSaved"
        >
          <template #actions>
            <!-- 통증을 기록한 종목은 대체 창이 "통증"과 그 부위를 고른 채로 열린다 -->
            <p v-if="logFor(item)?.pain_occurred" class="pain-alert">
              통증({{ PAIN_AREAS[logFor(item).pain_area] ?? '부위 미선택' }})을 기록했어요. 부담이 적은 운동으로 바꿔 보세요.
            </p>
            <div class="action-row">
              <button class="replace" :class="{ urgent: logFor(item)?.pain_occurred }" type="button" @click="replacing = item">
                <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 7h11l-3-3M16 13H5l3 3" /></svg>
                {{ logFor(item)?.pain_occurred ? '통증에 맞는 대체 운동 보기' : '대체 운동' }}
              </button>
              <!-- 직접 추가한 운동은 기록하기 전이면 뺄 수 있다 -->
              <button
                v-if="item.is_added && !logFor(item)" class="remove" type="button"
                :disabled="removingId === item.id" @click="removeAdded(item)"
              >{{ removingId === item.id ? '빼는 중...' : '빼기' }}</button>
            </div>
          </template>
        </ExerciseLogCard>
      </div>
      <p v-if="listError" class="list-error" role="alert">{{ listError }}</p>
      <button v-if="!finished" class="add-exercise" type="button" @click="adding = true">
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 4v12M4 10h12" /></svg>
        <span>
          <strong>운동 추가</strong>
          <small>더 하고 싶은 운동이 있으면 골라서 넣어요</small>
        </span>
      </button>
      <AddExerciseModal v-if="adding" :workout-day-id="day.id" @close="adding = false" @added="onAdded" />
      <ReplaceExerciseModal
        v-if="replacing" :planned="replacing" :workout-day-id="session.workout_day.id"
        :pain-area="logFor(replacing)?.pain_area ?? null" @close="replacing = null" @replaced="onReplaced"
      />

      <section v-if="replacedLogs.length" class="panel replaced">
        <h2>바꾸기 전에 한 운동</h2>
        <ul>
          <li v-for="log in replacedLogs" :key="log.id">
            <span class="replaced-name">{{ exerciseName(log.exercise) }}</span>
            <span class="replaced-info">{{ log.completed_sets }}세트<template v-if="log.pain_area"> · 통증 {{ PAIN_AREAS[log.pain_area] }}</template></span>
          </li>
        </ul>
      </section>

      <form v-if="!finished" class="panel finish" @submit.prevent="complete">
        <div>
          <h2>운동 마무리</h2>
          <p class="lead">오늘 운동 전체를 돌아보고 완료를 눌러 주세요.</p>
        </div>
        <ScorePicker
          v-model="form.overall_rpe" label="오늘 전체 강도(RPE)" :min="1" :max="10" :labels="RPE_LABELS"
          placeholder="1 아주 쉬움 ~ 10 한계"
        />
        <PainField v-model:occurred="form.pain_occurred" v-model:area="form.pain_area" label="운동 중 통증이 있었어요" />
        <label class="memo">
          <span>오늘 운동 메모</span>
          <textarea v-model="form.feedback_note" maxlength="1000" rows="3" placeholder="컨디션이나 다음에 바꾸고 싶은 점을 적어 두세요" />
        </label>
        <p v-if="requiredLeft" class="warn">필수 종목 {{ requiredLeft }}개가 남았어요. 지금 끝내면 출석으로 인정되지 않을 수 있어요.</p>
        <button class="btn primary finish-btn" type="submit" :disabled="completing || !session.exercise_logs.length">
          {{ completing ? '저장 중...' : '운동 완료' }}
        </button>
        <p v-if="!session.exercise_logs.length" class="hint center">한 종목 이상 저장하면 완료할 수 있어요.</p>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
      </form>
    </template>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { word-break: keep-all; }

.btn {
  display: inline-flex; align-items: center; justify-content: center; min-width: 88px; height: 44px; padding: 0 18px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; color: #344054; font: inherit; font-weight: 600; text-decoration: none; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn:focus-visible, .replace:focus-visible, .remove:focus-visible, .add-exercise:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

.state {
  display: grid; justify-items: center; gap: 10px; margin: 0; padding: 40px 20px;
  background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; color: #667085; text-align: center;
}
.state p { margin: 0; }
.state.error { color: #b42318; }

/* 위쪽 요약 */
.head {
  display: grid; gap: 14px; margin-bottom: 16px; padding: 22px 24px 24px;
  background: #f5f9ff; border: 1px solid #d1e9ff; border-radius: 16px;
}
.head p { margin: 0; }
.when { display: flex; align-items: center; gap: 8px; color: #344054; font-weight: 500; }
.week { padding: 2px 10px; background: #d1e9ff; border-radius: 999px; color: #175cd3; font-size: 0.85rem; font-weight: 700; }
.head h1 { margin: -6px 0 0; color: #101828; font-size: 1.9rem; line-height: 1.2; }
.progress { display: grid; gap: 8px; }
.progress-text { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 4px 12px; color: #344054; }
.progress-text strong { color: #101828; font-size: 1.3rem; }
.left { color: #b54708; font-size: 0.9rem; font-weight: 600; }
.left.ok { color: #067647; }
.bar { display: block; height: 8px; background: #fff; border: 1px solid #d1e9ff; border-radius: 999px; overflow: hidden; }
.bar span { display: block; height: 100%; background: #175cd3; border-radius: 999px; transition: width 0.3s; }
@media (prefers-reduced-motion: reduce) { .bar span { transition: none; } }
.hint { color: #667085; font-size: 0.88rem; }
.hint.center { text-align: center; }

.head.finished { background: #f6fef9; border-color: #abefc6; }
.done-title { color: #067647; font-size: 1.05rem; font-weight: 700; }
.stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 0; background: #fff; border: 1px solid #abefc6; border-radius: 12px; }
.stats div { display: grid; gap: 4px; padding: 14px 20px; }
.stats div + div { border-left: 1px solid #e4e7ec; }
.stats dt { color: #475467; font-size: 0.9rem; font-weight: 500; }
.stats dd { margin: 0; color: #101828; font-size: 1.5rem; font-weight: 700; line-height: 1.2; }
.stats dd span { margin-left: 4px; color: #475467; font-size: 0.95rem; font-weight: 600; }
.streak { color: #344054; font-weight: 600; }
.head-actions { display: flex; flex-wrap: wrap; gap: 8px; }

.notice {
  display: flex; align-items: flex-start; gap: 8px; margin: 0 0 16px; padding: 12px 14px;
  background: #fffaeb; border: 1px solid #fedf89; border-radius: 12px; color: #93370d; font-size: 0.9rem; line-height: 1.55;
}
.notice svg { flex: none; width: 18px; height: 18px; margin-top: 1px; fill: none; stroke: #b54708; stroke-width: 2; stroke-linecap: round; }

.logs { display: grid; gap: 20px; }
/* 운동을 추가하고 그 카드로 내려갈 때 위쪽 메뉴에 가리지 않게 한다 */
.logs > * { scroll-margin-top: 84px; }
/* 종목 카드 안의 대체 운동 버튼 (슬롯) */
.replace {
  display: inline-flex; align-items: center; gap: 6px; height: 36px; padding: 0 14px;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 8px; color: #344054; font: inherit; font-size: 0.9rem; font-weight: 600; cursor: pointer;
}
.replace:hover { background: #f9fafb; }
.replace svg { width: 16px; height: 16px; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.replace.urgent { background: #b42318; border-color: #b42318; color: #fff; }
.replace.urgent:hover { background: #912018; }
.action-row { display: flex; flex-wrap: wrap; gap: 8px; }
.remove {
  height: 36px; padding: 0 14px; background: #fff; border: 1px solid #fda29b; border-radius: 8px;
  color: #b42318; font: inherit; font-size: 0.9rem; font-weight: 600; cursor: pointer;
}
.remove:hover:not(:disabled) { background: #fef3f2; }
.remove:disabled { opacity: 0.6; cursor: default; }
.list-error { margin: 12px 0 0; color: #b42318; font-weight: 600; }

/* 운동 마무리 위의 운동 추가 버튼 */
.add-exercise {
  display: flex; align-items: center; gap: 14px; width: 100%; margin-top: 20px; padding: 16px 20px; box-sizing: border-box;
  background: #f5f9ff; border: 1.5px dashed #84adff; border-radius: 16px; color: #175cd3; font: inherit; text-align: left; cursor: pointer;
}
.add-exercise:hover { background: #eff6ff; border-color: #175cd3; }
.add-exercise svg {
  flex: none; width: 36px; height: 36px; padding: 8px; box-sizing: border-box; background: #175cd3; border-radius: 10px;
  fill: none; stroke: #fff; stroke-width: 2; stroke-linecap: round;
}
.add-exercise span { display: grid; gap: 2px; }
.add-exercise strong { font-size: 1.05rem; }
.add-exercise small { color: #475467; font-size: 0.88rem; }
.pain-alert { margin: 0; padding: 8px 12px; background: #fef3f2; border: 1px solid #fda29b; border-radius: 10px; color: #b42318; font-size: 0.88rem; line-height: 1.5; }

.panel { margin-top: 16px; padding: 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
.panel h2 { color: #101828; font-size: 1.15rem; }
.replaced ul { display: grid; margin: 10px 0 0; padding: 0; list-style: none; }
.replaced li { display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; border-top: 1px solid #f2f4f7; }
.replaced-name { color: #344054; font-weight: 600; }
.replaced-info { color: #667085; font-size: 0.9rem; }

.finish { display: grid; gap: 20px; }
.finish .lead { margin: 4px 0 0; color: #667085; font-size: 0.9rem; }
.memo { display: grid; gap: 6px; }
.memo span { color: #101828; font-weight: 600; }
.memo textarea {
  padding: 10px 12px; box-sizing: border-box; background: #fff; border: 1px solid #d0d5dd; border-radius: 10px;
  color: #101828; font: inherit; line-height: 1.55; resize: vertical; outline: none;
}
.memo textarea:focus { border-color: #84adff; box-shadow: 0 0 0 3px #d1e9ff; }
.memo textarea::placeholder { color: #98a2b3; }
.warn { margin: 0; padding: 10px 14px; background: #fffaeb; border: 1px solid #fedf89; border-radius: 10px; color: #93370d; font-size: 0.9rem; }
.finish-btn { width: 100%; height: 48px; font-size: 1.05rem; font-weight: 700; }
.finish .hint, .finish .error { margin: -10px 0 0; }
.finish .error { font-weight: 600; text-align: center; }

@media (max-width: 480px) {
  .head { padding: 18px 16px; }
  .head h1 { font-size: 1.6rem; }
  .stats div { padding: 12px; }
  .stats dd { font-size: 1.25rem; }
  .panel { padding: 16px 14px; }
}
</style>
