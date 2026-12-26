import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { TrendingUp, Plus, Target, BookOpen, ArrowRight, AlertCircle } from 'lucide-react'
import { employeeService } from '../../services/employeeService'
import { useEmployeeData } from '../../hooks/useEmployeeData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function DevelopmentPage() {
  const navigate = useNavigate()
  const fetcher = useCallback((id) => employeeService.getDevelopment(id), [])
  const { data, loading, error, refetch, activeEmployeeId } = useEmployeeData(fetcher)
  const [showAdd, setShowAdd] = useState(false)
  const [newGoal, setNewGoal] = useState({ title: '', description: '', goal_type: 'personal_goal', phase: 'day_30_90' })
  const [editingGoal, setEditingGoal] = useState(null)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState(null)

  const handleCreateGoal = async (e) => {
    e.preventDefault()
    if (!newGoal.title.trim()) return
    setSaving(true)
    setNotice(null)
    try {
      await employeeService.createGoal(activeEmployeeId, newGoal)
      setNewGoal({ title: '', description: '', goal_type: 'personal_goal', phase: 'day_30_90' })
      setShowAdd(false)
      setNotice({ type: 'success', text: 'New development goal added.' })
      refetch()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Could not add goal.' })
    } finally {
      setSaving(false)
    }
  }

  const handleSaveGoalUpdate = async (e) => {
    e.preventDefault()
    if (!editingGoal) return
    setSaving(true)
    setNotice(null)
    try {
      await employeeService.updateGoal(activeEmployeeId, editingGoal.id, {
        progress_percent: Number(editingGoal.progress_percent),
        self_reflection: editingGoal.self_reflection || '',
        discussion_notes: editingGoal.discussion_notes || '',
      })
      setEditingGoal(null)
      setNotice({ type: 'success', text: 'Goal progress & reflection saved.' })
      refetch()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Could not update goal.' })
    } finally {
      setSaving(false)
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
      <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load development plan" description={error} action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>} /></CardBody></Card>
    )
  }

  if (!data) return null

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Employee Development"
        subtitle={`Role expectations, personal goals, competencies, and self-reflection for ${data.designation} (${data.department}).`}
        badge={`${data.average_progress}% Avg Progress`}
        badgeVariant="violet"
        actions={
          <Button variant="primary" size="sm" onClick={() => setShowAdd(true)}>
            <Plus className="h-3.5 w-3.5" />
            Add Personal Goal
          </Button>
        }
      />

      {notice && (
        <div className={`rounded-xl border px-4 py-3 text-xs font-medium ${notice.type === 'success' ? 'border-teal-200 bg-teal-50 text-teal-900' : 'border-rose-200 bg-rose-50 text-rose-900'}`}>
          {notice.text}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          {data.goals.map((goal) => (
            <Card key={goal.id}>
              <CardBody className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="violet">{goal.goal_type.replace('_', ' ').toUpperCase()}</Badge>
                      <Badge variant={goal.status === 'completed' ? 'teal' : goal.status === 'in_progress' ? 'blue' : 'neutral'}>
                        {goal.status_label}
                      </Badge>
                      <span className="text-[11px] text-slate-400">{goal.phase_label}</span>
                    </div>
                    <h3 className="text-sm font-semibold text-[#292A27]">{goal.title}</h3>
                  </div>
                  {goal.employee_editable && (
                    <Button variant="secondary" size="sm" onClick={() => setEditingGoal({ ...goal })}>
                      Update
                    </Button>
                  )}
                </div>

                <ProgressBar value={goal.progress_percent} tone={goal.progress_percent === 100 ? 'teal' : 'violet'} height="h-2" label="Goal progress" />

                {goal.self_reflection && (
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-3 text-xs text-slate-700">
                    <span className="font-semibold text-[#292A27]">Self-reflection: </span>
                    {goal.self_reflection}
                  </div>
                )}
                {goal.discussion_notes && (
                  <div className="rounded-lg bg-blue-50/50 border border-blue-100 p-3 text-xs text-blue-900">
                    <span className="font-semibold">Discussion prep: </span>
                    {goal.discussion_notes}
                  </div>
                )}
              </CardBody>
            </Card>
          ))}
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader icon={BookOpen} iconTone="teal" title="Recommended Learning" subtitle="Incomplete modules aligned with your role." />
            <CardBody className="space-y-3">
              {data.recommended_learning.length === 0 ? (
                <p className="text-xs text-slate-500">All available learning modules are completed!</p>
              ) : (
                data.recommended_learning.map((res) => (
                  <div key={res.id} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 space-y-1.5">
                    <p className="text-xs font-semibold text-[#292A27]">{res.title}</p>
                    <div className="flex items-center justify-between text-[11px] text-slate-500">
                      <span>{res.category} · {res.duration_minutes}m</span>
                      <button
                        type="button"
                        onClick={() => navigate('/employee/resources')}
                        className="inline-flex items-center gap-1 font-medium text-blue-600 cursor-pointer"
                      >
                        Open <ArrowRight className="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </CardBody>
          </Card>

          <Card>
            <CardHeader icon={TrendingUp} iconTone="violet" title="Overall Development" subtitle="Average progress across all tracked goals." />
            <CardBody className="space-y-2">
              <p className="font-sans text-3xl font-bold text-[#292A27]">{data.average_progress}%</p>
              <ProgressBar value={data.average_progress} tone="violet" height="h-2" />
            </CardBody>
          </Card>
        </div>
      </div>

      {/* Add goal modal */}
      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40">
          <form onSubmit={handleCreateGoal} className="w-full max-w-md rounded-2xl border border-slate-200 bg-[#FBFAF6] p-6 shadow-xl space-y-4">
            <h2 className="text-base font-bold text-[#292A27] flex items-center gap-2"><Target className="h-4 w-4 text-violet-600" /> Add Development Goal</h2>
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-700">Goal Title</label>
              <input required value={newGoal.title} onChange={(e) => setNewGoal({ ...newGoal, title: e.target.value })} placeholder="e.g. Lead a cross-team knowledge share" className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1">
                <label className="text-xs font-medium text-slate-700">Type</label>
                <select value={newGoal.goal_type} onChange={(e) => setNewGoal({ ...newGoal, goal_type: e.target.value })} className="h-9 w-full rounded-lg border border-slate-200 px-2.5 text-xs bg-[#FBFAF6]">
                  <option value="personal_goal">Personal Goal</option>
                  <option value="skill">Skill to Develop</option>
                  <option value="competency">Competency</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-slate-700">Phase</label>
                <select value={newGoal.phase} onChange={(e) => setNewGoal({ ...newGoal, phase: e.target.value })} className="h-9 w-full rounded-lg border border-slate-200 px-2.5 text-xs bg-[#FBFAF6]">
                  <option value="day_1_30">Day 1–30</option>
                  <option value="day_30_90">Day 30–90</option>
                </select>
              </div>
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-700">Description</label>
              <textarea rows={2} value={newGoal.description} onChange={(e) => setNewGoal({ ...newGoal, description: e.target.value })} className="w-full rounded-lg border border-slate-200 p-2.5 text-xs" />
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="secondary" size="sm" onClick={() => setShowAdd(false)}>Cancel</Button>
              <Button variant="primary" size="sm" type="submit" disabled={saving}>{saving ? 'Saving…' : 'Create Goal'}</Button>
            </div>
          </form>
        </div>
      )}

      {/* Update goal modal */}
      {editingGoal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40">
          <form onSubmit={handleSaveGoalUpdate} className="w-full max-w-md rounded-2xl border border-slate-200 bg-[#FBFAF6] p-6 shadow-xl space-y-4">
            <h2 className="text-base font-bold text-[#292A27]">Update Goal Progress</h2>
            <p className="text-xs text-slate-500">{editingGoal.title}</p>
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-700">Progress: {editingGoal.progress_percent}%</label>
              <input type="range" min={0} max={100} step={5} value={editingGoal.progress_percent} onChange={(e) => setEditingGoal({ ...editingGoal, progress_percent: e.target.value })} className="w-full accent-violet-600" />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-700">Self-Reflection</label>
              <textarea rows={3} value={editingGoal.self_reflection || ''} onChange={(e) => setEditingGoal({ ...editingGoal, self_reflection: e.target.value })} className="w-full rounded-lg border border-slate-200 p-2.5 text-xs" placeholder="Key wins, challenges, learnings…" />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-700">Discussion Preparation Notes</label>
              <textarea rows={2} value={editingGoal.discussion_notes || ''} onChange={(e) => setEditingGoal({ ...editingGoal, discussion_notes: e.target.value })} className="w-full rounded-lg border border-slate-200 p-2.5 text-xs" placeholder="Questions for your next manager 1:1…" />
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="secondary" size="sm" onClick={() => setEditingGoal(null)}>Cancel</Button>
              <Button variant="primary" size="sm" type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save Update'}</Button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
