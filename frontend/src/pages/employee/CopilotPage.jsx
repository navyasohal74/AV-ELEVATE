import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sparkles, Send, BookOpen, ArrowRight, Info, User, AlertCircle } from 'lucide-react'
import { employeeService } from '../../services/employeeService'
import { useEmployeeData } from '../../hooks/useEmployeeData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function CopilotPage() {
  const navigate = useNavigate()
  const fetcher = useCallback((id) => employeeService.getCopilotContext(id), [])
  const { data, loading, error, refetch } = useEmployeeData(fetcher)
  const [draft, setDraft] = useState('')
  const [pendingNotice, setPendingNotice] = useState(null)

  const handleSendAttempt = (e) => {
    e.preventDefault()
    if (!draft.trim()) return
    setPendingNotice(
      'Live Gemini API & RAG responses will be activated in Phase 5. NEXORA 90 intentionally does not display fake or hardcoded AI answers.',
    )
    setDraft('')
  }

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <Skeleton className="h-80 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load Copilot context" description={error} action={<Button variant="primary" size="sm" onClick={refetch}>Retry</Button>} /></CardBody></Card>
    )
  }

  if (!data) return null

  const { employee_context: ctx, stats, recommended_actions, relevant_resources, suggested_questions, ai_status_message } = data

  return (
    <div className="space-y-6">
      <SectionHeader
        title="AI Onboarding Copilot"
        subtitle="Context-aware workspace connected to your live database record and approved policy catalog. Gemini + RAG activation is scheduled for Phase 5."
        badge="Live AI · Phase 5"
        badgeVariant="violet"
      />

      <div className="flex items-start gap-3 rounded-xl border border-violet-200 bg-violet-50/70 px-4 py-3 text-xs text-violet-950">
        <Info className="h-4 w-4 shrink-0 mt-0.5 text-violet-600" />
        <div>
          <span className="font-semibold">Honest integration status: </span>
          {ai_status_message}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Conversation panel */}
        <Card className="lg:col-span-2 flex flex-col">
          <CardHeader
            icon={Sparkles}
            iconTone="violet"
            title="Copilot Conversation"
            subtitle="Ready for Gemini + RAG streaming in Phase 5."
            action={<Badge variant="violet">No Fake AI</Badge>}
          />
          <CardBody className="flex flex-1 flex-col justify-between gap-6">
            <div className="space-y-4">
              <EmptyState
                compact
                icon={Sparkles}
                title="AI engine awaiting Phase 5 activation"
                description="Your live employee context, tasks, and approved policy references are already wired into this endpoint (GET /api/v1/employee/{id}/copilot/context)."
              />

              <div className="space-y-2">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Suggested Questions (prepared for Phase 5)
                </p>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {suggested_questions.map((q) => (
                    <button
                      key={q}
                      type="button"
                      onClick={() => setDraft(q)}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-left text-xs text-slate-700 hover:border-violet-300 hover:bg-violet-50/40 cursor-pointer transition-colors"
                    >
                      &ldquo;{q}&rdquo;
                    </button>
                  ))}
                </div>
              </div>

              {pendingNotice && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
                  {pendingNotice}
                </div>
              )}
            </div>

            <form onSubmit={handleSendAttempt} className="flex items-center gap-2 border-t border-slate-100 pt-4">
              <input
                type="text"
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                placeholder="Ask about your tasks, policies, or upcoming milestones (live AI in Phase 5)…"
                className="h-10 flex-1 rounded-lg border border-slate-200 bg-white px-3.5 text-xs text-[#0F172A] focus:border-violet-500 focus:outline-none focus:ring-2 focus:ring-violet-500/20"
              />
              <Button variant="primary" size="md" type="submit" disabled={!draft.trim()}>
                <Send className="h-3.5 w-3.5" />
                Send
              </Button>
            </form>
          </CardBody>
        </Card>

        {/* Live Context Rail */}
        <div className="space-y-6">
          <Card>
            <CardHeader icon={User} iconTone="blue" title="Live Employee Context" subtitle="Authorised DB payload sent to Phase 5 Copilot." />
            <CardBody className="space-y-2 text-xs">
              <div className="flex justify-between"><span className="text-slate-500">Employee</span><span className="font-semibold text-[#0F172A]">{ctx.full_name}</span></div>
              <div className="flex justify-between"><span className="text-slate-500">Department</span><span className="text-[#0F172A]">{ctx.department}</span></div>
              <div className="flex justify-between"><span className="text-slate-500">Role</span><span className="text-[#0F172A]">{ctx.designation}</span></div>
              <div className="flex justify-between"><span className="text-slate-500">Phase</span><span className="text-[#0F172A]">{ctx.current_phase_label}</span></div>
              <div className="flex justify-between"><span className="text-slate-500">Progress</span><span className="font-semibold text-blue-700">{ctx.progress_percent}% ({stats.completed_tasks}/{stats.total_tasks})</span></div>
              <div className="flex justify-between"><span className="text-slate-500">Manager</span><span className="text-[#0F172A]">{ctx.manager?.full_name || '—'}</span></div>
            </CardBody>
          </Card>

          <Card>
            <CardHeader icon={Sparkles} iconTone="teal" title="Recommended Next Actions" />
            <CardBody className="space-y-2.5">
              {recommended_actions.map((rec, i) => (
                <div key={i} className="rounded-lg border border-slate-200 bg-slate-50/70 p-2.5 space-y-1">
                  <p className="text-xs font-semibold text-[#0F172A]">{rec.title}</p>
                  <button
                    type="button"
                    onClick={() => navigate(rec.action_path)}
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-600 cursor-pointer"
                  >
                    {rec.action_label} <ArrowRight className="h-3 w-3" />
                  </button>
                </div>
              ))}
            </CardBody>
          </Card>

          <Card>
            <CardHeader icon={BookOpen} iconTone="slate" title="Policy & Learning References" subtitle="RAG sources indexed in Phase 5." />
            <CardBody className="space-y-2">
              {relevant_resources.map((res) => (
                <div key={res.id} className="flex items-center justify-between gap-2 text-xs">
                  <span className="truncate text-slate-700">{res.title}</span>
                  <Badge variant={res.progress_status === 'completed' ? 'teal' : 'neutral'}>
                    {res.progress_status === 'completed' ? 'Done' : 'Open'}
                  </Badge>
                </div>
              ))}
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  )
}
