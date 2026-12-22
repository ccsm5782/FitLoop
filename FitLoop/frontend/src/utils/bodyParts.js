// 프로필 선택지와 운동 목록 필터에서 쓰는 부위·기구 목록. 한글 이름은 labels.js를 그대로 쓴다.
import { EQUIPMENT, MUSCLES, PAIN_AREAS } from '@/utils/labels'

// 상체 앞 → 등 → 팔 → 코어 → 하체 순서
const MUSCLE_ORDER = [
  'chest', 'shoulders', 'lats', 'middle back', 'traps', 'biceps', 'triceps', 'forearms',
  'abdominals', 'lower back', 'glutes', 'quadriceps', 'hamstrings', 'calves', 'adductors', 'abductors', 'neck',
]

export const MUSCLE_OPTIONS = MUSCLE_ORDER.map((value) => ({ value, label: MUSCLES[value] }))
export const PAIN_AREA_OPTIONS = Object.entries(PAIN_AREAS).map(([value, label]) => ({ value, label }))
export const EQUIPMENT_OPTIONS = Object.entries(EQUIPMENT).map(([value, label]) => ({ value, label }))

const PAIN_CODE_BY_KO = Object.fromEntries(Object.entries(PAIN_AREAS).map(([code, label]) => [label, code]))

// 예전에 쉼표로 적은 값('Lower_Back', '무릎')도 선택지 값으로 맞추고, 모르는 값은 버린다
export function toMuscleValues(values = []) {
  const normalized = values.map((value) => String(value).trim().toLowerCase().replace(/_/g, ' '))
  return [...new Set(normalized)].filter((value) => value in MUSCLES)
}

export function toPainAreaValues(values = []) {
  const normalized = values.map((value) => {
    const text = String(value).trim()
    return PAIN_CODE_BY_KO[text] ?? text.toUpperCase().replace(/ /g, '_')
  })
  return [...new Set(normalized)].filter((value) => value in PAIN_AREAS)
}
