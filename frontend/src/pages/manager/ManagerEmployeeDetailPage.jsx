import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  Route,
  Lock,
  Target,
  UserCheck,
  Eye,
  MessageSquareHeart,
  CheckCircle2,
  AlertCircle,
  Plus,
} from 'lucide-react'
import { managerService } from '../../services/managerService'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function ManagerEmployeeDetailPage() {
  const { employeeId } = useParams()
  const navigate = useNavigate()
  const { activeManagerId, triggerEmployeeRefresh } = useRole()
  const [data, setData] = useState(null)
  const [candidates, setCandidates] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)

  const [newGoal, setNewGoal] = useState({ title: '', goal_type: 'role_expectation', phase: 'day_30_90' })
  const [newShadow, setNewShadow] = useState({ mentor_name: '', topic: '', scheduled_date: '' })
  const [obsText, setObsText] = useState('')
  const [obsRating, setObsRating] = useState(4)
  const [obsType, setObsType] = useState('day_30')

  const loadDetail = useCallback(async () => {
    if (!activeManagerId || !employeeId) return
    setLoading(true)
    setError(null)
    try {
      const [detail, cands] = await Promise.all([
        managerService.getEmployeeDetail(activeManagerId, Number(employeeId)),
        managerService.getBuddyCandidates(),
      ])
      setData(detail)
      setCandidates(cands)
    } catch (err) {
      setError(err?.message || 'Unable to load employee detail.')
    } finally {
      setLoading(false)
    }
  }, [activeManagerId, employeeId])

  useEffect(() => {
    loadDetail()
  }, [loadDetail])

  const handleTaskUpdate = async (taskId, status) => {
    setNotice(null)
    try {
      const res = await managerService.updateTaskStatus(activeManagerId, Number(employeeId), taskId, status)
      setNotice({
        type: 'success',
        text: `Updated manager task "${res.task.title}" to ${res.task.status_label}. Employee progress recalculated to ${res.overall_progress_percent}% (synced across Employee & HR dashboards).`,
      })
      await loadDetail()
      triggerEmployeeRefresh()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Task update blocked.' })
    }
  }

  const handleAssignBuddy = async (buddyId) => {
    setNotice(null)
    try {
      await managerService.assignBuddy(activeManagerId, Number(employeeId), Number(buddyId))
      setNotice({ type: 'success', text: 'Buddy assignment updated.' })
      await loadDetail()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Could not assign buddy.' })
    }
  }

  const handleCreateGoal = async (e) => {
    e.preventDefault()
    if (!newGoal.title.trim()) return
    try {
      await managerService.createGoal(activeManagerId, Number(employeeId), newGoal)
      setNewGoal({ title: '', goal_type: 'role_expectation', phase: 'day_30_90' })
      setNotice({ type: 'success', text: 'Goal added to employee development plan.' })
      await loadDetail()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Could not create goal.' })
    }
  }

  const handleAddShadow = async (e) => {
    e.preventDefault()
    if (!newShadow.mentor_name.trim() || !newShadow.topic.trim()) return
    try {
      await managerService.addShadowing(activeManagerId, Number(employeeId), {
        mentor_name: newShadow.mentor_name,
        topic: newShadow.topic,
        scheduled_date: newShadow.scheduled_date || null,
      })
      setNewShadow({ mentor_name: '', topic: '', scheduled_date: '' })
      setNotice({ type: 'success', text: 'Role-shadowing session scheduled.' })
      await loadDetail()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Could not schedule shadowing.' })
    }
  }

  const handleShadowStatus = async (sessionId, status) => {
    try {
      await managerService.updateShadowing(activeManagerId, Number(employeeId), sessionId, { status })
      await loadDetail()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Could not update shadowing session.' })
    }
  }

  const handleAddObservation = async (e) => {
    e.preventDefault()
    if (!obsText.trim()) return
    try {
      await managerService.addObservation(activeManagerId, Number(employeeId), {
        observation: obsText,
        rating: obsRating,
        review_type: obsType,
      })
      setObsText('')
      setNotice({ type: 'success', text: 'Manager feedback / observation saved.' })
      await loadDetail()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Could not save observation.' })
    }
  }

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card>
        <CardBody>
          <EmptyState
            icon={AlertCircle}
            title="Access restricted or employee not found"
            description={error}
            action={<Button variant="primary" size="sm" onClick={() => navigate('/manager/team')}>Back to Team</Button>}
          />
        </CardBody>
      </Card>
    )
  }

  if (!data) return null

  const { profile, phases, development, buddy, shadowing_sessions, reviews } = data

  return (
    <div className="space-y-6">
      <SectionHeader
        title={profile.full_name}
        subtitle={`${profile.designation} · ${profile.department} · ${profile.current_phase_label} · ${profile.progress_percent}% Complete`}
        badge={profile.manager_feedback_pending ? 'Feedback Pending' : profile.health_status.replace('_', ' ').toUpperCase()}
        badgeVariant={profile.manager_feedback_pending ? 'amber' : 'teal'}
        actions={
          <Button variant="secondary" size="sm" onClick={() => navigate('/manager/team')}>
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Team
          </Button>
        }
      />

      {notice && (
        <div className={`flex items-center gap-2 rounded-xl border px-4 py-3 text-xs font-medium ${notice.type === 'success' ? 'border-teal-200 bg-teal-50 text-teal-900' : 'border-rose-200 bg-rose-50 text-rose-900'}`}>
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{notice.text}</span>
        </div>
      )}

      {/* Journey tasks (manager-owned editable; others strictly read-only) */}
      <Card>
        <CardHeader
          icon={Route}
          iconTone="violet"
          title="Onboarding Journey & Manager-Owned Tasks"
          subtitle="Managers can only update MANAGER-owned tasks. Employee-owned and HR-owned tasks are protected."
        />
        <CardBody className="space-y-5">
          <ProgressBar value={profile.progress_percent} tone={profile.progress_percent >= 75 ? 'teal' : 'violet'} height="h-2.5" label="Overall Onboarding Progress (Shared SQLite Record)" />
          {phases.map((phase) => (
            <div key={phase.phase} className="space-y-2">
              <div className="flex items-center justify-between">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">{phase.label} ({phase.completed_tasks}/{phase.total_tasks})</h4>
                <span className="text-xs text-slate-400">{phase.progress_percent}%</span>
              </div>
              <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-[#FBFAF6]">
                {phase.tasks.map((task) => {
                  const isManagerOwned = task.owner_type === 'manager'
                  return (
                    <div key={task.id} className={`flex flex-col gap-2 px-4 py-3 sm:flex-row sm:items-center sm:justify-between ${isManagerOwned ? 'bg-violet-50/30' : ''}`}>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-xs font-semibold text-[#292A27]">{task.title}</span>
                          <Badge variant={isManagerOwned ? 'violet' : 'neutral'}>
                            {!isManagerOwned && <Lock className="h-2.5 w-2.5" />}
                            {task.owner_type.toUpperCase()}
                          </Badge>
                          {task.depends_on_task_title && !task.dependency_met && (
                            <Badge variant="amber">Depends on: {task.depends_on_task_title}</Badge>
                          )}
                        </div>
                        <p className="mt-0.5 text-[11px] text-slate-500">Due: {task.due_date || '—'} · Owner: {task.responsible_name || task.owner_type}</p>
                      </div>
                      {isManagerOwned ? (
                        <select
                          aria-label={`Manager status for ${task.title}`}
                          value={task.status}
                          onChange={(e) => handleTaskUpdate(task.id, e.target.value)}
                          className="h-8 rounded-lg border border-violet-300 bg-[#FBFAF6] px-2.5 text-xs font-medium text-violet-900 cursor-pointer"
                        >
                          <option value="pending">NOT STARTED</option>
                          <option value="in_progress">IN PROGRESS</option>
                          <option value="completed">COMPLETED</option>
                        </select>
                      ) : (
                        <Badge variant={task.status === 'completed' ? 'teal' : task.status === 'in_progress' ? 'blue' : 'neutral'}>
                          {task.status_label}
                        </Badge>
                      )}
                    </div>
                  )
                })}
              </div>
            </div>
          ))}
        </CardBody>
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Goals */}
        <Card>
          <CardHeader icon={Target} iconTone="blue" title="Goals & Development Plan" subtitle="Set and monitor role expectations." />
          <CardBody className="space-y-4">
            <form onSubmit={handleCreateGoal} className="flex gap-2">
              <input
                type="text"
                value={newGoal.title}
                onChange={(e) => setNewGoal({ ...newGoal, title: e.target.value })}
                placeholder="Add new role expectation or goal…"
                className="h-9 flex-1 rounded-lg border border-slate-200 px-3 text-xs"
              />
              <Button variant="primary" size="sm" type="submit"><Plus className="h-3.5 w-3.5" />Add</Button>
            </form>
            <div className="space-y-2.5">
              {development.goals.map((g) => (
                <div key={g.id} className="rounded-lg border border-slate-200 p-3 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-[#292A27]">{g.title}</span>
                    <Badge variant={g.status === 'completed' ? 'teal' : 'neutral'}>{g.progress_percent}%</Badge>
                  </div>
                  <ProgressBar value={g.progress_percent} tone="blue" height="h-1.5" />
                </div>
              ))}
            </div>
          </CardBody>
        </Card>

        {/* Buddy & Shadowing */}
        <div className="space-y-6">
          <Card>
            <CardHeader icon={UserCheck} iconTone="teal" title="Buddy Coordination" subtitle="Assign or update onboarding buddy." />
            <CardBody className="space-y-3">
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs text-slate-600">Current buddy: <strong className="text-[#292A27]">{buddy?.full_name || 'Unassigned'}</strong></span>
                <select
                  value={buddy?.id || ''}
                  onChange={(e) => handleAssignBuddy(e.target.value)}
                  className="h-8 rounded-lg border border-slate-200 bg-[#FBFAF6] px-2.5 text-xs"
                >
                  <option value="" disabled>Select buddy…</option>
                  {candidates.filter((c) => c.id !== profile.id).map((c) => (
                    <option key={c.id} value={c.id}>{c.full_name} ({c.department})</option>
                  ))}
                </select>
              </div>
            </CardBody>
          </Card>

          <Card>
            <CardHeader icon={Eye} iconTone="violet" title="Role Shadowing Management" />
            <CardBody className="space-y-3">
              <form onSubmit={handleAddShadow} className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                <input required placeholder="Mentor name" value={newShadow.mentor_name} onChange={(e) => setNewShadow({ ...newShadow, mentor_name: e.target.value })} className="h-8 rounded-lg border border-slate-200 px-2.5 text-xs" />
                <input required placeholder="Shadowing topic" value={newShadow.topic} onChange={(e) => setNewShadow({ ...newShadow, topic: e.target.value })} className="h-8 rounded-lg border border-slate-200 px-2.5 text-xs" />
                <Button variant="secondary" size="sm" type="submit">Schedule</Button>
              </form>
              <div className="divide-y divide-slate-100">
                {shadowing_sessions.map((s) => (
                  <div key={s.id} className="flex items-center justify-between gap-2 py-2 text-xs">
                    <div className="min-w-0">
                      <p className="font-medium text-[#292A27] truncate">{s.topic}</p>
                      <p className="text-[11px] text-slate-500">{s.mentor_name}</p>
                    </div>
                    <select
                      value={s.status}
                      onChange={(e) => handleShadowStatus(s.id, e.target.value)}
                      className="h-7 rounded border border-slate-200 bg-[#FBFAF6] px-2 text-[11px]"
                    >
                      <option value="pending">Pending</option>
                      <option value="in_progress">In Progress</option>
                      <option value="completed">Completed</option>
                    </select>
                  </div>
                ))}
              </div>
            </CardBody>
          </Card>
        </div>
      </div>

      {/* Manager observations & feedback history */}
      <Card>
        <CardHeader icon={MessageSquareHeart} iconTone="amber" title="Manager Observations & Milestone Feedback" />
        <CardBody className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <form onSubmit={handleAddObservation} className="space-y-3">
            <div className="flex gap-3">
              <select value={obsType} onChange={(e) => setObsType(e.target.value)} className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs">
                <option value="day_30">30-Day Observation</option>
                <option value="day_90">90-Day Review Note</option>
              </select>
              <select value={obsRating} onChange={(e) => setObsRating(Number(e.target.value))} className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs">
                {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>Rating: {n}/5</option>)}
              </select>
            </div>
            <textarea
              required
              rows={3}
              value={obsText}
              onChange={(e) => setObsText(e.target.value)}
              placeholder="Document strengths, growth areas, and discussion notes…"
              className="w-full rounded-lg border border-slate-200 p-3 text-xs"
            />
            <Button variant="primary" size="sm" type="submit">Save Manager Feedback</Button>
          </form>

          <div className="space-y-2.5">
            {reviews.length === 0 ? (
              <EmptyState compact icon={MessageSquareHeart} title="No observations saved yet" description="Logged feedback appears in the employee's review history." />
            ) : (
              reviews.map((r) => (
                <div key={r.id} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <Badge variant="blue">{r.review_type.toUpperCase()}</Badge>
                    {r.rating && <span className="font-semibold text-[#292A27]">{r.rating}/5</span>}
                  </div>
                  <p className="text-slate-700">{r.summary}</p>
                </div>
              ))
            )}
          </div>
        </CardBody>
      </Card>
    </div>
  )
}
