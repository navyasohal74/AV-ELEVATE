import { useCallback, useState } from 'react'
import {
  Route,
  CheckCircle2,
  Clock,
  Lock,
  Info,
  Award,
  Link2,
  AlertCircle,
} from 'lucide-react'
import { employeeService } from '../../services/employeeService'
import { useEmployeeData } from '../../hooks/useEmployeeData'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

function formatDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

export function OnboardingJourneyPage() {
  const { triggerEmployeeRefresh } = useRole()
  const fetcher = useCallback((id) => employeeService.getPhases(id), [])
  const { data: phases, loading, error, refetch, activeEmployeeId } = useEmployeeData(fetcher)
  const [updatingId, setUpdatingId] = useState(null)
  const [expandedWhy, setExpandedWhy] = useState({})
  const [toast, setToast] = useState(null)

  const handleStatusChange = async (taskId, newStatus) => {
    setUpdatingId(taskId)
    setToast(null)
    try {
      const res = await employeeService.updateTaskStatus(activeEmployeeId, taskId, newStatus)
      setToast({
        type: 'success',
        text: `Updated "${res.task.title}" to ${res.task.status_label}. Overall progress is now ${res.overall_progress_percent}% (${res.completed_tasks}/${res.total_tasks}).`,
      })
      refetch()
      triggerEmployeeRefresh()
    } catch (err) {
      setToast({ type: 'error', text: err?.message || 'Unable to update task status.' })
    } finally {
      setUpdatingId(null)
    }
  }

  if (loading && !phases) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-64 w-full rounded-xl" />
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card>
        <CardBody>
          <EmptyState icon={AlertCircle} title="Failed to load onboarding journey" description={error} action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>} />
        </CardBody>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="My 90-Day Onboarding Journey"
        subtitle="Track role-specific tasks, dependencies, responsible owners, deadlines, and milestones across all three phases."
        badge="Live Database"
        badgeVariant="teal"
      />

      {toast && (
        <div
          className={`flex items-center justify-between rounded-xl border px-4 py-3 text-xs font-medium ${
            toast.type === 'success'
              ? 'border-teal-200 bg-teal-50 text-teal-900'
              : 'border-rose-200 bg-rose-50 text-rose-900'
          }`}
        >
          <span>{toast.text}</span>
          <button type="button" onClick={() => setToast(null)} className="ml-4 text-[11px] underline cursor-pointer">
            Dismiss
          </button>
        </div>
      )}

      {(phases || []).map((phase, idx) => (
        <Card key={phase.phase}>
          <CardHeader
            icon={Route}
            iconTone={idx === 0 ? 'teal' : idx === 1 ? 'blue' : 'violet'}
            title={`Phase ${idx + 1}: ${phase.label} (${phase.window})`}
            subtitle={phase.description}
            action={
              <div className="flex items-center gap-3">
                <Badge variant={phase.progress_percent === 100 ? 'teal' : 'blue'}>
                  {phase.completed_tasks}/{phase.total_tasks} completed · {phase.progress_percent}%
                </Badge>
              </div>
            }
          />
          <CardBody className="space-y-5">
            <ProgressBar
              value={phase.progress_percent}
              tone={phase.progress_percent === 100 ? 'teal' : idx === 2 ? 'violet' : 'blue'}
              height="h-2"
            />

            {/* Phase Milestones */}
            {phase.milestones.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {phase.milestones.map((m) => (
                  <div
                    key={m.id}
                    className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs"
                  >
                    <Award className={`h-3.5 w-3.5 ${m.status === 'completed' ? 'text-teal-600' : 'text-violet-600'}`} />
                    <span className="font-medium text-[#292A27]">{m.title}</span>
                    <span className="text-slate-400">Day {m.target_day}</span>
                    <Badge variant={m.status === 'completed' ? 'teal' : m.status === 'in_progress' ? 'blue' : 'neutral'}>
                      {m.status_label}
                    </Badge>
                  </div>
                ))}
              </div>
            )}

            {/* Task List */}
            <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-[#FBFAF6]">
              {phase.tasks.map((task) => {
                const isExpanded = !!expandedWhy[task.id]
                return (
                  <div key={task.id} className="p-4 space-y-2.5">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                      <div className="space-y-1 min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          {task.status === 'completed' ? (
                            <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-600" />
                          ) : (
                            <Clock className="h-4 w-4 shrink-0 text-slate-400" />
                          )}
                          <span className="text-sm font-semibold text-[#292A27]">{task.title}</span>
                          {task.owner_type !== 'employee' && (
                            <Badge variant="violet">
                              <Lock className="h-2.5 w-2.5" />
                              {task.owner_type.toUpperCase()} owned
                            </Badge>
                          )}
                          {!task.dependency_met && (
                            <Badge variant="amber">Dependency pending</Badge>
                          )}
                        </div>
                        <p className="text-xs text-slate-500 pl-6">{task.description}</p>
                        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 pl-6 text-[11px] text-slate-500">
                          <span>Responsible: <strong className="font-medium text-slate-700">{task.responsible_name || task.owner_type}</strong></span>
                          <span>Deadline: <strong className="font-medium text-slate-700">{formatDate(task.due_date)}</strong></span>
                          {task.completed_at && (
                            <span className="text-teal-700">Completed: {formatDate(task.completed_at)}</span>
                          )}
                          {task.depends_on_task_title && (
                            <span className="inline-flex items-center gap-1">
                              <Link2 className="h-3 w-3" />
                              Depends on: {task.depends_on_task_title}
                            </span>
                          )}
                        </div>
                      </div>

                      <div className="flex items-center gap-2 pl-6 sm:pl-0 shrink-0">
                        {task.why_it_matters && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() =>
                              setExpandedWhy((prev) => ({ ...prev, [task.id]: !prev[task.id] }))
                            }
                            title="Why this activity matters"
                          >
                            <Info className="h-3.5 w-3.5" />
                            Why?
                          </Button>
                        )}
                        {task.employee_editable ? (
                          <select
                            aria-label={`Status for ${task.title}`}
                            disabled={updatingId === task.id}
                            value={task.status}
                            onChange={(e) => handleStatusChange(task.id, e.target.value)}
                            className={`h-8 rounded-lg border px-2.5 text-xs font-medium cursor-pointer focus:outline-none focus:ring-2 focus:ring-blue-500/20 ${
                              task.status === 'completed'
                                ? 'border-teal-200 bg-teal-50 text-teal-800'
                                : task.status === 'in_progress'
                                  ? 'border-blue-200 bg-blue-50 text-blue-800'
                                  : 'border-slate-200 bg-[#FBFAF6] text-slate-700'
                            }`}
                          >
                            <option value="pending">NOT STARTED</option>
                            <option value="in_progress">IN PROGRESS</option>
                            <option value="completed">COMPLETED</option>
                          </select>
                        ) : (
                          <Badge variant={task.status === 'completed' ? 'teal' : 'neutral'}>
                            {task.status_label}
                          </Badge>
                        )}
                      </div>
                    </div>

                    {isExpanded && task.why_it_matters && (
                      <div className="ml-6 rounded-lg border border-blue-100 bg-blue-50/50 px-3 py-2 text-xs text-blue-900">
                        <strong className="font-semibold">Why this matters: </strong>
                        {task.why_it_matters}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </CardBody>
        </Card>
      ))}
    </div>
  )
}
