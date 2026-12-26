import { useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Users,
  AlertCircle,
  BellRing,
  ShieldCheck,
  TrendingUp,
  Award,
  ArrowRight,
  Clock,
  CheckCircle2,
} from 'lucide-react'
import { managerService } from '../../services/managerService'
import { useManagerData } from '../../hooks/useManagerData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function ManagerDashboard() {
  const navigate = useNavigate()
  const fetcher = useCallback((id) => managerService.getOverview(id), [])
  const { data, loading, error, refetch } = useManagerData(fetcher)

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-80" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-28 w-full rounded-xl" />)}
        </div>
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load manager dashboard" description={error} action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>} /></CardBody></Card>
    )
  }

  if (!data) return null

  const { manager, stats, team, upcoming_milestones, recent_updates, nudges, interventions } = data

  return (
    <div className="space-y-6">
      <SectionHeader
        title={`Welcome, ${manager.full_name.split(' ')[0]}`}
        subtitle={`${manager.designation} · ${manager.department} · Managing ${stats.assigned_employees} assigned new joiner${stats.assigned_employees === 1 ? '' : 's'}`}
        badge="Live Database"
        badgeVariant="violet"
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={() => navigate('/manager/nudges')}>
              <BellRing className="h-3.5 w-3.5" />
              Smart Nudges ({stats.open_nudges})
            </Button>
            <Button variant="primary" size="sm" onClick={() => navigate('/manager/approvals')}>
              <ShieldCheck className="h-3.5 w-3.5" />
              Approvals ({stats.awaiting_approval})
            </Button>
          </>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Assigned New Joiners" value={stats.assigned_employees} helper={`Average progress: ${stats.avg_progress}%`} icon={Users} tone="violet" />
        <MetricCard label="Avg Team Progress" value={`${stats.avg_progress}%`} helper="Calculated live from SQLite tasks" icon={TrendingUp} tone="blue" />
        <MetricCard label="Manager Pending Tasks" value={stats.pending_manager_tasks} helper={`${stats.overdue_activities} overdue across team`} icon={AlertCircle} tone="amber" />
        <MetricCard label="Awaiting Approval" value={stats.awaiting_approval} helper={`${stats.open_nudges} open smart nudge${stats.open_nudges === 1 ? '' : 's'}`} icon={ShieldCheck} tone="teal" />
      </div>

      <Card>
        <CardHeader
          icon={Users}
          iconTone="violet"
          title="Assigned Direct Reports"
          subtitle="Strictly scoped to employees reporting to you. Click any employee to manage their journey."
          action={
            <Button variant="ghost" size="sm" onClick={() => navigate('/manager/team')}>
              Open Team <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          }
        />
        <CardBody>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-100 text-[11px] font-medium text-slate-500">
                  <th className="pb-2.5 pr-4">Employee</th>
                  <th className="pb-2.5 pr-4">Phase</th>
                  <th className="pb-2.5 pr-4 w-44">Progress</th>
                  <th className="pb-2.5 pr-4">Pending</th>
                  <th className="pb-2.5 pr-4">Attention Signals</th>
                  <th className="pb-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {team.map((emp) => (
                  <tr key={emp.employee_id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-3.5 pr-4">
                      <p className="font-semibold text-[#0F172A]">{emp.full_name}</p>
                      <p className="text-[11px] text-slate-500">{emp.designation}</p>
                    </td>
                    <td className="py-3.5 pr-4"><Badge variant="neutral">{emp.current_phase_label}</Badge></td>
                    <td className="py-3.5 pr-4"><ProgressBar value={emp.progress_percent} tone={emp.progress_percent >= 75 ? 'teal' : 'violet'} height="h-2" label="Completion" /></td>
                    <td className="py-3.5 pr-4 text-slate-600">
                      {emp.pending_tasks_count} total
                      {emp.manager_pending_count > 0 && (
                        <span className="block text-[11px] text-amber-700 font-medium">{emp.manager_pending_count} manager-owned</span>
                      )}
                    </td>
                    <td className="py-3.5 pr-4">
                      <div className="flex flex-wrap gap-1">
                        {emp.attention_reasons.length === 0 ? (
                          <Badge variant="teal">On Track</Badge>
                        ) : (
                          emp.attention_reasons.slice(0, 2).map((reason, idx) => (
                            <Badge key={idx} variant={reason.includes('overdue') || reason.includes('POSH') ? 'rose' : 'amber'}>{reason}</Badge>
                          ))
                        )}
                      </div>
                    </td>
                    <td className="py-3.5 text-right">
                      <Button variant="secondary" size="sm" onClick={() => navigate(`/manager/team/${emp.employee_id}`)}>Manage</Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardBody>
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader icon={BellRing} iconTone="amber" title="Smart Nudges" subtitle="Owner-aware team friction items." action={<Button variant="ghost" size="sm" onClick={() => navigate('/manager/nudges')}>All</Button>} />
          <CardBody className="space-y-3">
            {nudges.length === 0 ? (
              <EmptyState compact icon={CheckCircle2} title="No active nudges" description="Your team has no flagged bottlenecks right now." />
            ) : (
              nudges.slice(0, 3).map((n) => (
                <div key={n.id} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-xs font-semibold text-[#0F172A]">{n.title}</p>
                    <Badge variant={n.status === 'resolved' ? 'teal' : n.severity === 'high' ? 'rose' : 'amber'}>
                      {n.status === 'resolved' ? 'RESOLVED' : n.owner_type.toUpperCase()}
                    </Badge>
                  </div>
                  <p className="text-[11px] text-slate-500 leading-relaxed">{n.message}</p>
                </div>
              ))
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={ShieldCheck} iconTone="violet" title="Intervention Approvals" subtitle="Rule-based actions awaiting human approval." action={<Button variant="ghost" size="sm" onClick={() => navigate('/manager/approvals')}>Review</Button>} />
          <CardBody className="space-y-3">
            {interventions.length === 0 ? (
              <EmptyState compact icon={ShieldCheck} title="Queue clear" description="No interventions pending for your team." />
            ) : (
              interventions.slice(0, 3).map((i) => (
                <div key={i.id} className="rounded-lg border border-violet-100 bg-violet-50/40 p-3 space-y-1.5">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-xs font-semibold text-[#0F172A]">{i.problem_summary}</p>
                    <Badge variant={i.status === 'awaiting_approval' ? 'amber' : i.status === 'resolved' ? 'teal' : 'violet'}>
                      {i.status.replace('_', ' ').toUpperCase()}
                    </Badge>
                  </div>
                  <p className="text-[11px] text-slate-600">{i.employee_name} · Owner: {i.owner_name || i.owner_type}</p>
                </div>
              ))
            )}
          </CardBody>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader icon={Award} iconTone="blue" title="Upcoming Milestones" />
            <CardBody className="space-y-2.5">
              {upcoming_milestones.map((m) => (
                <div key={`${m.employee_id}-${m.id}`} className="flex items-center justify-between gap-2 text-xs">
                  <div className="min-w-0">
                    <p className="font-medium text-[#0F172A] truncate">{m.employee_name}</p>
                    <p className="text-[11px] text-slate-500 truncate">{m.title}</p>
                  </div>
                  <Badge variant="neutral">Day {m.target_day}</Badge>
                </div>
              ))}
            </CardBody>
          </Card>

          <Card>
            <CardHeader icon={Clock} iconTone="teal" title="Recent Employee Updates" />
            <CardBody className="space-y-2">
              {recent_updates.length === 0 ? (
                <p className="text-xs text-slate-500">No recent completions logged.</p>
              ) : (
                recent_updates.slice(0, 4).map((u) => (
                  <div key={u.task_id} className="text-xs">
                    <span className="font-medium text-[#0F172A]">{u.employee_name}: </span>
                    <span className="text-slate-600">{u.title}</span>
                  </div>
                ))
              )}
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  )
}
