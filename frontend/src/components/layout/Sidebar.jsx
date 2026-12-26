import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import { X, Database, LogOut, Users } from 'lucide-react'
import { ROLE_NAVIGATION, ROLES } from '../../config/navigation'
import { useAuth } from '../../context/RoleContext'
import { BrandLogo } from '../brand/BrandLogo'

export function Sidebar({ mobileOpen, onClose }) {
  const { user, apiStatus, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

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
    <div className="flex h-full flex-col bg-[#292A27] text-[#F0EEE7] border-r border-[#20211F]">
      {/* Brand mark */}
      <div className="flex h-16 shrink-0 items-center justify-between px-5 border-b border-[#3D3E3A]">
        <button
          type="button"
          onClick={() => {
            navigate(ROLES[user?.role || 'employee']?.defaultPath || '/employee')
            onClose?.()
          }}
          className="flex items-center gap-2.5 text-left cursor-pointer"
        >
          <BrandLogo darkSurface />
        </button>
        <button
          type="button"
          onClick={onClose}
          className="lg:hidden rounded-lg p-1.5 text-[#9D9A90] hover:bg-[#3A3B37] hover:text-[#FBFAF6] cursor-pointer"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Workspace Role Box */}
      <div className="px-4 pt-4 pb-2 space-y-2">
        <div className="rounded-lg border border-[#3D3E3A] bg-[#20211F] px-3 py-2.5">
          <p className="font-mono text-[10px] font-medium uppercase tracking-wider text-[#9D9A90]">
            Workspace Role
          </p>
          <p className="mt-0.5 text-[13px] font-semibold text-[#FBFAF6]">
            {ROLES[user?.role || 'employee']?.label}
          </p>
          <p className="text-[11px] text-[#B5B2A8] truncate">{user?.department}</p>
        </div>

        {/* Authorised dual-hat link strictly for HR users who manage direct reports */}
        {isManagingHr && (
          <button
            type="button"
            onClick={() => {
              navigate(viewingManagerSection ? '/hr' : '/manager')
              onClose?.()
            }}
            className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg border border-[#A47B55]/45 bg-[#A47B55]/18 px-3 py-1.5 text-[11px] font-medium text-[#F4ECE3] hover:bg-[#A47B55]/30 cursor-pointer transition-colors"
          >
            <Users className="h-3.5 w-3.5 text-[#DECAB5]" />
            {viewingManagerSection ? 'Back to HR Operations' : `My Direct Reports (${user.managed_employees_count})`}
          </button>
        )}
      </div>

      {/* Navigation groups */}
      <nav className="nx-scrollbar flex-1 overflow-y-auto px-3 py-2 space-y-5">
        {navGroups.map((group) => (
          <div key={group.section}>
            <p className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-[#9D9A90]">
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
                            ? 'bg-[#A47B55]/25 text-[#FBFAF6] border-[#A47B55]/45 border-l-[3px] border-l-[#A47B55]'
                            : 'border-transparent text-[#C8C5BC] hover:bg-[#3A3B37] hover:text-[#FBFAF6]'
                        }`
                      }
                    >
                      <span className="flex items-center gap-2.5 min-w-0">
                        <Icon className="h-4 w-4 shrink-0" strokeWidth={1.75} />
                        <span className="truncate">{item.label}</span>
                      </span>
                    </NavLink>
                  </li>
                )
              })}
            </ul>
          </div>
        ))}
      </nav>

      {/* Footer: API Connection (JetBrains Mono metadata) & Sign Out */}
      <div className="shrink-0 border-t border-[#3D3E3A] p-4 space-y-2.5">
        <div className="flex items-center justify-between rounded-lg border border-[#3D3E3A] bg-[#20211F] px-3 py-2">
          <div className="flex items-center gap-2 min-w-0">
            <Database className="h-3.5 w-3.5 shrink-0 text-[#9D9A90]" />
            <div className="min-w-0">
              <p className="text-[11px] font-medium text-[#F0EEE7] truncate">API Connection</p>
              <p className="font-mono text-[10px] text-[#9D9A90] truncate">
                {apiStatus.state === 'connected'
                  ? `connected · ${apiStatus.database}`
                  : apiStatus.state === 'checking'
                    ? 'checking…'
                    : 'offline'}
              </p>
            </div>
          </div>
          <span
            className={`h-2 w-2 shrink-0 rounded-full ${
              apiStatus.state === 'connected'
                ? 'bg-[#5E7E6A]'
                : apiStatus.state === 'checking'
                  ? 'bg-[#A47B55] animate-pulse'
                  : 'bg-[#BA6464]'
            }`}
            aria-label={`API status: ${apiStatus.state}`}
          />
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="w-full inline-flex items-center justify-center gap-2 rounded-lg border border-[#3D3E3A] bg-[#20211F] px-3 py-2 text-xs font-medium text-[#F0EEE7] hover:bg-[#3A3B37] hover:border-[#A47B55]/50 cursor-pointer transition-colors"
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
            className="fixed inset-0 bg-[#20211F]/50 backdrop-blur-[1px]"
            onClick={onClose}
            aria-hidden="true"
          />
          <aside className="fixed inset-y-0 left-0 w-72 max-w-[85vw] shadow-2xl">
            {sidebarContent}
          </aside>
        </div>
      )}
    </>
  )
}
