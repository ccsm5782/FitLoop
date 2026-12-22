import http from './http'

export function getBodyCompositions() {
  return http.get('/body-compositions/')
}

export function extractBodyComposition(file) {
  const form = new FormData()
  form.append('image', file)
  // http.js의 기본값이 application/json이라 파일을 보낼 때는 바꿔줘야 한다
  return http.post('/body-compositions/extract/', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function saveBodyComposition(payload) {
  return http.post('/body-compositions/', payload)
}

export function deleteBodyComposition(id) {
  return http.delete(`/body-compositions/${id}/`)
}
