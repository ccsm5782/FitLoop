import http from './http'

export function generatePlan() {
  return http.post('/plans/generate/')
}

export function getCurrentPlan() {
  return http.get('/plans/current/')
}

export function adjustNextWeek(planId) {
  return http.post(`/plans/${planId}/adjust-next-week/`)
}

export function getTodayWorkout() {
  return http.get('/workouts/today/')
}

export function startWorkout(workoutDayId) {
  return http.post(`/workout-days/${workoutDayId}/start/`)
}

export function getSession(id) {
  return http.get(`/sessions/${id}/`)
}

export function saveExerciseLog(sessionId, payload) {
  return http.post(`/sessions/${sessionId}/logs/`, payload)
}

export function completeSession(sessionId, payload) {
  return http.post(`/sessions/${sessionId}/complete/`, payload)
}
