<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import { extractBodyComposition } from '@/api/bodyMetrics'
import { useBodyMetricsStore } from '@/stores/bodyMetrics'
import { errorMessage } from '@/utils/labels'

const MAX_BYTES = 10 * 1024 * 1024
const TYPES = ['image/jpeg', 'image/png', 'image/webp']

const router = useRouter()
const store = useBodyMetricsStore()
const file = ref(null)
const preview = ref('')
const analyzing = ref(false)
const error = ref('')

function clearPreview() {
  if (preview.value) URL.revokeObjectURL(preview.value)
  preview.value = ''
}

function select(event) {
  clearPreview(); error.value = ''; file.value = null
  const selected = event.target.files[0]
  if (!selected) return
  if (!TYPES.includes(selected.type)) { error.value = 'jpg, png, webp 이미지만 올릴 수 있습니다.'; return }
  if (selected.size > MAX_BYTES) { error.value = '이미지는 10MB 이하만 올릴 수 있습니다.'; return }
  file.value = selected
  preview.value = URL.createObjectURL(selected)
}

async function analyze() {
  analyzing.value = true; error.value = ''
  try {
    store.setDraft((await extractBodyComposition(file.value)).data)
    await router.push('/body-compositions/confirm')
  } catch (e) { error.value = errorMessage(e, '이미지를 분석하지 못했습니다. 잠시 후 다시 시도해 주세요.') }
  finally { analyzing.value = false }
}
onBeforeUnmount(clearPreview)
</script>

<template>
  <main>
    <h1>인바디 이미지 올리기</h1>
    <section class="card">
      <h2>촬영 가이드</h2>
      <ul>
        <li>결과지 전체가 보이도록 정면에서 찍어 주세요.</li>
        <li>빛 반사와 그림자를 피하고, 숫자와 단위가 선명하게 보여야 합니다.</li>
        <li>인바디 앱은 주요 수치가 한 화면에 보이게 캡처해 주세요.</li>
      </ul>
      <p class="notice">올린 이미지는 숫자를 읽는 데만 쓰고 서버에서 바로 삭제합니다. 확인한 숫자만 저장합니다.</p>
    </section>
    <form class="card" @submit.prevent="analyze">
      <label>이미지 선택 (jpg, png, webp · 10MB 이하)
        <input type="file" accept="image/jpeg,image/png,image/webp" :disabled="analyzing" @change="select" />
      </label>
      <img v-if="preview" :src="preview" alt="선택한 인바디 이미지 미리보기" />
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <p v-if="analyzing" role="status">AI가 숫자를 읽고 있어요. 잠시만 기다려 주세요.</p>
      <div class="row">
        <button class="primary" type="submit" :disabled="!file || analyzing">{{ analyzing ? '분석 중...' : error && file ? '다시 분석하기' : '분석하기' }}</button>
        <RouterLink class="button" to="/body-compositions/confirm">직접 입력하기</RouterLink>
      </div>
    </form>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
form, label { display: grid; gap: 12px; }
img { max-width: 100%; max-height: 420px; object-fit: contain; border-radius: 8px; }
</style>
