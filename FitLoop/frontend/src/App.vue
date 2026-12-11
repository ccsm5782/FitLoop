<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <header>
    <RouterLink to="/">홈</RouterLink>
    |
    <RouterLink to="/login">로그인</RouterLink>
    |
    <RouterLink to="/signup">회원가입</RouterLink>
  </header>
  <RouterView />
</template>