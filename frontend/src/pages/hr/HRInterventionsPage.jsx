import { useCallback, useEffect, useState } from 'react'
import { ShieldCheck, CheckCircle2, XCircle, AlertCircle } from 'lucide-react'
import { hrService } from '../../services/hrService'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function HRInterventionsPage() {
  const { refreshTick } = useRole()
  const [items, setItems] = useState([])
  const [owners, setOwners] = useState([])
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [notes, setNotes] = useState({})
  const [notice, setNotice] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [list, ownerList] = await Promise.all([
        hrService.getInterventions(filter),
        hrService.getOwners(),
      ])
      setItems(list)
      setOwners(ownerList)
    } catch (err) {
      setError(err?.message || 'Unable to load interventions.')
    } finally {
      setLoading(false)
    }
  }, [filter])

  useEffect(() => {
    load()
  }, [load, refreshTick])

  const handleDecision = async (id, action, ownerUserId) => {
    setNotice(null)
    try {
      await hrService.decideIntervention(id, {
        action,
        owner_user_id: ownerUserId ? Number(ownerUserId) : undefined,
        resolution_notes: notes[id] || undefined,
      })
      setNotice(`Intervention #${id} updated (${action.toUpperCase()}).`)
      await load()
    } catch (err) {
      setNotice(err?.message || 'Action failed.')
    }
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="HR Intervention Management"
        subtitle="Review evidence, assign responsible owners, approve/reject proposed actions, and track resolution end-to-end."
        badge={`${items.length} Record${items.length === 1 ? '' : 's'}`}
        badgeVariant="violet"
        actions={
          <select value={filter} onChange={(e) => setFilter(e.target.value)} className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-xs">
            <option value="all">All Statuses</option>
            <option value="awaiting_approval">Awaiting Approval</option>
            <option value="approved">Approved</option>
            <option value="executed">Executed</option>
            <option value="resolved">Resolved</option>
            <option value="rejected">Rejected</option>
          </select>
        }
      />

      {notice && <div className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-xs font-medium text-teal-900">{notice}</div>}

      {error ? (
        <Card><CardBody><EmptyState icon={AlertCircle} title="Error loading interventions" description={error} /></CardBody></Card>
      ) : loading ? (
        <Skeleton className="h-64 w-full rounded-xl" />
      ) : items.length === 0 ? (
        <Card><CardBody><EmptyState icon={ShieldCheck} title="No interventions match this filter" description="Adjust the status filter to see completed or pending interventions." /></CardBody></Card>
      ) : (
        <div className="space-y-4">
          {items.map((i) => (
            <Card key={i.id}>
              <CardBody className="space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <Badge variant={i.status === 'awaiting_approval' ? 'amber' : i.status === 'resolved' ? 'teal' : i.status === 'rejected' ? 'rose' : 'violet'}>
                        {i.status.replace('_', ' ').toUpperCase()}
                      </Badge>
                      <Badge variant="neutral">{i.department}</Badge>
                      <span className="text-xs text-slate-500">{i.employee_name}</span>
                    </div>
                    <h3 className="text-sm font-bold text-[#0F172A]">{i.problem_summary}</h3>
                  </div>
                  <select
                    value={i.owner_user_id || ''}
                    onChange={(e) => handleDecision(i.id, i.status === 'awaiting_approval' ? 'approve' : 'execute', e.target.value)}
                    disabled={i.status === 'resolved' || i.status === 'rejected'}
                    title="Assigned responsible owner"
                    className="h-8 rounded-lg border border-slate-200 bg-white px-2.5 text-xs"
                  >
                    <option value="">Assign owner…</option>
                    {owners.map((o) => <option key={o.id} value={o.id}>{o.full_name} ({o.department})</option>)}
                  </select>
                </div>

                {i.context_investigation && (
                  <div className="rounded-lg bg-slate-50 border border-slate-100 p-3 text-xs text-slate-600">
                    <strong className="text-[#0F172A]">Supporting Evidence: </strong>{i.context_investigation}
                  </div>
                )}

                <div className="rounded-lg bg-violet-50/50 border border-violet-100 p-3 text-xs text-violet-950">
                  <strong>Recommended Action: </strong>{i.recommended_action}
                </div>

                {i.resolution_notes && <p className="text-xs text-teal-800"><strong>Resolution Notes: </strong>{i.resolution_notes}</p>}

                {i.status !== 'resolved' && i.status !== 'rejected' && (
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center pt-1">
                    <input
                      type="text"
                      placeholder="Add governance or resolution note…"
                      value={notes[i.id] || ''}
                      onChange={(e) => setNotes((prev) => ({ ...prev, [i.id]: e.target.value }))}
                      className="h-9 flex-1 rounded-lg border border-slate-200 px-3 text-xs"
                    />
                    <div className="flex items-center gap-2">
                      {i.status === 'awaiting_approval' && (
                        <>
                          <Button variant="primary" size="sm" onClick={() => handleDecision(i.id, 'approve')}>
                            <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                          </Button>
                          <Button variant="secondary" size="sm" onClick={() => handleDecision(i.id, 'reject')}>
                            <XCircle className="h-3.5 w-3.5" /> Reject
                          </Button>
                        </>
                      )}
                      {i.status === 'approved' && (
                        <Button variant="accent" size="sm" onClick={() => handleDecision(i.id, 'execute')}>Mark Executed</Button>
                      )}
                      {(i.status === 'approved' || i.status === 'executed') && (
                        <Button variant="primary" size="sm" onClick={() => handleDecision(i.id, 'resolve')}>Resolve</Button>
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
