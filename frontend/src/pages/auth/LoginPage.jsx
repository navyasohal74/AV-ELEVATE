import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, Lock, Mail, ShieldCheck, AlertCircle } from 'lucide-react'
import { useAuth } from '../../context/RoleContext'
import { ROLES } from '../../config/navigation'
import { Button } from '../../components/ui/Button'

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
    <div className="min-h-screen bg-[#F8FAFC] flex flex-col lg:flex-row">
      {/* Left Brand Panel */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between bg-[#0F172A] p-12 text-white">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white text-[#0F172A] font-display text-sm font-extrabold">
            N9
          </div>
          <div>
            <p className="font-display text-lg font-bold tracking-tight">NEXORA 90</p>
            <p className="text-xs text-slate-400">Onboarding &amp; Experience Intelligence</p>
          </div>
        </div>

        <div className="space-y-5 max-w-md">
          <h1 className="font-display text-3xl font-bold leading-tight tracking-tight">
            Understand People. Detect Friction. Enable Growth.
          </h1>
          <p className="text-sm text-slate-300 leading-relaxed">
            Enterprise-grade 90-day onboarding workspace with role-scoped access for new joiners,
            hiring managers, and HR operations.
          </p>
          <div className="space-y-3 pt-2 text-xs text-slate-300">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-4 w-4 text-teal-400 shrink-0" />
              <span>Signed JWT sessions with Argon2id password verification</span>
            </div>
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-4 w-4 text-blue-400 shrink-0" />
              <span>Strict server-side RBAC isolating private records and manager cohorts</span>
            </div>
          </div>
        </div>

        <p className="text-[11px] text-slate-500">
          NEXORA 90 · Local Development Environment
        </p>
      </div>

      {/* Right Login Card */}
      <div className="flex flex-1 items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6">
          <div className="lg:hidden flex items-center gap-2.5 justify-center">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0F172A] text-white font-display text-xs font-extrabold">
              N9
            </div>
            <span className="font-display text-lg font-bold text-[#0F172A]">NEXORA 90</span>
          </div>

          <div className="nx-card p-7 sm:p-8 space-y-6">
            <div className="space-y-1">
              <h2 className="font-display text-xl font-bold text-[#0F172A]">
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
                    placeholder="name@nexora90.local"
                    className="h-10 w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-sm text-[#0F172A] placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="login-password" className="text-xs font-medium text-slate-700">
                  Password
                </label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="h-10 w-full rounded-lg border border-slate-200 bg-white pl-9 pr-10 text-sm text-[#0F172A] placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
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
              <span className="inline-flex items-center gap-1.5 font-medium text-[#0F172A]">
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
            Use your provisioned NEXORA 90 credentials. Demo passwords are managed locally via{' '}
            <code className="rounded bg-slate-100 px-1 py-0.5 text-slate-600">
              provision_demo_users
            </code>{' '}
            and never embedded in the client.
          </p>
        </div>
      </div>
    </div>
  )
}
