<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { signup } from '@/api/auth'

const router = useRouter()

const form = ref({
  username: '',
  nickname: '',
  password: '',
  password_confirm: '',
})
const errorMessage = ref('')
const loading = ref(false)

async function handleSignup() {
  errorMessage.value = ''
  loading.value = true
  try {
    await signup(form.value)
    router.push('/login')
  } catch (err) {
    errorMessage.value = JSON.stringify(err.response?.data ?? '회원가입에 실패했습니다.')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section>
    <h1>회원가입</h1>
    <form @submit.prevent="handleSignup">
      <div>
        <label>아이디</label>
        <input v-model="form.username" type="text" required />
      </div>
      <div>
        <label>닉네임</label>
        <input v-model="form.nickname" type="text" required />
      </div>
      <div>
        <label>비밀번호</label>
        <input v-model="form.password" type="password" required />
      </div>
      <div>
        <label>비밀번호 확인</label>
        <input v-model="form.password_confirm" type="password" required />
      </div>
      <button type="submit" :disabled="loading">
        {{ loading ? '가입 중...' : '회원가입' }}
      </button>
    </form>
    <p v-if="errorMessage">{{ errorMessage }}</p>
  </section>
</template>