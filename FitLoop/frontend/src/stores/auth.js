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

  const isAuthenticated = computed(() => {
    return Boolean(localStorage.getItem('accessToken'))
  })

  async function login(credentials) {
    loading.value = true
    error.value = null

    try {
      const response = await loginRequest(credentials)

      saveTokens({
        access: response.data.access,
        refresh: response.data.refresh,
      })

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
