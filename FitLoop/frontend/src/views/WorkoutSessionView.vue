<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { completeSession, getSession } from '@/api/workouts'
import ExerciseLogCard from '@/components/workout/ExerciseLogCard.vue'
import ReplaceExerciseModal from '@/components/workout/ReplaceExerciseModal.vue'
import { PAIN_AREAS, errorMessage, exerciseName } from '@/utils/labels'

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

const finished = computed(() => session.value?.status === 'COMPLETED')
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
const doneCount = computed(() => exercises.value.filter(logFor).length)
const requiredLeft = computed(() => exercises.value.filter((item) => item.is_required && !logFor(item)).length)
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
  completing.value = true; error.value = ''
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
onMounted(load)
</script>

<template>
  <main>
    <p v-if="loading">불러오는 중...</p>
    <section v-else-if="loadError" class="card">
      <p class="error" role="alert">{{ loadError }}</p>
      <RouterLink v-if="notFound" class="button primary" to="/workout/today">오늘의 운동</RouterLink>
      <button v-else type="button" @click="load">다시 시도</button>
    </section>
    <template v-else>
      <h1>{{ session.workout_day.title }}</h1>
      <section v-if="finished" class="card" role="status">
        <h2>운동을 완료했어요</h2>
        <p>총 볼륨 <strong>{{ session.total_volume_kg.toLocaleString() }}kg</strong> · 기록한 종목 {{ session.exercise_logs.length }}개<template v-if="session.overall_rpe"> · 전체 강도 {{ session.overall_rpe }}</template></p>
        <p v-if="attendance?.current_streak">계획한 운동을 {{ attendance.current_streak }}회 연속으로 지켰어요.</p>
        <p v-if="missedAttendance" class="muted">필수 운동을 모두 마친 날만 출석으로 기록돼요.</p>
        <div class="row">
          <!-- 후기는 운동 하나에 한 번만 쓸 수 있다 -->
          <RouterLink v-if="!session.is_posted" class="button primary" :to="`/community/new?session=${session.id}`">후기 쓰기</RouterLink>
          <RouterLink class="button" to="/plans">플랜으로 돌아가기</RouterLink>
        </div>
      </section>
      <p v-else class="muted"><strong>진행률 {{ doneCount }}/{{ exercises.length }}</strong> · 한 종목을 마칠 때마다 저장해 주세요.</p>

      <p class="notice">사진은 운동 동작을 이해하기 위한 참고 자료입니다. 통증이나 이상 증상이 느껴지면 즉시 운동을 중단하세요.</p>
      <ExerciseLogCard
        v-for="item in exercises" :key="`${item.id}-${item.exercise.id}`"
        :session-id="session.id" :planned="item" :log="logFor(item)" :readonly="finished" @saved="onSaved"
      >
        <template #actions>
          <!-- 통증을 기록한 종목은 대체 창이 "통증"과 그 부위를 고른 채로 열린다 -->
          <p v-if="logFor(item)?.pain_occurred" class="notice">
            통증({{ PAIN_AREAS[logFor(item).pain_area] ?? '부위 미선택' }})을 기록했어요. 부담이 적은 운동으로 바꿔 보세요.
          </p>
          <button type="button" :class="{ primary: logFor(item)?.pain_occurred }" @click="replacing = item">
            {{ logFor(item)?.pain_occurred ? '통증에 맞는 대체 운동 보기' : '대체 운동' }}
          </button>
        </template>
      </ExerciseLogCard>
      <ReplaceExerciseModal
        v-if="replacing" :planned="replacing" :workout-day-id="session.workout_day.id"
        :pain-area="logFor(replacing)?.pain_area ?? null" @close="replacing = null" @replaced="onReplaced"
      />
      <section v-if="replacedLogs.length" class="card">
        <h3>교체하기 전에 한 운동</h3>
        <p v-for="log in replacedLogs" :key="log.id">{{ exerciseName(log.exercise) }} {{ log.completed_sets }}세트<template v-if="log.pain_area"> · 통증 {{ PAIN_AREAS[log.pain_area] }}</template></p>
      </section>

      <form v-if="!finished" class="card finish" @submit.prevent="complete">
        <h2>운동 마무리</h2>
        <label class="row">오늘 전체 강도(RPE)
          <select v-model="form.overall_rpe" required>
            <option :value="null" disabled>선택</option>
            <option v-for="value in 10" :key="value" :value="value">{{ value }}</option>
          </select>
        </label>
        <label class="row"><input v-model="form.pain_occurred" type="checkbox" /> 운동 중 통증이 있었어요</label>
        <label v-if="form.pain_occurred" class="row">통증 부위
          <select v-model="form.pain_area" required>
            <option :value="null" disabled>선택</option>
            <option v-for="(label, value) in PAIN_AREAS" :key="value" :value="value">{{ label }}</option>
          </select>
        </label>
        <label class="note">오늘 운동 메모 <textarea v-model="form.feedback_note" maxlength="1000" rows="3" /></label>
        <p v-if="requiredLeft" class="notice">필수 종목 {{ requiredLeft }}개가 남았습니다. 지금 완료하면 출석으로 인정되지 않을 수 있어요.</p>
        <button class="primary" type="submit" :disabled="completing || !session.exercise_logs.length">{{ completing ? '저장 중...' : '운동 완료' }}</button>
        <p v-if="!session.exercise_logs.length" class="muted">한 종목 이상 저장하면 완료할 수 있어요.</p>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
      </form>
    </template>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
.finish { display: grid; gap: 12px; }
.note { display: grid; gap: 4px; }
</style>
