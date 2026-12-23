<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import { extractBodyComposition } from '@/api/bodyMetrics'
import { useBodyMetricsStore } from '@/stores/bodyMetrics'
import { errorMessage } from '@/utils/labels'

const MAX_BYTES = 10 * 1024 * 1024
const TYPES = ['image/jpeg', 'image/png', 'image/webp']
const GUIDE = [
  '결과지 전체가 보이도록 정면에서 찍어 주세요.',
  '빛 반사와 그림자를 피하고, 숫자와 단위가 선명하게 보여야 합니다.',
  '인바디 앱은 주요 수치가 한 화면에 보이게 캡처해 주세요.',
]

const router = useRouter()
const store = useBodyMetricsStore()
const input = ref(null)
const file = ref(null)
const preview = ref('')
const dragging = ref(false)
const analyzing = ref(false)
const error = ref('')
let alive = true // 분석 중에 취소하고 나가면 결과가 와도 확인 화면으로 넘어가지 않는다

const fileSize = computed(() => (file.value ? `${(file.value.size / 1024 / 1024).toFixed(1)}MB` : ''))

function clearPreview() {
  if (preview.value) URL.revokeObjectURL(preview.value)
  preview.value = ''
}

function pick(selected) {
  clearPreview(); error.value = ''; file.value = null
  if (!selected) return
  if (!TYPES.includes(selected.type)) { error.value = 'jpg, png, webp 이미지만 올릴 수 있습니다.'; return }
  if (selected.size > MAX_BYTES) { error.value = '이미지는 10MB 이하만 올릴 수 있습니다.'; return }
  file.value = selected
  preview.value = URL.createObjectURL(selected)
}

function select(event) {
  pick(event.target.files[0])
  event.target.value = '' // 같은 사진을 다시 골라도 바뀐 것으로 알 수 있게 비운다
}

function drop(event) {
  dragging.value = false
  if (!analyzing.value) pick(event.dataTransfer.files[0])
}

async function analyze() {
  analyzing.value = true; error.value = ''
  try {
    const { data } = await extractBodyComposition(file.value)
    if (!alive) return
    store.setDraft(data)
    await router.push('/body-compositions/confirm')
  } catch (e) { error.value = errorMessage(e, '이미지를 분석하지 못했습니다. 잠시 후 다시 시도해 주세요.') }
  finally { analyzing.value = false }
}
onBeforeUnmount(() => {
  alive = false
  clearPreview()
})
</script>

<template>
  <main>
    <h1>인바디 이미지 올리기</h1>
    <p class="lead">결과지 사진을 올리면 AI가 숫자를 읽어 와요. 저장하기 전에 직접 확인하고 고칠 수 있어요.</p>

    <div class="layout">
      <form class="panel upload" @submit.prevent="analyze">
        <label
          class="drop" :class="{ over: dragging, filled: preview, busy: analyzing }"
          @dragover.prevent="dragging = true" @dragleave="dragging = false" @drop.prevent="drop"
        >
          <input
            ref="input" class="sr-only" type="file" accept="image/jpeg,image/png,image/webp"
            :disabled="analyzing" @change="select"
          />
          <img v-if="preview" :src="preview" alt="선택한 인바디 이미지 미리보기" />
          <span v-else class="empty">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 16V5M7.5 9.5 12 5l4.5 4.5" />
              <path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3" />
            </svg>
            <strong>결과지 사진을 끌어다 놓거나 눌러서 고르세요</strong>
            <span>jpg, png, webp 이미지, 10MB 이하</span>
          </span>
          <span v-if="analyzing" class="overlay" role="status">
            <span class="spinner" aria-hidden="true" />AI가 숫자를 읽고 있어요. 잠시만 기다려 주세요.
          </span>
        </label>

        <div v-if="file" class="file">
          <span class="name">{{ file.name }}</span>
          <span class="size">{{ fileSize }}</span>
          <button type="button" class="text" :disabled="analyzing" @click="input.click()">다른 사진 고르기</button>
        </div>
        <p v-if="error" class="error" role="alert">{{ error }}</p>

        <div class="actions">
          <RouterLink class="btn" to="/body-compositions">취소</RouterLink>
          <button class="btn primary" type="submit" :disabled="!file || analyzing">
            {{ analyzing ? '분석 중...' : error && file ? '다시 분석하기' : '분석하기' }}
          </button>
        </div>
      </form>

      <aside class="panel guide">
        <h2>촬영 가이드</h2>
        <ul>
          <li v-for="text in GUIDE" :key="text">
            <svg class="check" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12.5l4 4 8-9" /></svg>{{ text }}
          </li>
        </ul>
        <p class="privacy">
          <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 0 1 8 0v3" /></svg>
          올린 이미지는 숫자를 읽는 데만 쓰고 서버에서 바로 삭제합니다. 확인한 숫자만 저장합니다.
        </p>
      </aside>
    </div>
  </main>
</template>

<style scoped src="@/styles/fitloop.css"></style>
<style scoped>
main { word-break: keep-all; } /* 한글이 낱자로 끊기지 않게 */
h1 { margin-bottom: 6px; }
.lead { margin: 0 0 20px; color: #475467; }

/* 왼쪽 올리기(3) : 오른쪽 가이드(2) */
.layout { display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); gap: 16px; align-items: stretch; }
.panel { padding: 20px; background: #fff; border: 1px solid #e4e7ec; border-radius: 16px; }
.upload { display: grid; gap: 14px; }

.drop {
  position: relative; display: grid; place-items: center; aspect-ratio: 4 / 3; overflow: hidden;
  background: #f9fafb; border: 2px dashed #d0d5dd; border-radius: 14px; cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}
.drop:hover, .drop.over { background: #f5f9ff; border-color: #84adff; }
.drop:focus-within { outline: 2px solid #175cd3; outline-offset: 2px; }
.drop.filled { border-style: solid; border-color: #e4e7ec; background: #f2f4f7; }
.drop.busy { cursor: progress; }
/* 세로로 긴 결과지도 잘리지 않게 칸 안에 맞춘다 */
.drop img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
.empty { display: grid; justify-items: center; gap: 8px; padding: 24px; color: #475467; text-align: center; }
.empty svg { width: 44px; height: 44px; padding: 10px; background: #eff6ff; border-radius: 50%; fill: none; stroke: #175cd3; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.empty strong { color: #101828; font-size: 1.02rem; }
.empty span { font-size: 0.88rem; color: #667085; }

.overlay {
  position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; gap: 10px; padding: 16px;
  background: rgba(255, 255, 255, 0.88); color: #175cd3; font-weight: 600; text-align: center;
}
.spinner { flex: none; width: 18px; height: 18px; border: 2px solid #d1e9ff; border-top-color: #175cd3; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .spinner { animation: none; } }

.file { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px; font-size: 0.9rem; }
.name { overflow: hidden; color: #101828; font-weight: 600; white-space: nowrap; text-overflow: ellipsis; max-width: 60%; }
.size { color: #667085; }
.text { margin-left: auto; padding: 0; background: none; border: 0; color: #175cd3; font-weight: 600; cursor: pointer; }
.text:hover { text-decoration: underline; }
.error { margin: 0; }

.actions { display: flex; justify-content: flex-end; gap: 8px; padding-top: 4px; }
.btn {
  display: inline-flex; align-items: center; justify-content: center; min-width: 96px; padding: 11px 18px;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 10px;
  color: #344054; font: inherit; font-weight: 600; text-decoration: none; cursor: pointer;
}
.btn:hover { background: #f9fafb; }
.btn.primary { min-width: 128px; background: #175cd3; border-color: #175cd3; color: #fff; }
.btn.primary:hover { background: #1849a9; }
.btn:disabled { opacity: 0.5; cursor: default; }
.btn:focus-visible, .text:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

/* 왼쪽 높이에 맞춰 늘리고, 안내 문구는 아래에 붙인다 */
.guide { display: grid; grid-template-rows: auto auto 1fr; gap: 14px; }
.guide h2 { font-size: 1.1rem; color: #101828; }
.guide ul { display: grid; gap: 12px; margin: 0; padding: 0; list-style: none; }
.guide li { display: grid; grid-template-columns: 24px minmax(0, 1fr); gap: 10px; color: #344054; font-size: 0.93rem; line-height: 1.5; }
.check { width: 24px; height: 24px; padding: 4px; background: #eff6ff; border-radius: 50%; fill: none; stroke: #175cd3; stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; box-sizing: border-box; }
.privacy {
  display: grid; grid-template-columns: 18px minmax(0, 1fr); gap: 8px; margin: 0; padding: 12px 14px;
  align-self: end; background: #f9fafb; border-radius: 10px; color: #475467; font-size: 0.86rem; line-height: 1.5;
}
.privacy svg { width: 18px; height: 18px; margin-top: 1px; fill: none; stroke: #667085; stroke-width: 1.8; stroke-linecap: round; }

.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

@media (max-width: 760px) {
  .layout { grid-template-columns: 1fr; }
}
@media (max-width: 480px) {
  .panel { padding: 16px; }
  .actions .btn { flex: 1; }
}
</style>
