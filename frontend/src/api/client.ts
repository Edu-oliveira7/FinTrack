import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api'

let accessToken: string | null = null
let refreshInFlight: Promise<string | null> | null = null
let csrfToken: string | null = null

export const authStorage = {
  getAccess: () => accessToken,
  setAccess: (token: string) => {
    accessToken = token
  },
  clear: () => {
    accessToken = null
    csrfToken = null
  },
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  withCredentials: true,
})

api.interceptors.request.use((config) => {
  const token = authStorage.getAccess()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export async function refreshAccessToken() {
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      csrfToken = (await api.get<{ csrfToken: string }>('/auth/csrf/')).data.csrfToken
      const response = await api.post<{ access: string }>('/auth/refresh/', undefined, {
        headers: { 'X-CSRFToken': csrfToken },
      })
      if (response.status === 204) return null
      authStorage.setAccess(response.data.access)
      return response.data.access
    })().finally(() => {
      refreshInFlight = null
    })
  }
  return refreshInFlight
}

export async function fetchCsrfToken() {
  csrfToken = (await api.get<{ csrfToken: string }>('/auth/csrf/')).data.csrfToken
  return csrfToken
}

type RetriableRequest = InternalAxiosRequestConfig & { _retried?: boolean }

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const request = error.config as RetriableRequest | undefined
    const authEndpoint = /\/auth\/(csrf|login|register|refresh|logout)\//
    if (
      error.response?.status !== 401 ||
      !request ||
      request._retried ||
      authEndpoint.test(request.url ?? '')
    ) {
      return Promise.reject(error)
    }

    request._retried = true
    try {
      const token = await refreshAccessToken()
      if (!token) throw new Error('No refresh session is available.')
      request.headers.Authorization = `Bearer ${token}`
      return api(request)
    } catch {
      authStorage.clear()
      window.dispatchEvent(new Event('fintrack:auth-expired'))
      return Promise.reject(error)
    }
  },
)
