import http from './http'

// 대체 후보 상위 5개. params: { reason, pain_area, workout_day_id }
export function getAlternatives(exerciseId, params = {}) {
  return http.get(`/exercises/${exerciseId}/alternatives/`, { params })
}

// payload: { planned_exercise_id, to_exercise_id, reason, pain_area }
export function replaceExercise(workoutDayId, payload) {
  return http.post(`/workout-days/${workoutDayId}/replace/`, payload)
}

// 운동 추가 창의 목록. params: { search, muscle, page }. 항목마다 pain_areas(부담 부위), in_day(오늘 이미 있음)
export function getAddableExercises(workoutDayId, params = {}) {
  return http.get(`/workout-days/${workoutDayId}/exercise-options/`, { params })
}

// 오늘 운동 맨 뒤에 추가한다. 세트·횟수·중량은 지난 기록, 없으면 AI가 체성분을 보고 채운다
export function addExercise(workoutDayId, exerciseId) {
  return http.post(`/workout-days/${workoutDayId}/exercises/`, { exercise_id: exerciseId })
}

// 쉬는 날에 이번 주의 가장 가까운 다음 운동을 오늘로 당긴다. 원래 날짜는 쉬는 날이 된다
export function moveToToday(workoutDayId) {
  return http.post(`/workout-days/${workoutDayId}/move-to-today/`)
}

// 직접 추가한 운동을 기록하기 전에 뺀다
export function removeAddedExercise(workoutDayId, plannedExerciseId) {
  return http.delete(`/workout-days/${workoutDayId}/exercises/${plannedExerciseId}/`)
}
