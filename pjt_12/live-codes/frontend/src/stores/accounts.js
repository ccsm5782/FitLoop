import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

export const useAccountStore = defineStore('account', () => {
  const API_URL = 'http://127.0.0.1:8000'
  const token = ref(null)
  const user = ref(null)  
  const refresh = ref(null)  // refresh token 저장

  const router = useRouter()

  const signUp = function ({ username, password1, password2, age }) {

    axios({
      method: 'post',
      url: `${API_URL}/accounts/signup/`,
      data: {
        username, password1, password2, age
      }
    })
      .then(res => {
        console.log('회원 가입이 완료되었습니다.')
        logIn({ username, password: password1 })
      })
      .catch(err => console.log(err))
  }

  const logIn = function ({ username, password }) {
    
    axios({
      method: 'post',
      url: `${API_URL}/accounts/login/`,
      data: {
        username, password
      }
    })
      .then(res => {
        console.log('로그인이 완료되었습니다.')
        console.log(res.data)
        // token.value = res.data.key     // 기존 token 방식
        token.value = res.data.access   // jwt token 값
        user.value = res.data.user      // 같이 전달되는 로그인 user 정보 저장
        refresh.value = res.data.refresh // refresh 토큰 저장
        router.push({ name: 'ArticleView' })
      })
      .catch(err => console.log(err))
  }

  const isLogin = computed(() => {
    return token.value ? true : false
  })

  const logOut = function () {
    axios({
      method: 'post',
      url: `${API_URL}/accounts/logout/`
    })
      .then(res => {
        token.value = null
        // user.value = null
        // refresh.value = null
        router.push({ name: 'LogInView' })
      })
      .catch(err => console.log(err))
  }

  // refresh token 활용하여 token 갱신
  const refreshAccessToken = function () {
    return axios({
      method: 'post',
      url: `${API_URL}/accounts/token/refresh/`,
      data: {
        refresh: refresh.value,
      }
    })
      .then(res => {
        // console.log(res)
        token.value = res.data.access // access 토큰 갱신
        return true
      })
      .catch(err => {
        console.log(err)
        return false
      })
  }

  return {
    signUp,
    logIn,
    token,
    isLogin,
    logOut,
    user,
    refresh,
    refreshAccessToken,
  }
}, { persist: true })
