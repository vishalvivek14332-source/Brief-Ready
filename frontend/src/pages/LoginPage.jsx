import { useEffect, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Check,
  Copy,
  Eye,
  EyeOff,
  FileCheck2,
  Info,
  Loader2,
  Lock,
  Mail,
  Sparkles,
} from 'lucide-react'
import AuthBrandingPanel from '../components/AuthBrandingPanel'
import ErrorAlert from '../components/ErrorAlert'
import { useAuth } from '../hooks/useAuth'
import { fetchDemoAccount, formatApiError } from '../services/api'

export default function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, login } = useAuth()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(true)
  const [showPassword, setShowPassword] = useState(false)
  const [showForgotHelp, setShowForgotHelp] = useState(false)
  const [validationError, setValidationError] = useState('')
  const [apiError, setApiError] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [demoInfo, setDemoInfo] = useState(null)
  const [demoSubmitting, setDemoSubmitting] = useState(false)
  const [copiedField, setCopiedField] = useState('')

  useEffect(() => {
    let active = true
    fetchDemoAccount()
      .then((data) => {
        if (active && data?.enabled && data?.email && data?.password) {
          setDemoInfo(data)
        }
      })
      .catch(() => {
        // Silently ignore if demo endpoint is unavailable
      })
    return () => {
      active = false
    }
  }, [])

  const handleCopyDemo = async (field, value) => {
    if (!value) return
    try {
      await navigator.clipboard.writeText(value)
      setCopiedField(field)
      setTimeout(() => {
        setCopiedField((prev) => (prev === field ? '' : prev))
      }, 2000)
    } catch {
      // Clipboard API unavailable in non-secure test contexts
    }
  }

  const handleDemoLogin = async () => {
    if (!demoInfo || submitting || demoSubmitting) return
    setApiError(null)
    setValidationError('')
    setDemoSubmitting(true)
    try {
      await login({
        email: demoInfo.email,
        password: demoInfo.password,
        rememberMe: true,
      })
      navigate(redirectTo, { replace: true })
    } catch (error) {
      setApiError(formatApiError(error))
    } finally {
      setDemoSubmitting(false)
    }
  }

  const redirectTo = location.state?.from?.pathname || '/'

  if (user) {
    return <Navigate to={redirectTo} replace />
  }

  const validate = () => {
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      return 'Please enter a valid email address.'
    }
    if (!password) {
      return 'Please enter your password.'
    }
    return ''
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setApiError(null)
    const err = validate()
    if (err) {
      setValidationError(err)
      return
    }

    setValidationError('')
    setSubmitting(true)
    try {
      await login({
        email: email.trim(),
        password,
        rememberMe,
      })
      navigate(redirectTo, { replace: true })
    } catch (error) {
      setApiError(formatApiError(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="grid min-h-screen bg-[#f5f4ff] lg:grid-cols-12">
      <AuthBrandingPanel />

      <div className="flex flex-col items-center justify-center px-4 py-8 sm:px-6 lg:col-span-7 lg:px-12">
        {/* Mobile Brand Header */}
        <div className="mb-6 flex items-center gap-2.5 lg:hidden">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[#8b5cf6] to-[#6d28d9] text-white shadow-sm">
            <FileCheck2 className="h-5 w-5" />
          </div>
          <div>
            <p className="text-lg font-bold leading-none text-slate-900">
              Brief<span className="text-brand-600">Ready</span>
            </p>
            <p className="text-[11px] text-slate-500">
              Turn Client Ideas into Clear Plans
            </p>
          </div>
        </div>

        <div className="card w-full max-w-md border-slate-200/80 p-6 shadow-elevated sm:p-8">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              Welcome back.
            </h1>
            <p className="mt-1.5 text-sm text-slate-600">
              Sign in to access your BriefReady workspace, project briefs, and
              requirement analyses.
            </p>
          </div>

          {apiError && (
            <div className="mt-4">
              <ErrorAlert
                title={apiError.title}
                message={apiError.message}
                details={apiError.details}
              />
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-4">
            <div>
              <label
                htmlFor="login-email"
                className="block text-xs font-semibold text-slate-700"
              >
                Email Address
              </label>
              <div className="relative mt-1.5">
                <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  disabled={submitting}
                  onChange={(e) => {
                    setEmail(e.target.value)
                    if (validationError) setValidationError('')
                  }}
                  placeholder="you@example.com"
                  className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-3.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-xs font-semibold text-slate-700"
              >
                Password
              </label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  disabled={submitting}
                  onChange={(e) => {
                    setPassword(e.target.value)
                    if (validationError) setValidationError('')
                  }}
                  placeholder="Enter your password"
                  className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-10 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label
                htmlFor="login-remember"
                className="flex items-center gap-2 text-slate-600"
              >
                <input
                  id="login-remember"
                  type="checkbox"
                  checked={rememberMe}
                  disabled={submitting}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="h-4 w-4 rounded accent-brand-600"
                />
                Remember me
              </label>

              <button
                type="button"
                onClick={() => setShowForgotHelp((prev) => !prev)}
                className="font-semibold text-brand-700 hover:text-brand-800 hover:underline"
              >
                Forgot password?
              </button>
            </div>

            {showForgotHelp && (
              <div className="flex items-start gap-2 rounded-xl border border-brand-200 bg-brand-50/70 p-3 text-xs text-brand-900">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                <span>
                  This local MVP does not send external reset emails. If you forgot
                  your local password, you can create a new account or reset{' '}
                  <code>backend/data/briefready.db</code>.
                </span>
              </div>
            )}

            {validationError && (
              <p className="text-xs font-semibold text-rose-600" role="alert">
                {validationError}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting || demoSubmitting}
              className="btn-primary w-full py-2.5"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Signing In...
                </>
              ) : (
                <>
                  Sign In
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </form>

          {demoInfo?.enabled && (
            <div className="mt-6 rounded-2xl border border-brand-200 bg-brand-50/70 p-4">
              <div className="flex items-start gap-2.5">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-brand-100 text-brand-700">
                  <Sparkles className="h-4 w-4" />
                </div>
                <div>
                  <h2 className="text-sm font-bold text-slate-900">
                    Try BriefReady as a Judge
                  </h2>
                  <p className="mt-0.5 text-xs leading-relaxed text-slate-600">
                    Explore BriefReady instantly using our preconfigured demo
                    account. No registration required.
                  </p>
                </div>
              </div>

              <div className="mt-3 space-y-2 rounded-xl border border-brand-200/80 bg-white/90 p-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <span className="block text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                      Demo Email
                    </span>
                    <code className="block truncate font-mono text-xs font-medium text-slate-800">
                      {demoInfo.email}
                    </code>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleCopyDemo('email', demoInfo.email)}
                    aria-label="Copy demo email"
                    className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-semibold text-slate-700 transition-colors hover:bg-slate-100"
                  >
                    {copiedField === 'email' ? (
                      <>
                        <Check className="h-3 w-3 text-emerald-600" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-3 w-3" />
                        Copy
                      </>
                    )}
                  </button>
                </div>

                <div className="flex items-center justify-between gap-2 border-t border-slate-100 pt-2">
                  <div className="min-w-0">
                    <span className="block text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                      Demo Password
                    </span>
                    <code className="block truncate font-mono text-xs font-medium text-slate-800">
                      {demoInfo.password}
                    </code>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleCopyDemo('password', demoInfo.password)}
                    aria-label="Copy demo password"
                    className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-semibold text-slate-700 transition-colors hover:bg-slate-100"
                  >
                    {copiedField === 'password' ? (
                      <>
                        <Check className="h-3 w-3 text-emerald-600" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-3 w-3" />
                        Copy
                      </>
                    )}
                  </button>
                </div>
              </div>

              <button
                type="button"
                onClick={handleDemoLogin}
                disabled={submitting || demoSubmitting}
                className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-brand-800 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {demoSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Signing in to Demo...
                  </>
                ) : (
                  <>
                    Login with Demo Account
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </button>
            </div>
          )}

          <p className="mt-6 text-center text-xs text-slate-600">
            Don&apos;t have an account?{' '}
            <Link
              to="/signup"
              className="font-semibold text-brand-700 hover:text-brand-800 hover:underline"
            >
              Create account
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
