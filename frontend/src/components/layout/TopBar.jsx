import { Menu, Sparkles, Shield } from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useRole } from '../../context/RoleContext'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'

const ROUTE_LABELS = {
  '/employee': 'New Joiner Dashboard',
  '/manager': 'Hiring Manager Dashboard',
  '/hr': 'HR Operations Dashboard',
}

export function TopBar({ onMenuClick }) {
  const {
    activeRole,
    roleMeta,
    employees,
    activeEmployeeId,
    activeEmployee,
    setActiveEmployeeId,
    managers,
    activeManagerId,
    activeManager,
    setActiveManagerId,
  } = useRole()
  const location = useLocation()
  const navigate = useNavigate()

  const rootTitle = ROUTE_LABELS[`/${activeRole}`] || roleMeta.label
  const segments = location.pathname.split('/').filter(Boolean)
  const subPage =
    segments.length > 1
      ? segments[1].charAt(0).toUpperCase() + segments[1].slice(1)
      : 'Overview'

  const copilotPath = `/${activeRole}/copilot`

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
            <span className="truncate">{rootTitle}</span>
            <span>/</span>
            <span className="font-medium text-[#0F172A] truncate">{subPage}</span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2.5 shrink-0">
        {activeRole === 'employee' && employees.length > 0 && (
          <div className="flex items-center gap-2">
            <label htmlFor="employee-selector" className="hidden xl:inline text-[11px] font-medium text-slate-500">
              Preview Joiner
            </label>
            <select
              id="employee-selector"
              value={activeEmployeeId ?? ''}
              onChange={(e) => setActiveEmployeeId(Number(e.target.value))}
              className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs font-medium text-[#0F172A] focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            >
              {employees.map((emp) => (
                <option key={emp.id} value={emp.id}>
                  {emp.full_name} ({emp.progress_percent}%)
                </option>
              ))}
            </select>
          </div>
        )}

        {activeRole === 'manager' && managers.length > 0 && (
          <div className="flex items-center gap-2">
            <label htmlFor="manager-selector" className="hidden xl:inline text-[11px] font-medium text-slate-500">
              Preview Manager
            </label>
            <select
              id="manager-selector"
              value={activeManagerId ?? ''}
              onChange={(e) => {
                setActiveManagerId(Number(e.target.value))
                if (location.pathname.startsWith('/manager/team/')) {
                  navigate('/manager/team')
                }
              }}
              className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs font-medium text-[#0F172A] focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-500/20"
            >
              {managers.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.full_name} ({m.assigned_count})
                </option>
              ))}
            </select>
          </div>
        )}

        <Badge
          variant={roleMeta.accent}
          className="hidden sm:inline-flex"
        >
          <Shield className="h-3 w-3" />
          RBAC · Phase 4
        </Badge>

        <Button
          variant="subtleViolet"
          size="sm"
          onClick={() => navigate(copilotPath)}
        >
          <Sparkles className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">AI Copilot</span>
        </Button>

        <div
          className="hidden md:flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5"
          title={roleMeta.personaNote}
        >
          <div className="flex h-6 w-6 items-center justify-center rounded-full bg-[#0F172A] text-[10px] font-semibold text-white">
            {activeRole === 'employee' && activeEmployee
              ? activeEmployee.full_name.split(' ').map((p) => p[0]).join('').slice(0, 2)
              : activeRole === 'manager' && activeManager
                ? activeManager.full_name.split(' ').map((p) => p[0]).join('').slice(0, 2)
                : roleMeta.shortLabel.slice(0, 2).toUpperCase()}
          </div>
          <div className="leading-none">
            <p className="text-xs font-medium text-[#0F172A]">
              {activeRole === 'employee' && activeEmployee
                ? activeEmployee.full_name
                : activeRole === 'manager' && activeManager
                  ? activeManager.full_name
                  : roleMeta.label}
            </p>
            <p className="mt-0.5 text-[10px] text-slate-500">
              {activeRole === 'employee' && activeEmployee
                ? activeEmployee.department
                : activeRole === 'manager' && activeManager
                  ? activeManager.department
                  : 'Organisation'}
            </p>
          </div>
        </div>
      </div>
    </header>
  )
}
