import { Menu, Sparkles, ShieldCheck, LogOut } from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/RoleContext'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'

const ROUTE_LABELS = {
  '/employee': 'New Joiner Dashboard',
  '/manager': 'Hiring Manager Dashboard',
  '/hr': 'HR Intelligence Dashboard',
}

export function TopBar({ onMenuClick }) {
  const { user, roleMeta, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const sectionPrefix = location.pathname.startsWith('/hr')
    ? '/hr'
    : location.pathname.startsWith('/manager')
      ? '/manager'
      : '/employee'

  const rootTitle = ROUTE_LABELS[sectionPrefix] || roleMeta.label
  const segments = location.pathname.split('/').filter(Boolean)
  const subPage =
    segments.length > 1
      ? segments[1].charAt(0).toUpperCase() + segments[1].slice(1)
      : 'Overview'

  const copilotPath = `${sectionPrefix}/copilot`

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white/95 backdrop-blur-sm px-4 sm:px-6 lg:px-8">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onMenuClick}
          className="lg:hidden rounded-lg p-2 text-slate-600 hover:bg-slate-100 cursor-pointer"
          aria-label="Open navigation"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="min-w-0">
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span className="hidden sm:inline truncate">{rootTitle}</span>
            <span className="hidden sm:inline">/</span>
            <span className="font-medium text-[#0F172A] truncate">{subPage}</span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2.5 shrink-0">
        <Badge variant="teal" className="hidden sm:inline-flex">
          <ShieldCheck className="h-3 w-3" />
          JWT · RBAC Enforced
        </Badge>

        <Button
          variant="subtleViolet"
          size="sm"
          onClick={() => navigate(copilotPath)}
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">AI Copilot</span>
        </Button>

        {user && (
          <div className="hidden md:flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5">
            <div className="flex h-6 w-6 items-center justify-center rounded-full bg-[#0F172A] text-[10px] font-semibold text-white">
              {user.full_name.split(' ').map((p) => p[0]).join('').slice(0, 2)}
            </div>
            <div className="leading-none">
              <p className="text-xs font-medium text-[#0F172A]">{user.full_name}</p>
              <p className="mt-0.5 text-[10px] text-slate-500">
                {user.role.toUpperCase()} · {user.department}
              </p>
            </div>
          </div>
        )}

        <Button
          variant="ghost"
          size="sm"
          onClick={handleLogout}
          title="Sign out"
          aria-label="Sign out"
        >
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  )
}
