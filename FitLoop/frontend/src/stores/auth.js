import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import {
  getMe,
  login as loginRequest,
} from '@/api/auth'
import {
  clearTokens,
  saveTokens,
} from '@/api/http'


export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const loading = ref(false)
  const error = ref(null)
  // localStorage는 반응형이 아니라서 토큰 존재 여부를 ref로 들고 있는다
  const accessToken = ref(localStorage.getItem('accessToken'))

  const isAuthenticated = computed(() => Boolean(accessToken.value))

  async function login(credentials) {
    loading.value = true
    error.value = null

    try {
      const response = await loginRequest(credentials)

      saveTokens({
        access: response.data.access,
        refresh: response.data.refresh,
      })
      accessToken.value = response.data.access

      await fetchMe()
    } catch (requestError) {
      error.value =
        requestError.response?.data ??
        '로그인에 실패했습니다.'

      throw requestError
    } finally {
      loading.value = false
    }
  }

  async function fetchMe() {
    const response = await getMe()
    user.value = response.data
  }

  function logout() {
    clearTokens()
    accessToken.value = null
    user.value = null
  }

  return {
    user,
    loading,
    error,
    isAuthenticated,
    login,
    fetchMe,
    logout,
  }
})
