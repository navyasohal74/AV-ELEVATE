import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Users,
  UserPlus,
  Search,
  AlertCircle,
  CheckCircle2,
  Clock,
  Ban,
  ChevronRight,
  Archive,
  RotateCcw,
  Trash2,
} from 'lucide-react'
import { hrManagementService } from '../../services/hrManagementService'
import { DeleteEmployeeModal } from '../../components/hr/DeleteEmployeeModal'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { MetricCard } from '../../components/ui/MetricCard'
import { Card, CardBody } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

const STATUS_BADGE = {
  active: { label: 'ACTIVE', variant: 'teal', icon: CheckCircle2 },
  pending_activation: { label: 'PENDING ACTIVATION', variant: 'amber', icon: Clock },
  deactivated: { label: 'DEACTIVATED', variant: 'neutral', icon: Ban },
  archived: { label: 'ARCHIVED', variant: 'rose', icon: Archive },
}

export function HREmployeeManagementPage() {
  const navigate = useNavigate()
  const [employees, setEmployees] = useState([])
  const [meta, setMeta] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [search, setSearch] = useState('')
  const [department, setDepartment] = useState('all')
  const [phase, setPhase] = useState('all')
  const [accountStatus, setAccountStatus] = useState('not_archived')
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [notice, setNotice] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [metaData, rows] = await Promise.all([
        hrManagementService.getMeta(),
        hrManagementService.listEmployees({
          search,
          department,
          phase,
          account_status: accountStatus,
        }),
      ])
      setMeta(metaData)
      setEmployees(rows)
    } catch (err) {
      setError(err?.message || 'Unable to load Employee Directory.')
    } finally {
      setLoading(false)
    }
  }, [search, department, phase, accountStatus])

  useEffect(() => {
    load()
  }, [load])

  const activeCount = employees.filter((e) => e.account_status === 'active').length
  const pendingCount = employees.filter((e) => e.account_status === 'pending_activation').length
  const archivedCount = employees.filter((e) => e.account_status === 'archived').length

  const handleRestore = async (emp) => {
    setNotice(null)
    try {
      await hrManagementService.restoreEmployee(emp.employee_id)
      setNotice(`${emp.full_name} has been restored.`)
      load()
    } catch (err) {
      setNotice(err?.message || 'Could not restore employee.')
    }
  }

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Employee Directory"
        subtitle="Manage AceVector new joiner accounts, onboarding progress, and invite-only activation status."
        badge="HR Only"
        badgeVariant="teal"
        actions={
          <Button variant="primary" size="sm" onClick={() => navigate('/hr/management/new')}>
            <UserPlus className="h-3.5 w-3.5" />
            Add Employee
          </Button>
        }
      />

      {notice && (
        <div className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-xs font-medium text-teal-900">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Shown Employees" value={employees.length} icon={Users} tone="violet" />
        <MetricCard label="Active Accounts" value={activeCount} icon={CheckCircle2} tone="teal" />
        <MetricCard label="Pending Activation" value={pendingCount} icon={Clock} tone="amber" />
        <MetricCard label="Archived" value={archivedCount} icon={Archive} tone="slate" />
      </div>

      {/* Filters */}
      <Card>
        <CardBody className="flex flex-col gap-3 md:flex-row md:items-center">
          <div className="relative flex-1 min-w-0">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by name, email, designation, manager…"
              aria-label="Search employees"
              className="h-9 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] pl-9 pr-3 text-xs text-[#292A27] placeholder:text-slate-400 focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
            />
          </div>

          <div className="flex flex-wrap gap-2">
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              aria-label="Filter by department"
              className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-2.5 text-xs text-slate-700 focus:border-teal-500 focus:outline-none"
            >
              <option value="all">All Departments</option>
              {(meta?.departments || []).map((d) => (
                <option key={d.id} value={d.name}>{d.name}</option>
              ))}
            </select>

            <select
              value={phase}
              onChange={(e) => setPhase(e.target.value)}
              aria-label="Filter by phase"
              className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-2.5 text-xs text-slate-700 focus:border-teal-500 focus:outline-none"
            >
              <option value="all">All Phases</option>
              <option value="pre_joining">Pre-Joining</option>
              <option value="day_1_30">Day 1–30</option>
              <option value="day_30_90">Day 30–90</option>
            </select>

            <select
              value={accountStatus}
              onChange={(e) => setAccountStatus(e.target.value)}
              aria-label="Filter by account status"
              className="h-9 rounded-lg border border-slate-200 bg-[#FBFAF6] px-2.5 text-xs text-slate-700 focus:border-teal-500 focus:outline-none"
            >
              <option value="not_archived">Active &amp; Pending</option>
              <option value="active">Active Only</option>
              <option value="pending_activation">Pending Activation</option>
              <option value="deactivated">Deactivated</option>
              <option value="archived">Archived Employees</option>
              <option value="all">All (incl. Archived)</option>
            </select>
          </div>
        </CardBody>
      </Card>

      {error && (
        <Card>
          <CardBody>
            <EmptyState icon={AlertCircle} title="Could not load employees" description={error} />
          </CardBody>
        </Card>
      )}

      {loading && !error ? (
        <Skeleton className="h-72 w-full rounded-xl" />
      ) : !error && employees.length === 0 ? (
        <Card>
          <CardBody>
            <EmptyState
              icon={Users}
              title="No employees match your filters"
              description="Try clearing filters or add a new employee to generate their 90-day onboarding journey."
              action={
                <Button variant="primary" size="sm" onClick={() => navigate('/hr/management/new')}>
                  <UserPlus className="h-3.5 w-3.5" />
                  Add Employee
                </Button>
              }
            />
          </CardBody>
        </Card>
      ) : !error && (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/80 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="px-4 py-3">Employee</th>
                  <th className="px-4 py-3">Department</th>
                  <th className="px-4 py-3">Manager</th>
                  <th className="px-4 py-3">Joining Date</th>
                  <th className="px-4 py-3">Phase</th>
                  <th className="px-4 py-3 min-w-[140px]">Progress</th>
                  <th className="px-4 py-3">Account</th>
                  <th className="px-4 py-3 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {employees.map((emp) => {
                  const st = STATUS_BADGE[emp.account_status] || STATUS_BADGE.active
                  return (
                    <tr key={emp.employee_id} className="hover:bg-slate-50/70 transition-colors">
                      <td className="px-4 py-3">
                        <Link
                          to={`/hr/management/${emp.employee_id}`}
                          className="font-semibold text-[#292A27] hover:text-teal-700"
                        >
                          {emp.full_name}
                        </Link>
                        <p className="text-[11px] text-slate-500">{emp.email}</p>
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-medium text-slate-800">{emp.department}</p>
                        <p className="text-[11px] text-slate-500">{emp.designation}</p>
                      </td>
                      <td className="px-4 py-3 text-slate-700">{emp.manager_name}</td>
                      <td className="px-4 py-3 text-slate-700 whitespace-nowrap">{emp.start_date}</td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <Badge variant="violet">{emp.current_phase_label}</Badge>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <ProgressBar value={emp.progress_percent} className="flex-1" />
                          <span className="w-8 text-right font-semibold text-[#292A27]">
                            {emp.progress_percent}%
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <Badge variant={st.variant}>{st.label}</Badge>
                      </td>
                      <td className="px-4 py-3 text-right whitespace-nowrap">
                        <div className="inline-flex items-center gap-1.5">
                          {emp.account_status === 'archived' && (
                            <button
                              type="button"
                              onClick={() => handleRestore(emp)}
                              className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-2 py-1.5 text-[11px] font-medium text-teal-700 hover:bg-teal-100 cursor-pointer"
                              title="Restore employee"
                            >
                              <RotateCcw className="h-3 w-3" />
                              Restore
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => setDeleteTarget(emp)}
                            className="inline-flex items-center rounded-lg border border-slate-200 bg-[#FBFAF6] p-1.5 text-slate-500 hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600 cursor-pointer"
                            title={emp.account_status === 'archived' ? 'Check permanent delete eligibility' : 'Archive or delete employee'}
                            aria-label={`Remove ${emp.full_name}`}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                          <Link
                            to={`/hr/management/${emp.employee_id}`}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-[#FBFAF6] px-2.5 py-1.5 text-[11px] font-medium text-slate-700 hover:border-teal-300 hover:text-teal-700 transition-colors"
                          >
                            View
                            <ChevronRight className="h-3 w-3" />
                          </Link>
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {deleteTarget && (
        <DeleteEmployeeModal
          employee={deleteTarget}
          onClose={() => setDeleteTarget(null)}
          onCompleted={(action) => {
            const name = deleteTarget.full_name
            setDeleteTarget(null)
            setNotice(
              action === 'deleted'
                ? `${name} was permanently deleted.`
                : `${name} was safely archived. Historical records remain preserved.`,
            )
            load()
          }}
        />
      )}
    </div>
  )
}
