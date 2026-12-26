import { useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Users, ArrowRight, AlertCircle } from 'lucide-react'
import { managerService } from '../../services/managerService'
import { useManagerData } from '../../hooks/useManagerData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function ManagerTeamPage() {
  const navigate = useNavigate()
  const fetcher = useCallback((id) => managerService.getEmployees(id), [])
  const { data: team, loading, error, refetch } = useManagerData(fetcher)

  if (loading && !team) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-56 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load assigned employees" description={error} action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>} /></CardBody></Card>
    )
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Assigned Employees"
        subtitle="Open any direct report to update manager-owned tasks, coordinate buddies, schedule shadowing, set goals, and log feedback."
        badge={`${(team || []).length} Assigned`}
        badgeVariant="violet"
      />

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        {(team || []).map((emp) => (
          <Card key={emp.employee_id} interactive>
            <CardBody className="space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-full bg-violet-100 text-xs font-bold text-violet-700">
                    {emp.full_name.split(' ').map((p) => p[0]).join('').slice(0, 2)}
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-[#0F172A]">{emp.full_name}</h3>
                    <p className="text-xs text-slate-500">{emp.designation} · {emp.department}</p>
                  </div>
                </div>
                <Badge variant={emp.health_status === 'at_risk' ? 'rose' : emp.health_status === 'watch' ? 'amber' : 'teal'}>
                  {emp.health_status.replace('_', ' ').toUpperCase()}
                </Badge>
              </div>

              {emp.scenario_summary && (
                <p className="text-xs text-slate-600 rounded-lg bg-slate-50 border border-slate-100 px-3 py-2">
                  {emp.scenario_summary}
                </p>
              )}

              <ProgressBar value={emp.progress_percent} tone={emp.progress_percent >= 75 ? 'teal' : 'violet'} height="h-2" label={`${emp.current_phase_label} · Onboarding Progress`} />

              <div className="grid grid-cols-3 gap-2 text-center text-xs">
                <div className="rounded-lg border border-slate-100 bg-slate-50 py-2">
                  <p className="font-bold text-[#0F172A]">{emp.pending_tasks_count}</p>
                  <p className="text-[10px] text-slate-500">Pending</p>
                </div>
                <div className="rounded-lg border border-slate-100 bg-slate-50 py-2">
                  <p className="font-bold text-amber-700">{emp.manager_pending_count}</p>
                  <p className="text-[10px] text-slate-500">Your Actions</p>
                </div>
                <div className="rounded-lg border border-slate-100 bg-slate-50 py-2">
                  <p className="font-bold text-rose-700">{emp.overdue_tasks_count}</p>
                  <p className="text-[10px] text-slate-500">Overdue</p>
                </div>
              </div>

              <div className="flex items-center justify-between pt-2 border-t border-slate-100 text-xs">
                <span className="text-slate-500 inline-flex items-center gap-1.5">
                  <Users className="h-3.5 w-3.5" />
                  Buddy: <strong className="text-[#0F172A]">{emp.buddy?.full_name || 'Unassigned'}</strong>
                </span>
                <Button variant="primary" size="sm" onClick={() => navigate(`/manager/team/${emp.employee_id}`)}>
                  Manage Journey <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              </div>
            </CardBody>
          </Card>
        ))}
      </div>
    </div>
  )
}
