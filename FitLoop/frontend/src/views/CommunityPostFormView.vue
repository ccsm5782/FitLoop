<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import {
  createPost,
  errorMessage,
  getPost,
  getShareableSessions,
  updatePost,
} from '@/api/community'
import { getSession } from '@/api/workouts'
import RoutineSnapshotCard from '@/components/community/RoutineSnapshotCard.vue'
import { useAuthStore } from '@/stores/auth'

// /community/new 와 /community/:id/edit 를 함께 처리한다
const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const editId = computed(() => (route.params.id ? Number(route.params.id) : null))

const form = reactive({
  workout_session: null,
  title: '',
  content: '',
  show_set_details: false,
})
const sessions = ref([])
const editingSnapshot = ref(null)
const loading = ref(false)
const submitting = ref(false)
const error = ref('')
// 주소의 ?session= 운동을 고를 수 없을 때 보여 줄 안내
const sessionNotice = ref('')
// 수정 화면: 게시물을 못 불러왔거나 남의 게시물이면 폼 대신 안내만 보여 준다
const loadFailed = ref(false)
const postAuthorId = ref(null)
const notAuthor = computed(() => Boolean(postAuthorId.value && authStore.user && postAuthorId.value !== authStore.user.id))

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
      is_hold: log.is_hold,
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
    } else if (fromQuery) {
      // 다른 운동을 조용히 고르지 않고, 왜 고를 수 없는지 알려 준 뒤 직접 고르게 한다
      sessionNotice.value = await explainUnavailable(fromQuery)
    } else if (data.length) {
      form.workout_session = data[0].id
    }
  } catch (e) {
    error.value = errorMessage(e, '완료한 운동을 불러오지 못했습니다.')
  }
}

async function explainUnavailable(sessionId) {
  try {
    const { data } = await getSession(sessionId)
    if (data.is_posted) return '이미 후기를 쓴 운동입니다. 아래에서 다른 완료 운동을 골라 주세요.'
    if (data.status !== 'COMPLETED') return '아직 완료하지 않은 운동입니다. 운동을 완료한 뒤 후기를 쓸 수 있습니다.'
  } catch {
    // 내 운동이 아니거나 없는 운동이면 아래 공통 안내를 쓴다
  }
  return '후기를 쓸 수 없는 운동입니다. 아래에서 다른 완료 운동을 골라 주세요.'
}

async function loadPost() {
  try {
    const { data } = await getPost(editId.value)
    form.title = data.title
    form.content = data.content
    form.show_set_details = data.show_set_details
    editingSnapshot.value = data.routine_snapshot
    postAuthorId.value = data.author.id
    if (!authStore.user) authStore.fetchMe().catch(() => {})
  } catch (e) {
    loadFailed.value = true
    error.value = e.response?.status === 404 ? '삭제되었거나 없는 게시물입니다.' : errorMessage(e, '게시물을 불러오지 못했습니다.')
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
    <RouterLink :to="editId ? `/community/${editId}` : '/community'" class="back">
      <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12 5l-5 5 5 5" /></svg>
      {{ editId ? '후기로' : '목록' }}
    </RouterLink>
    <h1>{{ editId ? '후기 수정' : '운동 후기 작성' }}</h1>
    <p v-if="loading" class="muted">불러오는 중...</p>

    <section v-else-if="loadFailed || notAuthor" class="state">
      <p role="alert">{{ notAuthor ? '본인이 쓴 후기만 수정할 수 있습니다.' : error }}</p>
      <RouterLink to="/community" class="btn">목록으로</RouterLink>
    </section>

    <form v-else class="sheet" @submit.prevent="submit">
      <div v-if="!editId" class="field">
        <label for="session">공유할 완료 운동</label>
        <p v-if="sessionNotice" class="notice" role="status">{{ sessionNotice }}</p>
        <select v-if="sessions.length" id="session" v-model.number="form.workout_session">
          <option v-if="!form.workout_session" :value="null" disabled>운동을 골라 주세요</option>
          <option v-for="session in sessions" :key="session.id" :value="session.id">
            {{ session.workout_date }} · {{ session.title }}
          </option>
        </select>
        <p v-else class="hint">
          후기를 쓸 수 있는 완료 운동이 없습니다.
          <RouterLink to="/workout/today">오늘의 운동</RouterLink>을 완료하면 여기에 나타납니다.
        </p>
      </div>

      <RoutineSnapshotCard v-if="preview" :snapshot="preview" start-open />

      <label class="check">
        <input v-model="form.show_set_details" type="checkbox" />
        <span>
          세트별 중량과 횟수도 공개하기
          <small>종목, 완료 세트 수, 총 볼륨은 항상 공개돼요.</small>
        </span>
      </label>

      <div class="field">
        <label for="title">제목</label>
        <input id="title" v-model="form.title" maxlength="100" required placeholder="예) 목표 중량을 달성한 하체 운동" />
      </div>

      <div class="field">
        <label for="content">후기</label>
        <textarea id="content" v-model="form.content" maxlength="2000" rows="7" required placeholder="오늘 운동은 어땠나요?" />
        <span class="counter">{{ form.content.length }} / 2000</span>
      </div>

      <p v-if="error" class="error" role="alert">{{ error }}</p>

      <div class="actions">
        <RouterLink :to="editId ? `/community/${editId}` : '/community'" class="btn">취소</RouterLink>
        <button
          class="btn primary"
          :disabled="submitting || (!editId && !form.workout_session) || !form.title.trim() || !form.content.trim()"
        >
          {{ submitting ? '저장 중...' : editId ? '수정하기' : '게시하기' }}
        </button>
      </div>
    </form>
  </main>
</template>

<style scoped>
main { max-width: 760px; margin: 32px auto; padding: 0 16px; word-break: keep-all; }
h1 { margin: 0 0 18px; }
p { margin: 0; }

.back {
  display: inline-flex; align-items: center; gap: 4px; margin-bottom: 14px;
  color: #475467; font-weight: 600; text-decoration: none;
}
.back:hover { color: #175cd3; }
.back svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }

.btn {
  display: inline-flex; align-items: center; justify-content: center; min-width: 88px; height: 44px; padding: 0 18px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px; color: #344054; font: inherit; font-weight: 600;
  text-decoration: none; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn:focus-visible, .back:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

.state {
  display: grid; justify-items: center; gap: 12px; padding: 40px 20px;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 16px; color: #b42318; text-align: center;
}

.sheet { display: grid; gap: 18px; padding: 24px; background: #fff; border: 1px solid #d0d5dd; border-radius: 16px; }
.field { display: grid; gap: 8px; }
label { color: #344054; font-weight: 600; }
input:not([type="checkbox"]), select, textarea {
  box-sizing: border-box; width: 100%; padding: 10px 12px; border: 1px solid #d0d5dd; border-radius: 10px;
  background: #fff; font: inherit; line-height: 1.5;
}
input:not([type="checkbox"]), select { height: 44px; }
textarea { resize: vertical; }
input:focus-visible, select:focus-visible, textarea:focus-visible { outline: 2px solid #175cd3; outline-offset: 1px; border-color: #175cd3; }
.counter { justify-self: end; color: #667085; font-size: 0.8rem; }
.hint { color: #667085; }
.hint a { color: #175cd3; font-weight: 600; }

.check {
  display: flex; align-items: flex-start; gap: 10px; padding: 12px 14px;
  background: #f9fafb; border: 1px solid #e4e7ec; border-radius: 12px; font-weight: 600; cursor: pointer;
}
.check input { width: 18px; height: 18px; margin: 2px 0 0; accent-color: #175cd3; }
.check span { display: grid; gap: 2px; }
.check small { color: #667085; font-size: 0.82rem; font-weight: 400; }

.actions { display: flex; justify-content: flex-end; gap: 8px; padding-top: 4px; }
.muted { color: #667085; }
.error { color: #b42318; white-space: pre-line; }
.notice { padding: 10px 12px; border-radius: 10px; background: #fffaeb; border: 1px solid #fedf89; color: #93370d; }

@media (max-width: 560px) {
  .sheet { padding: 18px; }
  .actions .btn { flex: 1; }
}
</style>
