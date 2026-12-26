import { NavLink, useNavigate } from 'react-router-dom'
import { X, Compass, UserCog, Building2, Database } from 'lucide-react'
import { ROLE_NAVIGATION, ROLES } from '../../config/navigation'
import { useRole } from '../../context/RoleContext'

const ROLE_ICONS = {
  employee: Compass,
  manager: UserCog,
  hr: Building2,
}

const ACCENT_ACTIVE = {
  blue: 'bg-blue-50 text-blue-700 border-blue-100',
  violet: 'bg-violet-50 text-violet-700 border-violet-100',
  teal: 'bg-teal-50 text-teal-700 border-teal-100',
  amber: 'bg-amber-50 text-amber-700 border-amber-100',
}

const ROLE_BUTTON_ACTIVE = {
  employee: 'bg-white text-blue-700 shadow-xs border-slate-200',
  manager: 'bg-white text-violet-700 shadow-xs border-slate-200',
  hr: 'bg-white text-teal-700 shadow-xs border-slate-200',
}

export function Sidebar({ mobileOpen, onClose }) {
  const { activeRole, setActiveRole, apiStatus } = useRole()
  const navigate = useNavigate()
  const navGroups = ROLE_NAVIGATION[activeRole] || ROLE_NAVIGATION.employee

  const handleRoleSwitch = (roleId) => {
    setActiveRole(roleId)
    navigate(ROLES[roleId].defaultPath)
    onClose?.()
  }

  const sidebarContent = (
    <div className="flex h-full flex-col bg-white border-r border-slate-200">
      {/* Brand mark */}
      <div className="flex h-16 shrink-0 items-center justify-between px-5 border-b border-slate-100">
        <button
          type="button"
          onClick={() => handleRoleSwitch(activeRole)}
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
              <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-500">
                P1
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

      {/* Role perspective switcher */}
      <div className="px-4 pt-4 pb-3">
        <p className="mb-2 px-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
          Workspace View
        </p>
        <div className="grid grid-cols-3 gap-1 rounded-lg bg-slate-100 p-1">
          {Object.values(ROLES).map((role) => {
            const Icon = ROLE_ICONS[role.id]
            const isActive = activeRole === role.id
            return (
              <button
                key={role.id}
                type="button"
                onClick={() => handleRoleSwitch(role.id)}
                title={role.label}
                className={`flex flex-col items-center justify-center gap-1 rounded-md border py-1.5 px-1 text-[11px] font-medium transition-all cursor-pointer ${
                  isActive
                    ? ROLE_BUTTON_ACTIVE[role.id]
                    : 'border-transparent text-slate-500 hover:text-slate-800'
                }`}
              >
                <Icon className="h-3.5 w-3.5" strokeWidth={1.9} />
                <span className="truncate max-w-full">{role.shortLabel}</span>
              </button>
            )
          })}
        </div>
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
                            ? ACCENT_ACTIVE[item.accent || ROLES[activeRole].accent]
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

      {/* Footer: live backend connectivity indicator */}
      <div className="shrink-0 border-t border-slate-100 p-4 space-y-2.5">
        <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
          <div className="flex items-center gap-2 min-w-0">
            <Database className="h-3.5 w-3.5 shrink-0 text-slate-500" />
            <div className="min-w-0">
              <p className="text-[11px] font-medium text-[#0F172A] truncate">
                FastAPI Backend
              </p>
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
        <p className="px-1 text-[10px] text-slate-400 leading-snug">
          Understand People. Detect Friction. Enable Growth.
        </p>
      </div>
    </div>
  )

  return (
    <>
      {/* Desktop persistent sidebar */}
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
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
