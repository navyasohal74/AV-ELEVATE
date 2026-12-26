import { apiClient } from './apiClient'

export const managerService = {
  getDirectory: () => apiClient.get('/manager/directory'),
  getBuddyCandidates: () => apiClient.get('/manager/buddy-candidates'),
  getOverview: (managerId) => apiClient.get(`/manager/${managerId}/overview`),
  getEmployees: (managerId) => apiClient.get(`/manager/${managerId}/employees`),
  getEmployeeDetail: (managerId, employeeId) =>
    apiClient.get(`/manager/${managerId}/employees/${employeeId}`),
  updateTaskStatus: (managerId, employeeId, taskId, status) =>
    apiClient.patch(`/manager/${managerId}/employees/${employeeId}/tasks/${taskId}`, { status }),
  createGoal: (managerId, employeeId, payload) =>
    apiClient.post(`/manager/${managerId}/employees/${employeeId}/goals`, payload),
  updateGoal: (managerId, employeeId, goalId, payload) =>
    apiClient.patch(`/manager/${managerId}/employees/${employeeId}/goals/${goalId}`, payload),
  assignBuddy: (managerId, employeeId, buddyId) =>
    apiClient.patch(`/manager/${managerId}/employees/${employeeId}/buddy`, { buddy_id: buddyId }),
  addShadowing: (managerId, employeeId, payload) =>
    apiClient.post(`/manager/${managerId}/employees/${employeeId}/shadowing`, payload),
  updateShadowing: (managerId, employeeId, sessionId, payload) =>
    apiClient.patch(`/manager/${managerId}/employees/${employeeId}/shadowing/${sessionId}`, payload),
  addObservation: (managerId, employeeId, payload) =>
    apiClient.post(`/manager/${managerId}/employees/${employeeId}/feedback`, payload),
  updateNudgeStatus: (managerId, nudgeId, status) =>
    apiClient.patch(`/manager/${managerId}/nudges/${nudgeId}`, { status }),
  decideIntervention: (managerId, interventionId, payload) =>
    apiClient.post(`/manager/${managerId}/interventions/${interventionId}/decision`, payload),
}
