import axios from 'axios'

const rawApiUrl = (import.meta.env.VITE_API_BASE_URL || '')
  .trim()
  .replace(/\/+$/, '')
const apiBaseUrl = rawApiUrl
  ? rawApiUrl.endsWith('/api')
    ? rawApiUrl
    : `${rawApiUrl}/api`
  : '/api'

const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 65000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

let csrfToken = null
let csrfFetchPromise = null
const inflightGetRequests = new Map()

function deduplicatedGet(url, config = undefined) {
  const key = config?.params ? `${url}?${JSON.stringify(config.params)}` : url
  if (inflightGetRequests.has(key)) {
    return inflightGetRequests.get(key)
  }
  const promise = apiClient
    .get(url, config)
    .then((response) => response.data)
    .finally(() => {
      inflightGetRequests.delete(key)
    })
  inflightGetRequests.set(key, promise)
  return promise
}

const MUTATING_METHODS = new Set(['post', 'put', 'patch', 'delete'])
const CSRF_EXEMPT_ENDPOINTS = new Set(['/auth/login', '/auth/signup'])

export async function ensureCsrfToken(forceRefresh = false) {
  if (!forceRefresh && csrfToken) {
    return csrfToken
  }
  if (!forceRefresh && csrfFetchPromise) {
    return csrfFetchPromise
  }
  csrfFetchPromise = apiClient
    .get('/auth/csrf')
    .then((res) => {
      csrfToken = res.data?.csrf_token || null
      return csrfToken
    })
    .finally(() => {
      csrfFetchPromise = null
    })
  return csrfFetchPromise
}

export function clearCsrfToken() {
  csrfToken = null
}

apiClient.interceptors.request.use(async (config) => {
  if (typeof FormData !== 'undefined' && config.data instanceof FormData && config.headers) {
    delete config.headers['Content-Type']
  }
  const method = (config.method || 'get').toLowerCase()
  const url = config.url || ''
  if (MUTATING_METHODS.has(method) && !CSRF_EXEMPT_ENDPOINTS.has(url)) {
    const token = await ensureCsrfToken()
    if (token) {
      config.headers = config.headers || {}
      config.headers['X-CSRF-Token'] = token
    }
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => {
    const url = response.config?.url || ''
    if ((url === '/auth/login' || url === '/auth/signup') && response.data?.csrf_token) {
      csrfToken = response.data.csrf_token
    } else if (url === '/auth/logout' || url === '/auth/account') {
      csrfToken = null
    }
    return response
  },
  async (error) => {
    const originalRequest = error.config
    if (
      error.response?.status === 403 &&
      error.response?.data?.error === 'CSRF validation failed' &&
      originalRequest &&
      !originalRequest._csrfRetried
    ) {
      originalRequest._csrfRetried = true
      csrfToken = null
      try {
        const freshToken = await ensureCsrfToken(true)
        if (freshToken) {
          originalRequest.headers = originalRequest.headers || {}
          originalRequest.headers['X-CSRF-Token'] = freshToken
          return apiClient(originalRequest)
        }
      } catch {
        // Fall through to reject with original error
      }
    }
    return Promise.reject(error)
  }
)

export function formatApiError(error) {
  if (error.code === 'ECONNABORTED') {
    return {
      title: 'Request Timed Out',
      message:
        'The analysis request took too long to complete. Please try again with a shorter request or wait a moment.',
      details: [],
    }
  }

  if (!error.response) {
    return {
      title: 'Backend Unavailable',
      message:
        'Could not reach the BriefReady analysis server. Make sure the Flask backend is running on port 5001.',
      details: [],
    }
  }

  const { status, data } = error.response
  const message =
    data?.message ||
    (status === 503
      ? 'Gemini AI is not configured on the backend server.'
      : 'An unexpected error occurred during analysis.')

  return {
    title: data?.error || `Request Failed (${status})`,
    message,
    details: Array.isArray(data?.details) ? data.details : [],
  }
}

export async function checkHealth() {
  return deduplicatedGet('/health')
}

export async function testGeminiConnection() {
  const response = await apiClient.post('/health/gemini')
  return response.data
}

export async function updateUserProfile({ fullName, email }) {
  const response = await apiClient.patch('/auth/profile', {
    full_name: fullName,
    email,
  })
  return response.data
}

export async function changeUserPassword({ currentPassword, newPassword }) {
  const response = await apiClient.post('/auth/password', {
    current_password: currentPassword,
    new_password: newPassword,
  })
  return response.data
}

export async function deleteUserAccount({ password }) {
  const response = await apiClient.delete('/auth/account', {
    data: { password },
  })
  return response.data
}

export async function analyzeClientRequest(requestText, analysisType = 'standard') {
  const response = await apiClient.post('/analyze', {
    request_text: requestText,
    analysis_type: analysisType,
  })
  return response.data
}

export async function fetchCurrentUser() {
  return deduplicatedGet('/auth/me')
}

export async function fetchDemoAccount() {
  return deduplicatedGet('/auth/demo')
}

export async function signupUser({ fullName, email, password, acceptTerms }) {
  const response = await apiClient.post('/auth/signup', {
    full_name: fullName,
    email,
    password,
    accept_terms: acceptTerms,
  })
  return response.data
}

export async function loginUser({ email, password, rememberMe }) {
  const response = await apiClient.post('/auth/login', {
    email,
    password,
    remember_me: rememberMe,
  })
  return response.data
}

export async function logoutUser() {
  const response = await apiClient.post('/auth/logout')
  return response.data
}

export async function fetchAnalyses({ limit = 50, offset = 0 } = {}) {
  return deduplicatedGet('/analyses', {
    params: { limit, offset },
  })
}

export async function createAnalysisRecord(payload) {
  const response = await apiClient.post('/analyses', payload)
  return response.data
}

export async function updateAnalysisRecord(analysisId, payload) {
  const response = await apiClient.patch(`/analyses/${encodeURIComponent(analysisId)}`, payload)
  return response.data
}

export async function deleteAnalysisRecord(analysisId) {
  const response = await apiClient.delete(`/analyses/${encodeURIComponent(analysisId)}`)
  return response.data
}

export async function deleteAllAnalysisRecords() {
  const response = await apiClient.delete('/analyses')
  return response.data
}

export async function extractDocumentText(file) {
  const formData = new FormData()
  formData.append('file', file)
  const response = await apiClient.post('/documents/extract', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  return response.data
}

export async function exportProjectBrief(analysisId, { format = 'pdf', clientName = '' } = {}) {
  try {
    const response = await apiClient.post(
      `/analyses/${encodeURIComponent(analysisId)}/export`,
      {
        format,
        client_name: clientName || undefined,
      },
      {
        responseType: 'blob',
      }
    )
    const disposition = response.headers?.['content-disposition'] || ''
    const match = disposition.match(/filename="?([^";]+)"?/i)
    const filename = match?.[1] || `project-brief.${format}`
    return {
      blob: response.data,
      filename,
    }
  } catch (err) {
    if (typeof Blob !== 'undefined' && err?.response?.data instanceof Blob) {
      try {
        const text = await err.response.data.text()
        err.response.data = JSON.parse(text)
      } catch {
        // Leave original response data if not JSON
      }
    }
    throw err
  }
}
