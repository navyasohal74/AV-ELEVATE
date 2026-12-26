import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { AlertCircle, CheckCircle2, Eye, EyeOff, Lock, Mail, ShieldCheck } from 'lucide-react'
import { hrManagementService } from '../../services/hrManagementService'
import { BrandLogo } from '../../components/brand/BrandLogo'
import { Button } from '../../components/ui/Button'

export function ResetPasswordPage() {
  const [params] = useSearchParams()
  const token = params.get('token') || ''

  const [email, setEmail] = useState('')
  const [reqSubmitted, setReqSubmitted] = useState(false)
  const [reqMessage, setReqMessage] = useState('')
  const [smtpReady, setSmtpReady] = useState(true)

  const [checking, setChecking] = useState(Boolean(token))
  const [verifyInfo, setVerifyInfo] = useState(null)
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)
  const [done, setDone] = useState(false)

  useEffect(() => {
    if (!token) return
    let cancelled = false
    async function verify() {
      try {
        const res = await hrManagementService.verifyResetToken(token)
        if (!cancelled) setVerifyInfo(res)
      } catch (err) {
        if (!cancelled) setVerifyInfo({ valid: false, message: err?.message || 'Unable to verify reset link.' })
      } finally {
        if (!cancelled) setChecking(false)
      }
    }
    verify()
    return () => {
      cancelled = true
    }
  }, [token])

  const handleRequest = async (e) => {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      const res = await hrManagementService.requestPasswordReset(email.trim().toLowerCase())
      setReqMessage(res.message)
      setSmtpReady(Boolean(res.email_delivery_configured))
      setReqSubmitted(true)
    } catch (err) {
      setError(err?.message || 'Could not process password reset request.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleConfirm = async (e) => {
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
      await hrManagementService.confirmPasswordReset({
        token,
        password,
        confirm_password: confirmPassword,
      })
      setDone(true)
    } catch (err) {
      setError(err?.message || 'Could not reset password.')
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
          {!token ? (
            reqSubmitted ? (
              <div className="space-y-4 text-center">
                <CheckCircle2 className="mx-auto h-10 w-10 text-teal-600" />
                <h1 className="font-sans text-lg font-bold text-[#292A27]">Request Processed</h1>
                <p className="text-xs text-slate-600">{reqMessage}</p>
                {!smtpReady && (
                  <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] text-amber-900">
                    Email delivery (SMTP) is not configured in this environment, so no email was sent. Contact your administrator to complete SMTP setup.
                  </div>
                )}
                <Link to="/login" className="inline-flex h-10 w-full items-center justify-center rounded-lg bg-[#805B3D] hover:bg-[#6B4C33] text-sm font-medium text-[#FBFAF6] transition-colors">
                  Back to Sign In
                </Link>
              </div>
            ) : (
              <form onSubmit={handleRequest} className="space-y-4">
                <div className="space-y-1">
                  <h1 className="font-sans text-xl font-bold text-[#292A27]">Reset your password</h1>
                  <p className="text-xs text-slate-500">Enter your work email address to request a one-time reset link.</p>
                </div>
                {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">{error}</div>}
                <div className="space-y-1.5">
                  <label htmlFor="reset-email" className="text-xs font-medium text-slate-700">Work Email</label>
                  <div className="relative">
                    <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                    <input
                      id="reset-email"
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="name@company.com"
                      className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] pl-9 pr-3 text-sm focus:border-teal-500 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                    />
                  </div>
                </div>
                <Button type="submit" variant="primary" size="lg" disabled={submitting} className="w-full">
                  {submitting ? 'Processing…' : 'Send Reset Instructions'}
                </Button>
                <div className="text-center">
                  <Link to="/login" className="text-xs text-slate-500 hover:text-[#292A27]">Back to Sign In</Link>
                </div>
              </form>
            )
          ) : checking ? (
            <div className="py-8 text-center text-sm text-slate-500">Verifying reset link…</div>
          ) : done ? (
            <div className="space-y-4 text-center">
              <CheckCircle2 className="mx-auto h-10 w-10 text-teal-600" />
              <h1 className="font-sans text-lg font-bold text-[#292A27]">Password Updated</h1>
              <p className="text-xs text-slate-600">All prior sessions have been signed out. Sign in with your new password.</p>
              <Link to="/login" className="inline-flex h-10 w-full items-center justify-center rounded-lg bg-[#805B3D] hover:bg-[#6B4C33] text-sm font-medium text-[#FBFAF6] transition-colors">
                Continue to Sign In
              </Link>
            </div>
          ) : !verifyInfo?.valid ? (
            <div className="space-y-4 text-center">
              <AlertCircle className="mx-auto h-10 w-10 text-rose-600" />
              <h1 className="font-sans text-lg font-bold text-[#292A27]">Invalid Reset Link</h1>
              <p className="text-xs text-slate-600">{verifyInfo?.message}</p>
              <Link to="/reset-password" className="text-xs font-medium text-teal-700 hover:underline">Request a new reset link</Link>
            </div>
          ) : (
            <form onSubmit={handleConfirm} className="space-y-4">
              <div className="space-y-1">
                <h1 className="font-sans text-xl font-bold text-[#292A27]">Set a new password</h1>
                <p className="text-xs text-slate-500">{verifyInfo.email}</p>
              </div>
              {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">{error}</div>}
              <div className="space-y-1.5">
                <label htmlFor="rp-pw" className="text-xs font-medium text-slate-700">New Password</label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    id="rp-pw"
                    type={showPassword ? 'text' : 'password'}
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] pl-9 pr-10 text-sm focus:border-teal-500 focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    className="absolute right-2.5 top-2.5 text-slate-400 cursor-pointer"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>
              <div className="space-y-1.5">
                <label htmlFor="rp-confirm" className="text-xs font-medium text-slate-700">Confirm Password</label>
                <input
                  id="rp-confirm"
                  type={showPassword ? 'text' : 'password'}
                  required
                  minLength={8}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] px-3 text-sm focus:border-teal-500 focus:outline-none"
                />
              </div>
              <Button type="submit" variant="primary" size="lg" disabled={submitting} className="w-full">
                <ShieldCheck className="h-4 w-4" />
                {submitting ? 'Updating…' : 'Update Password'}
              </Button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
