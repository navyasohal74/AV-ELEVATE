import { useCallback, useEffect, useState } from 'react'
import { BarChart3, Layers, PieChart as PieIcon, Users, TrendingUp, AlertCircle, Info } from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { hrService } from '../../services/hrService'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

const PIE_COLORS = ['#292A27', '#A47B55', '#C4BEB2']

export function HRAnalyticsPage() {
  const { refreshTick } = useRole()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setData(await hrService.getAnalytics())
    } catch (err) {
      setError(err?.message || 'Unable to load analytics.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load, refreshTick])

  if (loading && !data) return <Skeleton className="h-96 w-full rounded-xl" />
  if (error) return <Card><CardBody><EmptyState icon={AlertCircle} title="Could not load analytics" description={error} /></CardBody></Card>
  if (!data) return null

  return (
    <div className="space-y-6">
      <SectionHeader
        title="People Analytics"
        subtitle="Live database-derived visualisations across departments, phases, task statuses, and individual new joiners."
        badge="No Fabricated Trends"
        badgeVariant="teal"
      />

      <div className="flex items-start gap-2.5 rounded-xl border border-[#DECAB5] bg-[#F4ECE3] px-4 py-3 text-xs text-[#4D4C46]">
        <Info className="h-4 w-4 shrink-0 mt-0.5 text-[#805B3D]" />
        <span>{data.data_note}</span>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader icon={BarChart3} iconTone="teal" title="Department-wise Completion" />
          <CardBody>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.department_analytics} margin={{ top: 10, right: 12, left: -16, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#D8D3C8" vertical={false} />
                  <XAxis dataKey="department" tick={{ fill: '#77766F', fontSize: 12 }} axisLine={{ stroke: '#D8D3C8' }} tickLine={false} />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fill: '#77766F', fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip formatter={(v) => [`${v}%`, 'Avg Completion']} />
                  <Bar dataKey="avg_completion" fill="#292A27" radius={[6, 6, 0, 0]} maxBarSize={52} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={Layers} iconTone="blue" title="Phase-wise Completion (Pre-Joining · Day 1–30 · Day 30–90)" />
          <CardBody>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.phase_analytics} margin={{ top: 10, right: 12, left: -16, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#D8D3C8" vertical={false} />
                  <XAxis dataKey="label" tick={{ fill: '#77766F', fontSize: 12 }} axisLine={{ stroke: '#D8D3C8' }} tickLine={false} />
                  <YAxis tick={{ fill: '#77766F', fontSize: 12 }} axisLine={false} tickLine={false} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                  <Bar dataKey="completed" stackId="a" fill="#292A27" name="Completed" />
                  <Bar dataKey="in_progress" stackId="a" fill="#A47B55" name="In Progress" />
                  <Bar dataKey="pending" stackId="a" fill="#C4BEB2" name="Not Started" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={PieIcon} iconTone="violet" title="Task Status Distribution" subtitle="Total across all 100 seeded onboarding tasks." />
          <CardBody>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={data.task_status_distribution} dataKey="count" nameKey="status" cx="50%" cy="50%" innerRadius={58} outerRadius={88} paddingAngle={3}>
                    {data.task_status_distribution.map((entry, idx) => (
                      <Cell key={entry.status} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={Users} iconTone="blue" title="Employee Progress Comparison" />
          <CardBody>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.employee_comparison} layout="vertical" margin={{ top: 8, right: 20, left: 20, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#D8D3C8" horizontal={false} />
                  <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fill: '#77766F', fontSize: 12 }} axisLine={{ stroke: '#D8D3C8' }} tickLine={false} />
                  <YAxis type="category" dataKey="name" width={100} tick={{ fill: '#292A27', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip formatter={(v) => [`${v}%`, 'Progress']} />
                  <Bar dataKey="progress" fill="#A47B55" radius={[0, 6, 6, 0]} maxBarSize={26} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardBody>
        </Card>
      </div>

      <Card>
        <CardHeader icon={TrendingUp} iconTone="slate" title="Historical Onboarding Trends" subtitle="Time-series view reserved for multi-period cohort snapshots." />
        <CardBody>
          <EmptyState
            icon={TrendingUp}
            title="No historical trend snapshots yet"
            description="AV Elevate does not fabricate past quarters or mock trend lines. Historical comparisons will populate automatically as onboarding snapshots accumulate over time."
          />
        </CardBody>
      </Card>
    </div>
  )
}
