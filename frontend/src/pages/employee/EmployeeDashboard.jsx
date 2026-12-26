import { useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Route,
  CheckSquare,
  Clock,
  Award,
  Users,
  Megaphone,
  Sparkles,
  ArrowRight,
  CheckCircle2,
  AlertCircle,
  CalendarDays,
  FileText,
} from 'lucide-react'
import { employeeService } from '../../services/employeeService'
import { useEmployeeData } from '../../hooks/useEmployeeData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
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

export function EmployeeDashboard() {
  const navigate = useNavigate()
  const fetcher = useCallback((id) => employeeService.getOverview(id), [])
  const { data, loading, error, refetch } = useEmployeeData(fetcher)

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-14 w-96 max-w-full" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-28 w-full rounded-xl" />
          ))}
        </div>
        <Skeleton className="h-52 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card>
        <CardBody>
          <EmptyState
            icon={AlertCircle}
            title="Could not load your onboarding dashboard"
            description={error}
            action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>}
          />
        </CardBody>
      </Card>
    )
  }

  if (!data) return null

  const { profile, stats, next_milestone, upcoming_activities, pending_activities, completed_activities, phase_summaries, announcements, recommendations } = data
  const healthBadge =
    profile.health_status === 'at_risk'
      ? { label: 'Needs Attention', variant: 'rose' }
      : profile.health_status === 'watch'
        ? { label: 'Watch · Feedback Pending', variant: 'amber' }
        : { label: 'On Track', variant: 'teal' }

  return (
    <div className="space-y-6">
      <SectionHeader
        title={`Welcome back, ${profile.full_name.split(' ')[0]}`}
        subtitle={`${profile.designation} · ${profile.department} Department · Started ${formatDate(profile.start_date)} (${profile.days_elapsed} days in, ${profile.days_remaining} days to Day 90)`}
        badge={healthBadge.label}
        badgeVariant={healthBadge.variant}
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={() => navigate('/employee/timeline')}>
              <Route className="h-3.5 w-3.5" />
              My Journey
            </Button>
            <Button variant="subtleViolet" size="sm" onClick={() => navigate('/employee/copilot')}>
              <Sparkles className="h-3.5 w-3.5" />
              AI Copilot
            </Button>
          </>
        }
      />

      {profile.scenario_summary && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#DECAB5] bg-[#F4ECE3] px-4 py-3 text-[13px] text-[#292A27]">
          <div className="flex items-center gap-2.5">
            <span className="h-2 w-2 shrink-0 rounded-full bg-[#A47B55]" />
            <span className="font-semibold">Current Focus:</span>
            <span className="text-[#4D4C46]">{profile.scenario_summary}</span>
          </div>
          {profile.manager_feedback_pending && (
            <Badge variant="amber">Manager feedback pending ({profile.manager?.full_name})</Badge>
          )}
        </div>
      )}

      {/* Live KPI strip computed strictly from SQLite */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Overall Progress"
          value={`${profile.progress_percent}%`}
          helper={`${stats.completed_tasks} of ${stats.total_tasks} activities done`}
          icon={CheckSquare}
          tone="blue"
        />
        <MetricCard
          label="Current Phase"
          value={profile.current_phase_label}
          helper={`Day ${profile.days_elapsed} of 90`}
          icon={Route}
          tone="teal"
        />
        <MetricCard
          label="Pending Activities"
          value={stats.pending_tasks + stats.in_progress_tasks}
          helper={`${stats.in_progress_tasks} in progress · ${stats.pending_documents} doc${stats.pending_documents === 1 ? '' : 's'} pending`}
          icon={Clock}
          tone="amber"
        />
        <MetricCard
          label="Next Milestone"
          value={next_milestone ? `Day ${next_milestone.target_day}` : 'All Done'}
          helper={next_milestone ? next_milestone.title : '90-day onboarding completed'}
          icon={Award}
          tone="violet"
        />
      </div>

      {/* Phase progression summary */}
      <Card>
        <CardHeader
          icon={Route}
          iconTone="blue"
          title="90-Day Journey Snapshot"
          subtitle="Live completion derived from database tasks across all three onboarding phases."
          action={
            <Button variant="ghost" size="sm" onClick={() => navigate('/employee/timeline')}>
              Open Full Timeline <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          }
        />
        <CardBody>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {phase_summaries.map((phase) => (
              <button
                key={phase.phase}
                type="button"
                onClick={() => navigate('/employee/timeline')}
                className="text-left rounded-xl border border-[#D8D3C8] bg-[#F7F6F1] p-4 space-y-3 hover:border-[#A47B55]/60 hover:bg-[#FBFAF6] transition-colors cursor-pointer"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[14px] font-semibold text-[#292A27]">{phase.label}</span>
                  <Badge variant={phase.progress_percent === 100 ? 'teal' : 'neutral'} className="font-mono text-[11px]">
                    {phase.completed_tasks}/{phase.total_tasks}
                  </Badge>
                </div>
                <p className="text-xs text-[#77766F]">{phase.window}</p>
                <ProgressBar
                  value={phase.progress_percent}
                  tone={phase.progress_percent === 100 ? 'teal' : 'saddle'}
                  height="h-2"
                  label="Phase completion"
                />
              </button>
            ))}
          </div>
        </CardBody>
      </Card>

      {/* Main two-column workspace */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* Upcoming & pending activities */}
          <Card>
            <CardHeader
              icon={CalendarDays}
              iconTone="amber"
              title="Upcoming & Pending Activities"
              subtitle="Prioritised by target deadline with responsible owner visibility."
              action={
                <Button variant="ghost" size="sm" onClick={() => navigate('/employee/timeline')}>
                  Update Tasks <ArrowRight className="h-3.5 w-3.5" />
                </Button>
              }
            />
            <CardBody className="divide-y divide-slate-100 py-2">
              {pending_activities.length === 0 ? (
                <EmptyState compact icon={CheckCircle2} title="All activities completed!" description="Congratulations — you have finished every scheduled onboarding task." />
              ) : (
                pending_activities.map((task) => (
                  <div key={task.id} className="flex items-start justify-between gap-4 py-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-medium text-[#292A27]">{task.title}</span>
                        <Badge variant={task.status === 'in_progress' ? 'blue' : 'neutral'}>
                          {task.status_label}
                        </Badge>
                        {task.owner_type !== 'employee' && (
                          <Badge variant="violet">{task.owner_type.toUpperCase()} owned</Badge>
                        )}
                      </div>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {task.phase_label} · Owner: {task.responsible_name || task.owner_type} · Due {formatDate(task.due_date)}
                      </p>
                    </div>
                  </div>
                ))
              )}
            </CardBody>
          </Card>

          {/* Recently completed */}
          <Card>
            <CardHeader
              icon={CheckCircle2}
              iconTone="teal"
              title="Recently Completed Activities"
              subtitle={`Latest milestones completed out of ${stats.completed_tasks} total.`}
            />
            <CardBody className="divide-y divide-slate-100 py-2">
              {completed_activities.length === 0 ? (
                <EmptyState compact icon={Clock} title="No completed tasks yet" description="Start with your first Pre-Joining item in My Journey." />
              ) : (
                completed_activities.map((task) => (
                  <div key={task.id} className="flex items-center justify-between gap-3 py-2.5">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-600" />
                      <span className="text-xs font-medium text-[#292A27] truncate">{task.title}</span>
                    </div>
                    <span className="shrink-0 text-[11px] text-slate-400">
                      {formatDate(task.completed_at)}
                    </span>
                  </div>
                ))
              )}
            </CardBody>
          </Card>
        </div>

        {/* Right rail */}
        <div className="space-y-6">
          {/* Personal recommendations */}
          <Card>
            <CardHeader
              icon={Sparkles}
              iconTone="violet"
              title="Personal Recommendations"
              subtitle="Derived from your live tasks, docs, and feedback state."
            />
            <CardBody className="space-y-3">
              {recommendations.map((rec, i) => (
                <div key={i} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-xs font-semibold text-[#292A27]">{rec.title}</p>
                    <Badge variant={rec.priority === 'high' ? 'amber' : 'neutral'}>
                      {rec.priority}
                    </Badge>
                  </div>
                  <p className="text-[11px] text-slate-500 leading-relaxed">{rec.reason}</p>
                  <button
                    type="button"
                    onClick={() => navigate(rec.action_path)}
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-600 hover:text-blue-700 cursor-pointer"
                  >
                    {rec.action_label} <ArrowRight className="h-3 w-3" />
                  </button>
                </div>
              ))}
            </CardBody>
          </Card>

          {/* Manager & Buddy */}
          <Card>
            <CardHeader
              icon={Users}
              iconTone="teal"
              title="Manager & Buddy"
              subtitle="Your primary onboarding support contacts."
              action={
                <Button variant="ghost" size="sm" onClick={() => navigate('/employee/people')}>
                  All People
                </Button>
              }
            />
            <CardBody className="space-y-3">
              {profile.manager && (
                <div className="flex items-center gap-3 rounded-lg border border-slate-100 bg-slate-50/60 p-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#292A27] text-xs font-semibold text-[#FBFAF6]">
                    {profile.manager.full_name.split(' ').map((p) => p[0]).join('').slice(0, 2)}
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-[#292A27] truncate">{profile.manager.full_name}</p>
                    <p className="text-[11px] text-slate-500 truncate">Reporting Manager · {profile.manager.designation}</p>
                    <p className="text-[11px] text-blue-600 truncate">{profile.manager.email}</p>
                  </div>
                </div>
              )}
              {profile.buddy && (
                <div className="flex items-center gap-3 rounded-lg border border-slate-100 bg-slate-50/60 p-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-teal-600 text-xs font-semibold text-[#FBFAF6]">
                    {profile.buddy.full_name.split(' ').map((p) => p[0]).join('').slice(0, 2)}
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-[#292A27] truncate">{profile.buddy.full_name}</p>
                    <p className="text-[11px] text-slate-500 truncate">Onboarding Buddy · {profile.buddy.designation}</p>
                    <p className="text-[11px] text-teal-700 truncate">{profile.buddy.email}</p>
                  </div>
                </div>
              )}
            </CardBody>
          </Card>

          {/* Announcements */}
          <Card>
            <CardHeader
              icon={Megaphone}
              iconTone="blue"
              title="Onboarding Announcements"
              subtitle={`Organisation & ${profile.department} updates.`}
            />
            <CardBody className="space-y-3">
              {announcements.map((a) => (
                <div key={a.id} className="space-y-1 border-b border-slate-100 pb-3 last:border-b-0 last:pb-0">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-semibold text-[#292A27]">{a.title}</p>
                    <Badge variant={a.category === 'compliance' ? 'amber' : 'neutral'}>
                      {a.category}
                    </Badge>
                  </div>
                  <p className="text-[11px] text-slate-500 leading-relaxed">{a.body}</p>
                </div>
              ))}
            </CardBody>
          </Card>

          {/* Quick links */}
          <Card>
            <CardBody className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs text-slate-600">
                <FileText className="h-4 w-4 text-slate-400" />
                <span>{stats.pending_documents} document{stats.pending_documents === 1 ? '' : 's'} pending upload</span>
              </div>
              <Button variant="secondary" size="sm" onClick={() => navigate('/employee/documents')}>
                Upload
              </Button>
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  )
}
