<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { signup } from '@/api/auth'
import AuthCard from '@/components/auth/AuthCard.vue'

const router = useRouter()

const form = reactive({
  username: '',
  nickname: '',
  password: '',
  password_confirm: '',
})
const FIELDS = [
  { name: 'username', label: '아이디', type: 'text', autocomplete: 'username' },
  { name: 'nickname', label: '닉네임', type: 'text', autocomplete: 'nickname', hint: '커뮤니티와 화면 위쪽에 보이는 이름입니다.' },
  {
    name: 'password', label: '비밀번호', type: 'password', autocomplete: 'new-password',
    hint: '8자 이상. 아이디와 비슷하거나, 숫자로만 되어 있거나, 흔한 비밀번호는 쓸 수 없습니다.',
  },
  { name: 'password_confirm', label: '비밀번호 확인', type: 'password', autocomplete: 'new-password' },
]

// 서버가 필드별로 돌려준 오류 ({ username: ['...'] })
const fieldErrors = ref({})
const error = ref('')
const loading = ref(false)

const passwordMismatch = computed(() => Boolean(form.password_confirm) && form.password !== form.password_confirm)
const canSubmit = computed(() =>
  !loading.value && form.username.trim() && form.nickname.trim() && form.password && form.password_confirm
  && !passwordMismatch.value,
)

const fieldError = (name) => [fieldErrors.value[name] ?? []].flat().join('\n')
const messageFor = (name) =>
  name === 'password_confirm' && passwordMismatch.value ? '비밀번호가 일치하지 않습니다.' : fieldError(name)

// 값을 고치면 그 칸의 서버 오류는 지운다
watch(
  () => ({ ...form }),
  (now, before) => {
    for (const name of Object.keys(now)) {
      if (now[name] !== before[name] && fieldErrors.value[name]) {
        const { [name]: _removed, ...rest } = fieldErrors.value
        fieldErrors.value = rest
      }
    }
  },
)

async function handleSignup() {
  if (!canSubmit.value) return
  fieldErrors.value = {}
  error.value = ''
  loading.value = true
  try {
    // 아이디와 닉네임의 앞뒤 공백만 지운다. 비밀번호는 입력한 그대로 보낸다
    await signup({ ...form, username: form.username.trim(), nickname: form.nickname.trim() })
    router.push({ path: '/login', query: { joined: '1' } })
  } catch (requestError) {
    const data = requestError.response?.data
    if (requestError.code === 'ERR_NETWORK') {
      error.value = '서버에 연결할 수 없습니다. 백엔드 서버가 켜져 있는지 확인해 주세요.'
    } else if (data && typeof data === 'object') {
      const { non_field_errors: common, detail, ...fields } = data
      fieldErrors.value = fields
      error.value = [common, detail].flat().filter(Boolean).join('\n')
    } else {
      error.value = '회원가입하지 못했습니다. 잠시 후 다시 시도해 주세요.'
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthCard title="회원가입">
    <form novalidate @submit.prevent="handleSignup">
      <div v-for="field in FIELDS" :key="field.name" class="field">
        <label :for="`signup-${field.name}`">{{ field.label }}</label>
        <input
          :id="`signup-${field.name}`"
          v-model="form[field.name]"
          :type="field.type"
          :autocomplete="field.autocomplete"
          required
          :autofocus="field.name === 'username'"
          :aria-invalid="Boolean(messageFor(field.name))"
          :aria-describedby="`signup-${field.name}-help`"
        />
        <p v-if="messageFor(field.name)" :id="`signup-${field.name}-help`" class="field-error">{{ messageFor(field.name) }}</p>
        <p v-else-if="field.hint" :id="`signup-${field.name}-help`" class="hint">{{ field.hint }}</p>
      </div>

      <p v-if="error" class="error" role="alert">{{ error }}</p>

      <button class="submit" type="submit" :disabled="!canSubmit">
        {{ loading ? '가입 중...' : '회원가입' }}
      </button>
    </form>

    <template #footer>
      이미 계정이 있나요? <RouterLink to="/login">로그인</RouterLink>
    </template>
  </AuthCard>
</template>
