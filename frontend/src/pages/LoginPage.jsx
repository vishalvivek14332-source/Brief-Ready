import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Eye,
  EyeOff,
  FileCheck2,
  Info,
  Loader2,
  Lock,
  Mail,
  UserRound,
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
  const [demoAvailable, setDemoAvailable] = useState(false)
  const [demoSubmitting, setDemoSubmitting] = useState(false)
  const isDemoSubmittingRef = useRef(false)

  useEffect(() => {
    let active = true
    fetchDemoAccount()
      .then((data) => {
        if (active) {
          setDemoAvailable(Boolean(data?.enabled && data?.email && data?.password))
        }
      })
      .catch(() => {
        if (active) {
          setDemoAvailable(false)
        }
      })
    return () => {
      active = false
    }
  }, [])

  const handleGuestLogin = async () => {
    if (isDemoSubmittingRef.current || submitting || demoSubmitting) return
    isDemoSubmittingRef.current = true
    setApiError(null)
    setValidationError('')
    setDemoSubmitting(true)
    try {
      const demoConfig = await fetchDemoAccount()
      if (!demoConfig?.enabled || !demoConfig?.email || !demoConfig?.password) {
        setDemoAvailable(false)
        setApiError({
          title: 'Guest Demo Unavailable',
          message: 'Guest demo access is currently disabled or unavailable.',
          details: [],
        })
        return
      }
      await login({
        email: demoConfig.email,
        password: demoConfig.password,
        rememberMe: true,
      })
      navigate(redirectTo, { replace: true })
    } catch (error) {
      setApiError(formatApiError(error))
    } finally {
      isDemoSubmittingRef.current = false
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

          {demoAvailable && (
            <div className="mt-4 space-y-2 border-t border-slate-100 pt-4">
              <button
                type="button"
                onClick={handleGuestLogin}
                disabled={submitting || demoSubmitting}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm font-semibold text-slate-700 transition-colors hover:border-brand-300 hover:bg-brand-50/60 hover:text-brand-800 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {demoSubmitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin text-brand-600" />
                    Signing in as Guest...
                  </>
                ) : (
                  <>
                    <UserRound className="h-4 w-4 text-brand-600" />
                    <span>Continue as Guest</span>
                    <span className="rounded-full bg-brand-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-brand-700">
                      Demo
                    </span>
                  </>
                )}
              </button>
              <p className="text-center text-xs text-slate-500">
                Explore BriefReady without creating an account.
              </p>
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
