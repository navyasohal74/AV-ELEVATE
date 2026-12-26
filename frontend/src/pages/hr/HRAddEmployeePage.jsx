import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  UserPlus,
  ArrowLeft,
  AlertCircle,
  CheckCircle2,
  Copy,
  Check,
  Mail,
  ShieldCheck,
} from 'lucide-react'
import { hrManagementService } from '../../services/hrManagementService'
import { SectionHeader } from '../../components/ui/SectionHeader'
import { Card, CardBody, CardHeader } from '../../components/ui/Card'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import { Skeleton } from '../../components/ui/Skeleton'

export function HRAddEmployeePage() {
  const navigate = useNavigate()
  const [meta, setMeta] = useState(null)
  const [loadingMeta, setLoadingMeta] = useState(true)
  const [metaError, setMetaError] = useState(null)

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    department_id: '',
    designation: '',
    start_date: new Date().toISOString().slice(0, 10),
    manager_id: '',
    buddy_id: '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const data = await hrManagementService.getMeta()
        if (!cancelled) {
          setMeta(data)
          if (data.departments.length > 0) {
            setForm((prev) => ({
              ...prev,
              department_id: prev.department_id || String(data.departments[0].id),
              manager_id: prev.manager_id || (data.managers[0] ? String(data.managers[0].id) : ''),
            }))
          }
        }
      } catch (err) {
        if (!cancelled) setMetaError(err?.message || 'Unable to load departments and managers.')
      } finally {
        if (!cancelled) setLoadingMeta(false)
      }
    }
    load()
    return () => {
      cancelled = true
    }
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)

    if (!form.full_name.trim() || !form.email.trim() || !form.designation.trim() || !form.start_date) {
      setError('Please complete all required fields.')
      return
    }
    if (!form.department_id || !form.manager_id) {
      setError('Please select a department and reporting manager.')
      return
    }

    setSubmitting(true)
    try {
      const payload = {
        full_name: form.full_name.trim(),
        email: form.email.trim().toLowerCase(),
        department_id: Number(form.department_id),
        designation: form.designation.trim(),
        start_date: form.start_date,
        manager_id: Number(form.manager_id),
        buddy_id: form.buddy_id ? Number(form.buddy_id) : null,
      }
      const created = await hrManagementService.createEmployee(payload)
      setResult(created)
    } catch (err) {
      setError(err?.message || 'Failed to create employee account.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleCopy = async (text) => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      // Clipboard may be unavailable in restricted contexts
    }
  }

  if (loadingMeta) return <Skeleton className="h-96 w-full rounded-xl" />

  return (
    <div className="space-y-6 max-w-3xl">
      <SectionHeader
        title="Add New Employee"
        subtitle="Create an invite-only employee account and automatically generate their 90-day AV Elevate onboarding journey."
        badge="Invite Only"
        badgeVariant="teal"
        actions={
          <Button variant="secondary" size="sm" onClick={() => navigate('/hr/management')}>
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Directory
          </Button>
        }
      />

      {metaError && (
        <div role="alert" className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-rose-600" />
          <span>{metaError}</span>
        </div>
      )}

      {result ? (
        <Card>
          <CardHeader
            icon={CheckCircle2}
            iconTone="teal"
            title="Employee Created & Onboarding Generated"
            subtitle={`${result.employee.full_name} (${result.employee.email}) is pending account activation.`}
          />
          <CardBody className="space-y-4">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[10px] font-semibold uppercase text-slate-500">Tasks Created</p>
                <p className="mt-1 font-sans text-xl font-bold text-[#292A27]">
                  {result.onboarding_generated.tasks_created}
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[10px] font-semibold uppercase text-slate-500">Milestones</p>
                <p className="mt-1 font-sans text-xl font-bold text-[#292A27]">
                  {result.onboarding_generated.milestones_created}
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[10px] font-semibold uppercase text-slate-500">Documents</p>
                <p className="mt-1 font-sans text-xl font-bold text-[#292A27]">
                  {result.onboarding_generated.documents_created}
                </p>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <p className="text-[10px] font-semibold uppercase text-slate-500">Learning Items</p>
                <p className="mt-1 font-sans text-xl font-bold text-[#292A27]">
                  {result.onboarding_generated.resources_assigned}
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-2 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <Mail className="h-4 w-4 text-slate-600" />
                <span className="font-semibold text-[#292A27]">Email Invitation Status:</span>
                <Badge
                  variant={
                    result.activation.email_delivery.status === 'SENT'
                      ? 'teal'
                      : result.activation.email_delivery.status === 'FAILED'
                        ? 'rose'
                        : 'amber'
                  }
                >
                  {result.activation.email_delivery.status === 'SENT'
                    ? 'SENT'
                    : result.activation.email_delivery.status === 'FAILED'
                      ? 'FAILED'
                      : 'NOT CONFIGURED'}
                </Badge>
                {result.activation.email_delivery.attempts > 0 && (
                  <span className="text-[11px] text-slate-500">
                    ({result.activation.email_delivery.attempts} attempt{result.activation.email_delivery.attempts === 1 ? '' : 's'})
                  </span>
                )}
              </div>
              <p className="text-slate-600">{result.activation.email_delivery.message}</p>
            </div>

            {result.activation.dev_activation_url && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-2.5">
                <p className="text-xs font-semibold text-amber-950">
                  Development-Only One-Time Activation Link
                </p>
                <p className="text-[11px] text-amber-900">{result.activation.dev_notice}</p>
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    readOnly
                    value={result.activation.dev_activation_url}
                    aria-label="Activation link"
                    className="h-9 flex-1 rounded-lg border border-amber-200 bg-[#FBFAF6] px-3 text-[11px] font-mono text-slate-800"
                  />
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => handleCopy(result.activation.dev_activation_url)}
                  >
                    {copied ? <Check className="h-3.5 w-3.5 text-teal-600" /> : <Copy className="h-3.5 w-3.5" />}
                    {copied ? 'Copied' : 'Copy'}
                  </Button>
                </div>
                <p className="text-[10px] text-amber-800">
                  Expires: {new Date(result.activation.expires_at).toLocaleString()} · Only the SHA-256 hash is stored in the database.
                </p>
              </div>
            )}

            <div className="flex flex-wrap gap-2.5 pt-2">
              <Button
                variant="primary"
                size="sm"
                onClick={() => navigate(`/hr/management/${result.employee.employee_id}`)}
              >
                Open Employee Details
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  setResult(null)
                  setForm((prev) => ({ ...prev, full_name: '', email: '', designation: '', buddy_id: '' }))
                }}
              >
                <UserPlus className="h-3.5 w-3.5" />
                Add Another Employee
              </Button>
            </div>
          </CardBody>
        </Card>
      ) : (
        <Card>
          <CardHeader
            icon={ShieldCheck}
            iconTone="teal"
            title="New Joiner Profile"
            subtitle="Role is enforced server-side as Employee. Accounts remain inactive until the employee activates via their one-time token."
          />
          <CardBody>
            {error && (
              <div role="alert" className="mb-4 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-rose-600" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label htmlFor="emp-name" className="text-xs font-medium text-slate-700">
                    Full Name <span className="text-rose-500">*</span>
                  </label>
                  <input
                    id="emp-name"
                    required
                    value={form.full_name}
                    onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                    placeholder="e.g. Priya Sharma"
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm text-[#292A27] focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="emp-email" className="text-xs font-medium text-slate-700">
                    Work Email <span className="text-rose-500">*</span>
                  </label>
                  <input
                    id="emp-email"
                    type="email"
                    required
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    placeholder={
                      meta?.allowed_work_email_domains?.length
                        ? `name@${meta.allowed_work_email_domains[0]}`
                        : 'name@company.com'
                    }
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm text-[#292A27] focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                  {meta?.allowed_work_email_domains?.length > 0 ? (
                    <p className="text-[10px] text-slate-500">
                      Approved work domains: <strong>{meta.allowed_work_email_domains.join(', ')}</strong>
                    </p>
                  ) : (
                    meta?.environment === 'production' && (
                      <p className="text-[10px] text-slate-500">
                        Use a verified corporate email domain (.local and personal domains blocked in production).
                      </p>
                    )
                  )}
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="emp-dept" className="text-xs font-medium text-slate-700">
                    Department <span className="text-rose-500">*</span>
                  </label>
                  <select
                    id="emp-dept"
                    required
                    value={form.department_id}
                    onChange={(e) => setForm({ ...form, department_id: e.target.value })}
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm text-[#292A27] focus:border-teal-500 focus:outline-none"
                  >
                    {(meta?.departments || []).map((d) => (
                      <option key={d.id} value={d.id}>{d.name}</option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="emp-designation" className="text-xs font-medium text-slate-700">
                    Designation <span className="text-rose-500">*</span>
                  </label>
                  <input
                    id="emp-designation"
                    required
                    value={form.designation}
                    onChange={(e) => setForm({ ...form, designation: e.target.value })}
                    placeholder="e.g. Associate Software Engineer"
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm text-[#292A27] focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="emp-start" className="text-xs font-medium text-slate-700">
                    Joining Date <span className="text-rose-500">*</span>
                  </label>
                  <input
                    id="emp-start"
                    type="date"
                    required
                    value={form.start_date}
                    onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm text-[#292A27] focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="emp-manager" className="text-xs font-medium text-slate-700">
                    Reporting Manager <span className="text-rose-500">*</span>
                  </label>
                  <select
                    id="emp-manager"
                    required
                    value={form.manager_id}
                    onChange={(e) => setForm({ ...form, manager_id: e.target.value })}
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm text-[#292A27] focus:border-teal-500 focus:outline-none"
                  >
                    {(meta?.managers || []).map((m) => (
                      <option key={m.id} value={m.id}>
                        {m.full_name} ({m.department} · {m.role.toUpperCase()})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5 sm:col-span-2">
                  <label htmlFor="emp-buddy" className="text-xs font-medium text-slate-700">
                    Onboarding Buddy <span className="text-slate-400">(optional)</span>
                  </label>
                  <select
                    id="emp-buddy"
                    value={form.buddy_id}
                    onChange={(e) => setForm({ ...form, buddy_id: e.target.value })}
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm text-[#292A27] focus:border-teal-500 focus:outline-none"
                  >
                    <option value="">— No buddy assigned yet —</option>
                    {(meta?.buddies || []).map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.full_name} ({b.designation}, {b.department})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-[11px] text-slate-600">
                <strong>Automatic Onboarding Setup:</strong> Submitting creates 20 tasks across Pre-Joining, Day 1–30, and Day 30–90, 5 milestones, 5 required document slots, and assigns department-relevant learning modules.
              </div>

              <div className="flex items-center justify-end gap-2.5 pt-2">
                <Button type="button" variant="secondary" size="sm" onClick={() => navigate('/hr/management')}>
                  Cancel
                </Button>
                <Button type="submit" variant="primary" size="sm" disabled={submitting}>
                  <UserPlus className="h-3.5 w-3.5" />
                  {submitting ? 'Creating Employee…' : 'Create Employee & Generate Journey'}
                </Button>
              </div>
            </form>
          </CardBody>
        </Card>
      )}
    </div>
  )
}
