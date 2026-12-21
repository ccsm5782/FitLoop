import http from './http'

export function getProfile() {
  return http.get('/profile/')
}

export function saveProfile(payload) {
  return http.patch('/profile/', payload)
}
