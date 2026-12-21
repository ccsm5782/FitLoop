<script setup>
import { RouterLink, RouterView, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import { useBodyMetricsStore } from '@/stores/bodyMetrics'

// 새로고침해도 로그인 사용자 정보를 다시 불러온다 (토큰 만료 시 http.js가 갱신·로그아웃 처리)
const authStore = useAuthStore()
const bodyMetricsStore = useBodyMetricsStore()
const router = useRouter()

if (authStore.isAuthenticated) {
  authStore.fetchMe().catch(() => {})
}

function handleLogout() {
  authStore.logout()
  // 다른 계정으로 로그인했을 때 이전 사용자의 인바디 분석값이 남지 않게 비운다
  bodyMetricsStore.clearDraft()
  router.push({ name: 'login' })
}
</script>

<template>
  <header>
    <template v-if="authStore.isAuthenticated">
      <RouterLink to="/">홈</RouterLink> | <RouterLink to="/onboarding">프로필</RouterLink> | <RouterLink to="/exercises">운동</RouterLink> | <RouterLink to="/plans">플랜</RouterLink> | <RouterLink to="/workout/today">오늘의 운동</RouterLink> | <RouterLink to="/body-compositions">인바디</RouterLink> | <RouterLink to="/community">커뮤니티</RouterLink>
      |
      <span v-if="authStore.user" class="nickname">{{ authStore.user.nickname }}님</span>
      <button type="button" class="logout" @click="handleLogout">로그아웃</button>
    </template>
    <template v-else>
      <RouterLink to="/login">로그인</RouterLink>
      |
      <RouterLink to="/signup">회원가입</RouterLink>
    </template>
  </header>
  <RouterView />
</template>

<style scoped>
.nickname { margin-right: 6px; font-weight: 600; }
.logout { background: none; border: none; padding: 0; font: inherit; color: #1d4ed8; cursor: pointer; text-decoration: underline; }
</style>
