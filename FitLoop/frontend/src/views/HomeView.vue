<script setup>
import { RouterLink } from 'vue-router'
</script>

<template>
  <main>
    <h1>FitLoop</h1>
    <p>로그인·회원가입·인증 흐름 테스트 홈 화면입니다.</p>
    <nav>
      <RouterLink to="/login">로그인</RouterLink>
      |
      <RouterLink to="/signup">회원가입</RouterLink>
    </nav>
  </main>
</template>