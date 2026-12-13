import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1'

export function getStoredToken() {
  return localStorage.getItem('medipredict_token') || sessionStorage.getItem('medipredict_token')
}

export function getStoredUser() {
  const raw = localStorage.getItem('medipredict_user') || sessionStorage.getItem('medipredict_user')
  return raw ? JSON.parse(raw) : null
}

export function clearStoredAuth() {
  localStorage.removeItem('medipredict_token')
  localStorage.removeItem('medipredict_user')
  sessionStorage.removeItem('medipredict_token')
  sessionStorage.removeItem('medipredict_user')
}

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const token = getStoredToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const requestUrl = error.config?.url || ''
    const isPublicAuthRequest =
      requestUrl.includes('/auth/login') ||
      requestUrl.includes('/auth/register') ||
      requestUrl.includes('/auth/verify-otp') ||
      requestUrl.includes('/auth/resend-otp') ||
      requestUrl.includes('/auth/forgot-password') ||
      requestUrl.includes('/auth/reset-password')
    const hadAuthHeader = Boolean(error.config?.headers?.Authorization || getStoredToken())

    if (status === 401 && !isPublicAuthRequest && hadAuthHeader) {
      clearStoredAuth()
      window.dispatchEvent(new Event('medipredict:unauthorized'))
    }
    return Promise.reject(error)
  }
)

export function extractApiError(error, fallback = 'An unexpected error occurred. Please try again.') {
  if (!error) return fallback

  if (!error.response) {
    return 'Unable to reach the backend server. Please verify the API service is running.'
  }

  const { status, data } = error.response

  if (status === 502 || status === 504) {
    return 'Backend API service is unavailable. Please ensure the FastAPI server is running.'
  }

  if (status === 503) {
    return typeof data?.detail === 'string'
      ? data.detail
      : 'Service temporarily unavailable due to a database or server issue.'
  }

  if (typeof data?.detail === 'string' && data.detail.trim()) {
    return data.detail
  }

  if (data?.detail && typeof data.detail === 'object' && !Array.isArray(data.detail)) {
    if (typeof data.detail.message === 'string') return data.detail.message
  }

  if (Array.isArray(data?.detail) && data.detail.length > 0) {
    return data.detail
      .map((item) => {
        const field = Array.isArray(item?.loc) ? item.loc[item.loc.length - 1] : ''
        const msg = (item?.msg || '').replace(/^Value error,\s*/i, '')
        return field && field !== 'body' ? `${String(field).replace(/_/g, ' ')}: ${msg}` : msg
      })
      .filter(Boolean)
      .join(' • ')
  }

  if (status >= 500) {
    return 'Unexpected server error occurred. Please try again shortly.'
  }

  return fallback
}

export const authApi = {
  login: (data) => api.post('/auth/login', data),
  register: (data) => api.post('/auth/register', data),
  verifyOtp: (data) => api.post('/auth/verify-otp', data),
  resendOtp: (data) => api.post('/auth/resend-otp', data),
  forgotPassword: (data) => api.post('/auth/forgot-password', data),
  resetPassword: (data) => api.post('/auth/reset-password', data),
  logout: () => api.post('/auth/logout'),
  me: () => api.get('/auth/me'),
  changePassword: (data) => api.post('/auth/change-password', data),
}

export const patientApi = {
  getProfile: () => api.get('/patients/profile'),
  updateProfile: (data) => api.put('/patients/profile', data),
  getPatientProfile: (id) => api.get(`/patients/${id}/profile`),
  listDoctors: () => api.get('/patients/doctors'),
  listAuthorizations: () => api.get('/patients/authorizations'),
  upsertAuthorization: (data) => api.post('/patients/authorizations', data),
  getAuthorizedPatients: () => api.get('/patients/authorized-patients'),
  adminListUsers: () => api.get('/patients/admin/users'),
  adminToggleUserStatus: (id, isActive) =>
    api.patch(`/patients/admin/users/${id}/status`, null, { params: { is_active: isActive } }),
  adminUpdateUserRole: (id, role) => api.patch(`/patients/admin/users/${id}/role`, { role }),
  adminAuditLogs: (limit = 100) => api.get('/patients/admin/audit-logs', { params: { limit } }),
}

export const predictionApi = {
  predictDiabetes: (data) => api.post('/diabetes/predict', data),
  predictHeart: (data) => api.post('/heart-disease/predict', data),
  predictKidney: (data) => api.post('/kidney-disease/predict', data),
  predictComprehensive: (data) => api.post('/predictions/comprehensive', data),
  getHistory: (params) => api.get('/predictions/history', { params }),
  getById: (id) => api.get(`/predictions/${id}`),
  getDashboardStats: (params) => api.get('/predictions/dashboard/stats', { params }),
  getModelPerformance: () => api.get('/predictions/models/performance'),
}

export const reportApi = {
  downloadPdf: async (predictionId) => {
    const res = await api.get(`/reports/${predictionId}/pdf`, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `medipredict_report_${predictionId}.pdf`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },
}

export const assistantApi = {
  chat: (data) => api.post('/assistant/chat', data),
}

export default api
