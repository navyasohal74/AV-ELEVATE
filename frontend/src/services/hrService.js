import { apiClient } from './apiClient'

export const hrService = {
  getOverview: () => apiClient.get('/hr/overview'),
  getEmployees: (params = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v && v !== 'all') qs.set(k, v)
    })
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return apiClient.get(`/hr/employees${suffix}`)
  },
  getEmployeeJourney: (employeeId) => apiClient.get(`/hr/employees/${employeeId}/journey`),
  getAnalytics: () => apiClient.get('/hr/analytics'),
  getHealthIndicators: () => apiClient.get('/hr/health-indicators'),
  getFeedbackSummary: () => apiClient.get('/hr/feedback-summary'),
  getOwners: () => apiClient.get('/hr/owners'),
  getInterventions: (status = 'all') => {
    const suffix = status && status !== 'all' ? `?status=${encodeURIComponent(status)}` : ''
    return apiClient.get(`/hr/interventions${suffix}`)
  },
  decideIntervention: (interventionId, payload) =>
    apiClient.post(`/hr/interventions/${interventionId}/decision`, payload),
}
