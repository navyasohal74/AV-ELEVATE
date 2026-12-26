import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  AlertCircle,
  CheckCircle2,
  Clock,
  Mail,
  Pencil,
  Save,
  Copy,
  Check,
  Ban,
  ShieldCheck,
  Archive,
  RotateCcw,
  Trash2,
} from 'lucide-react'
import { hrManagementService } from '../../services/hrManagementService'
import { DeleteEmployeeModal } from '../../components/hr/DeleteEmployeeModal'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { ProgressBar } from '../../components/ui/ProgressBar'
import { EmptyState } from '../../components/ui/EmptyState'
import { Skeleton } from '../../components/ui/Skeleton'

const STATUS_BADGE = {
  active: { label: 'ACTIVE', variant: 'teal' },
  pending_activation: { label: 'PENDING ACTIVATION', variant: 'amber' },
  deactivated: { label: 'DEACTIVATED', variant: 'neutral' },
  archived: { label: 'ARCHIVED', variant: 'rose' },
}

export function HREmployeeDetailPage() {
  const { employeeId } = useParams()
  const navigate = useNavigate()
  const [emp, setEmp] = useState(null)
  const [meta, setMeta] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [editing, setEditing] = useState(false)
  const [form, setForm] = useState({})
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState(null)
  const [inviteInfo, setInviteInfo] = useState(null)
  const [copied, setCopied] = useState(false)
  const [showDeleteModal, setShowDeleteModal] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [detail, metaData] = await Promise.all([
        hrManagementService.getEmployee(employeeId),
        hrManagementService.getMeta(),
      ])
      setEmp(detail)
      setMeta(metaData)
      setForm({
        full_name: detail.full_name,
        designation: detail.designation,
        department_id: String(detail.department_id),
        start_date: detail.start_date || '',
        manager_id: detail.manager_id ? String(detail.manager_id) : '',
        buddy_id: detail.buddy_id ? String(detail.buddy_id) : '',
      })
    } catch (err) {
      setError(err?.message || 'Unable to load employee profile.')
    } finally {
      setLoading(false)
    }
  }, [employeeId])

  useEffect(() => {
    load()
  }, [load])

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    setNotice(null)
    try {
      const updated = await hrManagementService.updateEmployee(employeeId, {
        full_name: form.full_name.trim(),
        designation: form.designation.trim(),
        department_id: Number(form.department_id),
        start_date: form.start_date,
        manager_id: form.manager_id ? Number(form.manager_id) : undefined,
        buddy_id: form.buddy_id ? Number(form.buddy_id) : null,
      })
      setEmp(updated)
      setEditing(false)
      setNotice('Employee profile updated.')
    } catch (err) {
      setNotice(err?.message || 'Could not update profile.')
    } finally {
      setSaving(false)
    }
  }

  const handleToggleActive = async (nextActive) => {
    setSaving(true)
    setNotice(null)
    try {
      const updated = await hrManagementService.updateEmployee(employeeId, { is_active: nextActive })
      setEmp(updated)
      setNotice(nextActive ? 'Account reactivated.' : 'Account deactivated. Unused activation invites revoked.')
    } catch (err) {
      setNotice(err?.message || 'Status update failed.')
    } finally {
      setSaving(false)
    }
  }

  const handleReissueInvite = async () => {
    setSaving(true)
    setNotice(null)
    try {
      const inv = await hrManagementService.reissueInvite(employeeId)
      setInviteInfo(inv)
      await load()
    } catch (err) {
      setNotice(err?.message || 'Could not reissue activation invite.')
    } finally {
      setSaving(false)
    }
  }

  if (loading && !emp) return <Skeleton className="h-96 w-full rounded-xl" />
  if (error) {
    return (
      <Card>
        <CardBody>
          <EmptyState icon={AlertCircle} title="Could not load employee" description={error} />
        </CardBody>
      </Card>
    )
  }

  const st = STATUS_BADGE[emp.account_status] || STATUS_BADGE.active

  return (
    <div className="space-y-6">
      <SectionHeader
        title={emp.full_name}
        subtitle={`${emp.designation} · ${emp.department} · ${emp.email}`}
        badge={st.label}
        badgeVariant={st.variant}
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={() => navigate('/hr/management')}>
              <ArrowLeft className="h-3.5 w-3.5" />
              Directory
            </Button>
            {emp.account_status !== 'active' && emp.account_status !== 'archived' && (
              <Button variant="subtleViolet" size="sm" disabled={saving} onClick={handleReissueInvite}>
                <Mail className="h-3.5 w-3.5" />
                Reissue Invite
              </Button>
            )}
            {emp.account_status === 'archived' && (
              <Button
                variant="primary"
                size="sm"
                disabled={saving}
                onClick={async () => {
                  setSaving(true)
                  try {
                    const updated = await hrManagementService.restoreEmployee(employeeId)
                    setEmp(updated)
                    setNotice('Employee restored cleanly.')
                  } catch (err) {
                    setNotice(err?.message || 'Restore failed.')
                  } finally {
                    setSaving(false)
                  }
                }}
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Restore Employee
              </Button>
            )}
            <Button variant="secondary" size="sm" onClick={() => setEditing((v) => !v)}>
              <Pencil className="h-3.5 w-3.5" />
              {editing ? 'Cancel Edit' : 'Edit Profile'}
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setShowDeleteModal(true)}
              className="border-rose-200 text-rose-700 hover:bg-rose-50"
            >
              {emp.account_status === 'archived' ? <Trash2 className="h-3.5 w-3.5" /> : <Archive className="h-3.5 w-3.5" />}
              {emp.account_status === 'archived' ? 'Delete Options' : 'Archive / Delete'}
            </Button>
          </>
        }
      />

      {notice && (
        <div className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-xs font-medium text-teal-900">
          {notice}
        </div>
      )}

      {inviteInfo?.dev_activation_url && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-2">
          <p className="text-xs font-semibold text-amber-950">New Development-Only One-Time Activation Link</p>
          <p className="text-[11px] text-amber-900">{inviteInfo.dev_notice}</p>
          <div className="flex items-center gap-2">
            <input
              type="text"
              readOnly
              value={inviteInfo.dev_activation_url}
              className="h-9 flex-1 rounded-lg border border-amber-200 bg-[#FBFAF6] px-3 text-[11px] font-mono text-slate-800"
            />
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={async () => {
                await navigator.clipboard.writeText(inviteInfo.dev_activation_url)
                setCopied(true)
                setTimeout(() => setCopied(false), 2000)
              }}
            >
              {copied ? <Check className="h-3.5 w-3.5 text-teal-600" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? 'Copied' : 'Copy'}
            </Button>
          </div>
        </div>
      )}

      {editing && (
        <Card>
          <CardHeader icon={Pencil} iconTone="violet" title="Edit Permitted Profile Fields" />
          <CardBody>
            <form onSubmit={handleSave} className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-1">
                <label className="text-xs font-medium text-slate-700">Full Name</label>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
                />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-slate-700">Designation</label>
                <input
                  required
                  value={form.designation}
                  onChange={(e) => setForm({ ...form, designation: e.target.value })}
                  className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
                />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-slate-700">Department</label>
                <select
                  value={form.department_id}
                  onChange={(e) => setForm({ ...form, department_id: e.target.value })}
                  className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
                >
                  {(meta?.departments || []).map((d) => (
                    <option key={d.id} value={d.id}>{d.name}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-slate-700">Joining Date</label>
                <input
                  type="date"
                  required
                  value={form.start_date}
                  onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                  className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
                />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-slate-700">Reporting Manager</label>
                <select
                  value={form.manager_id}
                  onChange={(e) => setForm({ ...form, manager_id: e.target.value })}
                  className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
                >
                  {(meta?.managers || []).map((m) => (
                    <option key={m.id} value={m.id}>{m.full_name} ({m.department})</option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-slate-700">Onboarding Buddy</label>
                <select
                  value={form.buddy_id}
                  onChange={(e) => setForm({ ...form, buddy_id: e.target.value })}
                  className="h-9 w-full rounded-lg border border-slate-200 px-3 text-xs"
                >
                  <option value="">— Unassigned —</option>
                  {(meta?.buddies || [])
                    .filter((b) => b.id !== emp.employee_id)
                    .map((b) => (
                      <option key={b.id} value={b.id}>{b.full_name} ({b.department})</option>
                    ))}
                </select>
              </div>
              <div className="sm:col-span-2 flex justify-end gap-2">
                <Button type="button" variant="secondary" size="sm" onClick={() => setEditing(false)}>Cancel</Button>
                <Button type="submit" variant="primary" size="sm" disabled={saving}>
                  <Save className="h-3.5 w-3.5" />
                  Save Changes
                </Button>
              </div>
            </form>
          </CardBody>
        </Card>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader icon={ShieldCheck} iconTone="teal" title="Profile & Onboarding Summary" />
          <CardBody className="space-y-4">
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 text-xs">
              <div><p className="text-slate-500">Joining Date</p><p className="mt-0.5 font-semibold text-[#292A27]">{emp.start_date}</p></div>
              <div><p className="text-slate-500">90-Day Target</p><p className="mt-0.5 font-semibold text-[#292A27]">{emp.target_90_day_date}</p></div>
              <div><p className="text-slate-500">Current Phase</p><p className="mt-0.5 font-semibold text-[#292A27]">{emp.current_phase_label}</p></div>
              <div><p className="text-slate-500">Reporting Manager</p><p className="mt-0.5 font-semibold text-[#292A27]">{emp.manager?.full_name || 'Unassigned'}</p></div>
              <div><p className="text-slate-500">Onboarding Buddy</p><p className="mt-0.5 font-semibold text-[#292A27]">{emp.buddy?.full_name || 'Unassigned'}</p></div>
              <div><p className="text-slate-500">Created By</p><p className="mt-0.5 font-semibold text-[#292A27]">{emp.created_by_name || 'Seeded Record'}</p></div>
            </div>

            <div className="space-y-1.5 pt-2">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-slate-600">Overall Onboarding Progress</span>
                <span className="font-bold text-[#292A27]">{emp.progress_percent}%</span>
              </div>
              <ProgressBar value={emp.progress_percent} />
            </div>
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={Clock} iconTone="amber" title="Account Status" />
          <CardBody className="space-y-3 text-xs">
            <Badge variant={st.variant}>{st.label}</Badge>
            {emp.activated_at && (
              <p className="text-slate-600">Activated: {new Date(emp.activated_at).toLocaleString()}</p>
            )}
            {emp.archived_at && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 p-2.5 text-[11px] text-rose-900 space-y-0.5">
                <p><strong>Archived:</strong> {new Date(emp.archived_at).toLocaleString()}</p>
                {emp.archived_by_name && <p>By: {emp.archived_by_name}</p>}
                {emp.archive_reason && <p>Reason: {emp.archive_reason}</p>}
              </div>
            )}
            {emp.pending_invite_expires_at && emp.account_status === 'pending_activation' && (
              <p className="text-slate-600">
                Invite expires: {new Date(emp.pending_invite_expires_at).toLocaleString()}
              </p>
            )}
            {emp.latest_invite && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 space-y-1 text-[11px]">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-slate-700">Email Delivery</span>
                  <Badge
                    variant={
                      emp.latest_invite.delivery_status === 'SENT'
                        ? 'teal'
                        : emp.latest_invite.delivery_status === 'FAILED'
                          ? 'rose'
                          : 'amber'
                    }
                  >
                    {emp.latest_invite.delivery_status === 'SENT'
                      ? 'SENT'
                      : emp.latest_invite.delivery_status === 'FAILED'
                        ? 'FAILED'
                        : 'NOT CONFIGURED'}
                  </Badge>
                </div>
                <p className="text-slate-500">
                  Attempts: {emp.latest_invite.delivery_attempts}
                  {emp.latest_invite.last_delivery_at
                    ? ` · ${new Date(emp.latest_invite.last_delivery_at).toLocaleString()}`
                    : ''}
                </p>
                {emp.latest_invite.delivery_error && (
                  <p className="text-rose-700">Error: {emp.latest_invite.delivery_error}</p>
                )}
              </div>
            )}
            <div className="pt-2">
              {emp.is_active ? (
                <Button variant="secondary" size="sm" disabled={saving} onClick={() => handleToggleActive(false)}>
                  <Ban className="h-3.5 w-3.5 text-rose-600" />
                  Deactivate Account
                </Button>
              ) : (
                emp.account_status === 'deactivated' && (
                  <Button variant="primary" size="sm" disabled={saving} onClick={() => handleToggleActive(true)}>
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Reactivate Account
                  </Button>
                )
              )}
            </div>
          </CardBody>
        </Card>
      </div>

      {/* Milestones */}
      <Card>
        <CardHeader icon={CheckCircle2} iconTone="violet" title="Milestones" />
        <CardBody className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {emp.milestones.map((m) => (
            <div key={m.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 space-y-1">
              <p className="text-[10px] font-semibold uppercase text-slate-500">Day {m.target_day}</p>
              <p className="text-xs font-semibold text-[#292A27]">{m.title}</p>
              <p className="text-[11px] text-slate-500">Due: {m.due_date}</p>
              <Badge variant={m.status === 'completed' ? 'teal' : m.status === 'in_progress' ? 'blue' : 'neutral'}>
                {m.status_label}
              </Badge>
            </div>
          ))}
        </CardBody>
      </Card>

      {/* Pending & Completed Tasks */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader icon={Clock} iconTone="amber" title={`Pending Tasks (${emp.pending_tasks.length})`} />
          <CardBody className="divide-y divide-slate-100 max-h-96 overflow-y-auto nx-scrollbar">
            {emp.pending_tasks.length === 0 ? (
              <p className="text-xs text-slate-500 py-3">All onboarding tasks are completed.</p>
            ) : (
              emp.pending_tasks.map((t) => (
                <div key={t.id} className="py-2.5 flex items-start justify-between gap-3 text-xs">
                  <div className="min-w-0">
                    <p className="font-medium text-[#292A27]">{t.title}</p>
                    <p className="text-[11px] text-slate-500">
                      {t.phase_label} · Owner: {t.owner_type.toUpperCase()} · Due {t.due_date}
                    </p>
                  </div>
                  <Badge variant="neutral">{t.status_label}</Badge>
                </div>
              ))
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={CheckCircle2} iconTone="teal" title={`Completed Tasks (${emp.completed_tasks.length})`} />
          <CardBody className="divide-y divide-slate-100 max-h-96 overflow-y-auto nx-scrollbar">
            {emp.completed_tasks.length === 0 ? (
              <p className="text-xs text-slate-500 py-3">No tasks completed yet.</p>
            ) : (
              emp.completed_tasks.map((t) => (
                <div key={t.id} className="py-2.5 flex items-start justify-between gap-3 text-xs">
                  <div className="min-w-0">
                    <p className="font-medium text-[#292A27]">{t.title}</p>
                    <p className="text-[11px] text-slate-500">{t.phase_label}</p>
                  </div>
                  <Badge variant="teal">COMPLETED</Badge>
                </div>
              ))
            )}
          </CardBody>
        </Card>
      </div>
      {showDeleteModal && (
        <DeleteEmployeeModal
          employee={emp}
          onClose={() => setShowDeleteModal(false)}
          onCompleted={(action) => {
            setShowDeleteModal(false)
            if (action === 'deleted') {
              navigate('/hr/management', { replace: true })
            } else {
              load()
              setNotice('Employee safely archived. All historical records remain preserved.')
            }
          }}
        />
      )}
    </div>
  )
}
