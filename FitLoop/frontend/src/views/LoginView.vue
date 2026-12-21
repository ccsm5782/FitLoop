<script setup>
import { reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'


const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const form = reactive({
  username: '',
  password: '',
})

async function handleSubmit() {
  try {
    await authStore.login(form)

    const redirectPath = route.query.redirect || '/'
    await router.push(redirectPath)
  } catch {
    // Store의 error를 화면에 표시한다.
  }
}
</script>

<template>
  <main>
    <h1>FitLoop 로그인</h1>

    <form @submit.prevent="handleSubmit">
      <label>
        아이디
        <input
          v-model.trim="form.username"
          type="text"
          autocomplete="username"
          required
        />
      </label>

      <label>
        비밀번호
        <input
          v-model="form.password"
          type="password"
          autocomplete="current-password"
          required
        />
      </label>

      <p v-if="authStore.error">
        로그인 정보를 확인해 주세요.
      </p>

      <button
        type="submit"
        :disabled="authStore.loading"
      >
        {{ authStore.loading ? '로그인 중...' : '로그인' }}
      </button>
    </form>
  </main>
</template>
