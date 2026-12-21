import http from './http'

// 게시물
export function getPosts(params = {}) {
  return http.get('/community/posts/', { params })
}

export function getPost(id) {
  return http.get(`/community/posts/${id}/`)
}

export function createPost(payload) {
  return http.post('/community/posts/', payload)
}

export function updatePost(id, payload) {
  return http.patch(`/community/posts/${id}/`, payload)
}

export function deletePost(id) {
  return http.delete(`/community/posts/${id}/`)
}

// 좋아요: 등록 PUT / 취소 DELETE
export function likePost(id) {
  return http.put(`/community/posts/${id}/like/`)
}

export function unlikePost(id) {
  return http.delete(`/community/posts/${id}/like/`)
}

// 댓글
export function getComments(postId) {
  return http.get(`/community/posts/${postId}/comments/`)
}

export function createComment(postId, content) {
  return http.post(`/community/posts/${postId}/comments/`, { content })
}

export function updateComment(id, content) {
  return http.patch(`/community/comments/${id}/`, { content })
}

export function deleteComment(id) {
  return http.delete(`/community/comments/${id}/`)
}

// 후기로 공유할 수 있는 완료 운동 (최성민 담당 API, workouts/sessions_completed.json)
export function getShareableSessions() {
  return http.get('/workout-sessions/completed/', { params: { unposted: true } })
}

// DRF 오류 응답을 화면에 보여줄 한 줄 문구로 바꾼다
export function errorMessage(error, fallback = '요청을 처리하지 못했습니다.') {
  if (error?.code === 'ERR_NETWORK') return 'Django 서버에 연결할 수 없습니다.'
  const data = error?.response?.data
  if (!data) return fallback
  if (typeof data === 'string') return data.trim() || fallback
  if (data.detail) return data.detail
  return Object.values(data).flat().join('\n') || fallback
}
