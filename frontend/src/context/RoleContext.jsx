import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { ROLES } from '../config/navigation'
import { apiClient } from '../services/apiClient'
import { employeeService } from '../services/employeeService'
import { managerService } from '../services/managerService'

const RoleContext = createContext(null)

/**
 * Provides active workspace role (employee | manager | hr), live FastAPI health,
 * and preview selectors for Phase 2/3 (replaced by JWT auth & RBAC in Phase 4).
 */
export function RoleProvider({ children }) {
  const [activeRole, setActiveRole] = useState('employee')
  const [employees, setEmployees] = useState([])
  const [managers, setManagers] = useState([])
  const [activeEmployeeId, setActiveEmployeeIdState] = useState(() => {
    const saved = window.localStorage.getItem('nexora_active_employee_id')
    return saved ? Number(saved) : null
  })
  const [activeManagerId, setActiveManagerIdState] = useState(() => {
    const saved = window.localStorage.getItem('nexora_active_manager_id')
    return saved ? Number(saved) : null
  })
  const [apiStatus, setApiStatus] = useState({
    state: 'checking',
    service: null,
    database: null,
  })
  const [refreshTick, setRefreshTick] = useState(0)

  const setActiveEmployeeId = useCallback((id) => {
    setActiveEmployeeIdState(id)
    if (id != null) {
      window.localStorage.setItem('nexora_active_employee_id', String(id))
    }
  }, [])

  const setActiveManagerId = useCallback((id) => {
    setActiveManagerIdState(id)
    if (id != null) {
      window.localStorage.setItem('nexora_active_manager_id', String(id))
    }
  }, [])

  const triggerEmployeeRefresh = useCallback(() => {
    setRefreshTick((t) => t + 1)
  }, [])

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
        const [empDir, mgrDir] = await Promise.all([
          employeeService.getDirectory(),
          managerService.getDirectory(),
        ])
        if (!cancelled && Array.isArray(empDir)) {
          setEmployees(empDir)
          setActiveEmployeeIdState((prev) => {
            if (prev && empDir.some((e) => e.id === prev)) return prev
            const fallback = empDir[0]?.id ?? null
            if (fallback != null) {
              window.localStorage.setItem('nexora_active_employee_id', String(fallback))
            }
            return fallback
          })
        }
        if (!cancelled && Array.isArray(mgrDir)) {
          setManagers(mgrDir)
          setActiveManagerIdState((prev) => {
            if (prev && mgrDir.some((m) => m.id === prev)) return prev
            const fallback = mgrDir[0]?.id ?? null
            if (fallback != null) {
              window.localStorage.setItem('nexora_active_manager_id', String(fallback))
            }
            return fallback
          })
        }
      } catch {
        if (!cancelled) {
          setApiStatus({
            state: 'offline',
            service: null,
            database: null,
          })
        }
      }
    }

    bootstrap()
    return () => {
      cancelled = true
    }
  }, [refreshTick])

  const roleMeta = ROLES[activeRole] || ROLES.employee
  const activeEmployee = employees.find((e) => e.id === activeEmployeeId) || null
  const activeManager = managers.find((m) => m.id === activeManagerId) || null

  return (
    <RoleContext.Provider
      value={{
        activeRole,
        setActiveRole,
        roleMeta,
        apiStatus,
        employees,
        activeEmployeeId,
        activeEmployee,
        setActiveEmployeeId,
        managers,
        activeManagerId,
        activeManager,
        setActiveManagerId,
        refreshTick,
        triggerEmployeeRefresh,
      }}
    >
      {children}
    </RoleContext.Provider>
  )
}

export function useRole() {
  const ctx = useContext(RoleContext)
  if (!ctx) {
    throw new Error('useRole must be used within a RoleProvider')
  }
  return ctx
}
