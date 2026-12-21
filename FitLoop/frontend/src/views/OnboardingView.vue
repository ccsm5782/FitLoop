<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { getProfile, saveProfile } from '@/api/profile'

const router = useRouter()
const loading = ref(false)
const error = ref('')
const focusText = ref('chest,quadriceps')
const painText = ref('')
const form = reactive({
  birth_year: 2000, gender: 'OTHER', height_cm: 170, weight_kg: 65,
  goal: 'HEALTH', level: 'BEGINNER', days_per_week: 3,
  minutes_per_session: 60, location: 'GYM', pain_note: '',
  disclaimer_agreed: false,
})
// 'loading' → 'new'(프로필 없음, 기본값으로 작성) | 'edit'(기존 값 불러옴) | 'failed'(불러오기 실패)
const status = ref('loading')
const agreedAt = ref('')
const toList = (value) => value.split(',').map(v => v.trim()).filter(Boolean)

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
      pain_note: data.pain_note ?? '',
      disclaimer_agreed: true, // 이미 동의한 사용자는 다시 체크하지 않아도 된다
    })
    focusText.value = (data.focus_muscles ?? []).join(',')
    painText.value = (data.pain_areas ?? []).join(',')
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
  loading.value = true; error.value = ''
  try {
    await saveProfile({ ...form, focus_muscles: toList(focusText.value), pain_areas: toList(painText.value) })
    await router.push('/')
  } catch (e) {
    error.value = JSON.stringify(e.response?.data ?? '프로필 저장 실패')
  } finally { loading.value = false }
}
</script>

<template>
  <main>
    <h1>{{ status === 'edit' ? '운동 프로필 수정' : '운동 프로필' }}</h1>
    <p v-if="status === 'loading'">프로필을 불러오는 중...</p>
    <p v-else-if="status === 'failed'">{{ error }}</p>
    <form v-else @submit.prevent="submit">
      <label>출생 연도 <input v-model.number="form.birth_year" type="number" min="1900" max="2100" required /></label>
      <label>성별 <select v-model="form.gender"><option value="OTHER">미응답</option><option value="MALE">남성</option><option value="FEMALE">여성</option></select></label>
      <label>키(cm) <input v-model.number="form.height_cm" type="number" step="0.1" required /></label>
      <label>체중(kg) <input v-model.number="form.weight_kg" type="number" step="0.1" required /></label>
      <label>목표 <select v-model="form.goal"><option value="WEIGHT_LOSS">체중 감량</option><option value="HYPERTROPHY">근육 증가</option><option value="FITNESS">체력 향상</option><option value="HEALTH">건강 관리</option></select></label>
      <label>운동 수준 <select v-model="form.level"><option value="BEGINNER">초급</option><option value="INTERMEDIATE">중급</option><option value="ADVANCED">숙련</option></select></label>
      <label>주당 운동일 <input v-model.number="form.days_per_week" type="number" min="1" max="7" required /></label>
      <label>회당 시간(분) <input v-model.number="form.minutes_per_session" type="number" min="20" max="180" required /></label>
      <label>장소 <select v-model="form.location"><option value="GYM">헬스장</option><option value="HOME">집</option><option value="OUTDOOR">야외</option></select></label>
      <label>집중 부위(쉼표 구분) <input v-model="focusText" /></label>
      <label>통증 부위(쉼표 구분) <input v-model="painText" placeholder="KNEE,SHOULDER" /></label>
      <label>통증 설명 <textarea v-model="form.pain_note" /></label>
      <p v-if="status === 'edit'" class="agreed">의료적 처방이 아닌 일반적인 운동 추천임을 확인했습니다.<span v-if="agreedAt"> ({{ agreedAt }} 동의)</span></p>
      <label v-else class="agree"><input v-model="form.disclaimer_agreed" type="checkbox" required /> 의료적 처방이 아닌 일반적인 운동 추천임을 확인했습니다.</label>
      <button :disabled="loading">{{ loading ? '저장 중...' : '프로필 저장' }}</button>
      <p v-if="error">{{ error }}</p>
    </form>
  </main>
</template>

<style scoped>
main { max-width: 640px; margin: 32px auto; } form { display: grid; gap: 12px; } label { display: grid; gap: 4px; } .agree { grid-template-columns: auto 1fr; align-items: center; } input, select, textarea, button { padding: 10px; } .agreed { margin: 0; color: #667085; }
</style>
