import { useCallback, useEffect, useState } from 'react'
import { ShieldCheck, CheckCircle2, XCircle, Play, History, X, AlertCircle, Sparkles, TrendingUp, Clock } from 'lucide-react'
import { interventionService } from '../../services/interventionService'
import { hrService } from '../../services/hrService'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function HRInterventionsPage() {
  const [data, setData] = useState(null)
  const [owners, setOwners] = useState([])
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [notes, setNotes] = useState({})
  const [notice, setNotice] = useState(null)
  const [auditModal, setAuditModal] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [summary, ownerList] = await Promise.all([
        interventionService.getHrSummary(filter),
        hrService.getOwners(),
      ])
      setData(summary)
      setOwners(ownerList)
    } catch (err) {
      setError(err?.message || 'Unable to load HR interventions.')
    } finally {
      setLoading(false)
    }
  }, [filter])

  useEffect(() => {
    load()
  }, [load])

  const handleDecision = async (id, action, ownerUserId = null) => {
    setNotice(null)
    try {
      const updated = await interventionService.decide(id, action, {
        note: notes[id] || null,
        ownerUserId,
      })
      setNotice({ type: 'success', text: `Intervention #${id} updated -> ${updated.status.replace('_', ' ').toUpperCase()}.` })
      await load()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Action failed.' })
    }
  }

  const openAudit = async (item) => {
    const res = await interventionService.getAuditHistory(item.id)
    setAuditModal({ title: item.problem_summary, history: res.history || [] })
  }

  if (loading && !data) return <Skeleton className="h-80 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load interventions" description={error} /></CardBody></Card>

  const metrics = data?.metrics || {}
  const items = data?.interventions || []

  return (
    <div className="space-y-6">
      <SectionHeader
        title="HR Intervention Centre & Outcomes"
        subtitle="Organisation-wide governance, evidence review, safe execution tracking, and outcome metrics."
        badge={`${metrics.awaiting_approval ?? 0} Pending`}
        badgeVariant="violet"
        actions={
          <select value={filter} onChange={(e) => setFilter(e.target.value)} className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs">
            <option value="all">All Statuses</option>
            <option value="awaiting_approval">Awaiting Approval</option>
            <option value="changes_requested">Changes Requested</option>
            <option value="approved">Approved</option>
            <option value="executed">Executed</option>
            <option value="resolved">Resolved</option>
            <option value="rejected">Rejected</option>
          </select>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Approval Rate" value={metrics.approval_rate_percent !== null ? `${metrics.approval_rate_percent}%` : '—'} helper={`Rejection rate: ${metrics.rejection_rate_percent !== null ? `${metrics.rejection_rate_percent}%` : '—'}`} icon={ShieldCheck} tone="violet" />
        <MetricCard label="Executed Safely" value={metrics.executed_count ?? 0} helper={`${metrics.resolved_count ?? 0} resolved`} icon={Play} tone="blue" />
        <MetricCard label="Avg Resolution Time" value={metrics.avg_resolution_hours !== null ? `${metrics.avg_resolution_hours}h` : '—'} helper="From resolved timestamps" icon={Clock} tone="teal" />
        <MetricCard label="Avg Progress Delta" value={metrics.avg_progress_delta_percent !== null ? `${metrics.avg_progress_delta_percent >= 0 ? '+' : ''}${metrics.avg_progress_delta_percent}%` : '—'} helper="Correlation only" icon={TrendingUp} tone="amber" />
      </div>

      {notice && (
        <div className={`rounded-xl border px-4 py-3 text-xs font-medium ${notice.type === 'success' ? 'border-teal-200 bg-teal-50 text-teal-900' : 'border-rose-200 bg-rose-50 text-rose-900'}`}>
          {notice.text}
        </div>
      )}

      <div className="space-y-4">
        {items.length === 0 ? (
          <Card><CardBody><EmptyState icon={ShieldCheck} title="No interventions match this filter" description="Switch status filter to view all records." /></CardBody></Card>
        ) : (
          items.map((i) => (
            <Card key={i.id}>
              <CardBody className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <Badge variant={i.status === 'awaiting_approval' ? 'amber' : i.status === 'resolved' ? 'teal' : i.status === 'rejected' ? 'rose' : 'violet'}>
                        {i.status.replace('_', ' ').toUpperCase()}
                      </Badge>
                      <Badge variant="neutral">{i.department}</Badge>
                      {i.ai_generated && <Badge variant="violet"><Sparkles className="h-2.5 w-2.5" />AI Proposed</Badge>}
                      <span className="text-xs text-slate-500">{i.employee_name}</span>
                    </div>
                    <h3 className="text-sm font-bold text-[#292A27]">{i.problem_summary}</h3>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button variant="ghost" size="sm" onClick={() => openAudit(i)}>
                      <History className="h-3.5 w-3.5" /> Audit
                    </Button>
                    <select
                      value={i.owner_user_id || ''}
                      onChange={(e) => handleDecision(i.id, i.status === 'awaiting_approval' ? 'approve' : 'resolve', e.target.value)}
                      disabled={i.status === 'resolved' || i.status === 'rejected'}
                      className="h-8 rounded-lg border border-slate-200 bg-[#FBFAF6] px-2 text-xs"
                    >
                      <option value="">Owner…</option>
                      {owners.map((o) => <option key={o.id} value={o.id}>{o.full_name}</option>)}
                    </select>
                  </div>
                </div>

                {i.evidence?.length > 0 && (
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-3 text-xs text-slate-600">
                    <strong className="text-[#292A27]">Verified Evidence: </strong>{i.evidence.join(' · ')}
                  </div>
                )}
                <div className="rounded-lg bg-violet-50/50 border border-violet-100 p-3 text-xs text-violet-950">
                  <strong>Recommended Action: </strong>{i.recommended_action}
                </div>
                {i.execution_status === 'executed' && i.execution_result && (
                  <p className="text-xs text-teal-800"><strong>Executed: </strong>{i.execution_result.action_executed.replace(/_/g, ' ')}</p>
                )}

                {i.status !== 'resolved' && i.status !== 'rejected' && (
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center pt-1">
                    <input
                      type="text"
                      placeholder="Governance note or rejection reason…"
                      value={notes[i.id] || ''}
                      onChange={(e) => setNotes((prev) => ({ ...prev, [i.id]: e.target.value }))}
                      className="h-9 flex-1 rounded-lg border border-slate-200 px-3 text-xs"
                    />
                    <div className="flex flex-wrap items-center gap-2">
                      {['awaiting_approval', 'changes_requested'].includes(i.status) && (
                        <>
                          <Button variant="primary" size="sm" onClick={() => handleDecision(i.id, 'approve')}>
                            <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                          </Button>
                          <Button variant="secondary" size="sm" onClick={() => handleDecision(i.id, 'reject')}>
                            <XCircle className="h-3.5 w-3.5" /> Reject
                          </Button>
                        </>
                      )}
                      {i.status === 'approved' && i.execution_status !== 'executed' && (
                        <Button variant="accent" size="sm" onClick={() => handleDecision(i.id, 'execute')}>
                          <Play className="h-3.5 w-3.5" /> Execute
                        </Button>
                      )}
                      {['approved', 'executed'].includes(i.status) && (
                        <Button variant="primary" size="sm" onClick={() => handleDecision(i.id, 'resolve')}>Resolve</Button>
                      )}
                    </div>
                  </div>
                )}
              </CardBody>
            </Card>
          ))
        )}
      </div>

      <p className="text-[11px] text-slate-400">{metrics.methodology_note}</p>

      {auditModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40">
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-[#FBFAF6] shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
              <h3 className="text-sm font-bold text-[#292A27]">Audit Trail — {auditModal.title}</h3>
              <button type="button" onClick={() => setAuditModal(null)} className="rounded p-1 hover:bg-slate-100 cursor-pointer"><X className="h-4 w-4" /></button>
            </div>
            <div className="max-h-96 overflow-y-auto p-5 divide-y divide-slate-100">
              {auditModal.history.map((h) => (
                <div key={h.id} className="py-2.5 text-xs space-y-0.5">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-[#292A27]">{h.event_type.toUpperCase()} ({h.from_status || 'INIT'} → {h.to_status})</span>
                    <span className="text-[10px] text-slate-400">{new Date(h.created_at).toLocaleString()}</span>
                  </div>
                  <p className="text-slate-600">{h.actor_name} ({h.actor_role}) — {h.note}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
