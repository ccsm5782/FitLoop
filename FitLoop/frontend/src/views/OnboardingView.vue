<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { saveProfile } from '@/api/profile'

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
const toList = (value) => value.split(',').map(v => v.trim()).filter(Boolean)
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
    <h1>운동 프로필</h1>
    <form @submit.prevent="submit">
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
      <label class="agree"><input v-model="form.disclaimer_agreed" type="checkbox" required /> 의료적 처방이 아닌 일반적인 운동 추천임을 확인했습니다.</label>
      <button :disabled="loading">{{ loading ? '저장 중...' : '프로필 저장' }}</button>
      <p v-if="error">{{ error }}</p>
    </form>
  </main>
</template>

<style scoped>
main { max-width: 640px; margin: 32px auto; } form { display: grid; gap: 12px; } label { display: grid; gap: 4px; } .agree { grid-template-columns: auto 1fr; align-items: center; } input, select, textarea, button { padding: 10px; }
</style>
