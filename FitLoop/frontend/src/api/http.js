import axios from 'axios'

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

http.interceptors.request.use(
  (config) => {
    const accessToken = localStorage.getItem('accessToken')

    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`
    }

    return config
  },
  (error) => Promise.reject(error),
)

http.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    const isUnauthorized = error.response?.status === 401
    // 로그인(/auth/token/)과 토큰 갱신(/auth/token/refresh/)의 401은 만료가 아니라 실패라서
    // 새로고침하지 않고 화면에 돌려준다. 그래야 로그인 화면이 "비밀번호가 맞지 않습니다"를 보여 줄 수 있다.
    const isTokenRequest = originalRequest?.url?.includes('/auth/token/')

    if (
      !isUnauthorized ||
      originalRequest?._retry ||
      isTokenRequest
    ) {
      return Promise.reject(error)
    }

    const refreshToken = localStorage.getItem('refreshToken')

    if (!refreshToken) {
      clearTokens()
      window.location.href = '/login'
      return Promise.reject(error)
    }

    originalRequest._retry = true

    try {
      const response = await axios.post(
        `${import.meta.env.VITE_API_BASE_URL}/auth/token/refresh/`,
        {
          refresh: refreshToken,
        },
      )

      const newAccessToken = response.data.access

      localStorage.setItem('accessToken', newAccessToken)

      originalRequest.headers.Authorization =
        `Bearer ${newAccessToken}`

      return http(originalRequest)
    } catch (refreshError) {
      clearTokens()
      window.location.href = '/login'
      return Promise.reject(refreshError)
    }
  },
)

export function saveTokens({ access, refresh }) {
  localStorage.setItem('accessToken', access)
  localStorage.setItem('refreshToken', refresh)
}

export function clearTokens() {
  localStorage.removeItem('accessToken')
  localStorage.removeItem('refreshToken')
}

// API가 주는 이미지 경로("/static/exercises/...")에 백엔드 서버 주소를 붙인다.
// VITE_API_BASE_URL은 "/api"까지 포함하므로 origin(프로토콜+호스트+포트)만 사용한다.
const API_ORIGIN = new URL(
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api',
).origin

export function mediaUrl(path) {
  if (!path) return ''
  if (/^https?:\/\//.test(path)) return path
  return `${API_ORIGIN}${path.startsWith('/') ? '' : '/'}${path}`
}

export default http
