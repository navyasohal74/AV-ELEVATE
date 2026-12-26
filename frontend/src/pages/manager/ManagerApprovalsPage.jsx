import { useCallback, useEffect, useState } from 'react'
import { ShieldCheck, CheckCircle2, XCircle, History, X, AlertCircle, Sparkles, Play } from 'lucide-react'
import { interventionService } from '../../services/interventionService'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function ManagerApprovalsPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [notes, setNotes] = useState({})
  const [busyId, setBusyId] = useState(null)
  const [notice, setNotice] = useState(null)
  const [auditModal, setAuditModal] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await interventionService.getManagerQueue())
    } catch (err) {
      setError(err?.message || 'Unable to load interventions.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const handleDecision = async (id, action) => {
    setBusyId(id)
    setNotice(null)
    try {
      const updated = await interventionService.decide(id, action, { note: notes[id] || null })
      setNotice({ type: 'success', text: `Intervention #${id} -> ${updated.status.replace('_', ' ').toUpperCase()}.` })
      await load()
    } catch (err) {
      setNotice({ type: 'error', text: err?.message || 'Action failed.' })
    } finally {
      setBusyId(null)
    }
  }

  const openAudit = async (item) => {
    const res = await interventionService.getAuditHistory(item.id)
    setAuditModal({ title: item.problem_summary, history: res.history || [] })
  }

  if (loading && !data) return <Skeleton className="h-72 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load approval queue" description={error} action={<Button variant="primary" size="sm" onClick={load}>Retry</Button>} /></CardBody></Card>

  const interventions = data?.interventions || []

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Manager Intervention Approval Centre"
        subtitle="Human-in-the-loop governance separating verified SQLite evidence from AI-generated hypotheses. Actions execute safely only after explicit approval."
        badge={`${data?.pending_approval_count ?? 0} Awaiting Approval`}
        badgeVariant="violet"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard label="Awaiting Approval" value={data?.pending_approval_count ?? 0} icon={ShieldCheck} tone="amber" />
        <MetricCard label="Executed Actions" value={data?.executed_count ?? 0} icon={Play} tone="blue" />
        <MetricCard label="Resolved" value={data?.resolved_count ?? 0} icon={CheckCircle2} tone="teal" />
      </div>

      {notice && (
        <div className={`rounded-xl border px-4 py-3 text-xs font-medium ${notice.type === 'success' ? 'border-teal-200 bg-teal-50 text-teal-900' : 'border-rose-200 bg-rose-50 text-rose-900'}`}>
          {notice.text}
        </div>
      )}

      {interventions.length === 0 ? (
        <Card><CardBody><EmptyState icon={ShieldCheck} title="Approval queue empty" description="No interventions are currently assigned to your direct reports." /></CardBody></Card>
      ) : (
        <div className="space-y-4">
          {interventions.map((i) => (
            <Card key={i.id}>
              <CardBody className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <Badge variant={i.status === 'awaiting_approval' ? 'amber' : i.status === 'resolved' ? 'teal' : i.status === 'rejected' ? 'rose' : 'violet'}>
                        {i.status.replace('_', ' ').toUpperCase()}
                      </Badge>
                      <Badge variant="neutral">{i.intervention_type.replace('_', ' ')}</Badge>
                      {i.ai_generated && <Badge variant="violet"><Sparkles className="h-2.5 w-2.5" />AI Proposed</Badge>}
                      <span className="text-xs text-slate-500">{i.employee_name} · Owner: {i.owner_name || i.owner_type}</span>
                    </div>
                    <h3 className="text-sm font-bold text-[#292A27]">{i.problem_summary}</h3>
                  </div>
                  <Button variant="ghost" size="sm" onClick={() => openAudit(i)}>
                    <History className="h-3.5 w-3.5" /> Audit
                  </Button>
                </div>

                {i.evidence?.length > 0 && (
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-3 text-xs text-slate-600">
                    <strong className="text-[#292A27]">Verified Evidence: </strong>{i.evidence.join(' · ')}
                  </div>
                )}

                {i.root_cause_hypothesis && (
                  <div className="rounded-lg bg-blue-50/50 border border-blue-100 p-3 text-xs text-blue-950">
                    <strong>Hypothesis (not guaranteed fact): </strong>{i.root_cause_hypothesis}
                  </div>
                )}

                <div className="rounded-lg bg-violet-50/50 border border-violet-100 p-3 text-xs text-violet-950 space-y-1">
                  <p><strong>Recommended Action: </strong>{i.recommended_action}</p>
                  {i.expected_outcome && <p className="text-[11px] text-violet-800"><strong>Expected Outcome: </strong>{i.expected_outcome}</p>}
                </div>

                {i.execution_status === 'executed' && i.execution_result && (
                  <div className="rounded-lg bg-teal-50 border border-teal-100 p-2.5 text-xs text-teal-900">
                    <strong>Executed Once: </strong>{i.execution_result.action_executed.replace(/_/g, ' ')} {i.execution_result.title ? `— ${i.execution_result.title}` : ''}
                  </div>
                )}

                {i.status !== 'resolved' && i.status !== 'rejected' && (
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center pt-1">
                    <input
                      type="text"
                      placeholder="Approval note, rejection reason (required to reject), or modification request…"
                      value={notes[i.id] || ''}
                      onChange={(e) => setNotes((prev) => ({ ...prev, [i.id]: e.target.value }))}
                      className="h-9 flex-1 rounded-lg border border-slate-200 px-3 text-xs"
                    />
                    <div className="flex flex-wrap items-center gap-2">
                      {['awaiting_approval', 'changes_requested'].includes(i.status) && (
                        <>
                          <Button variant="primary" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'approve')}>
                            <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                          </Button>
                          {i.status === 'awaiting_approval' && (
                            <Button variant="secondary" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'request_changes')}>
                              Request Changes
                            </Button>
                          )}
                          <Button variant="secondary" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'reject')}>
                            <XCircle className="h-3.5 w-3.5" /> Reject
                          </Button>
                        </>
                      )}
                      {i.status === 'approved' && i.execution_status !== 'executed' && (
                        <Button variant="accent" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'execute')}>
                          <Play className="h-3.5 w-3.5" /> Execute Approved Action
                        </Button>
                      )}
                      {['approved', 'executed'].includes(i.status) && (
                        <Button variant="primary" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'resolve')}>
                          Resolve
                        </Button>
                      )}
                    </div>
                  </div>
                )}
              </CardBody>
            </Card>
          ))}
        </div>
      )}

      {auditModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40">
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-[#FBFAF6] shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
              <h3 className="text-sm font-bold text-[#292A27]">Audit Trail — {auditModal.title}</h3>
              <button type="button" onClick={() => setAuditModal(null)} className="rounded p-1 hover:bg-slate-100 cursor-pointer"><X className="h-4 w-4" /></button>
            </div>
            <div className="max-h-96 overflow-y-auto p-5 divide-y divide-slate-100">
              {auditModal.history.length === 0 ? (
                <p className="text-xs text-slate-500">No audit entries logged yet.</p>
              ) : (
                auditModal.history.map((h) => (
                  <div key={h.id} className="py-2.5 text-xs space-y-0.5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-[#292A27]">{h.event_type.toUpperCase()} ({h.from_status || 'INIT'} → {h.to_status})</span>
                      <span className="text-[10px] text-slate-400">{new Date(h.created_at).toLocaleString()}</span>
                    </div>
                    <p className="text-slate-600">{h.actor_name} ({h.actor_role}) — {h.note}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
