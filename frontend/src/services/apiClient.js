const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export class ApiError extends Error {
  constructor(message, status, detail = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

async function request(path, options = {}) {
  const url = `${API_BASE}${path}`
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  }

  const response = await fetch(url, {
    ...options,
    headers,
  })

  if (!response.ok) {
    let detail = null
    try {
      detail = await response.json()
    } catch {
      detail = await response.text()
    }
    throw new ApiError(
      detail?.detail || `Request failed with status ${response.status}`,
      response.status,
      detail,
    )
  }

  if (response.status === 204) return null
  return response.json()
}

export const apiClient = {
  get: (path, options) => request(path, { ...options, method: 'GET' }),
  post: (path, body, options) =>
    request(path, { ...options, method: 'POST', body: JSON.stringify(body) }),
  patch: (path, body, options) =>
    request(path, { ...options, method: 'PATCH', body: JSON.stringify(body) }),
  delete: (path, options) => request(path, { ...options, method: 'DELETE' }),
  upload: async (path, formData) => {
    const response = await fetch(`${API_BASE}${path}`, {
      method: 'POST',
      body: formData,
    })
    if (!response.ok) {
      let detail = null
      try {
        detail = await response.json()
      } catch {
        detail = await response.text()
      }
      throw new ApiError(
        detail?.detail || `Upload failed with status ${response.status}`,
        response.status,
        detail,
      )
    }
    return response.json()
  },
  getApiBase: () => API_BASE,
  checkHealth: () => request('/health', { method: 'GET' }),
}
