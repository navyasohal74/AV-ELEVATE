import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Building2,
  BarChart3,
  Layers,
  Activity,
  AlertTriangle,
  ShieldCheck,
  ArrowRight,
  AlertCircle,
  TrendingUp,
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
import { hrService } from '../../services/hrService'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function HRDashboard() {
  const navigate = useNavigate()
  const { refreshTick } = useRole()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await hrService.getOverview())
    } catch (err) {
      setError(err?.message || 'Unable to load HR overview.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load, refreshTick])

  if (loading && !data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-80" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-28 w-full rounded-xl" />)}
        </div>
        <Skeleton className="h-64 w-full rounded-xl" />
      </div>
    )
  }

  if (error) {
    return (
      <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load HR overview" description={error} action={<Button variant="primary" size="sm" onClick={load}>Retry</Button>} /></CardBody></Card>
    )
  }

  if (!data) return null

  const { stats, analytics, health_preview, interventions_preview } = data

  return (
    <div className="space-y-6">
      <SectionHeader
        title="HR Intelligence Dashboard"
        subtitle="Organisation-wide onboarding analytics, health monitoring, feedback insights, and intervention governance — derived live from SQLite."
        badge="Current Snapshot"
        badgeVariant="teal"
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={() => navigate('/hr/analytics')}>
              <BarChart3 className="h-3.5 w-3.5" />
              People Analytics
            </Button>
            <Button variant="primary" size="sm" onClick={() => navigate('/hr/interventions')}>
              <ShieldCheck className="h-3.5 w-3.5" />
              Interventions ({stats.awaiting_interventions})
            </Button>
          </>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Active New Joiners" value={stats.total_joiners} helper="Organisation-wide cohort" icon={Building2} tone="teal" />
        <MetricCard label="Overall Completion" value={`${stats.overall_completion}%`} helper={`${stats.pending_activities} pending · ${stats.overdue_activities} overdue`} icon={TrendingUp} tone="blue" />
        <MetricCard label="Employees Needing Attention" value={stats.employees_needing_attention} helper={`${stats.high_severity_alerts} high-severity rule alert${stats.high_severity_alerts === 1 ? '' : 's'}`} icon={AlertTriangle} tone="amber" />
        <MetricCard label="Pending Interventions" value={stats.awaiting_interventions} helper={`${stats.survey_responses} survey response${stats.survey_responses === 1 ? '' : 's'} logged`} icon={ShieldCheck} tone="violet" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader icon={BarChart3} iconTone="teal" title="Department-wise Onboarding Completion" subtitle="Live average completion across seeded cohorts." />
          <CardBody>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.department_analytics} margin={{ top: 10, right: 12, left: -16, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#D8D3C8" vertical={false} />
                  <XAxis dataKey="department" tick={{ fill: '#77766F', fontSize: 12 }} axisLine={{ stroke: '#D8D3C8' }} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fill: '#77766F', fontSize: 12 }} axisLine={false} tickLine={false} unit="%" />
                  <Tooltip formatter={(v) => [`${v}%`, 'Avg Completion']} contentStyle={{ borderRadius: '0.5rem', borderColor: '#D8D3C8', fontSize: '12px' }} />
                  <Bar dataKey="avg_completion" fill="#292A27" radius={[6, 6, 0, 0]} maxBarSize={52} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={Layers} iconTone="blue" title="Phase-wise Completion" subtitle="Live completion across Pre-Joining, Day 1–30, and Day 30–90." />
          <CardBody>
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.phase_analytics} margin={{ top: 10, right: 12, left: -16, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#D8D3C8" vertical={false} />
                  <XAxis dataKey="label" tick={{ fill: '#77766F', fontSize: 12 }} axisLine={{ stroke: '#D8D3C8' }} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fill: '#77766F', fontSize: 12 }} axisLine={false} tickLine={false} unit="%" />
                  <Tooltip formatter={(v) => [`${v}%`, 'Completion']} contentStyle={{ borderRadius: '0.5rem', borderColor: '#D8D3C8', fontSize: '12px' }} />
                  <Bar dataKey="completion_percent" fill="#A47B55" radius={[6, 6, 0, 0]} maxBarSize={52} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardBody>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader
            icon={Activity}
            iconTone="amber"
            title="Rule-Based Health Alerts"
            subtitle="Transparent evidence behind every warning."
            action={<Button variant="ghost" size="sm" onClick={() => navigate('/hr/health')}>All Alerts <ArrowRight className="h-3.5 w-3.5" /></Button>}
          />
          <CardBody className="space-y-3">
            {health_preview.map((alert, idx) => (
              <div key={idx} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#292A27]">{alert.employee_name} — {alert.category}</span>
                  <Badge variant={alert.severity === 'high' ? 'rose' : 'amber'}>{alert.severity.toUpperCase()}</Badge>
                </div>
                <p className="text-[11px] text-slate-600">{alert.summary}</p>
              </div>
            ))}
          </CardBody>
        </Card>

        <Card>
          <CardHeader
            icon={ShieldCheck}
            iconTone="violet"
            title="Intervention Governance"
            subtitle="Approve, assign, and track onboarding interventions."
            action={<Button variant="ghost" size="sm" onClick={() => navigate('/hr/interventions')}>Manage <ArrowRight className="h-3.5 w-3.5" /></Button>}
          />
          <CardBody className="space-y-3">
            {interventions_preview.map((i) => (
              <div key={i.id} className="rounded-lg border border-violet-100 bg-violet-50/40 p-3 space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#292A27]">{i.problem_summary}</span>
                  <Badge variant={i.status === 'awaiting_approval' ? 'amber' : i.status === 'resolved' ? 'teal' : 'violet'}>
                    {i.status.replace('_', ' ').toUpperCase()}
                  </Badge>
                </div>
                <p className="text-[11px] text-slate-600">{i.employee_name} ({i.department}) · Owner: {i.owner_name || i.owner_type}</p>
              </div>
            ))}
          </CardBody>
        </Card>
      </div>
    </div>
  )
}
