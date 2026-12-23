<script setup>
import { computed, reactive, ref } from 'vue'
import { saveExerciseLog } from '@/api/workouts'
import ExerciseImageGallery from '@/components/workout/ExerciseImageGallery.vue'
import PainField from '@/components/workout/PainField.vue'
import ScorePicker, { RPE_LABELS } from '@/components/workout/ScorePicker.vue'
import { SATISFACTION, errorMessage, exerciseInfo, exerciseName, targetText } from '@/utils/labels'

const props = defineProps({
  sessionId: { type: Number, required: true },
  planned: { type: Object, required: true },
  log: { type: Object, default: null },
  readonly: { type: Boolean, default: false },
})
const emit = defineEmits(['saved'])

const saving = ref(false)
const saved = ref(false)
const error = ref('')

const newSet = (number, weight) => ({
  set_number: number, weight_kg: weight, reps: props.planned.target_reps_max, completed: false,
})
const form = reactive({
  satisfaction: props.log?.satisfaction ?? null,
  rpe: props.log?.rpe ?? null,
  pain_occurred: props.log?.pain_occurred ?? false,
  pain_area: props.log?.pain_area ?? null,
  note: props.log?.note ?? '',
  sets: props.log
    ? props.log.sets.map((item) => ({ ...item }))
    : Array.from({ length: props.planned.target_sets }, (_, i) => newSet(i + 1, props.planned.target_weight ?? 0)),
})

// 무게는 따로 보여 주므로 세트와 횟수만
const goal = computed(() => targetText({ ...props.planned, target_weight: null }))
const doneSets = computed(() => form.sets.filter((item) => item.completed).length)
const badge = computed(() => {
  if (props.log?.completed_sets) return { text: '기록 완료', tone: 'done' }
  if (props.log) return { text: '완료한 세트 없음', tone: 'empty' }
  if (props.planned.is_added) return { text: '직접 추가', tone: 'added' }
  return props.planned.is_required ? { text: '필수', tone: 'required' } : { text: '선택', tone: 'optional' }
})

// 중량을 바꾸면 아직 하지 않은 뒤 세트에도 같은 값을 넣어준다
function copyWeight(index) {
  form.sets.slice(index + 1).forEach((item) => {
    if (!item.completed) item.weight_kg = form.sets[index].weight_kg
  })
}
function addSet() {
  form.sets.push(newSet(form.sets.length + 1, form.sets.at(-1)?.weight_kg ?? 0))
}

async function save() {
  error.value = ''
  saved.value = false
  if (form.satisfaction === null) {
    error.value = '만족도를 골라 주세요.'
    return
  }
  if (form.pain_occurred && !form.pain_area) {
    error.value = '통증 부위를 골라 주세요.'
    return
  }
  // 완료한 세트가 없으면 출석으로 치지 않는다. 통증 때문에 못 한 운동은 그대로 저장할 수 있다
  if (!doneSets.value && !form.pain_occurred) {
    error.value = '끝낸 세트의 완료 칸에 체크해 주세요.'
    return
  }
  saving.value = true
  try {
    const response = await saveExerciseLog(props.sessionId, {
      ...form,
      pain_area: form.pain_occurred ? form.pain_area : null,
      planned_exercise_id: props.planned.id,
    })
    saved.value = true
    emit('saved', response.data)
  } catch (e) {
    error.value = errorMessage(e, '기록을 저장하지 못했습니다.')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <section class="log-card" :class="{ recorded: log?.completed_sets }">
    <div class="top">
      <div class="info">
        <div class="title">
          <span class="order" aria-hidden="true">{{ planned.order }}</span>
          <div class="name">
            <div class="name-row">
              <h2>{{ exerciseName(planned.exercise) }}</h2>
              <span class="badge" :class="badge.tone">{{ badge.text }}</span>
            </div>
            <p class="meta">{{ exerciseInfo(planned.exercise) }}</p>
            <p v-if="planned.replaced_from" class="replaced">{{ exerciseName(planned.replaced_from) }}에서 바꾼 운동이에요</p>
          </div>
        </div>
        <dl class="goal">
          <div>
            <dt>목표</dt>
            <dd>{{ goal }}<span v-if="planned.target_weight" class="weight">{{ planned.target_weight }}kg</span></dd>
          </div>
          <div>
            <dt>휴식</dt>
            <dd>{{ planned.rest_seconds }}초</dd>
          </div>
        </dl>
        <p v-if="planned.notes" class="tip">{{ planned.notes }}</p>
        <!-- 대체 운동 버튼과 통증 안내가 들어갈 자리 -->
        <div v-if="!readonly && $slots.actions" class="actions"><slot name="actions" /></div>
      </div>
      <ExerciseImageGallery class="photos" :exercise="planned.exercise" />
    </div>

    <form class="record" @submit.prevent="save">
      <fieldset :disabled="readonly || saving">
        <div class="sets-head">
          <h3>세트 기록</h3>
          <span class="count">{{ doneSets }} / {{ form.sets.length }}세트 완료</span>
        </div>
        <table class="sets">
          <thead>
            <tr><th>세트</th><th>중량</th><th>{{ planned.is_hold ? '시간' : '횟수' }}</th><th>완료</th></tr>
          </thead>
          <tbody>
            <tr v-for="(item, index) in form.sets" :key="item.set_number" :class="{ done: item.completed }">
              <td class="set-no">{{ item.set_number }}</td>
              <td>
                <span class="field">
                  <input
                    v-model.number="item.weight_kg" type="number" inputmode="decimal" min="0" max="1000" step="0.25" required
                    :aria-label="`${item.set_number}세트 중량`" @change="copyWeight(index)"
                  />
                  <span class="unit">kg</span>
                </span>
              </td>
              <td>
                <span class="field">
                  <input
                    v-model.number="item.reps" type="number" inputmode="numeric" min="0" max="1000" required
                    :aria-label="`${item.set_number}세트 ${planned.is_hold ? '시간' : '횟수'}`"
                  />
                  <span class="unit">{{ planned.is_hold ? '초' : '회' }}</span>
                </span>
              </td>
              <td><input v-model="item.completed" class="check" type="checkbox" :aria-label="`${item.set_number}세트 완료`" /></td>
            </tr>
          </tbody>
        </table>
        <div v-if="!readonly" class="set-actions">
          <button class="ghost" type="button" @click="addSet">+ 세트 추가</button>
          <button class="ghost" type="button" :disabled="form.sets.length < 2" @click="form.sets.pop()">마지막 세트 빼기</button>
        </div>

        <div class="ratings">
          <ScorePicker v-model="form.satisfaction" label="만족도" :min="0" :max="5" :labels="SATISFACTION" unit="점" placeholder="0~5점 중 골라 주세요" />
          <ScorePicker v-model="form.rpe" label="체감 강도(RPE)" :min="1" :max="10" :labels="RPE_LABELS" placeholder="1 아주 쉬움 ~ 10 한계" optional />
        </div>

        <PainField v-model:occurred="form.pain_occurred" v-model:area="form.pain_area">
          <p class="pain-note">이 운동은 바로 멈추고 다른 운동으로 바꿔 주세요. 통증이 계속되면 의료 전문가와 상담하세요.</p>
        </PainField>

        <label class="memo">
          <span>메모</span>
          <input v-model="form.note" maxlength="500" :placeholder="readonly ? '' : '자세나 컨디션을 적어 두면 다음에 도움이 돼요'" />
        </label>

        <div v-if="!readonly" class="foot">
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <p v-else-if="saved" class="ok" role="status">✓ 저장했어요</p>
          <button class="save" type="submit">{{ saving ? '저장 중...' : log ? '기록 고치기' : '이 종목 저장' }}</button>
        </div>
      </fieldset>
    </form>
  </section>
</template>

<style scoped>
.log-card {
  display: grid; gap: 20px; padding: 20px; background: #fff; border: 1px solid #c4cad4; border-radius: 16px;
  box-shadow: 0 1px 3px rgb(16 24 40 / 0.08); word-break: keep-all;
}
.log-card.recorded { border-color: #47cd89; }

/* 위: 운동 정보와 사진 */
/* 사진 칸 폭: 사진 아래 글씨가 왼쪽 대체 운동 버튼 높이쯤에서 끝나도록 맞췄다 */
.top { display: grid; grid-template-columns: minmax(0, 1fr) 526px; gap: 24px; align-items: start; }
/* 번호 옆에 이름과 기구·부위, 그 아래 목표·휴식·팁·대체 운동 버튼은 번호 칸의 가운데(23px)에서 시작한다 */
.info { display: grid; gap: 12px; min-width: 0; }
.info p { margin: 0; }
.title { display: grid; grid-template-columns: 46px minmax(0, 1fr); gap: 14px; align-items: start; }
.order {
  display: grid; place-items: center; width: 46px; height: 46px; border-radius: 12px;
  background: #eff6ff; color: #175cd3; font-size: 1.45rem; font-weight: 700; font-variant-numeric: tabular-nums;
}
.name { display: grid; gap: 3px; min-width: 0; }
.name-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; min-height: 46px; }
.name-row h2 { margin: 0; color: #101828; font-size: 1.5rem; line-height: 1.3; }
.badge { padding: 2px 10px; border: 1px solid transparent; border-radius: 999px; font-size: 0.8rem; font-weight: 600; white-space: nowrap; }
.badge.required { background: #f2f4f7; color: #344054; }
.badge.optional { background: #fff; border: 1px dashed #84adff; color: #175cd3; }
.badge.done { background: #ecfdf3; border-color: #abefc6; color: #067647; }
.badge.empty { background: #fffaeb; border-color: #fedf89; color: #b54708; }
.badge.added { background: #eff6ff; border-color: #b2ddff; color: #175cd3; }
.meta { color: #667085; font-size: 0.9rem; }
.replaced { color: #175cd3; font-size: 0.88rem; font-weight: 500; }
.goal { justify-self: start; display: grid; grid-template-columns: repeat(2, max-content); gap: 0; margin: 0 0 0 23px; background: #f9fafb; border: 1px solid #eaecf0; border-radius: 12px; }
.goal div { display: grid; gap: 2px; padding: 10px 16px; }
.goal div + div { border-left: 1px solid #eaecf0; }
.goal dt { color: #667085; font-size: 0.8rem; }
.goal dd { display: flex; align-items: center; gap: 6px; margin: 0; color: #101828; font-size: 1.05rem; font-weight: 700; }
.weight { padding: 1px 7px; background: #fff; border: 1px solid #e4e7ec; border-radius: 6px; color: #344054; font-size: 0.82rem; font-weight: 600; }
.info .tip { margin-left: 23px; padding-left: 10px; border-left: 3px solid #d0d5dd; color: #475467; font-size: 0.9rem; }
.actions { display: grid; justify-items: start; gap: 8px; margin-left: 23px; }

/* 아래: 기록 */
.record fieldset { display: grid; gap: 18px; margin: 0; padding: 18px 0 0; border: 0; border-top: 1px solid #eaecf0; min-width: 0; }
.sets-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }
.sets-head h3 { margin: 0; color: #101828; font-size: 1.02rem; }
.count { color: #667085; font-size: 0.88rem; font-variant-numeric: tabular-nums; }
.sets { width: 100%; border-collapse: separate; border-spacing: 0 4px; margin: -4px 0; }
.sets th { padding: 0 8px 2px; color: #667085; font-size: 0.82rem; font-weight: 500; text-align: center; }
.sets td { padding: 6px 8px; text-align: center; background: #f9fafb; }
.sets td:first-child { border-radius: 10px 0 0 10px; }
.sets td:last-child { border-radius: 0 10px 10px 0; }
.sets tr.done td { background: #eff6ff; }
.set-no { width: 48px; color: #344054; font-weight: 700; font-variant-numeric: tabular-nums; }
.field {
  display: inline-flex; align-items: center; width: 100%; max-width: 140px; height: 40px; box-sizing: border-box;
  background: #fff; border: 1px solid #d0d5dd; border-radius: 8px;
}
.field:focus-within { border-color: #84adff; box-shadow: 0 0 0 3px #d1e9ff; }
.field input {
  width: 0; flex: 1; min-width: 0; height: 100%; padding: 0 4px 0 12px; background: none; border: 0; border-radius: 8px;
  color: #101828; font: inherit; font-weight: 600; font-variant-numeric: tabular-nums; text-align: right; outline: none;
}
.unit { padding: 0 12px 0 4px; color: #667085; font-size: 0.85rem; }
fieldset:disabled .field { background: #f9fafb; border-color: #eaecf0; }
.check {
  width: 28px; height: 28px; margin: 0; vertical-align: middle; appearance: none; cursor: pointer;
  background: #fff center / 18px no-repeat; border: 1.5px solid #d0d5dd; border-radius: 8px;
}
.check:checked {
  background-color: #175cd3; border-color: #175cd3;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M3.5 8.5l3 3 6-7' fill='none' stroke='%23fff' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
}
.check:disabled { cursor: default; }
.check:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }
.set-actions { display: flex; gap: 8px; }
.ghost {
  height: 36px; padding: 0 14px; background: #fff; border: 1px solid #d0d5dd; border-radius: 8px;
  color: #344054; font: inherit; font-size: 0.9rem; font-weight: 600; cursor: pointer;
}
.ghost:hover:not(:disabled) { background: #f9fafb; }
.ghost:disabled { opacity: 0.5; cursor: default; }

/* 만족도와 체감 강도는 위아래로 나누고 사이에 선을 둔다 */
.ratings { display: grid; gap: 16px; padding: 16px; background: #fcfcfd; border: 1px solid #eaecf0; border-radius: 12px; }
.ratings > * + * { padding-top: 16px; border-top: 1px dashed #d0d5dd; }
.pain-note { margin: 0; color: #b42318; font-size: 0.88rem; line-height: 1.55; }
.memo { display: grid; gap: 6px; }
.memo span { color: #101828; font-weight: 600; }
.memo input {
  height: 44px; padding: 0 12px; box-sizing: border-box; background: #fff; border: 1px solid #d0d5dd; border-radius: 10px;
  color: #101828; font: inherit; outline: none;
}
.memo input:focus { border-color: #84adff; box-shadow: 0 0 0 3px #d1e9ff; }
.memo input::placeholder { color: #98a2b3; }
fieldset:disabled .memo input { background: #f9fafb; border-color: #eaecf0; }
.foot { display: flex; justify-content: flex-end; align-items: center; gap: 12px; }
.foot p { margin: 0 auto 0 0; font-size: 0.9rem; font-weight: 600; }
.error { color: #b42318; }
.ok { color: #067647; }
.save {
  min-width: 160px; height: 44px; padding: 0 20px; background: #175cd3; border: 1px solid #175cd3; border-radius: 10px;
  color: #fff; font: inherit; font-weight: 700; cursor: pointer;
}
.save:hover:not(:disabled) { background: #1849a9; }
.save:disabled { opacity: 0.6; cursor: default; }
.ghost:focus-visible, .save:focus-visible { outline: 2px solid #175cd3; outline-offset: 2px; }

@media (max-width: 920px) {
  .top { grid-template-columns: 1fr; gap: 16px; }
  .photos { width: 100%; max-width: 470px; }
}
@media (max-width: 480px) {
  .log-card { padding: 16px 14px; }
  .ratings { padding: 12px; }
  .sets td { padding: 6px 4px; }
  .set-no { width: 32px; }
  .field { height: 38px; }
  .field input { padding-left: 8px; }
  .unit { padding-right: 8px; }
  .foot { flex-wrap: wrap; }
  .save { width: 100%; }
}
</style>
