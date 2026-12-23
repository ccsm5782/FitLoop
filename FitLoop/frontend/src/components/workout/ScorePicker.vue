<script>
// 체감 강도(RPE) 1~10의 뜻. 종목 기록과 운동 마무리에서 같이 쓴다
export const RPE_LABELS = {
  1: '아주 쉬워요', 2: '쉬워요', 3: '가벼워요', 4: '조금 힘들어요', 5: '적당히 힘들어요',
  6: '꽤 힘들어요', 7: '힘들어요', 8: '많이 힘들어요', 9: '거의 한계예요', 10: '한계까지 했어요',
}
</script>

<script setup>
// 만족도(0~5)와 체감 강도(1~10)처럼 숫자 하나를 눌러 고르는 칸
import { computed, useId } from 'vue'

const model = defineModel({ type: Number, default: null })
const props = defineProps({
  label: { type: String, required: true },
  min: { type: Number, default: 0 },
  max: { type: Number, required: true },
  // 값마다 보여 줄 말 (배열이나 객체)
  labels: { type: [Array, Object], default: () => ({}) },
  unit: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  // 꼭 고르지 않아도 되는 칸. 같은 숫자를 다시 누르면 선택을 지운다
  optional: { type: Boolean, default: false },
})

const id = useId()
const values = computed(() => Array.from({ length: props.max - props.min + 1 }, (_, i) => props.min + i))
const summary = computed(() => (model.value === null ? props.placeholder : `${model.value}${props.unit} · ${props.labels[model.value]}`))

function pick(value) {
  model.value = props.optional && model.value === value ? null : value
}
</script>

<template>
  <div class="picker">
    <div class="head">
      <span :id="id" class="label">{{ label }}<small v-if="optional">선택</small></span>
      <span class="value" :class="{ empty: model === null }">{{ summary }}</span>
    </div>
    <div class="scale" role="group" :aria-labelledby="id" :style="{ gridTemplateColumns: `repeat(${values.length}, minmax(0, 1fr))` }">
      <button
        v-for="value in values" :key="value" type="button" :class="{ on: model === value }"
        :aria-pressed="model === value" :aria-label="`${value}${unit} ${labels[value] ?? ''}`" :title="labels[value]"
        @click="pick(value)"
      >{{ value }}</button>
    </div>
  </div>
</template>

<style scoped>
.picker { display: grid; gap: 8px; min-width: 0; }
.head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 4px 12px; }
.label { color: #101828; font-weight: 600; }
.label small { margin-left: 6px; color: #667085; font-size: 0.8rem; font-weight: 500; }
.value { color: #175cd3; font-size: 0.9rem; font-weight: 600; }
.value.empty { color: #667085; font-weight: 500; }
.scale { display: grid; gap: 2px; padding: 3px; background: #f2f4f7; border-radius: 10px; }
.scale button {
  height: 36px; padding: 0; background: none; border: 1px solid transparent; border-radius: 8px;
  color: #475467; font: inherit; font-weight: 600; font-variant-numeric: tabular-nums; cursor: pointer;
}
.scale button:hover:not(:disabled) { background: #fff; color: #101828; }
.scale button.on, .scale button.on:hover { background: #175cd3; border-color: #175cd3; color: #fff; }
.scale button:disabled { cursor: default; }
.scale button:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }
</style>
