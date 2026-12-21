<script setup>
import { computed, onMounted, ref } from 'vue'
import { getBodyCompositions } from '@/api/bodyMetrics'
import { errorMessage } from '@/utils/labels'

const FIELDS = [
  ['weight_kg', '체중', 'kg'], ['skeletal_muscle_mass_kg', '골격근량', 'kg'], ['body_fat_mass_kg', '체지방량', 'kg'],
  ['body_fat_percentage', '체지방률', '%'], ['bmi', 'BMI', ''],
]
const records = ref([])
const loading = ref(true)
const error = ref('')
const newestFirst = computed(() => [...records.value].reverse())

// 이전 측정과의 차이. 둘 중 하나라도 값이 없으면 표시하지 않는다.
function change(field) {
  const [latest, previous] = newestFirst.value
  if (latest?.[field] == null || previous?.[field] == null) return ''
  const diff = latest[field] - previous[field]
  return `이전보다 ${diff > 0 ? '+' : ''}${diff.toFixed(1)}`
}

async function load() {
  loading.value = true; error.value = ''
  try { records.value = (await getBodyCompositions()).data }
  catch (e) { error.value = errorMessage(e, '체성분 기록을 불러오지 못했습니다.') }
  finally { loading.value = false }
}
onMounted(load)
</script>

<template>
  <main>
    <h1>체성분 기록</h1>
    <div class="row actions">
      <RouterLink class="button primary" to="/body-compositions/upload">인바디 이미지로 추가</RouterLink>
      <RouterLink class="button" to="/body-compositions/confirm">직접 입력</RouterLink>
    </div>
    <p v-if="loading">불러오는 중...</p>
    <section v-else-if="error" class="card">
      <p class="error" role="alert">{{ error }}</p>
      <button type="button" @click="load">다시 시도</button>
    </section>
    <p v-else-if="!records.length" class="card">아직 기록이 없어요. 인바디 결과지를 올리면 숫자를 읽어 드립니다.</p>
    <template v-else>
      <section class="card">
        <h2>최근 측정 ({{ newestFirst[0].measured_at }})</h2>
        <div class="summary">
          <div v-for="[field, label, unit] in FIELDS" :key="field">
            <p class="muted">{{ label }}</p>
            <strong>{{ newestFirst[0][field] == null ? '-' : `${newestFirst[0][field]}${unit}` }}</strong>
            <p class="muted">{{ change(field) }}</p>
          </div>
        </div>
      </section>
      <div class="table">
        <table>
          <thead>
            <tr>
              <th>측정일</th>
              <th v-for="[field, label, unit] in FIELDS" :key="field">{{ unit ? `${label}(${unit})` : label }}</th>
              <th>입력</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in newestFirst" :key="item.id">
              <td>{{ item.measured_at }}</td>
              <td v-for="[field] in FIELDS" :key="field">{{ item[field] ?? '-' }}</td>
              <td>{{ item.source === 'IMAGE' ? '이미지' : '직접' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
.actions { margin-bottom: 16px; }
.summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 12px; margin-top: 12px; }
.summary p { margin: 0; }
.summary strong { font-size: 1.4rem; }
.table { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 8px; border-bottom: 1px solid #eee; text-align: center; white-space: nowrap; }
</style>
