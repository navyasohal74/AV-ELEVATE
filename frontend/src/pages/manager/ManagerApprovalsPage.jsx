import { useCallback, useState } from 'react'
import { ShieldCheck, CheckCircle2, AlertCircle, XCircle } from 'lucide-react'
import { managerService } from '../../services/managerService'
import { useManagerData } from '../../hooks/useManagerData'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function ManagerApprovalsPage() {
  const fetcher = useCallback((id) => managerService.getOverview(id), [])
  const { data, loading, error, refetch, activeManagerId } = useManagerData(fetcher)
  const [notes, setNotes] = useState({})
  const [busyId, setBusyId] = useState(null)
  const [notice, setNotice] = useState(null)

  const handleDecision = async (interventionId, action) => {
    setBusyId(interventionId)
    setNotice(null)
    try {
      await managerService.decideIntervention(activeManagerId, interventionId, {
        action,
        resolution_notes: notes[interventionId] || undefined,
        actor_user_id: activeManagerId,
      })
      setNotice(`Intervention marked as ${action.toUpperCase()}.`)
      refetch()
    } catch (err) {
      setNotice(err?.message || 'Action failed.')
    } finally {
      setBusyId(null)
    }
  }

  if (loading && !data) return <Skeleton className="h-64 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load interventions" description={error} /></CardBody></Card>

  const interventions = data?.interventions || []

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Intervention Approval Centre"
        subtitle="Human-in-the-loop review for rule-based onboarding interventions. Autonomous AI proposals arrive in Phase 7."
        badge={`${interventions.filter((i) => i.status === 'awaiting_approval').length} Awaiting Approval`}
        badgeVariant="violet"
      />

      {notice && (
        <div className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-xs font-medium text-teal-900">
          {notice}
        </div>
      )}

      {interventions.length === 0 ? (
        <Card><CardBody><EmptyState icon={ShieldCheck} title="No interventions assigned" description="Pending actions for your direct reports will appear here." /></CardBody></Card>
      ) : (
        <div className="space-y-4">
          {interventions.map((i) => (
            <Card key={i.id}>
              <CardBody className="space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <Badge variant={i.status === 'awaiting_approval' ? 'amber' : i.status === 'resolved' ? 'teal' : i.status === 'rejected' ? 'rose' : 'violet'}>
                        {i.status.replace('_', ' ').toUpperCase()}
                      </Badge>
                      <span className="text-xs text-slate-500">{i.employee_name} · Owner: {i.owner_name || i.owner_type}</span>
                    </div>
                    <h3 className="text-sm font-bold text-[#0F172A]">{i.problem_summary}</h3>
                  </div>
                </div>

                {i.context_investigation && (
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-3 text-xs text-slate-600">
                    <strong className="text-[#0F172A]">Evidence: </strong>{i.context_investigation}
                  </div>
                )}

                <div className="rounded-lg bg-violet-50/50 border border-violet-100 p-3 text-xs text-violet-950">
                  <strong>Recommended action: </strong>{i.recommended_action}
                </div>

                {i.resolution_notes && (
                  <p className="text-xs text-teal-800"><strong>Notes: </strong>{i.resolution_notes}</p>
                )}

                {i.status !== 'resolved' && i.status !== 'rejected' && (
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
                    <input
                      type="text"
                      placeholder="Optional approval or resolution note…"
                      value={notes[i.id] || ''}
                      onChange={(e) => setNotes((prev) => ({ ...prev, [i.id]: e.target.value }))}
                      className="h-9 flex-1 rounded-lg border border-slate-200 px-3 text-xs"
                    />
                    <div className="flex items-center gap-2">
                      {i.status === 'awaiting_approval' && (
                        <>
                          <Button variant="primary" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'approve')}>
                            <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                          </Button>
                          <Button variant="secondary" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'reject')}>
                            <XCircle className="h-3.5 w-3.5" /> Reject
                          </Button>
                        </>
                      )}
                      {i.status === 'approved' && (
                        <Button variant="accent" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'execute')}>
                          Execute Action
                        </Button>
                      )}
                      {(i.status === 'approved' || i.status === 'executed') && (
                        <Button variant="primary" size="sm" disabled={busyId === i.id} onClick={() => handleDecision(i.id, 'resolve')}>
                          Mark Resolved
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
    </div>
  )
}
