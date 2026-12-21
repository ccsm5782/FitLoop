<script setup>
// 로그인·회원가입 화면이 같이 쓰는 틀: 서비스 소개, 제목, 입력 폼(slot), 아래쪽 링크(footer slot)
defineProps({
  title: { type: String, required: true },
})
</script>

<template>
  <main class="auth">
    <div class="brand">
      <p class="logo">FitLoop</p>
      <p class="tagline">내 몸에 맞춘 AI 4주 루틴, 기록할수록 다음 주가 바뀝니다.</p>
    </div>

    <section class="card" :aria-label="title">
      <h1>{{ title }}</h1>
      <slot />
    </section>

    <p class="footer">
      <slot name="footer" />
    </p>
  </main>
</template>

<style scoped>
.auth { max-width: 400px; margin: 56px auto; padding: 0 16px; }
.brand { text-align: center; margin-bottom: 20px; }
.logo { margin: 0; font-size: 2rem; font-weight: 800; color: #175cd3; letter-spacing: -0.02em; }
.tagline { margin: 6px 0 0; color: #667085; font-size: 0.95rem; }
.card { border: 1px solid #ddd; border-radius: 12px; padding: 24px; background: #fff; }
h1 { margin: 0 0 16px; font-size: 1.25rem; }
.footer { margin-top: 16px; text-align: center; color: #667085; }
.footer :deep(a) { color: #175cd3; font-weight: 600; }

/* slot으로 들어오는 폼 요소에도 같은 모양을 준다 */
.card :deep(form) { display: grid; gap: 14px; }
.card :deep(.field) { display: grid; gap: 6px; font-weight: 600; font-size: 0.95rem; }
.card :deep(input) { padding: 10px 12px; border: 1px solid #ccc; border-radius: 8px; font: inherit; font-weight: 400; }
.card :deep(input:focus) { outline: 2px solid #84adff; outline-offset: 0; border-color: #175cd3; }
.card :deep(input[aria-invalid='true']) { border-color: #b42318; }
.card :deep(.hint) { margin: 0; color: #667085; font-size: 0.85rem; font-weight: 400; }
.card :deep(.field-error) { margin: 0; color: #b42318; font-size: 0.85rem; font-weight: 400; white-space: pre-line; }
.card :deep(.error) { margin: 0; padding: 10px 12px; border-radius: 8px; background: #fef3f2; color: #b42318; white-space: pre-line; }
.card :deep(.success) { margin: 0; padding: 10px 12px; border-radius: 8px; background: #ecfdf3; color: #067647; }
.card :deep(.submit) {
  padding: 12px; border: none; border-radius: 8px; background: #175cd3; color: #fff;
  font: inherit; font-weight: 600; cursor: pointer;
}
.card :deep(.submit:disabled) { opacity: 0.6; cursor: default; }
</style>
