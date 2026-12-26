import { useNavigate } from 'react-router-dom'
import { Compass } from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { useAuth } from '../../context/RoleContext'
import { ROLES } from '../../config/navigation'

export function NotFoundPage() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const homePath = user ? ROLES[user.role]?.defaultPath || '/login' : '/login'

  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center px-6">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-slate-200 bg-[#FBFAF6] text-slate-500 shadow-xs">
        <Compass className="h-6 w-6" />
      </div>
      <h1 className="text-xl font-bold text-[#292A27]">Page not found</h1>
      <p className="mt-1.5 max-w-sm text-sm text-slate-500">
        The route you requested does not exist in AV Elevate.
      </p>
      <div className="mt-5">
        <Button variant="primary" onClick={() => navigate(homePath)}>
          Return to Dashboard
        </Button>
      </div>
    </div>
  )
}
