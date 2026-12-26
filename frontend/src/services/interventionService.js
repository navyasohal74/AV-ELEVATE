import { apiClient } from './apiClient'

export const interventionService = {
  getEmployeeActions: () => apiClient.get('/interventions/employee'),
  getManagerQueue: () => apiClient.get('/interventions/manager'),
  getHrSummary: (status = 'all') => {
    const suffix = status && status !== 'all' ? `?status=${encodeURIComponent(status)}` : ''
    return apiClient.get(`/interventions/hr/summary${suffix}`)
  },
  proposeFromNudge: (nudgeId, useGemini = true) =>
    apiClient.post('/interventions/propose', { nudge_id: nudgeId, use_gemini: useGemini }),
  decide: (interventionId, action, { note = null, ownerUserId = null } = {}) =>
    apiClient.post(`/interventions/${interventionId}/decision`, {
      action,
      note,
      owner_user_id: ownerUserId ? Number(ownerUserId) : undefined,
    }),
  getAuditHistory: (interventionId) => apiClient.get(`/interventions/${interventionId}/audit`),
  getHrMemory: () => apiClient.get('/memory/hr'),
  refreshHrMemory: (useGemini = false) =>
    apiClient.post('/memory/hr/refresh', { use_gemini: useGemini }),
  getManagerMemory: () => apiClient.get('/memory/manager'),
}
