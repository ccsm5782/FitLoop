import http from './http'

// 대체 후보 상위 5개. params: { reason, pain_area, workout_day_id }
export function getAlternatives(exerciseId, params = {}) {
  return http.get(`/exercises/${exerciseId}/alternatives/`, { params })
}

// payload: { planned_exercise_id, to_exercise_id, reason, pain_area }
export function replaceExercise(workoutDayId, payload) {
  return http.post(`/workout-days/${workoutDayId}/replace/`, payload)
}
