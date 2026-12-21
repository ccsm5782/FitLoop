<script setup>
import { onMounted, ref } from 'vue'
import { getExercises } from '@/api/exercises'
import ExerciseImage from '@/components/ExerciseImage.vue'

const exercises = ref([])
const search = ref('')
const loading = ref(false)
const error = ref('')
async function load() {
  loading.value = true; error.value = ''
  try { exercises.value = (await getExercises({ search: search.value })).data.results }
  catch (e) { error.value = e.response?.data?.detail ?? '운동 목록을 불러오지 못했습니다.' }
  finally { loading.value = false }
}
onMounted(load)
</script>

<template>
  <main>
    <h1>운동 찾기</h1>
    <form @submit.prevent="load"><input v-model="search" placeholder="운동명 검색" /><button>검색</button></form>
    <p v-if="loading">불러오는 중...</p><p v-if="error">{{ error }}</p>
    <section class="grid">
      <RouterLink v-for="item in exercises" :key="item.id" :to="`/exercises/${item.id}`" class="card">
        <ExerciseImage :src="item.image_urls[0]" :alt="`${item.name_ko || item.name_en} 자세 예시`" />
        <h2>{{ item.name_ko || item.name_en }}</h2><p>{{ item.equipment }} · {{ item.primary_muscles.join(', ') }}</p>
      </RouterLink>
    </section>
  </main>
</template>

<style scoped>
main { max-width: 1100px; margin: 32px auto; } form { display: flex; gap: 8px; margin-bottom: 20px; } input, button { padding: 10px; } .grid { display: grid; grid-template-columns: repeat(auto-fill,minmax(220px,1fr)); gap: 16px; } .card { color: inherit; text-decoration: none; border: 1px solid #ddd; padding: 12px; border-radius: 12px; }
</style>
