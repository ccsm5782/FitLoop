<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { getExercise } from '@/api/exercises'
import ExerciseImage from '@/components/ExerciseImage.vue'

const route = useRoute(); const exercise = ref(null); const error = ref('')
onMounted(async () => { try { exercise.value = (await getExercise(route.params.id)).data } catch (e) { error.value = e.response?.data?.detail ?? '운동을 찾을 수 없습니다.' } })
</script>

<template>
  <main v-if="exercise">
    <h1>{{ exercise.name_ko || exercise.name_en }}</h1>
    <section class="images"><ExerciseImage v-for="(src,index) in exercise.image_urls.slice(0,2)" :key="src" :src="src" :alt="`${exercise.name_ko || exercise.name_en} 자세 ${index+1}`" /></section>
    <p>{{ exercise.equipment }} · {{ exercise.primary_muscles.join(', ') }}</p>
    <ol><li v-for="text in exercise.instructions" :key="text">{{ text }}</li></ol>
    <p class="notice">사진은 동작 이해를 위한 참고 자료입니다. 통증이 느껴지면 즉시 운동을 중단하세요.</p>
  </main>
  <p v-else-if="error">{{ error }}</p><p v-else>불러오는 중...</p>
</template>

<style scoped>
main { max-width: 900px; margin: 32px auto; } .images { display: grid; grid-template-columns: repeat(2,1fr); gap: 12px; } li { margin-bottom: 8px; } .notice { padding: 12px; background: #fff4e5; }
</style>
