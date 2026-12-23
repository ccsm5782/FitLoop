import http from './http'

// period: '7d' | '30d' | '90d'
export function getDashboardSummary(period = '30d') {
  return http.get('/dashboard/summary/', { params: { period } })
}

// month: 'YYYY-MM' (없으면 이번 달). 운동하기로 한 날과 운동을 완료한 날만 온다
export function getDashboardCalendar(month) {
  return http.get('/dashboard/calendar/', { params: month ? { month } : {} })
}
