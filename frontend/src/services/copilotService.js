import { apiClient } from './apiClient'

export const copilotService = {
  getStatus: () => apiClient.get('/copilot/status'),
  getContext: (scope = null) => {
    const suffix = scope ? `?scope=${encodeURIComponent(scope)}` : ''
    return apiClient.get(`/copilot/context${suffix}`)
  },
  getConversation: (conversationId) => apiClient.get(`/copilot/conversations/${conversationId}`),
  ask: (question, { scope = null, conversationId = null } = {}) =>
    apiClient.post('/copilot/chat', {
      question,
      scope,
      conversation_id: conversationId,
    }),
  reindex: () => apiClient.post('/copilot/reindex', {}),
}
