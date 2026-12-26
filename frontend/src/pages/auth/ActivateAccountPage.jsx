import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { AlertCircle, CheckCircle2, Eye, EyeOff, Lock, ShieldCheck } from 'lucide-react'
import { hrManagementService } from '../../services/hrManagementService'
import { BrandLogo } from '../../components/brand/BrandLogo'
import { Button } from '../../components/ui/Button'

export function ActivateAccountPage() {
  const [params] = useSearchParams()
  const token = params.get('token') || ''

  const [checking, setChecking] = useState(true)
  const [verifyInfo, setVerifyInfo] = useState(null)
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [done, setDone] = useState(false)

  useEffect(() => {
    let cancelled = false
    async function verify() {
      if (!token) {
        if (!cancelled) {
          setVerifyInfo({ valid: false, message: 'Missing activation token in invitation link.' })
          setChecking(false)
        }
        return
      }
      try {
        const res = await hrManagementService.verifyActivationToken(token)
        if (!cancelled) setVerifyInfo(res)
      } catch (err) {
        if (!cancelled) {
          setVerifyInfo({
            valid: false,
            message: err?.message || 'Unable to verify activation link.',
          })
        }
      } finally {
        if (!cancelled) setChecking(false)
      }
    }
    verify()
    return () => {
      cancelled = true
    }
  }, [token])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    if (password.length < 8) {
      setError('Password must be at least 8 characters long.')
      return
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    setSubmitting(true)
    try {
      await hrManagementService.activateAccount({
        token,
        password,
        confirm_password: confirmPassword,
      })
      setDone(true)
    } catch (err) {
      setError(err?.message || 'Could not activate your account.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#F0EEE7] flex items-center justify-center p-6">
      <div className="w-full max-w-md space-y-6">
        <div className="flex justify-center">
          <BrandLogo size="lg" />
        </div>

        <div className="nx-card p-7 sm:p-8 space-y-5">
          {checking ? (
            <div className="flex items-center justify-center gap-2 py-8 text-sm text-slate-500">
              <span className="h-4 w-4 rounded-full border-2 border-slate-200 border-t-teal-600 animate-spin" />
              <span>Verifying invitation link…</span>
            </div>
          ) : done ? (
            <div className="space-y-4 text-center">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-teal-50 text-teal-600">
                <CheckCircle2 className="h-6 w-6" />
              </div>
              <h1 className="font-sans text-xl font-bold text-[#292A27]">Account Activated</h1>
              <p className="text-xs text-slate-600">
                Your AV Elevate account is ready. Your password is stored securely using Argon2id hashing and this invitation link has been invalidated.
              </p>
              <Link
                to="/login"
                className="inline-flex h-10 w-full items-center justify-center rounded-lg bg-[#805B3D] px-4 text-sm font-medium text-[#FBFAF6] hover:bg-[#6B4C33] transition-colors"
              >
                Continue to Sign In
              </Link>
            </div>
          ) : !verifyInfo?.valid ? (
            <div className="space-y-4 text-center">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-rose-50 text-rose-600">
                <AlertCircle className="h-6 w-6" />
              </div>
              <h1 className="font-sans text-lg font-bold text-[#292A27]">Invitation Unavailable</h1>
              <p className="text-xs text-slate-600">{verifyInfo?.message}</p>
              <Link
                to="/login"
                className="inline-flex h-9 items-center justify-center rounded-lg border border-slate-200 px-4 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Back to Sign In
              </Link>
            </div>
          ) : (
            <>
              <div className="space-y-1">
                <h1 className="font-sans text-xl font-bold text-[#292A27]">
                  Activate your account
                </h1>
                <p className="text-xs text-slate-500">
                  Welcome to AceVector, <strong className="text-[#292A27]">{verifyInfo.employee_name}</strong> ({verifyInfo.designation}, {verifyInfo.department}).
                </p>
              </div>

              {error && (
                <div role="alert" className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
                  <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-rose-600" />
                  <span>{error}</span>
                </div>
              )}

              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-slate-700">Work Email</label>
                  <input
                    type="text"
                    readOnly
                    value={verifyInfo.email}
                    className="h-10 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 text-sm text-slate-600"
                  />
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="act-pw" className="text-xs font-medium text-slate-700">
                    Create Password
                  </label>
                  <div className="relative">
                    <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                    <input
                      id="act-pw"
                      type={showPassword ? 'text' : 'password'}
                      required
                      minLength={8}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="At least 8 characters"
                      className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] pl-9 pr-10 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((p) => !p)}
                      className="absolute right-2.5 top-2.5 text-slate-400 hover:text-slate-600 cursor-pointer"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="act-confirm" className="text-xs font-medium text-slate-700">
                    Confirm Password
                  </label>
                  <input
                    id="act-confirm"
                    type={showPassword ? 'text' : 'password'}
                    required
                    minLength={8}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Re-enter your password"
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                </div>

                <Button type="submit" variant="primary" size="lg" disabled={submitting} className="w-full">
                  <ShieldCheck className="h-4 w-4" />
                  {submitting ? 'Activating Account…' : 'Set Password & Activate'}
                </Button>
              </form>
            </>
          )}
        </div>

        <p className="text-center text-[11px] text-slate-400">
          AV Elevate by AceVector · Intelligent Onboarding. Meaningful Growth.
        </p>
      </div>
    </div>
  )
}
