import { useCallback, useEffect, useState } from 'react'
import { Activity, MessageSquareHeart, ShieldCheck, AlertCircle, CheckCircle2 } from 'lucide-react'
import { hrService } from '../../services/hrService'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function HRHealthPage() {
  const { refreshTick } = useRole()
  const [health, setHealth] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [h, f] = await Promise.all([
        hrService.getHealthIndicators(),
        hrService.getFeedbackSummary(),
      ])
      setHealth(h)
      setFeedback(f)
    } catch (err) {
      setError(err?.message || 'Unable to load health indicators.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load, refreshTick])

  if (loading && !health) return <Skeleton className="h-96 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load health data" description={error} /></CardBody></Card>

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Onboarding Health & Feedback Insights"
        subtitle="Transparent rule-based health indicators with underlying evidence plus confidential cohort survey summaries."
        badge={`${health?.total_alerts || 0} Active Alert${health?.total_alerts === 1 ? '' : 's'}`}
        badgeVariant="amber"
      />

      <Card>
        <CardHeader icon={Activity} iconTone="amber" title="Rule-Based Health Alerts" subtitle={health?.methodology} />
        <CardBody className="space-y-3">
          {(health?.alerts || []).length === 0 ? (
            <EmptyState compact icon={CheckCircle2} title="No health warnings detected" description="All onboarding rules are currently satisfied." />
          ) : (
            health.alerts.map((a, idx) => (
              <div key={idx} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold text-[#0F172A]">{a.employee_name}</span>
                    <Badge variant="neutral">{a.department}</Badge>
                    <Badge variant="blue">{a.category}</Badge>
                    <Badge variant="violet">Owner: {a.owner_type.toUpperCase()}</Badge>
                  </div>
                  <Badge variant={a.severity === 'high' ? 'rose' : 'amber'}>{a.severity.toUpperCase()}</Badge>
                </div>
                <p className="text-xs text-slate-700">{a.summary}</p>
                <div className="rounded-lg bg-white border border-slate-100 p-2.5">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400 mb-1">Supporting Evidence</p>
                  <ul className="list-disc pl-4 space-y-0.5 text-[11px] text-slate-600">
                    {a.evidence.map((ev, i) => <li key={i}>{ev}</li>)}
                  </ul>
                </div>
              </div>
            ))
          )}
        </CardBody>
      </Card>

      <Card>
        <CardHeader
          icon={MessageSquareHeart}
          iconTone="teal"
          title="Confidential Feedback & Survey Insights"
          subtitle={feedback?.confidentiality_note}
          action={<Badge variant="teal"><ShieldCheck className="h-3 w-3" />Anonymised</Badge>}
        />
        <CardBody className="space-y-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-200 p-4">
              <p className="text-xs text-slate-500">Total Responses</p>
              <p className="mt-1 font-display text-2xl font-bold text-[#0F172A]">{feedback?.total_responses ?? 0}</p>
            </div>
            <div className="rounded-xl border border-slate-200 p-4">
              <p className="text-xs text-slate-500">Avg Satisfaction</p>
              <p className="mt-1 font-display text-2xl font-bold text-teal-700">{feedback?.avg_satisfaction ?? '—'}</p>
            </div>
            <div className="rounded-xl border border-slate-200 p-4">
              <p className="text-xs text-slate-500">Avg Role Clarity</p>
              <p className="mt-1 font-display text-2xl font-bold text-blue-700">{feedback?.avg_clarity ?? '—'}</p>
            </div>
          </div>

          {feedback?.total_responses === 0 ? (
            <EmptyState compact icon={MessageSquareHeart} title="No feedback submissions yet" description="Once employees submit feedback or 30/90-day surveys, anonymous ratings and patterns appear here automatically." />
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="space-y-2">
                <p className="text-xs font-semibold text-[#0F172A]">By Category</p>
                {feedback.by_category.map((c) => (
                  <div key={c.category} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                    <span className="font-medium uppercase">{c.category}</span>
                    <span className="text-slate-600">{c.responses} resp · Sat {c.avg_satisfaction}/5 · Clarity {c.avg_clarity}/5</span>
                  </div>
                ))}
              </div>
              <div className="space-y-2">
                <p className="text-xs font-semibold text-[#0F172A]">Recent Anonymous Comments</p>
                {feedback.recent_anonymous.map((r) => (
                  <div key={r.id} className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs space-y-0.5">
                    <div className="flex justify-between text-[11px] text-slate-500">
                      <span>{r.department} · {r.category}</span>
                      <span>Sat {r.satisfaction_score}/5</span>
                    </div>
                    {r.comment && <p className="text-slate-700 italic">&ldquo;{r.comment}&rdquo;</p>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  )
}
