import { apiClient } from './apiClient'

export const hrManagementService = {
  getMeta: () => apiClient.get('/hr/management/meta'),
  listEmployees: (params = {}) => {
    const q = new URLSearchParams()
    if (params.search) q.set('search', params.search)
    if (params.department && params.department !== 'all') q.set('department', params.department)
    if (params.phase && params.phase !== 'all') q.set('phase', params.phase)
    if (params.account_status && params.account_status !== 'all') {
      q.set('account_status', params.account_status)
    }
    const qs = q.toString()
    return apiClient.get(`/hr/management/employees${qs ? `?${qs}` : ''}`)
  },
  createEmployee: (payload) => apiClient.post('/hr/management/employees', payload),
  getEmployee: (employeeId) => apiClient.get(`/hr/management/employees/${employeeId}`),
  updateEmployee: (employeeId, payload) =>
    apiClient.patch(`/hr/management/employees/${employeeId}`, payload),
  reissueInvite: (employeeId) =>
    apiClient.post(`/hr/management/employees/${employeeId}/activation-invite`, {}),
  getDeleteEligibility: (employeeId) =>
    apiClient.get(`/hr/management/employees/${employeeId}/delete-eligibility`),
  archiveEmployee: (employeeId, reason = '') =>
    apiClient.post(`/hr/management/employees/${employeeId}/archive`, { reason }),
  restoreEmployee: (employeeId) =>
    apiClient.post(`/hr/management/employees/${employeeId}/restore`, {}),
  permanentlyDeleteEmployee: (employeeId, confirmEmail) =>
    apiClient.delete(
      `/hr/management/employees/${employeeId}?confirm_email=${encodeURIComponent(confirmEmail)}`,
    ),
  verifyActivationToken: (token) =>
    apiClient.get(`/auth/activate/verify?token=${encodeURIComponent(token)}`),
  activateAccount: (payload) => apiClient.post('/auth/activate', payload),
  requestPasswordReset: (email) => apiClient.post('/auth/password-reset/request', { email }),
  verifyResetToken: (token) =>
    apiClient.get(`/auth/password-reset/verify?token=${encodeURIComponent(token)}`),
  confirmPasswordReset: (payload) => apiClient.post('/auth/password-reset/confirm', payload),
}
