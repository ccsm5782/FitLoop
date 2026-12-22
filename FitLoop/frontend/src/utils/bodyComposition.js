// 체성분 화면에서 같이 쓰는 항목 정의. 범위와 등급 값은 backend/bodymetrics/services.py와 같다.

// better: 늘어나면 좋은 항목은 'up', 줄어들면 좋은 항목은 'down', 목표마다 다른 항목은 null
export const METRICS = [
  { key: 'inbody_score', label: '인바디 점수', unit: '점', digits: 0, better: 'up' },
  { key: 'weight_kg', label: '체중', unit: 'kg', digits: 1, better: null },
  { key: 'skeletal_muscle_mass_kg', label: '골격근량', unit: 'kg', digits: 1, better: 'up' },
  { key: 'body_fat_mass_kg', label: '체지방량', unit: 'kg', digits: 1, better: 'down' },
  { key: 'body_fat_percentage', label: '체지방률', unit: '%', digits: 1, better: 'down' },
  { key: 'bmi', label: 'BMI', unit: '', digits: 1, better: null },
]

// angle: 오각형 그래프에서 놓는 방향(도). 몸통이 위, 왼팔이 왼쪽, 오른다리가 오른쪽 아래
export const SEGMENTS = [
  { key: 'trunk', label: '몸통', angle: -90 },
  { key: 'left_arm', label: '왼팔', angle: 198 },
  { key: 'right_arm', label: '오른팔', angle: -18 },
  { key: 'left_leg', label: '왼다리', angle: 126 },
  { key: 'right_leg', label: '오른다리', angle: 54 },
]

export const LEVELS = [
  { value: 'UNDER', label: '표준이하', step: 1 },
  { value: 'NORMAL', label: '표준', step: 2 },
  { value: 'OVER', label: '표준이상', step: 3 },
]
export const LEVEL_BY_VALUE = Object.fromEntries(LEVELS.map((level) => [level.value, level]))

export function shortDate(text) {
  const [, month, day] = text.split('-')
  return `${Number(month)}/${Number(day)}`
}

// 체성분은 소수 한 자리까지 늘 적는다 (25 → 25.0kg). 점수는 정수
export function formatValue(value, unit = '', digits = 1) {
  if (value === null || value === undefined) return '-'
  const options = { minimumFractionDigits: digits, maximumFractionDigits: digits }
  return `${Number(value).toLocaleString('ko-KR', options)}${unit}`
}

// ▲ 2점, ▼ 0.8kg처럼 화살표와 크기로 차이를 보여 준다. 차이가 없으면 '변화 없음'
export function formatChange(diff, unit = '', digits = 1) {
  if (diff === null || diff === undefined) return ''
  const rounded = Number(diff.toFixed(digits))
  if (rounded === 0) return '변화 없음'
  return `${rounded > 0 ? '▲' : '▼'} ${formatValue(Math.abs(rounded), unit, digits)}`
}
