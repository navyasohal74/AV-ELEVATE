import { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ShieldAlert,
  Clock,
  RefreshCw,
  Play,
  Square,
  History,
  X,
  AlertCircle,
} from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts'
import { nudgeService } from '../../services/nudgeService'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

const SEV_VARIANT = { critical: 'rose', high: 'amber', medium: 'blue', low: 'neutral' }

export function HRFrictionPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [evaluating, setEvaluating] = useState(false)
  const [notice, setNotice] = useState(null)
  const [auditModal, setAuditModal] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await nudgeService.getHrSummary())
    } catch (err) {
      setError(err?.message || 'Could not load friction analytics.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const handleEvaluate = async () => {
    setEvaluating(true)
    setNotice(null)
    try {
      const res = await nudgeService.evaluateNow()
      setNotice(`Evaluation complete: ${res.created} new, ${res.updated} updated, ${res.auto_resolved} auto-resolved, ${res.escalated} escalated (${res.total_active} active).`)
      await load()
    } catch (err) {
      setNotice(err?.message || 'Evaluation failed.')
    } finally {
      setEvaluating(false)
    }
  }

  const handleScheduler = async (action) => {
    try {
      await nudgeService.controlScheduler(action)
      setNotice(`Periodic evaluator ${action === 'start' ? 'started' : 'stopped'}.`)
      await load()
    } catch (err) {
      setNotice(err?.message || 'Could not update scheduler.')
    }
  }

  const openAudit = async (nudge) => {
    const res = await nudgeService.getAuditHistory(nudge.id)
    setAuditModal({ title: nudge.title, history: res.history || [] })
  }

  if (loading && !data) return <Skeleton className="h-96 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load HR friction intelligence" description={error} action={<Button variant="primary" size="sm" onClick={load}>Retry</Button>} /></CardBody></Card>

  const { metrics, department_distribution, severity_breakdown, top_blockers, escalated, scheduler } = data

  return (
    <div className="space-y-6">
      <SectionHeader
        title="HR Friction Intelligence & Nudges"
        subtitle="Organisation-wide active friction monitoring, deterministic rule evaluation, escalation tracking, and auditability."
        badge={scheduler?.running ? 'Evaluator Running' : 'Evaluator Stopped'}
        badgeVariant={scheduler?.running ? 'teal' : 'neutral'}
        actions={
          <>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => handleScheduler(scheduler?.running ? 'stop' : 'start')}
            >
              {scheduler?.running ? <Square className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              {scheduler?.running ? 'Stop Scheduler' : 'Start Scheduler'}
            </Button>
            <Button variant="primary" size="sm" disabled={evaluating} onClick={handleEvaluate}>
              <RefreshCw className={`h-3.5 w-3.5 ${evaluating ? 'animate-spin' : ''}`} />
              {evaluating ? 'Evaluating…' : 'Run Evaluation'}
            </Button>
          </>
        }
      />

      {notice && <div className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-xs font-medium text-teal-900">{notice}</div>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Active Friction Signals" value={metrics.active_friction_count} helper={`${metrics.resolved_count} resolved`} icon={Activity} tone="teal" />
        <MetricCard label="Critical / Escalated" value={metrics.critical_count} helper={`${metrics.escalated_count} escalated`} icon={ShieldAlert} tone="amber" />
        <MetricCard label="High Priority Alerts" value={metrics.high_count} icon={AlertTriangle} tone="amber" />
        <MetricCard label="Avg Resolution Time" value={metrics.avg_resolution_hours !== null ? `${metrics.avg_resolution_hours}h` : '—'} helper="Live from resolved timestamps" icon={Clock} tone="blue" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader icon={Activity} iconTone="teal" title="Active Friction by Department" />
          <CardBody>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={department_distribution} margin={{ top: 8, right: 12, left: -16, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#D8D3C8" vertical={false} />
                  <XAxis dataKey="department" tick={{ fill: '#77766F', fontSize: 12 }} axisLine={{ stroke: '#D8D3C8' }} tickLine={false} />
                  <YAxis tick={{ fill: '#77766F', fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip />
                  <Bar dataKey="active_friction" fill="#292A27" radius={[6, 6, 0, 0]} maxBarSize={48} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={AlertTriangle} iconTone="amber" title="Risk Severity Breakdown" />
          <CardBody>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={severity_breakdown} margin={{ top: 8, right: 12, left: -16, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#D8D3C8" vertical={false} />
                  <XAxis dataKey="severity" tick={{ fill: '#77766F', fontSize: 12 }} axisLine={{ stroke: '#D8D3C8' }} tickLine={false} />
                  <YAxis tick={{ fill: '#77766F', fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#A47B55" radius={[6, 6, 0, 0]} maxBarSize={48} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardBody>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader title="Top Recurring Blockers" subtitle="By deterministic rule ID." />
          <CardBody className="space-y-2">
            {top_blockers.map((b) => (
              <div key={b.rule_id} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                <span className="font-mono text-[11px] text-[#292A27] truncate pr-2">{b.rule_id}</span>
                <Badge variant="amber">{b.count}</Badge>
              </div>
            ))}
          </CardBody>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader title={`Escalated & Critical Issues (${escalated.length})`} subtitle="Auto-escalated or manually escalated signals." />
          <CardBody className="space-y-2.5 max-h-96 overflow-y-auto">
            {escalated.length === 0 ? (
              <EmptyState compact icon={ShieldAlert} title="No escalated issues" description="All active signals are currently within normal thresholds." />
            ) : (
              escalated.map((n) => (
                <div key={n.id} className="flex flex-col gap-2 rounded-lg border border-rose-100 bg-rose-50/40 p-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="space-y-0.5 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant={SEV_VARIANT[n.severity] || 'rose'}>{n.severity.toUpperCase()}</Badge>
                      <span className="text-xs font-semibold text-[#292A27]">{n.employee_name} ({n.department})</span>
                      <Badge variant="violet">Owner: {n.owner_type.toUpperCase()}</Badge>
                    </div>
                    <p className="text-xs text-slate-700">{n.title}</p>
                    <p className="text-[11px] text-slate-500">{n.escalation_reason || n.message}</p>
                  </div>
                  <Button variant="ghost" size="sm" onClick={() => openAudit(n)} className="shrink-0">
                    <History className="h-3.5 w-3.5" /> Audit
                  </Button>
                </div>
              ))
            )}
          </CardBody>
        </Card>
      </div>

      <p className="text-[11px] text-slate-400">{data.data_note}</p>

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
                    <span className="font-semibold text-[#292A27]">{h.from_status || 'INIT'} → {h.to_status.toUpperCase()}</span>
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
