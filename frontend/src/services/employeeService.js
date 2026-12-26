import { apiClient } from './apiClient'

export const employeeService = {
  getDirectory: () => apiClient.get('/employee/directory'),
  getProfile: (employeeId) => apiClient.get(`/employee/${employeeId}/profile`),
  getOverview: (employeeId) => apiClient.get(`/employee/${employeeId}/overview`),
  getPhases: (employeeId) => apiClient.get(`/employee/${employeeId}/phases`),
  getTasks: (employeeId, params = {}) => {
    const qs = new URLSearchParams()
    if (params.phase) qs.set('phase', params.phase)
    if (params.status) qs.set('status', params.status)
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return apiClient.get(`/employee/${employeeId}/tasks${suffix}`)
  },
  updateTaskStatus: (employeeId, taskId, status) =>
    apiClient.patch(`/employee/${employeeId}/tasks/${taskId}`, { status }),
  getMilestones: (employeeId) => apiClient.get(`/employee/${employeeId}/milestones`),
  getDocuments: (employeeId) => apiClient.get(`/employee/${employeeId}/documents`),
  uploadDocument: (employeeId, documentId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    return apiClient.upload(`/employee/${employeeId}/documents/${documentId}/upload`, formData)
  },
  getResources: (employeeId, params = {}) => {
    const qs = new URLSearchParams()
    if (params.search) qs.set('search', params.search)
    if (params.category && params.category !== 'all') qs.set('category', params.category)
    if (params.status && params.status !== 'all') qs.set('status', params.status)
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return apiClient.get(`/employee/${employeeId}/resources${suffix}`)
  },
  openResource: (employeeId, resourceId) =>
    apiClient.post(`/employee/${employeeId}/resources/${resourceId}/open`, {}),
  completeResource: (employeeId, resourceId, selectedOptionIndex = null) =>
    apiClient.post(`/employee/${employeeId}/resources/${resourceId}/complete`, {
      selected_option_index: selectedOptionIndex,
    }),
  getPeople: (employeeId) => apiClient.get(`/employee/${employeeId}/people`),
  requestIntroduction: (employeeId, payload) =>
    apiClient.post(`/employee/${employeeId}/people/introductions`, payload),
  getFeedbackForms: (employeeId) => apiClient.get(`/employee/${employeeId}/feedback/forms`),
  submitFeedback: (employeeId, payload) =>
    apiClient.post(`/employee/${employeeId}/feedback`, payload),
  getSurveys: (employeeId) => apiClient.get(`/employee/${employeeId}/surveys`),
  submitSurvey: (employeeId, surveyStage, payload) =>
    apiClient.post(`/employee/${employeeId}/surveys/${surveyStage}`, payload),
  getDevelopment: (employeeId) => apiClient.get(`/employee/${employeeId}/development`),
  createGoal: (employeeId, payload) =>
    apiClient.post(`/employee/${employeeId}/development/goals`, payload),
  updateGoal: (employeeId, goalId, payload) =>
    apiClient.patch(`/employee/${employeeId}/development/goals/${goalId}`, payload),
  getCopilotContext: (employeeId) => apiClient.get(`/employee/${employeeId}/copilot/context`),
}
