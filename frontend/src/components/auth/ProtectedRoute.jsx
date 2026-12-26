import { Navigate, useNavigate } from 'react-router-dom'
import { ShieldAlert } from 'lucide-react'
import { useAuth } from '../../context/RoleContext'
import { ROLES } from '../../config/navigation'
import { Button } from '../ui/Button'
import { Skeleton } from '../ui/Skeleton'

export function ProtectedRoute({ allowedRoles, allowManagingHr = false, children }) {
  const { user, isAuthenticated, authLoading } = useAuth()
  const navigate = useNavigate()

  if (authLoading) {
    return (
      <div className="min-h-screen bg-[#F8FAFC] flex items-center justify-center p-8">
        <div className="w-full max-w-md space-y-3">
          <Skeleton className="h-8 w-48 mx-auto" />
          <Skeleton className="h-24 w-full rounded-xl" />
        </div>
      </div>
    )
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />
  }

  const hasRole = allowedRoles.includes(user.role)
  const isManagingHr = allowManagingHr && user.role === 'hr' && user.managed_employees_count > 0

  if (!hasRole && !isManagingHr) {
    const home = ROLES[user.role]?.defaultPath || '/employee'
    return (
      <div className="flex min-h-[60vh] flex-col items-center justify-center text-center px-6">
        <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-rose-200 bg-rose-50 text-rose-600">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <h1 className="font-display text-xl font-bold text-[#0F172A]">Access Restricted</h1>
        <p className="mt-1.5 max-w-md text-xs text-slate-500 leading-relaxed">
          Your account ({user.email} · {user.role.toUpperCase()}) does not have permission to view
          this section. All permissions are enforced server-side.
        </p>
        <div className="mt-5">
          <Button variant="primary" onClick={() => navigate(home, { replace: true })}>
            Go to My Dashboard
          </Button>
        </div>
      </div>
    )
  }

  return children
}
