import { useCallback, useEffect, useState } from 'react'
import { Search, X, AlertCircle, Building2 } from 'lucide-react'
import { hrService } from '../../services/hrService'
import { useRole } from '../../context/RoleContext'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

export function HREmployeesPage() {
  const { refreshTick } = useRole()
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [filters, setFilters] = useState({ search: '', department: 'all', phase: 'all', health: 'all', sort_by: 'full_name', sort_dir: 'asc' })
  const [selectedJourney, setSelectedJourney] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setRows(await hrService.getEmployees(filters))
    } catch (err) {
      setError(err?.message || 'Unable to load directory.')
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    load()
  }, [load, refreshTick])

  const openJourney = async (employeeId) => {
    try {
      setSelectedJourney(await hrService.getEmployeeJourney(employeeId))
    } catch (err) {
      setError(err?.message || 'Unable to load employee journey.')
    }
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Organisation Employee Directory"
        subtitle="Search, filter, and sort all active new joiners across Technology, HR, and Customer Success."
        badge={`${rows.length} Employees`}
        badgeVariant="teal"
      />

      <Card>
        <CardBody className="flex flex-col gap-3 md:flex-row md:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search name, role, manager, department…"
              value={filters.search}
              onChange={(e) => setFilters({ ...filters, search: e.target.value })}
              className="h-9 w-full rounded-lg border border-slate-200 pl-9 pr-3 text-xs"
            />
          </div>
          <select value={filters.department} onChange={(e) => setFilters({ ...filters, department: e.target.value })} className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs">
            <option value="all">All Departments</option>
            <option value="Technology">Technology</option>
            <option value="HR">HR</option>
            <option value="Customer Success">Customer Success</option>
          </select>
          <select value={filters.phase} onChange={(e) => setFilters({ ...filters, phase: e.target.value })} className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs">
            <option value="all">All Phases</option>
            <option value="pre_joining">Pre-Joining</option>
            <option value="day_1_30">Day 1–30</option>
            <option value="day_30_90">Day 30–90</option>
          </select>
          <select value={filters.health} onChange={(e) => setFilters({ ...filters, health: e.target.value })} className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs">
            <option value="all">All Health</option>
            <option value="on_track">On Track</option>
            <option value="watch">Watch</option>
            <option value="at_risk">At Risk</option>
          </select>
          <select
            value={`${filters.sort_by}:${filters.sort_dir}`}
            onChange={(e) => {
              const [sort_by, sort_dir] = e.target.value.split(':')
              setFilters({ ...filters, sort_by, sort_dir })
            }}
            className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-xs"
          >
            <option value="full_name:asc">Name (A–Z)</option>
            <option value="progress_percent:desc">Progress (High–Low)</option>
            <option value="progress_percent:asc">Progress (Low–High)</option>
            <option value="overdue_tasks_count:desc">Overdue (Most First)</option>
          </select>
        </CardBody>
      </Card>

      {error ? (
        <Card><CardBody><EmptyState icon={AlertCircle} title="Error loading employees" description={error} /></CardBody></Card>
      ) : loading ? (
        <Skeleton className="h-64 w-full rounded-xl" />
      ) : (
        <Card>
          <CardBody className="overflow-x-auto">
            {rows.length === 0 ? (
              <EmptyState icon={Building2} title="No matching employees" description="Try broadening your search or filters." />
            ) : (
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-100 text-[11px] font-medium text-slate-500">
                    <th className="pb-2.5 pr-4">Employee</th>
                    <th className="pb-2.5 pr-4">Department</th>
                    <th className="pb-2.5 pr-4">Manager</th>
                    <th className="pb-2.5 pr-4">Phase</th>
                    <th className="pb-2.5 pr-4 w-40">Progress</th>
                    <th className="pb-2.5 pr-4">Pending</th>
                    <th className="pb-2.5 pr-4">Health</th>
                    <th className="pb-2.5 text-right">Journey</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {rows.map((r) => (
                    <tr key={r.employee_id} className="hover:bg-slate-50/70">
                      <td className="py-3.5 pr-4">
                        <p className="font-semibold text-[#292A27]">{r.full_name}</p>
                        <p className="text-[11px] text-slate-500">{r.designation}</p>
                      </td>
                      <td className="py-3.5 pr-4 text-slate-600">{r.department}</td>
                      <td className="py-3.5 pr-4 text-slate-600">{r.manager_name}</td>
                      <td className="py-3.5 pr-4"><Badge variant="neutral">{r.current_phase_label}</Badge></td>
                      <td className="py-3.5 pr-4"><ProgressBar value={r.progress_percent} tone={r.progress_percent >= 75 ? 'teal' : 'blue'} height="h-2" /></td>
                      <td className="py-3.5 pr-4 text-slate-600">{r.pending_tasks_count}{r.overdue_tasks_count > 0 && <span className="ml-1 text-rose-600 font-medium">({r.overdue_tasks_count} late)</span>}</td>
                      <td className="py-3.5 pr-4">
                        <Badge variant={r.health_status === 'at_risk' ? 'rose' : r.health_status === 'watch' ? 'amber' : 'teal'}>
                          {r.health_status.replace('_', ' ').toUpperCase()}
                        </Badge>
                      </td>
                      <td className="py-3.5 text-right">
                        <Button variant="secondary" size="sm" onClick={() => openJourney(r.employee_id)}>View</Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardBody>
        </Card>
      )}

      {selectedJourney && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40">
          <div className="w-full max-w-3xl max-h-[88vh] overflow-y-auto rounded-2xl border border-slate-200 bg-[#FBFAF6] shadow-xl">
            <div className="flex items-start justify-between gap-4 border-b border-slate-100 px-6 py-4">
              <div>
                <h2 className="text-base font-bold text-[#292A27]">{selectedJourney.profile.full_name} — Full Onboarding Journey</h2>
                <p className="text-xs text-slate-500">{selectedJourney.profile.designation} · {selectedJourney.profile.department} · Manager: {selectedJourney.profile.manager?.full_name} · {selectedJourney.profile.progress_percent}%</p>
              </div>
              <button type="button" onClick={() => setSelectedJourney(null)} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 cursor-pointer"><X className="h-4 w-4" /></button>
            </div>
            <div className="p-6 space-y-5">
              {selectedJourney.phases.map((p) => (
                <div key={p.phase} className="space-y-2">
                  <div className="flex items-center justify-between text-xs font-semibold text-[#292A27]">
                    <span>{p.label}</span>
                    <span>{p.completed_tasks}/{p.total_tasks} ({p.progress_percent}%)</span>
                  </div>
                  <div className="divide-y divide-slate-100 rounded-lg border border-slate-200">
                    {p.tasks.map((t) => (
                      <div key={t.id} className="flex items-center justify-between gap-2 px-3 py-2 text-xs">
                        <span>{t.title} <span className="text-[10px] text-slate-400">({t.owner_type})</span></span>
                        <Badge variant={t.status === 'completed' ? 'teal' : t.status === 'in_progress' ? 'blue' : 'neutral'}>{t.status_label}</Badge>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
