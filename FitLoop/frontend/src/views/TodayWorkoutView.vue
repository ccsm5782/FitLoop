<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getCurrentPlan, getTodayWorkout, startWorkout } from '@/api/workouts'
import ExerciseImageGallery from '@/components/workout/ExerciseImageGallery.vue'
import { dateLabel, errorMessage, exerciseInfo, exerciseName, targetText, todayText } from '@/utils/labels'

const router = useRouter()
const day = ref(null)
const plan = ref(null)
const loading = ref(true)
const starting = ref(false)
const error = ref('')
const today = todayText()

const nextDay = computed(() =>
  plan.value?.weeks.flatMap((week) => week.days).find((item) => item.scheduled_date > today),
)

async function load() {
  loading.value = true; error.value = ''
  try {
    day.value = (await getTodayWorkout()).data.workout_day
    // 쉬는 날인지, 플랜이 아예 없는지 구분한다
    if (!day.value) plan.value = (await getCurrentPlan()).data
  } catch (e) {
    if (e.response?.status !== 404) error.value = errorMessage(e, '오늘의 운동을 불러오지 못했습니다.')
  } finally { loading.value = false }
}

async function start() {
  starting.value = true; error.value = ''
  try { await router.push(`/workout/sessions/${(await startWorkout(day.value.id)).data.id}`) }
  catch (e) { error.value = errorMessage(e, '운동을 시작하지 못했습니다.') }
  finally { starting.value = false }
}
onMounted(load)
</script>

<template>
  <main>
    <h1>오늘의 운동</h1>
    <p v-if="loading">불러오는 중...</p>
    <section v-if="error" class="card">
      <p class="error" role="alert">{{ error }}</p>
      <button type="button" @click="load">다시 시도</button>
    </section>
    <template v-if="!loading && day">
      <section class="card">
        <h2>{{ day.title }}</h2>
        <p class="muted">{{ dateLabel(day.scheduled_date) }} · {{ day.week_number }}주차 · 예상 {{ day.estimated_minutes }}분 · {{ day.exercises.length }}종목</p>
        <RouterLink v-if="day.status === 'COMPLETED'" class="button" :to="`/workout/sessions/${day.session_id}`">오늘 운동 완료! 기록 보기</RouterLink>
        <button v-else class="primary" type="button" :disabled="starting" @click="start">{{ starting ? '준비 중...' : day.status === 'IN_PROGRESS' ? '이어서 하기' : '운동 시작' }}</button>
      </section>
      <section v-for="item in day.exercises" :key="item.id" class="card exercise">
        <ExerciseImageGallery :key="item.exercise.id" :exercise="item.exercise" />
        <div>
          <h3>{{ item.order }}. {{ exerciseName(item.exercise) }} <span v-if="!item.is_required" class="badge">선택</span></h3>
          <p class="muted">{{ exerciseInfo(item.exercise) }}</p>
          <p>{{ targetText(item) }} · 휴식 {{ item.rest_seconds }}초</p>
          <p v-if="item.notes" class="muted">{{ item.notes }}</p>
          <RouterLink :to="`/exercises/${item.exercise.id}`">자세 설명 보기</RouterLink>
        </div>
      </section>
      <p class="notice">사진은 운동 동작을 이해하기 위한 참고 자료입니다. 통증이나 이상 증상이 느껴지면 즉시 운동을 중단하세요.</p>
    </template>
    <section v-else-if="!loading && !error" class="card">
      <template v-if="plan">
        <h2>오늘은 쉬는 날이에요</h2>
        <p v-if="nextDay" class="muted">다음 운동은 {{ dateLabel(nextDay.scheduled_date) }} {{ nextDay.title }}입니다.</p>
        <p v-else class="muted">예정된 운동이 더 없습니다. 새 플랜을 만들어 보세요.</p>
        <RouterLink class="button" to="/plans">플랜 보기</RouterLink>
      </template>
      <template v-else>
        <h2>아직 플랜이 없어요</h2>
        <p><RouterLink class="button primary" to="/plans">4주 플랜 만들러 가기</RouterLink></p>
      </template>
    </section>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
.exercise { display: grid; grid-template-columns: minmax(0, 440px) 1fr; gap: 16px; }
@media (max-width: 760px) { .exercise { grid-template-columns: 1fr; } }
</style>
