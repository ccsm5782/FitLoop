<script setup>
import { computed, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import AuthCard from '@/components/auth/AuthCard.vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const form = reactive({
  username: '',
  password: '',
})
const error = ref('')
// 회원가입을 마치고 넘어오면 안내를 보여 준다
const justSignedUp = computed(() => route.query.joined === '1' && !error.value)

function loginErrorMessage(requestError) {
  if (requestError?.code === 'ERR_NETWORK') return '서버에 연결할 수 없습니다. 백엔드 서버가 켜져 있는지 확인해 주세요.'
  if (requestError?.response?.status === 401) return '아이디 또는 비밀번호가 맞지 않습니다.'
  return '로그인하지 못했습니다. 잠시 후 다시 시도해 주세요.'
}

async function handleSubmit() {
  error.value = ''
  try {
    await authStore.login(form)
    await router.push(route.query.redirect || '/')
  } catch (requestError) {
    error.value = loginErrorMessage(requestError)
  }
}
</script>

<template>
  <AuthCard title="로그인">
    <form novalidate @submit.prevent="handleSubmit">
      <p v-if="justSignedUp" class="success" role="status">가입했어요. 만든 아이디로 로그인해 주세요.</p>

      <div class="field">
        <label for="login-username">아이디</label>
        <input
          id="login-username"
          v-model.trim="form.username"
          type="text"
          autocomplete="username"
          required
          autofocus
        />
      </div>

      <div class="field">
        <label for="login-password">비밀번호</label>
        <input
          id="login-password"
          v-model="form.password"
          type="password"
          autocomplete="current-password"
          required
        />
      </div>

      <p v-if="error" class="error" role="alert">{{ error }}</p>

      <button
        class="submit"
        type="submit"
        :disabled="authStore.loading || !form.username || !form.password"
      >
        {{ authStore.loading ? '로그인 중...' : '로그인' }}
      </button>
    </form>

    <template #footer>
      아직 계정이 없나요? <RouterLink to="/signup">회원가입</RouterLink>
    </template>
  </AuthCard>
</template>
