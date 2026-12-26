import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, Lock, Mail, ShieldCheck, AlertCircle } from 'lucide-react'
import { useAuth } from '../../context/RoleContext'
import { ROLES } from '../../config/navigation'
import { Button } from '../../components/ui/Button'
import { BrandLogo } from '../../components/brand/BrandLogo'

export function LoginPage() {
  const { isAuthenticated, user, login, apiStatus } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  if (isAuthenticated && user) {
    return <Navigate to={ROLES[user.role]?.defaultPath || '/employee'} replace />
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)

    const trimmedEmail = email.trim()
    if (!trimmedEmail || !trimmedEmail.includes('@')) {
      setError('Please enter a valid work email address.')
      return
    }
    if (!password) {
      setError('Please enter your password.')
      return
    }

    setSubmitting(true)
    try {
      const authedUser = await login(trimmedEmail, password)
      navigate(ROLES[authedUser.role]?.defaultPath || '/employee', { replace: true })
    } catch (err) {
      setError(err?.message || 'Unable to sign in. Please verify your credentials.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#F0EEE7] flex flex-col lg:flex-row">
      {/* Left Brand Panel */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between bg-[#292A27] p-12 text-[#FBFAF6] border-r border-[#3A3B37]">
        <BrandLogo size="lg" darkSurface />

        <div className="space-y-5 max-w-md">
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.14em] text-[#A47B55]">
            AceVector · People Operations
          </p>
          <h1 className="font-sans text-[34px] font-semibold leading-[1.15] tracking-[-0.025em] text-[#FBFAF6]">
            Intelligent Onboarding. Meaningful Growth.
          </h1>
          <p className="text-sm text-[#C8C5BC] leading-relaxed">
            AceVector&apos;s executive employee onboarding and experience intelligence workspace —
            built for new joiners, hiring managers, and HR operations.
          </p>
          <div className="space-y-3 pt-3 border-t border-[#3A3B37] text-xs text-[#D8D3C8]">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-4 w-4 text-[#A47B55] shrink-0" />
              <span>Signed JWT sessions with Argon2id password verification</span>
            </div>
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-4 w-4 text-[#A47B55] shrink-0" />
              <span>Invite-only HR provisioning with strict server-side RBAC</span>
            </div>
          </div>
        </div>

        <p className="text-[11px] text-[#9D9A90]">
          AV Elevate by AceVector · Enterprise Onboarding Platform
        </p>
      </div>

      {/* Right Login Card */}
      <div className="flex flex-1 items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6">
          <div className="lg:hidden flex justify-center">
            <BrandLogo size="lg" />
          </div>

          <div className="nx-card p-7 sm:p-8 space-y-6">
            <div className="space-y-1">
              <h2 className="font-sans text-xl font-bold text-[#292A27]">
                Sign in to your workspace
              </h2>
              <p className="text-xs text-slate-500">
                Your dashboard and permissions are assigned securely by the server.
              </p>
            </div>

            {error && (
              <div
                role="alert"
                className="flex items-start gap-2.5 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800"
              >
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-rose-600" />
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4" noValidate>
              <div className="space-y-1.5">
                <label htmlFor="login-email" className="text-xs font-medium text-slate-700">
                  Work Email
                </label>
                <div className="relative">
                  <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    id="login-email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="name@company.local"
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] pl-9 pr-3 text-sm text-[#292A27] placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <label htmlFor="login-password" className="text-xs font-medium text-slate-700">
                    Password
                  </label>
                  <Link to="/reset-password" className="text-[11px] font-medium text-teal-700 hover:underline">
                    Forgot password?
                  </Link>
                </div>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="h-10 w-full rounded-lg border border-slate-200 bg-[#FBFAF6] pl-9 pr-10 text-sm text-[#292A27] placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    className="absolute right-2.5 top-2.5 rounded p-0.5 text-slate-400 hover:text-slate-600 cursor-pointer"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <Button
                type="submit"
                variant="primary"
                size="lg"
                disabled={submitting}
                className="w-full"
              >
                {submitting ? 'Signing in…' : 'Sign In'}
              </Button>
            </form>

            <div className="flex items-center justify-between border-t border-slate-100 pt-4 text-[11px] text-slate-500">
              <span>API status</span>
              <span className="inline-flex items-center gap-1.5 font-medium text-[#292A27]">
                <span
                  className={`h-2 w-2 rounded-full ${
                    apiStatus.state === 'connected'
                      ? 'bg-teal-500'
                      : apiStatus.state === 'checking'
                        ? 'bg-amber-400 animate-pulse'
                        : 'bg-rose-400'
                  }`}
                />
                {apiStatus.state === 'connected'
                  ? 'Backend connected'
                  : apiStatus.state === 'checking'
                    ? 'Connecting…'
                    : 'Backend offline'}
              </span>
            </div>
          </div>

          <p className="text-center text-[11px] text-slate-400 leading-relaxed">
            Accounts are provisioned exclusively by AceVector HR. New joiners activate their
            account using the one-time invitation link sent by HR.
          </p>
        </div>
      </div>
    </div>
  )
}
