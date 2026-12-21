<script setup>
import { RouterLink, RouterView } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

// 새로고침해도 로그인 사용자 정보를 다시 불러온다 (토큰 만료 시 http.js가 갱신·로그아웃 처리)
const authStore = useAuthStore()
if (authStore.isAuthenticated) {
  authStore.fetchMe().catch(() => {})
}
</script>

<template>
  <header>
    <RouterLink to="/">홈</RouterLink> | <RouterLink to="/onboarding">프로필</RouterLink> | <RouterLink to="/exercises">운동</RouterLink> | <RouterLink to="/plans">플랜</RouterLink> | <RouterLink to="/workout/today">오늘의 운동</RouterLink> | <RouterLink to="/body-compositions">인바디</RouterLink> | <RouterLink to="/community">커뮤니티</RouterLink>
    |
    <RouterLink to="/login">로그인</RouterLink>
    |
    <RouterLink to="/signup">회원가입</RouterLink>
  </header>
  <RouterView />
</template>