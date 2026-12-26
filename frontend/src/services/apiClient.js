const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const TOKEN_STORAGE_KEY = 'nexora_access_token'

export class ApiError extends Error {
  constructor(message, status, detail = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

export function getStoredToken() {
  try {
    return window.sessionStorage.getItem(TOKEN_STORAGE_KEY)
  } catch {
    return null
  }
}

export function setStoredToken(token) {
  try {
    if (token) {
      window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token)
    } else {
      window.sessionStorage.removeItem(TOKEN_STORAGE_KEY)
    }
  } catch {
    // Ignore storage restriction errors gracefully
  }
}

export function clearStoredToken() {
  setStoredToken(null)
}

function buildAuthHeaders(extra = {}) {
  const token = getStoredToken()
  return token ? { ...extra, Authorization: `Bearer ${token}` } : { ...extra }
}

function notifyUnauthorized(path, status) {
  if (status === 401 && !path.startsWith('/auth/login')) {
    clearStoredToken()
    window.dispatchEvent(new CustomEvent('nexora:unauthorized'))
  }
}

async function parseError(response) {
  let detail = null
  try {
    detail = await response.json()
  } catch {
    detail = await response.text()
  }
  const message =
    typeof detail === 'object' && detail?.detail
      ? detail.detail
      : `Request failed with status ${response.status}`
  return new ApiError(message, response.status, detail)
}

async function request(path, options = {}) {
  const url = `${API_BASE}${path}`
  const headers = buildAuthHeaders({
    'Content-Type': 'application/json',
    ...options.headers,
  })

  const response = await fetch(url, {
    ...options,
    headers,
  })

  if (!response.ok) {
    notifyUnauthorized(path, response.status)
    throw await parseError(response)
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
      headers: buildAuthHeaders(),
      body: formData,
    })
    if (!response.ok) {
      notifyUnauthorized(path, response.status)
      throw await parseError(response)
    }
    return response.json()
  },
  downloadBlob: async (path, fallbackFilename = 'document') => {
    const normalized = path.startsWith('/api/v1') ? path.slice('/api/v1'.length) : path
    const response = await fetch(`${API_BASE}${normalized}`, {
      method: 'GET',
      headers: buildAuthHeaders(),
    })
    if (!response.ok) {
      notifyUnauthorized(normalized, response.status)
      throw await parseError(response)
    }
    const blob = await response.blob()
    const blobUrl = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = blobUrl
    link.download = fallbackFilename
    document.body.appendChild(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000)
  },
  getApiBase: () => API_BASE,
  checkHealth: () => request('/health', { method: 'GET' }),
}
