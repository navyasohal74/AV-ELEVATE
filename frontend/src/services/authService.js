import { apiClient, clearStoredToken, setStoredToken } from './apiClient'

export const authService = {
  async login(email, password) {
    const data = await apiClient.post('/auth/login', { email, password })
    if (data?.access_token) {
      setStoredToken(data.access_token)
    }
    return data
  },
  me: () => apiClient.get('/auth/me'),
  async logout() {
    try {
      await apiClient.post('/auth/logout', {})
    } catch {
      // Clear local session regardless of network / token expiry status
    } finally {
      clearStoredToken()
    }
  },
}
