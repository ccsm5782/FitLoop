import http from './http'

// period: '7d' | '30d' | '90d'
export function getDashboardSummary(period = '30d') {
  return http.get('/dashboard/summary/', { params: { period } })
}
