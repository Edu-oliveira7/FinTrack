import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { api, authStorage, fetchCsrfToken, refreshAccessToken } from '../api/client'

export type Account = {
  username: string
  balance: string
  created_at: string
}

type AuthContextValue = {
  account: Account | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  register: (username: string, email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshAccount: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [account, setAccount] = useState<Account | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshAccount = useCallback(async () => {
    const response = await api.get<Account>('/auth/me/')
    setAccount(response.data)
  }, [])

  const logout = useCallback(async () => {
    try {
      const csrfToken = await fetchCsrfToken()
      await api.post('/auth/logout/', undefined, {
        headers: { 'X-CSRFToken': csrfToken },
      })
    } finally {
      authStorage.clear()
      setAccount(null)
    }
  }, [])

  useEffect(() => {
    const handleExpired = () => setAccount(null)
    window.addEventListener('fintrack:auth-expired', handleExpired)
    refreshAccessToken()
      .then((token) => (token ? refreshAccount() : undefined))
      .catch(() => {
        authStorage.clear()
        setAccount(null)
      })
      .finally(() => setLoading(false))
    return () => window.removeEventListener('fintrack:auth-expired', handleExpired)
  }, [refreshAccount])

  const login = useCallback(
    async (username: string, password: string) => {
      const csrfToken = await fetchCsrfToken()
      const response = await api.post<{ access: string }>(
        '/auth/login/',
        { username, password },
        { headers: { 'X-CSRFToken': csrfToken } },
      )
      authStorage.setAccess(response.data.access)
      await refreshAccount()
    },
    [refreshAccount],
  )

  const register = useCallback(
    async (username: string, email: string, password: string) => {
      await api.post('/auth/register/', { username, email, password })
      await login(username, password)
    },
    [login],
  )

  const value = useMemo(
    () => ({ account, loading, login, register, logout, refreshAccount }),
    [account, loading, login, register, logout, refreshAccount],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth deve ser usado dentro de AuthProvider.')
  return context
}
