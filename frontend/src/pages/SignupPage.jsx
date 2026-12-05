import { useMemo, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Eye,
  EyeOff,
  FileCheck2,
  Loader2,
  Lock,
  Mail,
  User,
} from 'lucide-react'
import AuthBrandingPanel from '../components/AuthBrandingPanel'
import ErrorAlert from '../components/ErrorAlert'
import { useAuth } from '../hooks/useAuth'
import { formatApiError } from '../services/api'

function getPasswordStrength(password) {
  if (!password) return { score: 0, label: '', color: 'bg-slate-200', text: 'text-slate-400' }
  let score = 0
  if (password.length >= 8) score += 1
  if (/[A-Za-z]/.test(password) && /\d/.test(password)) score += 1
  if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1
  if (/[^A-Za-z0-9]/.test(password) || password.length >= 12) score += 1

  if (score <= 1) return { score: 1, label: 'Weak', color: 'bg-rose-500', text: 'text-rose-600' }
  if (score === 2) return { score: 2, label: 'Fair', color: 'bg-amber-500', text: 'text-amber-600' }
  if (score === 3) return { score: 3, label: 'Good', color: 'bg-blue-500', text: 'text-blue-600' }
  return { score: 4, label: 'Strong', color: 'bg-emerald-500', text: 'text-emerald-600' }
}

export default function SignupPage() {
  const navigate = useNavigate()
  const { user, signup } = useAuth()

  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [acceptTerms, setAcceptTerms] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [validationError, setValidationError] = useState('')
  const [apiError, setApiError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const strength = useMemo(() => getPasswordStrength(password), [password])

  if (user) {
    return <Navigate to="/" replace />
  }

  const validate = () => {
    if (fullName.trim().length < 2) {
      return 'Full name must be at least 2 characters.'
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      return 'Please enter a valid email address.'
    }
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      return 'Password must be at least 8 characters and include a letter and a number.'
    }
    if (password !== confirmPassword) {
      return 'Passwords do not match.'
    }
    if (!acceptTerms) {
      return 'Please accept the Terms and Privacy Policy to continue.'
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
      await signup({
        fullName: fullName.trim(),
        email: email.trim(),
        password,
        acceptTerms,
      })
      navigate('/', { replace: true })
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
              Start building better projects.
            </h1>
            <p className="mt-1.5 text-sm text-slate-600">
              Create your BriefReady account to analyse client requests with
              evidence-backed requirement clarity.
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
                htmlFor="signup-name"
                className="block text-xs font-semibold text-slate-700"
              >
                Full Name
              </label>
              <div className="relative mt-1.5">
                <User className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="signup-name"
                  type="text"
                  autoComplete="name"
                  value={fullName}
                  disabled={submitting}
                  onChange={(e) => {
                    setFullName(e.target.value)
                    if (validationError) setValidationError('')
                  }}
                  placeholder="Vishal Vivek"
                  className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-3.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="signup-email"
                className="block text-xs font-semibold text-slate-700"
              >
                Email Address
              </label>
              <div className="relative mt-1.5">
                <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="signup-email"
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
                htmlFor="signup-password"
                className="block text-xs font-semibold text-slate-700"
              >
                Password
              </label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="signup-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  value={password}
                  disabled={submitting}
                  onChange={(e) => {
                    setPassword(e.target.value)
                    if (validationError) setValidationError('')
                  }}
                  placeholder="Minimum 8 chars (letter + number)"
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

              {password && (
                <div className="mt-2">
                  <div className="grid grid-cols-4 gap-1.5">
                    {[1, 2, 3, 4].map((step) => (
                      <div
                        key={step}
                        className={`h-1.5 rounded-full transition-colors ${
                          strength.score >= step ? strength.color : 'bg-slate-200'
                        }`}
                      />
                    ))}
                  </div>
                  <p className={`mt-1 text-[11px] font-semibold ${strength.text}`}>
                    Password strength: {strength.label}
                  </p>
                </div>
              )}
            </div>

            <div>
              <label
                htmlFor="signup-confirm"
                className="block text-xs font-semibold text-slate-700"
              >
                Confirm Password
              </label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                <input
                  id="signup-confirm"
                  type={showConfirm ? 'text' : 'password'}
                  autoComplete="new-password"
                  value={confirmPassword}
                  disabled={submitting}
                  onChange={(e) => {
                    setConfirmPassword(e.target.value)
                    if (validationError) setValidationError('')
                  }}
                  placeholder="Re-enter your password"
                  className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-10 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
                <button
                  type="button"
                  onClick={() => setShowConfirm((prev) => !prev)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                  aria-label={
                    showConfirm ? 'Hide confirm password' : 'Show confirm password'
                  }
                >
                  {showConfirm ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            <label
              htmlFor="signup-terms"
              className="flex items-start gap-2.5 text-xs text-slate-600"
            >
              <input
                id="signup-terms"
                type="checkbox"
                checked={acceptTerms}
                disabled={submitting}
                onChange={(e) => {
                  setAcceptTerms(e.target.checked)
                  if (validationError) setValidationError('')
                }}
                className="mt-0.5 h-4 w-4 rounded accent-brand-600"
              />
              <span>
                I accept the{' '}
                <span className="font-semibold text-brand-700">Terms of Use</span> and{' '}
                <span className="font-semibold text-brand-700">Privacy Policy</span>.
              </span>
            </label>

            {validationError && (
              <p className="text-xs font-semibold text-rose-600" role="alert">
                {validationError}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="btn-primary w-full py-2.5"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Creating Account...
                </>
              ) : (
                <>
                  Create Account
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-600">
            Already have an account?{' '}
            <Link
              to="/login"
              className="font-semibold text-brand-700 hover:text-brand-800 hover:underline"
            >
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
