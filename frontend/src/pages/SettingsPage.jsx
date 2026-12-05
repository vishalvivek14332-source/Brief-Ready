import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  Bell,
  Calendar,
  Check,
  CheckCircle2,
  Code2,
  Cpu,
  Database,
  Download,
  Edit3,
  Eye,
  EyeOff,
  FileCheck2,
  FileText,
  Info,
  KeyRound,
  Loader2,
  Monitor,
  Moon,
  Palette,
  RefreshCw,
  Save,
  Settings,
  Shield,
  Sun,
  Trash2,
  User,
  X,
} from 'lucide-react'
import ErrorAlert from '../components/ErrorAlert'
import PageBanner from '../components/PageBanner'
import { useAnalysis } from '../hooks/useAnalysis'
import { useAuth } from '../hooks/useAuth'
import { checkHealth, formatApiError, testGeminiConnection } from '../services/api'

const SECTIONS = [
  { id: 'account', label: 'Account Settings', icon: User },
  { id: 'appearance', label: 'Appearance', icon: Palette },
  { id: 'api', label: 'API Configuration', icon: Code2 },
  { id: 'notifications', label: 'Notification Preferences', icon: Bell },
  { id: 'privacy', label: 'Data & Privacy', icon: Shield },
  { id: 'about', label: 'About BriefReady', icon: Info },
]

function downloadFile(filename, content, mimeType) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

export default function SettingsPage() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const {
    uiSettings,
    updateSettings,
    resetUiSettings,
    recentRecords,
    clearAllHistory,
  } = useAnalysis()
  const { user, updateProfile, changePassword, deleteAccount } = useAuth()

  const initialTab = searchParams.get('tab')
  const validTab = SECTIONS.some((s) => s.id === initialTab) ? initialTab : 'account'
  const [activeSection, setActiveSection] = useState(validTab)

  const handleSelectSection = (id) => {
    setActiveSection(id)
    setSearchParams({ tab: id }, { replace: true })
  }

  // 1. Account Settings state
  const [isEditingProfile, setIsEditingProfile] = useState(false)
  const [profileName, setProfileName] = useState(user?.full_name || '')
  const [profileEmail, setProfileEmail] = useState(user?.email || '')
  const [profileSaving, setProfileSaving] = useState(false)
  const [profileFeedback, setProfileFeedback] = useState(null)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmNewPassword, setConfirmNewPassword] = useState('')
  const [showCurrentPw, setShowCurrentPw] = useState(false)
  const [showNewPw, setShowNewPw] = useState(false)
  const [showConfirmPw, setShowConfirmPw] = useState(false)
  const [pwSaving, setPwSaving] = useState(false)
  const [pwFeedback, setPwFeedback] = useState(null)

  useEffect(() => {
    if (user) {
      setProfileName(user.full_name || '')
      setProfileEmail(user.email || '')
    }
  }, [user])

  // 3. API Configuration state
  const [backendStatus, setBackendStatus] = useState({
    loading: true,
    online: false,
    geminiConfigured: false,
    provider: 'Google Gemini',
    model: '',
    error: null,
    checkedAt: null,
  })
  const [aiTest, setAiTest] = useState({
    loading: false,
    connected: null,
    message: '',
    checkedAt: null,
  })

  const runBackendCheck = async () => {
    setBackendStatus((prev) => ({ ...prev, loading: true, error: null }))
    try {
      const data = await checkHealth()
      setBackendStatus({
        loading: false,
        online: data.status === 'ok',
        geminiConfigured: Boolean(data.gemini_configured),
        provider: data.ai_provider || 'Google Gemini',
        model: data.gemini_model || 'Configured on backend',
        error: null,
        checkedAt: new Date().toLocaleTimeString(),
      })
    } catch (err) {
      const formatted = formatApiError(err)
      setBackendStatus((prev) => ({
        ...prev,
        loading: false,
        online: false,
        geminiConfigured: false,
        error: formatted.message,
        checkedAt: new Date().toLocaleTimeString(),
      }))
    }
  }

  const runGeminiCheck = async () => {
    setAiTest({ loading: true, connected: null, message: '', checkedAt: null })
    try {
      const data = await testGeminiConnection()
      setAiTest({
        loading: false,
        connected: Boolean(data.connected),
        message: data.message || 'Connected to Google Gemini.',
        checkedAt: new Date().toLocaleTimeString(),
      })
    } catch (err) {
      const formatted = formatApiError(err)
      setAiTest({
        loading: false,
        connected: false,
        message: formatted.message,
        checkedAt: new Date().toLocaleTimeString(),
      })
    }
  }

  useEffect(() => {
    runBackendCheck()
  }, [])

  // 4. Notification Preferences local draft
  const [notifDraft, setNotifDraft] = useState({
    notifyComplete: uiSettings.notifyComplete ?? true,
    notifyWarnings: uiSettings.notifyWarnings ?? true,
    notifyDeliverables: uiSettings.notifyDeliverables ?? true,
    notifyQuestions: uiSettings.notifyQuestions ?? true,
    notifyGeneral: uiSettings.notifyGeneral ?? true,
  })
  const [notifSaved, setNotifSaved] = useState(false)

  useEffect(() => {
    setNotifDraft({
      notifyComplete: uiSettings.notifyComplete ?? true,
      notifyWarnings: uiSettings.notifyWarnings ?? true,
      notifyDeliverables: uiSettings.notifyDeliverables ?? true,
      notifyQuestions: uiSettings.notifyQuestions ?? true,
      notifyGeneral: uiSettings.notifyGeneral ?? true,
    })
  }, [
    uiSettings.notifyComplete,
    uiSettings.notifyWarnings,
    uiSettings.notifyDeliverables,
    uiSettings.notifyQuestions,
    uiSettings.notifyGeneral,
  ])

  // 5. Data & Privacy confirmation modals
  const [confirmModal, setConfirmModal] = useState(null) // 'history' | 'workspace' | 'account' | null
  const [deletePassword, setDeletePassword] = useState('')
  const [deleteError, setDeleteError] = useState('')
  const [deletingAccount, setDeletingAccount] = useState(false)

  const storageSizeKb = useMemo(() => {
    try {
      const raw = JSON.stringify(recentRecords)
      return (new Blob([raw]).size / 1024).toFixed(1)
    } catch {
      return '0.0'
    }
  }, [recentRecords])

  // Handlers
  const handleSaveProfile = async (e) => {
    e.preventDefault()
    setProfileFeedback(null)
    if (profileName.trim().length < 2) {
      setProfileFeedback({ type: 'error', message: 'Full name must be at least 2 characters.' })
      return
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(profileEmail.trim())) {
      setProfileFeedback({ type: 'error', message: 'Please enter a valid email address.' })
      return
    }

    setProfileSaving(true)
    try {
      await updateProfile({
        fullName: profileName.trim(),
        email: profileEmail.trim(),
      })
      setIsEditingProfile(false)
      setProfileFeedback({ type: 'success', message: 'Profile updated successfully.' })
    } catch (err) {
      setProfileFeedback({ type: 'error', message: formatApiError(err).message })
    } finally {
      setProfileSaving(false)
    }
  }

  const handleCancelProfile = () => {
    setProfileName(user?.full_name || '')
    setProfileEmail(user?.email || '')
    setIsEditingProfile(false)
    setProfileFeedback(null)
  }

  const handleChangePassword = async (e) => {
    e.preventDefault()
    setPwFeedback(null)
    if (!currentPassword) {
      setPwFeedback({ type: 'error', message: 'Please enter your current password.' })
      return
    }
    if (newPassword.length < 8 || !/[A-Za-z]/.test(newPassword) || !/\d/.test(newPassword)) {
      setPwFeedback({
        type: 'error',
        message: 'New password must be at least 8 characters and include a letter and a number.',
      })
      return
    }
    if (newPassword !== confirmNewPassword) {
      setPwFeedback({ type: 'error', message: 'New passwords do not match.' })
      return
    }

    setPwSaving(true)
    try {
      const res = await changePassword({ currentPassword, newPassword })
      setCurrentPassword('')
      setNewPassword('')
      setConfirmNewPassword('')
      setPwFeedback({ type: 'success', message: res.message || 'Password updated.' })
    } catch (err) {
      setPwFeedback({ type: 'error', message: formatApiError(err).message })
    } finally {
      setPwSaving(false)
    }
  }

  const handleSaveNotifications = (e) => {
    e.preventDefault()
    updateSettings(notifDraft)
    setNotifSaved(true)
    setTimeout(() => setNotifSaved(false), 2500)
  }

  const handleExportAllJson = () => {
    downloadFile(
      'briefready-my-data.json',
      JSON.stringify(
        {
          exported_at: new Date().toISOString(),
          account: user || null,
          preferences: uiSettings,
          analyses: recentRecords,
        },
        null,
        2
      ),
      'application/json'
    )
  }

  const handleExportHistoryCsv = () => {
    const header = 'ID,Created At,Project Title,Analysis Type,Confirmed,Unclear,Missing,Deliverables,Questions'
    const rows = recentRecords.map((r) => {
      const a = r.analysis || {}
      const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`
      return [
        esc(r.id),
        esc(r.createdAt),
        esc(a.project_title),
        esc(r.analysisType || 'standard'),
        a.confirmed_requirements?.length || 0,
        a.unclear_requirements?.length || 0,
        a.missing_requirements?.length || 0,
        r.deliverables?.length || 0,
        a.clarification_questions?.length || 0,
      ].join(',')
    })
    downloadFile('briefready-analysis-history.csv', [header, ...rows].join('\n'), 'text/csv')
  }

  const handleExportBriefsMarkdown = () => {
    const md = recentRecords
      .map((r) => {
        const brief = r.editedBrief || r.analysis?.project_brief || {}
        return [
          `# ${r.analysis?.project_title || 'Project Brief'}`,
          `_Analyzed on ${new Date(r.createdAt).toLocaleString()}_`,
          '',
          '## Overview',
          brief.project_overview || '',
          '',
          '## Target Users',
          brief.target_users || 'To be confirmed',
          '',
          '## Confirmed Objectives',
          ...(brief.confirmed_objectives || []).map((o) => `- ${o}`),
          '',
          '## Scope & Deliverables',
          ...(brief.scope_and_deliverables || []).map((d) => `- ${d}`),
          '',
          '---',
          '',
        ].join('\n')
      })
      .join('\n')
    downloadFile('briefready-project-briefs.md', md, 'text/markdown')
  }

  const handleExportDeliverablesQuestions = () => {
    const payload = recentRecords.map((r) => ({
      project_title: r.analysis?.project_title,
      created_at: r.createdAt,
      deliverables: r.deliverables || [],
      clarification_questions: (r.analysis?.clarification_questions || []).map((q, idx) => ({
        ...q,
        state: r.questionStates?.[idx] || { status: 'pending', answerText: '' },
      })),
    }))
    downloadFile(
      'briefready-deliverables-and-questions.json',
      JSON.stringify(payload, null, 2),
      'application/json'
    )
  }

  const handleConfirmDeleteAccount = async () => {
    setDeleteError('')
    if (!deletePassword) {
      setDeleteError('Please enter your password to confirm account deletion.')
      return
    }
    setDeletingAccount(true)
    try {
      await deleteAccount({ password: deletePassword })
      clearAllHistory()
      resetUiSettings()
      navigate('/login', { replace: true })
    } catch (err) {
      setDeleteError(formatApiError(err).message)
    } finally {
      setDeletingAccount(false)
    }
  }

  const initials = (user?.full_name || 'BR')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0].toUpperCase())
    .join('')

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageBanner
        icon={Settings}
        title="Settings"
        subtitle="Manage your account, appearance, AI service status, notifications, and data privacy."
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left Navigation Card */}
        <nav
          aria-label="Settings sections"
          className="card h-fit space-y-1.5 p-3 lg:col-span-3"
        >
          {SECTIONS.map(({ id, label, icon: Icon }) => {
            const active = activeSection === id
            return (
              <button
                key={id}
                type="button"
                onClick={() => handleSelectSection(id)}
                className={`flex w-full items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-left text-xs font-semibold transition-all focus:outline-none focus:ring-2 focus:ring-brand-500 ${
                  active
                    ? 'bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] text-white shadow-sm'
                    : 'text-slate-700 hover:bg-brand-50/60 hover:text-brand-700'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </button>
            )
          })}
        </nav>

        {/* Right Panel */}
        <div className="space-y-6 lg:col-span-9">
          {/* 1. ACCOUNT SETTINGS */}
          {activeSection === 'account' && (
            <div className="space-y-6">
              <form onSubmit={handleSaveProfile} className="card space-y-5 p-6">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                  <div className="flex items-center gap-3.5">
                    <div className="flex h-12 w-12 items-center justify-center rounded-full bg-gradient-to-br from-[#7c3aed] to-[#5b21b6] text-base font-bold text-white shadow-sm">
                      {initials}
                    </div>
                    <div>
                      <h2 className="text-base font-bold text-slate-900">
                        Account Settings
                      </h2>
                      <p className="text-xs text-slate-500">
                        Manage your profile information stored in the BriefReady backend.
                      </p>
                    </div>
                  </div>

                  {!isEditingProfile ? (
                    <button
                      type="button"
                      onClick={() => {
                        setIsEditingProfile(true)
                        setProfileFeedback(null)
                      }}
                      className="btn-secondary py-1.5 text-xs"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      Edit Profile
                    </button>
                  ) : (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={handleCancelProfile}
                        disabled={profileSaving}
                        className="btn-secondary py-1.5 text-xs"
                      >
                        <X className="h-3.5 w-3.5" />
                        Cancel
                      </button>
                      <button
                        type="submit"
                        disabled={profileSaving}
                        className="btn-primary py-1.5 text-xs"
                      >
                        {profileSaving ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Save className="h-3.5 w-3.5" />
                        )}
                        Save Changes
                      </button>
                    </div>
                  )}
                </div>

                {profileFeedback && (
                  <div
                    role="status"
                    className={`rounded-xl border px-4 py-2.5 text-xs font-medium ${
                      profileFeedback.type === 'success'
                        ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                        : 'border-rose-200 bg-rose-50 text-rose-800'
                    }`}
                  >
                    {profileFeedback.message}
                  </div>
                )}

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label
                      htmlFor="account-name"
                      className="block text-xs font-semibold text-slate-700"
                    >
                      Full Name
                    </label>
                    <input
                      id="account-name"
                      type="text"
                      value={profileName}
                      disabled={!isEditingProfile || profileSaving}
                      onChange={(e) => setProfileName(e.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900 disabled:bg-slate-50 disabled:text-slate-600 focus:border-brand-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="account-email"
                      className="block text-xs font-semibold text-slate-700"
                    >
                      Email Address
                    </label>
                    <input
                      id="account-email"
                      type="email"
                      value={profileEmail}
                      disabled={!isEditingProfile || profileSaving}
                      onChange={(e) => setProfileEmail(e.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900 disabled:bg-slate-50 disabled:text-slate-600 focus:border-brand-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="grid gap-4 rounded-xl border border-slate-100 bg-slate-50/70 p-4 sm:grid-cols-2">
                  <div>
                    <p className="text-[11px] font-medium text-slate-500">Account ID</p>
                    <p className="mt-0.5 text-xs font-semibold text-slate-900">
                      {user?.id ? `#${user.id}` : 'Unavailable'}
                    </p>
                  </div>
                  <div>
                    <p className="flex items-center gap-1 text-[11px] font-medium text-slate-500">
                      <Calendar className="h-3.5 w-3.5 text-brand-600" />
                      Account Created
                    </p>
                    <p className="mt-0.5 text-xs font-semibold text-slate-900">
                      {user?.created_at
                        ? new Date(user.created_at).toLocaleString()
                        : 'Unavailable'}
                    </p>
                  </div>
                </div>
              </form>

              {/* Change Password */}
              <form onSubmit={handleChangePassword} className="card space-y-4 p-6">
                <div className="border-b border-slate-100 pb-3">
                  <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                    <KeyRound className="h-4 w-4 text-brand-600" />
                    Change Password
                  </h3>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Verify your current password to set a new password (min 8 chars,
                    letter + number).
                  </p>
                </div>

                {pwFeedback && (
                  <div
                    role="status"
                    className={`rounded-xl border px-4 py-2.5 text-xs font-medium ${
                      pwFeedback.type === 'success'
                        ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                        : 'border-rose-200 bg-rose-50 text-rose-800'
                    }`}
                  >
                    {pwFeedback.message}
                  </div>
                )}

                <div className="grid gap-4 sm:grid-cols-3">
                  <div>
                    <label
                      htmlFor="pw-current"
                      className="block text-xs font-semibold text-slate-700"
                    >
                      Current Password
                    </label>
                    <div className="relative mt-1.5">
                      <input
                        id="pw-current"
                        type={showCurrentPw ? 'text' : 'password'}
                        value={currentPassword}
                        onChange={(e) => setCurrentPassword(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 px-3 py-2 pr-9 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => setShowCurrentPw((p) => !p)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                        aria-label="Toggle current password visibility"
                      >
                        {showCurrentPw ? (
                          <EyeOff className="h-4 w-4" />
                        ) : (
                          <Eye className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor="pw-new"
                      className="block text-xs font-semibold text-slate-700"
                    >
                      New Password
                    </label>
                    <div className="relative mt-1.5">
                      <input
                        id="pw-new"
                        type={showNewPw ? 'text' : 'password'}
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 px-3 py-2 pr-9 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => setShowNewPw((p) => !p)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                        aria-label="Toggle new password visibility"
                      >
                        {showNewPw ? (
                          <EyeOff className="h-4 w-4" />
                        ) : (
                          <Eye className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor="pw-confirm"
                      className="block text-xs font-semibold text-slate-700"
                    >
                      Confirm New Password
                    </label>
                    <div className="relative mt-1.5">
                      <input
                        id="pw-confirm"
                        type={showConfirmPw ? 'text' : 'password'}
                        value={confirmNewPassword}
                        onChange={(e) => setConfirmNewPassword(e.target.value)}
                        className="w-full rounded-xl border border-slate-200 px-3 py-2 pr-9 text-sm text-slate-900 focus:border-brand-500 focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => setShowConfirmPw((p) => !p)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                        aria-label="Toggle confirm password visibility"
                      >
                        {showConfirmPw ? (
                          <EyeOff className="h-4 w-4" />
                        ) : (
                          <Eye className="h-4 w-4" />
                        )}
                      </button>
                    </div>
                  </div>
                </div>

                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={pwSaving}
                    className="btn-primary py-2 text-xs"
                  >
                    {pwSaving ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <KeyRound className="h-3.5 w-3.5" />
                    )}
                    Update Password
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* 2. APPEARANCE */}
          {activeSection === 'appearance' && (
            <div className="card space-y-6 p-6">
              <div className="border-b border-slate-100 pb-4">
                <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                  <Palette className="h-5 w-5 text-brand-600" />
                  Appearance
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Choose how BriefReady looks across all pages. Changes apply
                  immediately and persist across reloads.
                </p>
              </div>

              <div>
                <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Theme Mode
                </p>
                <div className="grid gap-3 sm:grid-cols-3">
                  {[
                    {
                      id: 'light',
                      label: 'Light Theme',
                      desc: 'Lavender workspace & crisp white cards',
                      icon: Sun,
                    },
                    {
                      id: 'dark',
                      label: 'Dark Theme',
                      desc: 'Low-glare dark surfaces with violet accents',
                      icon: Moon,
                    },
                    {
                      id: 'system',
                      label: 'System Default',
                      desc: 'Automatically match your OS appearance',
                      icon: Monitor,
                    },
                  ].map(({ id, label, desc, icon: Icon }) => {
                    const selected = (uiSettings.theme || 'light') === id
                    return (
                      <button
                        key={id}
                        type="button"
                        onClick={() => updateSettings({ theme: id })}
                        className={`relative rounded-xl border p-4 text-left transition-all ${
                          selected
                            ? 'border-brand-500 bg-brand-50/40 ring-1 ring-brand-500'
                            : 'border-slate-200 hover:border-brand-200'
                        }`}
                      >
                        {selected && (
                          <span className="absolute right-3 top-3 flex h-5 w-5 items-center justify-center rounded-full bg-brand-600 text-white">
                            <Check className="h-3 w-3" />
                          </span>
                        )}
                        <Icon className="h-5 w-5 text-brand-600" />
                        <p className="mt-2.5 text-sm font-semibold text-slate-900">
                          {label}
                        </p>
                        <p className="mt-0.5 text-xs text-slate-500">{desc}</p>
                      </button>
                    )
                  })}
                </div>
              </div>

              <div className="flex items-center justify-between rounded-xl border border-slate-200 p-4">
                <div>
                  <p className="text-sm font-semibold text-slate-900">
                    Compact Sidebar Width
                  </p>
                  <p className="text-xs text-slate-500">
                    Use a narrower navigation sidebar on desktop screens.
                  </p>
                </div>
                <input
                  type="checkbox"
                  aria-label="Compact sidebar width"
                  checked={Boolean(uiSettings.compactSidebar)}
                  onChange={(e) =>
                    updateSettings({ compactSidebar: e.target.checked })
                  }
                  className="h-4 w-4 accent-brand-600"
                />
              </div>

              {/* Live Theme Preview */}
              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Live Theme Preview
                </p>
                <div className="overflow-hidden rounded-2xl border border-slate-200 shadow-sm">
                  <div className="flex">
                    <div className="sidebar-bg w-28 p-3 text-white">
                      <div className="h-2.5 w-14 rounded bg-white/30" />
                      <div className="mt-3 h-5 w-full rounded-lg bg-brand-600" />
                      <div className="mt-2 h-4 w-16 rounded bg-white/10" />
                    </div>
                    <div className="flex-1 bg-[#f5f4ff] p-4">
                      <div className="banner-gradient rounded-xl p-3">
                        <div className="h-3 w-32 rounded bg-slate-900/20" />
                      </div>
                      <div className="mt-3 grid grid-cols-2 gap-2">
                        <div className="card p-3">
                          <div className="h-3 w-10 rounded bg-emerald-500/40" />
                          <div className="mt-2 h-2 w-20 rounded bg-slate-400/30" />
                        </div>
                        <div className="card p-3">
                          <div className="h-3 w-10 rounded bg-brand-500/40" />
                          <div className="mt-2 h-2 w-20 rounded bg-slate-400/30" />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 3. API CONFIGURATION */}
          {activeSection === 'api' && (
            <div className="card space-y-6 p-6">
              <div className="border-b border-slate-100 pb-4">
                <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                  <Code2 className="h-5 w-5 text-brand-600" />
                  API Configuration &amp; Service Status
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  API keys are stored securely in <code>backend/.env</code> and are
                  never exposed to the browser.
                </p>
              </div>

              {backendStatus.error && (
                <ErrorAlert
                  title="Backend Connection Error"
                  message={backendStatus.error}
                />
              )}

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-xs font-semibold text-slate-600">
                      <Activity className="h-4 w-4 text-brand-600" />
                      Backend Connection
                    </span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                        backendStatus.online
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-rose-100 text-rose-700'
                      }`}
                    >
                      {backendStatus.loading
                        ? 'Checking...'
                        : backendStatus.online
                          ? 'Connected'
                          : 'Unavailable'}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-500">
                    Endpoint: <code>http://127.0.0.1:5001/api/health</code>
                  </p>
                  {backendStatus.checkedAt && (
                    <p className="mt-1 text-[11px] text-slate-400">
                      Last check: {backendStatus.checkedAt}
                    </p>
                  )}
                  <button
                    type="button"
                    onClick={runBackendCheck}
                    disabled={backendStatus.loading}
                    className="btn-secondary mt-3 py-1.5 text-xs"
                  >
                    <RefreshCw
                      className={`h-3.5 w-3.5 ${
                        backendStatus.loading ? 'animate-spin' : ''
                      }`}
                    />
                    Test Backend Connection
                  </button>
                </div>

                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-xs font-semibold text-slate-600">
                      <Cpu className="h-4 w-4 text-brand-600" />
                      Gemini AI Configuration
                    </span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                        backendStatus.geminiConfigured
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-amber-100 text-amber-800'
                      }`}
                    >
                      {backendStatus.geminiConfigured ? 'Configured' : 'Not Configured'}
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-slate-600">
                    Provider: <strong>{backendStatus.provider}</strong>
                  </p>
                  <p className="mt-0.5 text-xs text-slate-600">
                    Model: <code>{backendStatus.model || 'Unknown'}</code>
                  </p>
                  <button
                    type="button"
                    onClick={runGeminiCheck}
                    disabled={aiTest.loading}
                    className="btn-primary mt-3 py-1.5 text-xs"
                  >
                    {aiTest.loading ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    )}
                    Test AI Connection
                  </button>
                </div>
              </div>

              {aiTest.message && (
                <div
                  role="status"
                  className={`rounded-xl border px-4 py-3 text-xs ${
                    aiTest.connected
                      ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
                      : 'border-rose-200 bg-rose-50 text-rose-900'
                  }`}
                >
                  <p className="font-semibold">
                    {aiTest.connected
                      ? 'Gemini AI Service Connected'
                      : 'Gemini AI Connection Failed'}
                  </p>
                  <p className="mt-0.5">{aiTest.message}</p>
                  {aiTest.checkedAt && (
                    <p className="mt-1 text-[11px] opacity-75">
                      Checked at {aiTest.checkedAt} (metadata check; no generation
                      tokens consumed)
                    </p>
                  )}
                </div>
              )}
            </div>
          )}

          {/* 4. NOTIFICATION PREFERENCES */}
          {activeSection === 'notifications' && (
            <form onSubmit={handleSaveNotifications} className="card space-y-5 p-6">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                    <Bell className="h-5 w-5 text-brand-600" />
                    In-App Notification Preferences
                  </h2>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Notifications are displayed inside BriefReady only (external email
                    and push delivery are not enabled in this MVP).
                  </p>
                </div>
                <button type="submit" className="btn-primary py-1.5 text-xs">
                  {notifSaved ? (
                    <Check className="h-3.5 w-3.5" />
                  ) : (
                    <Save className="h-3.5 w-3.5" />
                  )}
                  {notifSaved ? 'Saved' : 'Save Preferences'}
                </button>
              </div>

              <div className="divide-y divide-slate-100">
                {[
                  {
                    key: 'notifyComplete',
                    title: 'Analysis Completion Notifications',
                    desc: 'Show activity badge and status when requirement analysis completes.',
                  },
                  {
                    key: 'notifyWarnings',
                    title: 'Important Analysis Warnings',
                    desc: 'Highlight vague terms, missing evidence, or contradictory requirements.',
                  },
                  {
                    key: 'notifyDeliverables',
                    title: 'Deliverable Progress Reminders',
                    desc: 'Display checklist completion reminders for pending deliverables.',
                  },
                  {
                    key: 'notifyQuestions',
                    title: 'Clarification Question Reminders',
                    desc: 'Track unanswered high-priority client clarification questions.',
                  },
                  {
                    key: 'notifyGeneral',
                    title: 'General Application Notifications',
                    desc: 'Workspace validation feedback appears inline; no separate general broadcast feed is active in this MVP.',
                  },
                ].map(({ key, title, desc }) => (
                  <label
                    key={key}
                    htmlFor={`notif-${key}`}
                    className="flex items-center justify-between gap-4 py-3.5 text-xs"
                  >
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{title}</p>
                      <p className="mt-0.5 text-slate-500">{desc}</p>
                    </div>
                    <input
                      id={`notif-${key}`}
                      type="checkbox"
                      checked={Boolean(notifDraft[key])}
                      onChange={(e) =>
                        setNotifDraft((prev) => ({
                          ...prev,
                          [key]: e.target.checked,
                        }))
                      }
                      className="h-4 w-4 shrink-0 accent-brand-600"
                    />
                  </label>
                ))}
              </div>
            </form>
          )}

          {/* 5. DATA & PRIVACY */}
          {activeSection === 'privacy' && (
            <div className="space-y-6">
              <div className="card space-y-5 p-6">
                <div className="border-b border-slate-100 pb-4">
                  <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                    <Shield className="h-5 w-5 text-brand-600" />
                    Data &amp; Privacy
                  </h2>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Analyses, brief edits, and checklist states are stored locally in
                    your browser&apos;s <code>localStorage</code>. Your account profile
                    is stored in the backend SQLite database.
                  </p>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <p className="text-xs text-slate-500">Total Saved Analyses</p>
                    <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                      {recentRecords.length}
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <p className="text-xs text-slate-500">Local Browser Storage Used</p>
                    <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                      {storageSizeKb} KB
                    </p>
                  </div>
                </div>

                <div>
                  <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Export Your Data
                  </p>
                  <div className="grid gap-2.5 sm:grid-cols-2">
                    <button
                      type="button"
                      onClick={handleExportAllJson}
                      className="btn-secondary justify-start text-xs"
                    >
                      <Database className="h-4 w-4 text-brand-600" />
                      Export My Data (Full JSON)
                    </button>
                    <button
                      type="button"
                      onClick={handleExportHistoryCsv}
                      disabled={recentRecords.length === 0}
                      className="btn-secondary justify-start text-xs"
                    >
                      <Download className="h-4 w-4 text-brand-600" />
                      Export Analysis History (CSV)
                    </button>
                    <button
                      type="button"
                      onClick={handleExportBriefsMarkdown}
                      disabled={recentRecords.length === 0}
                      className="btn-secondary justify-start text-xs"
                    >
                      <FileText className="h-4 w-4 text-brand-600" />
                      Export Project Briefs (Markdown)
                    </button>
                    <button
                      type="button"
                      onClick={handleExportDeliverablesQuestions}
                      disabled={recentRecords.length === 0}
                      className="btn-secondary justify-start text-xs"
                    >
                      <Download className="h-4 w-4 text-brand-600" />
                      Export Deliverables &amp; Questions (JSON)
                    </button>
                  </div>
                </div>

                <div className="space-y-3 border-t border-slate-100 pt-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-rose-600">
                    Destructive Actions
                  </p>

                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 p-3.5">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">
                        Clear Analysis History
                      </p>
                      <p className="text-xs text-slate-500">
                        Removes all saved analyses from localStorage while keeping your
                        account and UI preferences.
                      </p>
                    </div>
                    <button
                      type="button"
                      disabled={recentRecords.length === 0}
                      onClick={() => setConfirmModal('history')}
                      className="btn-secondary border-rose-200 text-xs text-rose-700 hover:bg-rose-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Clear Analysis History
                    </button>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 p-3.5">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">
                        Clear All Workspace Data
                      </p>
                      <p className="text-xs text-slate-500">
                        Removes all local analyses AND resets theme/notification
                        preferences to defaults.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setConfirmModal('workspace')}
                      className="btn-secondary border-rose-200 text-xs text-rose-700 hover:bg-rose-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Clear All Workspace Data
                    </button>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50/40 p-3.5">
                    <div>
                      <p className="text-sm font-semibold text-rose-900">
                        Delete Account
                      </p>
                      <p className="text-xs text-rose-700">
                        Permanently deletes your account from the backend database and
                        clears local workspace data.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => {
                        setDeletePassword('')
                        setDeleteError('')
                        setConfirmModal('account')
                      }}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Delete Account
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 6. ABOUT BRIEFREADY */}
          {activeSection === 'about' && (
            <div className="card space-y-5 p-6">
              <div className="flex items-center gap-4 border-b border-slate-100 pb-4">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-[#8b5cf6] to-[#6d28d9] text-white shadow-md">
                  <FileCheck2 className="h-6 w-6" />
                </div>
                <div>
                  <h2 className="text-lg font-bold text-slate-900">BriefReady</h2>
                  <p className="text-xs font-medium text-brand-700">
                    Transform unclear client requests into structured, actionable
                    project briefs.
                  </p>
                </div>
              </div>

              <p className="text-sm leading-relaxed text-slate-600">
                BriefReady helps freelancers, student developers, and small software
                teams analyse informal client requests before estimation or development
                begins. Every confirmed and unclear requirement is deterministically
                verified against exact verbatim phrases from the client&apos;s original
                text.
              </p>

              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                  <p className="text-[11px] font-medium text-slate-500">Version</p>
                  <p className="mt-0.5 text-sm font-bold text-slate-900">v1.0.0 MVP</p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                  <p className="text-[11px] font-medium text-slate-500">AI Provider</p>
                  <p className="mt-0.5 text-sm font-bold text-slate-900">
                    Google Gemini ({backendStatus.model || 'gemini-3.5-flash-lite'})
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                  <p className="text-[11px] font-medium text-slate-500">Copyright</p>
                  <p className="mt-0.5 text-sm font-bold text-slate-900">
                    &copy; 2026 BriefReady
                  </p>
                </div>
              </div>

              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Technology Stack
                </p>
                <div className="flex flex-wrap gap-2">
                  {[
                    'React 19',
                    'Vite',
                    'Tailwind CSS',
                    'React Router',
                    'Axios',
                    'Python Flask',
                    'Pydantic v2',
                    'SQLite Auth',
                    'Google Gemini API',
                  ].map((tech) => (
                    <span
                      key={tech}
                      className="rounded-full border border-brand-200 bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700"
                    >
                      {tech}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Confirmation Modal */}
      {confirmModal && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-xs"
        >
          <div className="card w-full max-w-md space-y-4 p-6 shadow-elevated">
            <div className="flex items-start gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-rose-100 text-rose-600">
                <AlertTriangle className="h-5 w-5" />
              </span>
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  {confirmModal === 'history' && 'Clear Analysis History?'}
                  {confirmModal === 'workspace' && 'Clear All Workspace Data?'}
                  {confirmModal === 'account' && 'Permanently Delete Account?'}
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">
                  {confirmModal === 'history' &&
                    'This will permanently remove all saved analyses, edited briefs, and checklists from browser localStorage. Your account and settings will remain intact.'}
                  {confirmModal === 'workspace' &&
                    'This will permanently remove all saved analyses from browser localStorage and reset your theme and notification preferences to defaults.'}
                  {confirmModal === 'account' &&
                    'This will permanently delete your account from the backend database and clear all local workspace data. This action cannot be undone.'}
                </p>
              </div>
            </div>

            {confirmModal === 'account' && (
              <div>
                <label
                  htmlFor="delete-account-pw"
                  className="block text-xs font-semibold text-slate-700"
                >
                  Confirm with your password
                </label>
                <input
                  id="delete-account-pw"
                  type="password"
                  value={deletePassword}
                  onChange={(e) => setDeletePassword(e.target.value)}
                  placeholder="Enter your password"
                  className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900 focus:border-rose-500 focus:outline-none"
                />
                {deleteError && (
                  <p className="mt-1.5 text-xs font-semibold text-rose-600">
                    {deleteError}
                  </p>
                )}
              </div>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setConfirmModal(null)}
                className="btn-secondary py-1.5 text-xs"
              >
                Cancel
              </button>
              {confirmModal === 'history' && (
                <button
                  type="button"
                  onClick={() => {
                    clearAllHistory()
                    setConfirmModal(null)
                  }}
                  className="rounded-xl bg-rose-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                >
                  Confirm Clear History
                </button>
              )}
              {confirmModal === 'workspace' && (
                <button
                  type="button"
                  onClick={() => {
                    clearAllHistory()
                    resetUiSettings()
                    setConfirmModal(null)
                  }}
                  className="rounded-xl bg-rose-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                >
                  Confirm Reset Workspace
                </button>
              )}
              {confirmModal === 'account' && (
                <button
                  type="button"
                  disabled={deletingAccount}
                  onClick={handleConfirmDeleteAccount}
                  className="rounded-xl bg-rose-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                >
                  {deletingAccount ? 'Deleting...' : 'Delete My Account'}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
