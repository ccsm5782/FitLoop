import { defineStore } from 'pinia'
import { ref } from 'vue'

// 업로드 화면에서 분석한 값을 확인 화면으로 넘긴다. 이미지는 보관하지 않는다.
export const useBodyMetricsStore = defineStore('bodyMetrics', () => {
  const draft = ref(null)

  function setDraft(result) {
    draft.value = result
  }

  function clearDraft() {
    draft.value = null
  }

  return { draft, setDraft, clearDraft }
})
