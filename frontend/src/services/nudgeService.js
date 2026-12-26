import { apiClient } from './apiClient'

export const nudgeService = {
  getRules: () => apiClient.get('/nudges/rules'),
  getEmployeeNotifications: () => apiClient.get('/nudges/employee'),
  actEmployee: (nudgeId, status, note = null) =>
    apiClient.post(`/nudges/employee/${nudgeId}/action`, { status, note }),
  getManagerNudges: () => apiClient.get('/nudges/manager'),
  actManager: (nudgeId, status, note = null) =>
    apiClient.post(`/nudges/manager/${nudgeId}/action`, { status, note }),
  getHrSummary: () => apiClient.get('/nudges/hr/summary'),
  actHr: (nudgeId, status, note = null) =>
    apiClient.post(`/nudges/hr/${nudgeId}/action`, { status, note }),
  evaluateNow: () => apiClient.post('/nudges/hr/evaluate', {}),
  controlScheduler: (action) => apiClient.post('/nudges/hr/scheduler', { action }),
  getAuditHistory: (nudgeId) => apiClient.get(`/nudges/${nudgeId}/audit`),
}
