import http from './http'

export function signup(payload) {
  return http.post('/auth/signup/', payload)
}

export function login(payload) {
  return http.post('/auth/token/', payload)
}

export function getMe() {
  return http.get('/auth/me/')
}
