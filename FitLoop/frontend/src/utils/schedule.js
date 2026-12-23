// 운동 날짜 옮기기 규칙 (김유민). 서버가 같은 조건을 다시 확인하고, 화면은 할 수 있는 때만 버튼을 보여 준다.

// 놓친 운동을 늦게 하거나 다음 운동을 당겨서 할 수 있는 범위. workouts/services.py의 MAX_SHIFT_DAYS와 같다
export const MAX_SHIFT_DAYS = 2

const DAY_MS = 86400000

// "2026-12-21"끼리 며칠 차이인지
export const daysBetween = (from, to) => Math.round((Date.parse(to) - Date.parse(from)) / DAY_MS)

export const addDays = (text, days) => new Date(Date.parse(text) + days * DAY_MS).toISOString().slice(0, 10)
