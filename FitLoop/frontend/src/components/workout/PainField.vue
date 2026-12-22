<script setup>
// "통증이 있었어요" 체크와 통증 부위 고르기. 종목 기록과 운동 마무리에서 같이 쓴다
import { useId } from 'vue'
import { PAIN_AREAS } from '@/utils/labels'

const occurred = defineModel('occurred', { type: Boolean, default: false })
const area = defineModel('area', { type: String, default: null })
defineProps({
  label: { type: String, default: '통증이 있었어요' },
})
const id = useId()
</script>

<template>
  <div class="pain">
    <label class="toggle">
      <input v-model="occurred" type="checkbox" />
      <span>{{ label }}</span>
    </label>
    <template v-if="occurred">
      <div class="areas" role="group" :aria-labelledby="id">
        <span :id="id" class="areas-label">어디가 아팠나요?</span>
        <button
          v-for="(name, value) in PAIN_AREAS" :key="value" type="button" class="area"
          :class="{ on: area === value }" :aria-pressed="area === value" @click="area = value"
        >{{ name }}</button>
      </div>
      <slot />
    </template>
  </div>
</template>

<style scoped>
.pain { display: grid; gap: 10px; }
.toggle { justify-self: start; display: inline-flex; align-items: center; gap: 8px; color: #344054; font-weight: 500; cursor: pointer; }
.toggle input {
  flex: none; width: 20px; height: 20px; margin: 0; appearance: none; cursor: pointer;
  background: #fff center / 14px no-repeat; border: 1.5px solid #d0d5dd; border-radius: 6px;
}
.toggle input:checked {
  background-color: #b42318; border-color: #b42318;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M3.5 8.5l3 3 6-7' fill='none' stroke='%23fff' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
}
.toggle input:disabled { cursor: default; opacity: 0.6; }
.toggle input:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }
.areas { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; padding: 12px; background: #fef3f2; border-radius: 12px; }
.areas-label { width: 100%; margin-bottom: 2px; color: #b42318; font-size: 0.88rem; font-weight: 600; }
.area {
  padding: 6px 12px; background: #fff; border: 1px solid #fda29b; border-radius: 999px;
  color: #344054; font: inherit; font-size: 0.9rem; cursor: pointer;
}
.area:not(.on):not(:disabled):hover { background: #fff8f7; }
.area.on { background: #b42318; border-color: #b42318; color: #fff; font-weight: 600; }
.area:disabled { cursor: default; }
.area:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }
</style>
