import { useEffect, useState } from 'react'
import { AlertTriangle, Archive, Trash2, X, ShieldAlert } from 'lucide-react'
import { hrManagementService } from '../../services/hrManagementService'
import { Button } from '../ui/Button'

/**
 * HR confirmation dialog for Safe Archive vs. Permanent Delete.
 * Eligibility is always fetched live from the backend.
 */
export function DeleteEmployeeModal({ employee, onClose, onCompleted }) {
  const [loading, setLoading] = useState(true)
  const [eligibility, setEligibility] = useState(null)
  const [error, setError] = useState(null)
  const [archiveReason, setArchiveReason] = useState('')
  const [confirmEmail, setConfirmEmail] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let cancelled = false
    async function check() {
      setLoading(true)
      setError(null)
      try {
        const res = await hrManagementService.getDeleteEligibility(employee.employee_id)
        if (!cancelled) setEligibility(res)
      } catch (err) {
        if (!cancelled) setError(err?.message || 'Unable to verify deletion eligibility.')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    check()
    return () => {
      cancelled = true
    }
  }, [employee.employee_id])

  const handleArchive = async () => {
    setSubmitting(true)
    setError(null)
    try {
      await hrManagementService.archiveEmployee(employee.employee_id, archiveReason.trim())
      onCompleted?.('archived')
    } catch (err) {
      setError(err?.message || 'Archive failed.')
    } finally {
      setSubmitting(false)
    }
  }

  const handlePermanentDelete = async () => {
    if (confirmEmail.trim().toLowerCase() !== employee.email.toLowerCase()) {
      setError('Please type the exact employee email address to confirm permanent deletion.')
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      await hrManagementService.permanentlyDeleteEmployee(employee.employee_id, confirmEmail.trim())
      onCompleted?.('deleted')
    } catch (err) {
      const msg =
        typeof err?.detail?.detail === 'object' && err.detail.detail?.message
          ? err.detail.detail.message
          : err?.message || 'Permanent deletion failed.'
      setError(msg)
    } finally {
      setSubmitting(false)
    }
  }

  const canConfirmDelete =
    Boolean(eligibility?.eligible) &&
    confirmEmail.trim().toLowerCase() === employee.email.toLowerCase()

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-[1px]" onClick={onClose} aria-hidden="true" />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="delete-emp-title"
        className="relative z-10 w-full max-w-lg rounded-2xl border border-slate-200 bg-[#FBFAF6] p-6 shadow-xl space-y-5"
      >
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-rose-50 text-rose-600 border border-rose-100">
              <AlertTriangle className="h-5 w-5" />
            </div>
            <div>
              <h2 id="delete-emp-title" className="font-sans text-base font-bold text-[#292A27]">
                Remove Employee Account
              </h2>
              <p className="text-xs text-slate-600 mt-0.5">
                <strong>{employee.full_name}</strong> ({employee.email})
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
            aria-label="Close modal"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {error && (
          <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
            {error}
          </div>
        )}

        {loading ? (
          <div className="py-6 text-center text-xs text-slate-500">Checking retention &amp; deletion eligibility…</div>
        ) : (
          <div className="space-y-4">
            {/* Option A: Safe Archive (always available for non-archived accounts) */}
            {employee.account_status !== 'archived' && (
              <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 space-y-2.5">
                <div className="flex items-center gap-2">
                  <Archive className="h-4 w-4 text-amber-700" />
                  <h3 className="text-xs font-bold text-amber-950">Safe Archive / Deactivate (Recommended)</h3>
                </div>
                <p className="text-[11px] text-amber-900">
                  Blocks login, revokes active sessions &amp; pending invites, removes the employee from active lists and nudges, while preserving all historical onboarding and audit records. Can be restored by HR later.
                </p>
                <input
                  type="text"
                  value={archiveReason}
                  onChange={(e) => setArchiveReason(e.target.value)}
                  placeholder="Optional reason (e.g. Offer withdrawn, role change, exited)"
                  className="h-9 w-full rounded-lg border border-amber-200 bg-[#FBFAF6] px-3 text-xs text-[#292A27] focus:border-amber-500 focus:outline-none"
                />
                <Button variant="secondary" size="sm" disabled={submitting} onClick={handleArchive}>
                  <Archive className="h-3.5 w-3.5" />
                  {submitting ? 'Archiving…' : 'Archive Employee'}
                </Button>
              </div>
            )}

            {/* Option B: Permanent Delete (strictly backend-gated) */}
            <div
              className={`rounded-xl border p-4 space-y-2.5 ${
                eligibility?.eligible ? 'border-rose-200 bg-rose-50/60' : 'border-slate-200 bg-slate-50'
              }`}
            >
              <div className="flex items-center gap-2">
                {eligibility?.eligible ? (
                  <Trash2 className="h-4 w-4 text-rose-600" />
                ) : (
                  <ShieldAlert className="h-4 w-4 text-slate-500" />
                )}
                <h3 className="text-xs font-bold text-[#292A27]">
                  Permanent Deletion {eligibility?.eligible ? '(Eligible)' : '(Not Permitted)'}
                </h3>
              </div>

              {eligibility?.eligible ? (
                <>
                  <p className="text-[11px] text-rose-900">
                    This account has never been activated and has zero retention-bound business records. Permanent deletion cannot be undone. Type <strong>{employee.email}</strong> to confirm:
                  </p>
                  <input
                    type="email"
                    value={confirmEmail}
                    onChange={(e) => setConfirmEmail(e.target.value)}
                    placeholder={employee.email}
                    aria-label="Confirm employee email for permanent deletion"
                    className="h-9 w-full rounded-lg border border-rose-200 bg-[#FBFAF6] px-3 text-xs text-[#292A27] focus:border-rose-500 focus:outline-none"
                  />
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={submitting || !canConfirmDelete}
                    onClick={handlePermanentDelete}
                    className="border-[#991B1B] bg-[#991B1B] text-[#FBFAF6] hover:bg-[#7F1D1D] disabled:bg-rose-300"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    {submitting ? 'Deleting…' : 'Permanently Delete Account'}
                  </Button>
                </>
              ) : (
                <div className="space-y-1.5 text-[11px] text-slate-600">
                  <p>Permanent deletion is blocked by retention controls:</p>
                  <ul className="list-disc pl-4 space-y-0.5 text-slate-700">
                    {(eligibility?.reasons || []).map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}

        <div className="flex justify-end">
          <Button variant="ghost" size="sm" onClick={onClose}>
            Cancel
          </Button>
        </div>
      </div>
    </div>
  )
}
