import http from './http'

export function getExercises(params = {}) {
  return http.get('/exercises/', { params })
}

export function getExercise(id) {
  return http.get(`/exercises/${id}/`)
}
