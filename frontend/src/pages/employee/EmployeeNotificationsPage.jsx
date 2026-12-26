import { useCallback, useEffect, useState } from 'react'
import { Bell, CheckCircle2, Clock, AlertCircle, ShieldCheck } from 'lucide-react'
import { nudgeService } from '../../services/nudgeService'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

const SEV_VARIANT = { critical: 'rose', high: 'amber', medium: 'blue', low: 'neutral' }

export function EmployeeNotificationsPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [busyId, setBusyId] = useState(null)
  const [tab, setTab] = useState('active')

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await nudgeService.getEmployeeNotifications())
    } catch (err) {
      setError(err?.message || 'Could not load notifications.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const handleAction = async (id, status) => {
    setBusyId(id)
    try {
      await nudgeService.actEmployee(id, status)
      await load()
    } catch (err) {
      setError(err?.message || 'Action failed.')
    } finally {
      setBusyId(null)
    }
  }

  if (loading && !data) return <Skeleton className="h-72 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Error loading notifications" description={error} action={<Button variant="primary" size="sm" onClick={load}>Retry</Button>} /></CardBody></Card>

  const active = data?.active || []
  const history = data?.history || []
  const list = tab === 'active' ? active : history

  return (
    <div className="space-y-6">
      <SectionHeader
        title="My Notifications & Reminders"
        subtitle="Personal action items, training deadlines, and milestone reminders scoped strictly to your account. Manager-private and HR alerts are never shown here."
        badge={`${data?.counts?.active || 0} Active`}
        badgeVariant="blue"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard label="Active Reminders" value={data?.counts?.active ?? 0} icon={Bell} tone="blue" />
        <MetricCard label="Acknowledged" value={data?.counts?.acknowledged ?? 0} icon={Clock} tone="amber" />
        <MetricCard label="Resolved History" value={data?.counts?.resolved ?? 0} icon={CheckCircle2} tone="teal" />
      </div>

      <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-[#FBFAF6] p-1 w-fit">
        <button
          type="button"
          onClick={() => setTab('active')}
          className={`rounded-md px-3.5 py-1.5 text-xs font-medium cursor-pointer ${tab === 'active' ? 'bg-[#292A27] text-[#FBFAF6]' : 'text-slate-600'}`}
        >
          Active ({active.length})
        </button>
        <button
          type="button"
          onClick={() => setTab('history')}
          className={`rounded-md px-3.5 py-1.5 text-xs font-medium cursor-pointer ${tab === 'history' ? 'bg-[#292A27] text-[#FBFAF6]' : 'text-slate-600'}`}
        >
          Resolved History ({history.length})
        </button>
      </div>

      {list.length === 0 ? (
        <Card><CardBody><EmptyState icon={CheckCircle2} title={tab === 'active' ? 'All caught up!' : 'No resolved items yet'} description={tab === 'active' ? 'You have no pending employee-owned reminders.' : 'Resolved notifications appear here automatically once completed.'} /></CardBody></Card>
      ) : (
        <div className="space-y-3">
          {list.map((n) => (
            <Card key={n.id}>
              <CardBody className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div className="space-y-1.5 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={SEV_VARIANT[n.severity] || 'neutral'}>{n.severity.toUpperCase()}</Badge>
                    <Badge variant="neutral">{n.status.replace('_', ' ').toUpperCase()}</Badge>
                    <span className="text-[11px] font-mono text-slate-400">{n.rule_id}</span>
                  </div>
                  <h3 className="text-sm font-semibold text-[#292A27]">{n.title}</h3>
                  <p className="text-xs text-slate-600">{n.message}</p>
                  {n.recommended_action && (
                    <p className="text-xs text-blue-700 font-medium">Next step: {n.recommended_action}</p>
                  )}
                </div>
                {tab === 'active' && (
                  <div className="flex items-center gap-2 shrink-0">
                    {n.status !== 'acknowledged' && n.status !== 'in_progress' && (
                      <Button variant="secondary" size="sm" disabled={busyId === n.id} onClick={() => handleAction(n.id, 'acknowledged')}>
                        Acknowledge
                      </Button>
                    )}
                    {n.status !== 'in_progress' && (
                      <Button variant="primary" size="sm" disabled={busyId === n.id} onClick={() => handleAction(n.id, 'in_progress')}>
                        Mark In Progress
                      </Button>
                    )}
                  </div>
                )}
              </CardBody>
            </Card>
          ))}
        </div>
      )}

      <div className="flex items-center gap-2 text-[11px] text-slate-500">
        <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
        Privacy enforced server-side: you only see reminders owned by you.
      </div>
    </div>
  )
}
