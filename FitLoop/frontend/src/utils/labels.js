// 화면 표시용 한글 이름. 키는 백엔드가 주는 값 그대로 쓴다.
export const MUSCLES = {
  abdominals: '복근', abductors: '외전근', adductors: '내전근', biceps: '이두', calves: '종아리',
  chest: '가슴', forearms: '전완', glutes: '엉덩이', hamstrings: '햄스트링', lats: '광배',
  'lower back': '허리', 'middle back': '등 중앙', neck: '목', quadriceps: '대퇴사두',
  shoulders: '어깨', traps: '승모', triceps: '삼두',
}

export const EQUIPMENT = {
  'body only': '맨몸', barbell: '바벨', dumbbell: '덤벨', cable: '케이블', machine: '머신',
  kettlebells: '케틀벨', bands: '밴드', 'medicine ball': '메디신볼', 'exercise ball': '짐볼',
  'foam roll': '폼롤러', 'e-z curl bar': 'EZ바', other: '기타',
}

export const PAIN_AREAS = {
  NECK: '목', SHOULDER: '어깨', ELBOW: '팔꿈치', WRIST: '손목',
  LOWER_BACK: '허리', HIP: '고관절', KNEE: '무릎', ANKLE: '발목',
}

export const DAY_STATUS = { PLANNED: '예정', IN_PROGRESS: '진행 중', COMPLETED: '완료', SKIPPED: '건너뜀' }

export const SATISFACTION = ['매우 불만족', '불만족', '다소 불만족', '보통', '만족', '매우 만족']

export const exerciseName = (exercise) => exercise.name_ko || exercise.name_en

export const exerciseInfo = (exercise) =>
  [
    EQUIPMENT[exercise.equipment] ?? exercise.equipment,
    exercise.primary_muscles.map((muscle) => MUSCLES[muscle] ?? muscle).join(', '),
  ].filter(Boolean).join(' · ')

// "3세트 × 10~12회 · 20kg". 플랭크처럼 버티는 운동은 횟수 대신 초로 보여준다.
export function targetText(planned) {
  const { target_reps_min: min, target_reps_max: max, target_weight: weight } = planned
  const reps = `${min === max ? min : `${min}~${max}`}${planned.is_hold ? '초' : '회'}`
  return `${planned.target_sets}세트 × ${reps}${weight ? ` · ${weight}kg` : ''}`
}

// 날짜가 지났는데 하지 않은 운동은 "예정"이 아니라 "미완료"로 보여준다
export function dayStatus(day) {
  if (day.status !== 'PLANNED') return DAY_STATUS[day.status]
  const today = todayText()
  if (day.scheduled_date === today) return '오늘'
  return day.scheduled_date < today ? '미완료' : DAY_STATUS.PLANNED
}

// 백엔드 날짜 기준(KST)의 오늘. "2026-12-21"
export const todayText = () => new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Seoul' })

export const dateLabel = (text) =>
  new Date(`${text}T00:00:00`).toLocaleDateString('ko-KR', { month: 'long', day: 'numeric', weekday: 'short' })

// DRF 오류 형식({"detail": "..."} 또는 {"필드": ["..."]})에서 보여줄 문장을 꺼낸다
export function errorMessage(error, fallback) {
  const find = (value) => {
    if (typeof value === 'string') return value
    if (value && typeof value === 'object') {
      for (const item of Object.values(value)) {
        const text = find(item)
        if (text) return text
      }
    }
    return ''
  }
  const data = error.response?.data
  return (data && typeof data === 'object' && find(data)) || fallback
}
