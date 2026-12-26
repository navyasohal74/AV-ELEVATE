import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import { X, Database, LogOut, Users } from 'lucide-react'
import { ROLE_NAVIGATION, ROLES } from '../../config/navigation'
import { useAuth } from '../../context/RoleContext'

const ACCENT_ACTIVE = {
  blue: 'bg-blue-50 text-blue-700 border-blue-100',
  violet: 'bg-violet-50 text-violet-700 border-violet-100',
  teal: 'bg-teal-50 text-teal-700 border-teal-100',
  amber: 'bg-amber-50 text-amber-700 border-amber-100',
}

export function Sidebar({ mobileOpen, onClose }) {
  const { user, apiStatus, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  // HR leads who also directly manage joiners (e.g. Sonal Arora) can view their direct reports nav
  const isManagingHr = user?.role === 'hr' && user.managed_employees_count > 0
  const viewingManagerSection = isManagingHr && location.pathname.startsWith('/manager')
  const navRole = viewingManagerSection ? 'manager' : user?.role || 'employee'
  const navGroups = ROLE_NAVIGATION[navRole] || ROLE_NAVIGATION.employee

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
    onClose?.()
  }

  const sidebarContent = (
    <div className="flex h-full flex-col bg-white border-r border-slate-200">
      {/* Brand mark */}
      <div className="flex h-16 shrink-0 items-center justify-between px-5 border-b border-slate-100">
        <button
          type="button"
          onClick={() => {
            navigate(ROLES[user?.role || 'employee']?.defaultPath || '/employee')
            onClose?.()
          }}
          className="flex items-center gap-2.5 text-left cursor-pointer group"
        >
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0F172A] text-white font-display text-xs font-extrabold tracking-tight">
            N9
          </div>
          <div className="leading-tight">
            <div className="flex items-center gap-1.5">
              <span className="font-display text-sm font-bold tracking-tight text-[#0F172A]">
                NEXORA 90
              </span>
              <span className="rounded bg-violet-50 border border-violet-100 px-1.5 py-0.5 text-[10px] font-medium text-violet-700">
                v1.0
              </span>
            </div>
            <p className="text-[11px] text-slate-500">Experience Intelligence</p>
          </div>
        </button>
        <button
          type="button"
          onClick={onClose}
          className="lg:hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Authenticated Role Label (no arbitrary role switching) */}
      <div className="px-4 pt-4 pb-2 space-y-2">
        <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
          <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            Authenticated Role
          </p>
          <p className="mt-0.5 text-xs font-semibold text-[#0F172A]">
            {ROLES[user?.role || 'employee']?.label}
          </p>
          <p className="text-[11px] text-slate-500 truncate">{user?.department}</p>
        </div>

        {/* Authorised dual-hat link strictly for HR users who manage direct reports */}
        {isManagingHr && (
          <button
            type="button"
            onClick={() => {
              navigate(viewingManagerSection ? '/hr' : '/manager')
              onClose?.()
            }}
            className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg border border-violet-200 bg-violet-50 px-3 py-1.5 text-[11px] font-medium text-violet-700 hover:bg-violet-100 cursor-pointer transition-colors"
          >
            <Users className="h-3.5 w-3.5" />
            {viewingManagerSection ? 'Back to HR Operations' : `My Direct Reports (${user.managed_employees_count})`}
          </button>
        )}
      </div>

      {/* Navigation groups */}
      <nav className="nx-scrollbar flex-1 overflow-y-auto px-3 py-2 space-y-5">
        {navGroups.map((group) => (
          <div key={group.section}>
            <p className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              {group.section}
            </p>
            <ul className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = item.icon
                return (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      end={item.end}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `flex items-center justify-between gap-2 rounded-lg border px-2.5 py-2 text-[13px] font-medium transition-colors ${
                          isActive
                            ? ACCENT_ACTIVE[item.accent || ROLES[navRole].accent]
                            : 'border-transparent text-slate-600 hover:bg-slate-50 hover:text-[#0F172A]'
                        }`
                      }
                    >
                      <span className="flex items-center gap-2.5 min-w-0">
                        <Icon className="h-4 w-4 shrink-0" strokeWidth={1.85} />
                        <span className="truncate">{item.label}</span>
                      </span>
                      {item.targetPhase && (
                        <span className="shrink-0 rounded bg-slate-100 px-1.5 py-0.5 text-[9px] font-medium text-slate-400">
                          {item.targetPhase.replace('Phase ', 'P')}
                        </span>
                      )}
                    </NavLink>
                  </li>
                )
              })}
            </ul>
          </div>
        ))}
      </nav>

      {/* Footer: live backend connectivity & sign out */}
      <div className="shrink-0 border-t border-slate-100 p-4 space-y-2.5">
        <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
          <div className="flex items-center gap-2 min-w-0">
            <Database className="h-3.5 w-3.5 shrink-0 text-slate-500" />
            <div className="min-w-0">
              <p className="text-[11px] font-medium text-[#0F172A] truncate">FastAPI Backend</p>
              <p className="text-[10px] text-slate-500 truncate">
                {apiStatus.state === 'connected'
                  ? `Connected · ${apiStatus.database}`
                  : apiStatus.state === 'checking'
                    ? 'Checking connection…'
                    : 'Not running locally'}
              </p>
            </div>
          </div>
          <span
            className={`h-2 w-2 shrink-0 rounded-full ${
              apiStatus.state === 'connected'
                ? 'bg-teal-500'
                : apiStatus.state === 'checking'
                  ? 'bg-amber-400 animate-pulse'
                  : 'bg-slate-300'
            }`}
            aria-label={`API status: ${apiStatus.state}`}
          />
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="w-full inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-rose-50 hover:border-rose-200 hover:text-rose-700 cursor-pointer transition-colors"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  )

  return (
    <>
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/30 backdrop-blur-[1px]"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="fixed inset-y-0 left-0 w-72 max-w-[85vw] shadow-xl">
            {sidebarContent}
          </aside>
        </div>
      )}
    </>
  )
}
