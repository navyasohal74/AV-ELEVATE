import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { ROLES } from '../config/navigation'
import { apiClient, clearStoredToken, getStoredToken } from '../services/apiClient'
import { authService } from '../services/authService'

const RoleContext = createContext(null)

/**
 * Authenticated session context for AV Elevate (by AceVector).
 *
 * Identity, role, and scoped IDs come strictly from the verified FastAPI JWT
 * session (GET /api/v1/auth/me). Arbitrary frontend role switching and preview
 * user selectors have been removed in Phase 4.
 */
export function RoleProvider({ children }) {
  const [user, setUser] = useState(null)
  const [authLoading, setAuthLoading] = useState(true)
  const [apiStatus, setApiStatus] = useState({
    state: 'checking',
    service: null,
    database: null,
  })
  const [refreshTick, setRefreshTick] = useState(0)

  const triggerEmployeeRefresh = useCallback(() => {
    setRefreshTick((t) => t + 1)
  }, [])

  // Bootstrap API health + restore authenticated session if a token exists
  useEffect(() => {
    let cancelled = false

    async function bootstrap() {
      try {
        const health = await apiClient.checkHealth()
        if (!cancelled) {
          setApiStatus({
            state: 'connected',
            service: health?.status || 'ok',
            database: health?.database || 'sqlite',
          })
        }
      } catch {
        if (!cancelled) {
          setApiStatus({ state: 'offline', service: null, database: null })
        }
      }

      const token = getStoredToken()
      if (!token) {
        if (!cancelled) {
          setUser(null)
          setAuthLoading(false)
        }
        return
      }

      try {
        const me = await authService.me()
        if (!cancelled) {
          setUser(me)
        }
      } catch {
        clearStoredToken()
        if (!cancelled) {
          setUser(null)
        }
      } finally {
        if (!cancelled) {
          setAuthLoading(false)
        }
      }
    }

    bootstrap()
    return () => {
      cancelled = true
    }
  }, [])

  // Listen for centralised 401 expiry events from apiClient
  useEffect(() => {
    const handleUnauthorized = () => {
      clearStoredToken()
      setUser(null)
    }
    window.addEventListener('nexora:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('nexora:unauthorized', handleUnauthorized)
  }, [])

  const login = useCallback(async (email, password) => {
    const res = await authService.login(email, password)
    setUser(res.user)
    setRefreshTick((t) => t + 1)
    return res.user
  }, [])

  const logout = useCallback(async () => {
    await authService.logout()
    setUser(null)
  }, [])

  const activeRole = user?.role || 'employee'
  const roleMeta = ROLES[activeRole] || ROLES.employee

  // Backwards-compatible IDs strictly bound to the authenticated backend user
  const activeEmployeeId = user?.role === 'employee' ? user.id : null
  const activeManagerId =
    user?.role === 'manager' || (user?.role === 'hr' && user.managed_employees_count > 0)
      ? user.id
      : null

  return (
    <RoleContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        authLoading,
        login,
        logout,
        activeRole,
        roleMeta,
        apiStatus,
        activeEmployeeId,
        activeManagerId,
        refreshTick,
        triggerEmployeeRefresh,
      }}
    >
      {children}
    </RoleContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(RoleContext)
  if (!ctx) {
    throw new Error('useAuth must be used within a RoleProvider')
  }
  return ctx
}

export function useRole() {
  return useAuth()
}
