import { useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { TopBar } from './TopBar'
import { useRole } from '../../context/RoleContext'

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const { setActiveRole } = useRole()
  const location = useLocation()

  // Keep sidebar perspective synchronized when user visits a role URL directly
  useEffect(() => {
    if (location.pathname.startsWith('/manager')) {
      setActiveRole('manager')
    } else if (location.pathname.startsWith('/hr')) {
      setActiveRole('hr')
    } else if (location.pathname.startsWith('/employee')) {
      setActiveRole('employee')
    }
  }, [location.pathname, setActiveRole])

  return (
    <div className="flex min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar onMenuClick={() => setMobileOpen(true)} />
        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8 max-w-[1400px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
