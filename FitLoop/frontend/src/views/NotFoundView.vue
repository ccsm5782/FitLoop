<script setup>
import { RouterLink, useRoute } from 'vue-router'

const route = useRoute()
</script>

<template>
  <main class="not-found">
    <p class="code" aria-hidden="true">404</p>
    <h1>페이지를 찾을 수 없어요</h1>
    <p class="muted">주소가 바뀌었거나 없는 페이지예요. <code>{{ route.fullPath }}</code></p>
    <div class="row">
      <RouterLink class="button primary" to="/">홈으로</RouterLink>
      <RouterLink class="button" to="/workout/today">오늘의 운동</RouterLink>
    </div>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
.not-found { max-width: 560px; text-align: center; padding-top: 48px; }
.code { margin: 0; font-size: 3rem; font-weight: 800; color: #d0d5dd; }
h1 { margin: 8px 0; }
code { word-break: break-all; }
.row { justify-content: center; margin-top: 20px; }
</style>
