import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  BellRing,
  AlertTriangle,
  ShieldAlert,
  CheckCircle2,
  History,
  ArrowRight,
  AlertCircle,
  X,
} from 'lucide-react'
import { nudgeService } from '../../services/nudgeService'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

const SEV_VARIANT = { critical: 'rose', high: 'amber', medium: 'blue', low: 'neutral' }

export function ManagerNudgesPage() {
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [severityFilter, setSeverityFilter] = useState('all')
  const [showResolved, setShowResolved] = useState(false)
  const [busyId, setBusyId] = useState(null)
  const [auditModal, setAuditModal] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await nudgeService.getManagerNudges())
    } catch (err) {
      setError(err?.message || 'Could not load smart nudges.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const handleAction = async (nudgeId, status) => {
    setBusyId(nudgeId)
    try {
      await nudgeService.actManager(nudgeId, status)
      await load()
    } catch (err) {
      setError(err?.message || 'Action failed.')
    } finally {
      setBusyId(null)
    }
  }

  const openAudit = async (nudge) => {
    try {
      const res = await nudgeService.getAuditHistory(nudge.id)
      setAuditModal({ title: nudge.title, history: res.history || [] })
    } catch (err) {
      setError(err?.message || 'Could not load audit trail.')
    }
  }

  if (loading && !data) return <Skeleton className="h-80 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load nudges" description={error} action={<Button variant="primary" size="sm" onClick={load}>Retry</Button>} /></CardBody></Card>

  const summary = data?.summary || {}
  const nudges = (data?.nudges || []).filter((n) => {
    const isClosed = n.status === 'resolved' || n.status === 'dismissed'
    if (!showResolved && isClosed) return false
    if (showResolved && !isClosed) return false
    if (severityFilter !== 'all' && n.severity !== severityFilter) return false
    return true
  })

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Manager Smart Nudges & Risk Timeline"
        subtitle="Explainable rule-based friction signals strictly scoped to your assigned direct reports with accurate owner attribution and audit history."
        badge={`${summary.total_active || 0} Active`}
        badgeVariant="amber"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Active Team Alerts" value={summary.total_active ?? 0} helper={`${summary.manager_owned ?? 0} manager-owned`} icon={BellRing} tone="violet" />
        <MetricCard label="Critical / Escalated" value={summary.critical ?? 0} helper={`${summary.escalated ?? 0} escalated`} icon={ShieldAlert} tone="amber" />
        <MetricCard label="High Priority" value={summary.high ?? 0} icon={AlertTriangle} tone="amber" />
        <MetricCard label="Resolved" value={summary.resolved ?? 0} icon={CheckCircle2} tone="teal" />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-[#FBFAF6] p-1">
          <button type="button" onClick={() => setShowResolved(false)} className={`rounded-md px-3 py-1.5 text-xs font-medium cursor-pointer ${!showResolved ? 'bg-[#292A27] text-[#FBFAF6]' : 'text-slate-600'}`}>
            Active ({summary.total_active ?? 0})
          </button>
          <button type="button" onClick={() => setShowResolved(true)} className={`rounded-md px-3 py-1.5 text-xs font-medium cursor-pointer ${showResolved ? 'bg-[#292A27] text-[#FBFAF6]' : 'text-slate-600'}`}>
            Resolved ({summary.resolved ?? 0})
          </button>
        </div>
        <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs">
          <option value="all">All Severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </div>

      {nudges.length === 0 ? (
        <Card><CardBody><EmptyState icon={CheckCircle2} title="No matching nudges" description="No friction alerts match your current view filter." /></CardBody></Card>
      ) : (
        <div className="space-y-3">
          {nudges.map((n) => (
            <Card key={n.id}>
              <CardBody className="space-y-3">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="space-y-1.5 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={SEV_VARIANT[n.severity] || 'neutral'}>{n.severity.toUpperCase()}</Badge>
                      <Badge variant={n.status === 'escalated' ? 'rose' : n.status === 'resolved' ? 'teal' : 'blue'}>{n.status.replace('_', ' ').toUpperCase()}</Badge>
                      <Badge variant="violet">Owner: {n.owner_type.toUpperCase()} ({n.responsible_owner_name || 'TBD'})</Badge>
                      <span className="text-[11px] font-mono text-slate-400">{n.rule_id}</span>
                    </div>
                    <h3 className="text-sm font-semibold text-[#292A27]">{n.title}</h3>
                    <p className="text-xs text-slate-600">{n.message}</p>
                    {n.recommended_action && (
                      <p className="text-xs text-violet-800 font-medium">Recommended: {n.recommended_action}</p>
                    )}
                    {n.evidence?.length > 0 && (
                      <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-[11px] text-slate-600">
                        <span className="font-semibold text-[#292A27]">Evidence: </span>
                        {n.evidence.join(' · ')}
                      </div>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <Button variant="ghost" size="sm" onClick={() => openAudit(n)}>
                      <History className="h-3.5 w-3.5" /> Audit
                    </Button>
                    {n.employee_id && (
                      <Button variant="ghost" size="sm" onClick={() => navigate(`/manager/team/${n.employee_id}`)}>
                        Journey <ArrowRight className="h-3 w-3" />
                      </Button>
                    )}
                    {n.status !== 'resolved' && n.status !== 'dismissed' && (
                      <>
                        {['open', 'active', 'detected'].includes(n.status) && (
                          <Button variant="secondary" size="sm" disabled={busyId === n.id} onClick={() => handleAction(n.id, 'acknowledged')}>Acknowledge</Button>
                        )}
                        {n.status !== 'escalated' && (
                          <Button variant="secondary" size="sm" disabled={busyId === n.id} onClick={() => handleAction(n.id, 'escalated')}>Escalate</Button>
                        )}
                        <Button variant="primary" size="sm" disabled={busyId === n.id} onClick={() => handleAction(n.id, 'resolved')}>Resolve</Button>
                      </>
                    )}
                  </div>
                </div>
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
                      <span className="font-semibold text-[#292A27]">{h.from_status || 'INIT'} → {h.to_status.toUpperCase()}</span>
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
