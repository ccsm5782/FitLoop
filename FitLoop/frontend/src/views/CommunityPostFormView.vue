<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import {
  createPost,
  errorMessage,
  getPost,
  getShareableSessions,
  updatePost,
} from '@/api/community'
import RoutineSnapshotCard from '@/components/community/RoutineSnapshotCard.vue'

// /community/new 와 /community/:id/edit 를 함께 처리한다
const route = useRoute()
const router = useRouter()
const editId = computed(() => (route.params.id ? Number(route.params.id) : null))

const form = reactive({
  workout_session: null,
  title: '',
  content: '',
  show_set_details: false,
})
const sessions = ref([])
const sessionsApiReady = ref(true)
const editingSnapshot = ref(null)
const loading = ref(false)
const submitting = ref(false)
const error = ref('')

const selectedSession = computed(() =>
  sessions.value.find((session) => session.id === form.workout_session),
)

// 완료 세션 응답(sessions_completed.json)을 게시물 snapshot 모양으로 바꿔 미리보기에 쓴다
const preview = computed(() => {
  if (editId.value) {
    if (!editingSnapshot.value) return null
    return withSetVisibility(editingSnapshot.value)
  }
  const session = selectedSession.value
  if (!session) return null

  const exercises = session.exercise_logs.map((log) => {
    const done = log.sets.filter((set) => set.completed)
    return {
      exercise_id: log.exercise.id,
      name_en: log.exercise.name_en,
      name_ko: log.exercise.name_ko,
      image_url: log.exercise.image_urls[0] ?? null,
      completed_sets: done.length,
      sets: form.show_set_details ? done : null,
    }
  })
  const minutes = session.ended_at
    ? Math.floor((new Date(session.ended_at) - new Date(session.started_at)) / 60000)
    : null

  return {
    title: session.title,
    workout_date: session.workout_date,
    duration_minutes: minutes,
    exercise_count: exercises.length,
    completed_sets: exercises.reduce((sum, item) => sum + item.completed_sets, 0),
    total_volume_kg: session.total_volume_kg,
    exercises,
  }
})

function withSetVisibility(snapshot) {
  // 수정 화면: 서버가 숨긴 sets는 다시 볼 수 없으므로, 체크 해제 시에만 숨겨서 보여준다
  if (form.show_set_details) return snapshot
  return {
    ...snapshot,
    exercises: snapshot.exercises.map((exercise) => ({ ...exercise, sets: null })),
  }
}

async function loadSessions() {
  try {
    const { data } = await getShareableSessions()
    sessions.value = data
    const fromQuery = Number(route.query.session)
    if (fromQuery && data.some((session) => session.id === fromQuery)) {
      form.workout_session = fromQuery
    } else if (data.length) {
      form.workout_session = data[0].id
    }
  } catch (e) {
    if (e.response?.status === 404) {
      // 완료 세션 목록 API가 아직 없을 때: 세션 번호를 직접 입력해 테스트할 수 있게 한다
      sessionsApiReady.value = false
      form.workout_session = Number(route.query.session) || null
    } else {
      error.value = errorMessage(e, '완료한 운동을 불러오지 못했습니다.')
    }
  }
}

async function loadPost() {
  try {
    const { data } = await getPost(editId.value)
    form.title = data.title
    form.content = data.content
    form.show_set_details = data.show_set_details
    editingSnapshot.value = data.routine_snapshot
  } catch (e) {
    error.value = errorMessage(e, '게시물을 불러오지 못했습니다.')
  }
}

async function submit() {
  submitting.value = true
  error.value = ''
  try {
    const payload = {
      title: form.title,
      content: form.content,
      show_set_details: form.show_set_details,
    }
    const { data } = editId.value
      ? await updatePost(editId.value, payload)
      : await createPost({ ...payload, workout_session: form.workout_session })
    router.replace(`/community/${data.id}`)
  } catch (e) {
    error.value = errorMessage(e, '후기를 저장하지 못했습니다.')
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  loading.value = true
  await (editId.value ? loadPost() : loadSessions())
  loading.value = false
})
</script>

<template>
  <main>
    <h1>{{ editId ? '후기 수정' : '운동 후기 작성' }}</h1>
    <p v-if="loading" class="muted">불러오는 중...</p>

    <form v-else @submit.prevent="submit">
      <template v-if="!editId">
        <label>공유할 완료 운동</label>

        <select v-if="sessionsApiReady && sessions.length" v-model.number="form.workout_session">
          <option v-for="session in sessions" :key="session.id" :value="session.id">
            {{ session.workout_date }} · {{ session.title }}
          </option>
        </select>

        <p v-else-if="sessionsApiReady" class="muted">
          후기를 쓸 수 있는 완료 운동이 없습니다. 오늘의 운동을 완료하면 여기에 나타납니다.
        </p>

        <div v-else class="notice">
          완료 운동 목록 API(<code>/api/workout-sessions/completed/</code>)가 아직 연결되지 않았습니다.
          개발 중에는 admin에서 만든 COMPLETED 세션 번호를 입력하세요.
          <input v-model.number="form.workout_session" type="number" min="1" placeholder="세션 ID" />
        </div>
      </template>

      <RoutineSnapshotCard v-if="preview" :snapshot="preview" />

      <label for="title">제목</label>
      <input id="title" v-model="form.title" maxlength="100" required placeholder="예) 목표 중량을 달성한 하체 운동" />

      <label for="content">후기</label>
      <textarea id="content" v-model="form.content" maxlength="2000" rows="6" required placeholder="오늘 운동은 어땠나요?" />
      <span class="counter">{{ form.content.length }} / 2000</span>

      <label class="check">
        <input v-model="form.show_set_details" type="checkbox" />
        세트별 중량과 횟수도 공개하기
      </label>
      <p class="muted small">종목, 완료 세트 수, 총 볼륨은 항상 공개됩니다.</p>

      <p v-if="error" class="error">{{ error }}</p>

      <button
        class="primary"
        :disabled="submitting || (!editId && !form.workout_session) || !form.title.trim() || !form.content.trim()"
      >
        {{ submitting ? '저장 중...' : editId ? '수정하기' : '게시하기' }}
      </button>
    </form>
  </main>
</template>

<style scoped>
main { max-width: 720px; margin: 32px auto; padding: 0 16px; }
form { display: grid; gap: 10px; }
label { font-weight: 600; }
input, select, textarea { padding: 10px; font: inherit; }
.check { display: flex; gap: 8px; align-items: center; font-weight: 400; }
.counter { justify-self: end; color: #667085; font-size: 12px; }
.notice { background: #fffaeb; border: 1px solid #fedf89; border-radius: 10px; padding: 12px; display: grid; gap: 8px; }
.primary { background: #1d4ed8; color: #fff; border: none; padding: 12px; border-radius: 8px; cursor: pointer; }
.primary:disabled { opacity: 0.5; cursor: default; }
.muted { color: #667085; }
.small { font-size: 13px; margin: 0; }
.error { color: #d92d20; white-space: pre-line; }
</style>
