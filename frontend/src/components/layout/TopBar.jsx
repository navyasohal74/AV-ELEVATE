import { Menu, Sparkles, LogOut } from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/RoleContext'
import { Button } from '../ui/Button'
import { BrandMark } from '../brand/BrandLogo'

const ROUTE_LABELS = {
  '/employee': 'New Joiner Workspace',
  '/manager': 'Hiring Manager Workspace',
  '/hr': 'HR Intelligence Workspace',
}

const SUB_PAGE_LABELS = {
  friction: 'Challenges & Support',
  copilot: 'AI Assistant',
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
      ? SUB_PAGE_LABELS[segments[1]] || segments[1].charAt(0).toUpperCase() + segments[1].slice(1)
      : 'Overview'

  const copilotPath = `${sectionPrefix}/copilot`

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-[#D8D3C8] bg-[#F7F6F1]/95 backdrop-blur-sm px-4 sm:px-6 lg:px-8">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onMenuClick}
          className="lg:hidden rounded-lg p-2 text-[#5F5E58] hover:bg-[#E6E3DA] cursor-pointer"
          aria-label="Open navigation"
        >
          <Menu className="h-5 w-5" />
        </button>

        <BrandMark size="sm" className="lg:hidden" />

        <div className="min-w-0">
          <div className="flex items-center gap-2 text-[13px] text-[#77766F]">
            <span className="hidden sm:inline truncate">{rootTitle}</span>
            <span className="hidden sm:inline text-[#C4BEB2]">/</span>
            <span className="font-semibold text-[#292A27] truncate">{subPage}</span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-2.5 shrink-0">
        <Button
          variant="subtleViolet"
          size="sm"
          onClick={() => navigate(copilotPath)}
        >
          <Sparkles className="h-3.5 w-3.5 text-[#805B3D]" />
          <span className="hidden sm:inline">AI Copilot</span>
        </Button>

        {user && (
          <div className="hidden md:flex items-center gap-2 rounded-lg border border-[#D8D3C8] bg-[#FBFAF6] px-2.5 py-1.5">
            <div className="flex h-6 w-6 items-center justify-center rounded-full bg-[#292A27] text-[10px] font-semibold text-[#FBFAF6]">
              {user.full_name.split(' ').map((p) => p[0]).join('').slice(0, 2)}
            </div>
            <div className="leading-none">
              <p className="text-xs font-medium text-[#292A27]">{user.full_name}</p>
              <p className="mt-0.5 font-mono text-[10px] text-[#77766F]">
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
