<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import { useBodyMetricsStore } from '@/stores/bodyMetrics'

// 새로고침해도 로그인 사용자 정보를 다시 불러온다 (토큰 만료 시 http.js가 갱신·로그아웃 처리)
const authStore = useAuthStore()
const bodyMetricsStore = useBodyMetricsStore()
const route = useRoute()
const router = useRouter()

if (authStore.isAuthenticated) {
  authStore.fetchMe().catch(() => {})
}

// match: 이 주소로 시작하는 화면에 있으면 메뉴를 선택한 것으로 보여 준다 (운동 수행 → 오늘의 운동)
const MENU = [
  { to: '/', label: '홈', match: ['/dashboard'] },
  { to: '/onboarding', label: '프로필', match: ['/onboarding'] },
  { to: '/exercises', label: '운동', match: ['/exercises'] },
  { to: '/plans', label: '플랜', match: ['/plans'] },
  { to: '/workout/today', label: '오늘의 운동', match: ['/workout'] },
  { to: '/body-compositions', label: '인바디', match: ['/body-compositions'] },
  { to: '/community', label: '커뮤니티', match: ['/community'] },
]
const isActive = (item) => route.path === item.to || item.match.some((path) => route.path.startsWith(path))
const initial = computed(() => authStore.user?.nickname?.slice(0, 1) ?? '')

// 좁은 화면에서는 메뉴 줄이 옆으로 밀리므로, 선택된 메뉴가 가려져 있으면 보이는 곳으로 당겨 온다
const navEl = ref(null)
watch(() => route.path, async () => {
  await nextTick()
  navEl.value?.querySelector('.active')?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
})

function handleLogout() {
  authStore.logout()
  // 다른 계정으로 로그인했을 때 이전 사용자의 인바디 분석값이 남지 않게 비운다
  bodyMetricsStore.clearDraft()
  router.push({ name: 'login' })
}
</script>

<template>
  <header class="site-header">
    <div class="bar">
      <RouterLink to="/" class="brand">
        <svg class="mark" viewBox="0 0 28 28" aria-hidden="true">
          <rect width="28" height="28" rx="8" />
          <path d="M8.5 14a5.5 5.5 0 0 1 9.4-3.9M19.5 14a5.5 5.5 0 0 1-9.4 3.9" />
          <path d="M18.4 6.9v3.6h-3.6M9.6 21.1v-3.6h3.6" />
        </svg>
        FitLoop
      </RouterLink>
      <template v-if="authStore.isAuthenticated">
        <nav ref="navEl" aria-label="주요 메뉴">
          <RouterLink
            v-for="item in MENU" :key="item.to" :to="item.to" class="nav-link"
            :class="{ active: isActive(item) }" :aria-current="isActive(item) ? 'page' : undefined"
          >{{ item.label }}</RouterLink>
        </nav>
        <div class="account">
          <span v-if="authStore.user" class="me">
            <span class="avatar" aria-hidden="true">{{ initial }}</span>{{ authStore.user.nickname }}님
          </span>
          <button type="button" class="logout" @click="handleLogout">로그아웃</button>
        </div>
      </template>
      <div v-else class="account">
        <RouterLink class="outline" to="/login">로그인</RouterLink>
        <RouterLink class="join" to="/signup">회원가입</RouterLink>
      </div>
    </div>
  </header>
  <RouterView />
</template>

<style>
/* 머리글이 화면 끝까지 닿도록 브라우저 기본 여백을 없애고,
   스크롤바가 생기고 사라질 때 화면이 옆으로 흔들리지 않게 자리를 미리 잡아 둔다 */
html { scrollbar-gutter: stable; }
body { margin: 0; }
</style>

<style scoped>
.site-header {
  position: sticky; top: 0; z-index: 20;
  background: rgba(255, 255, 255, 0.96); border-bottom: 1px solid #e4e7ec;
}
/* 본문(main 900px)과 왼쪽·오른쪽 끝을 맞춘다 */
.bar { display: flex; align-items: center; gap: 20px; max-width: 900px; height: 64px; margin: 0 auto; padding: 0 16px; }

.brand { display: inline-flex; align-items: center; gap: 8px; color: #101828; font-size: 1.2rem; font-weight: 800; letter-spacing: -0.01em; text-decoration: none; }
.mark { width: 28px; height: 28px; }
.mark rect { fill: #175cd3; }
.mark path { fill: none; stroke: #fff; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }

nav { display: flex; align-items: center; gap: 2px; }
.nav-link { padding: 8px 12px; border-radius: 8px; color: #475467; font-size: 0.95rem; font-weight: 600; text-decoration: none; white-space: nowrap; }
.nav-link:hover { background: #f2f4f7; color: #101828; }
.nav-link.active { background: #eff6ff; color: #175cd3; }

.account { display: flex; align-items: center; gap: 10px; margin-left: auto; }
.me { display: inline-flex; align-items: center; gap: 8px; color: #344054; font-size: 0.9rem; font-weight: 600; white-space: nowrap; }
.avatar { display: grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; background: #d1e9ff; color: #175cd3; font-size: 0.85rem; font-weight: 700; }
.logout, .outline, .join {
  padding: 7px 14px; border-radius: 8px; font: inherit; font-size: 0.9rem; font-weight: 600;
  text-decoration: none; white-space: nowrap; cursor: pointer;
}
.logout, .outline { background: #fff; border: 1px solid #d0d5dd; color: #344054; }
.logout:hover, .outline:hover { background: #f9fafb; }
.join { background: #175cd3; border: 1px solid #175cd3; color: #fff; }
.join:hover { background: #1849a9; }

.brand:focus-visible, .nav-link:focus-visible, .logout:focus-visible, .outline:focus-visible, .join:focus-visible {
  outline: 2px solid #175cd3; outline-offset: 2px;
}

/* 좁은 화면: 메뉴를 둘째 줄로 내리고 옆으로 밀어서 본다 */
@media (max-width: 880px) {
  .bar { flex-wrap: wrap; height: auto; padding-top: 10px; gap: 8px 16px; }
  nav {
    order: 3; flex-basis: 100%; overflow-x: auto; padding-bottom: 8px; scrollbar-width: none;
  }
  nav::-webkit-scrollbar { display: none; }
}
@media (max-width: 480px) {
  .me { font-size: 0; gap: 0; } /* 닉네임 글자는 숨기고 동그란 첫 글자만 */
  .avatar { font-size: 0.85rem; }
}
</style>
