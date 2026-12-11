import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Calendar,
  Check,
  CheckCircle2,
  ChevronRight,
  Copy,
  Download,
  Edit3,
  Eye,
  FileText,
  HelpCircle,
  History,
  Info,
  Lightbulb,
  Loader2,
  RotateCcw,
  Save,
  Settings2,
  ShieldCheck,
  Star,
  Target,
  Users,
  X,
  Zap,
} from 'lucide-react'
import EmptyState from '../components/EmptyState'
import ErrorAlert from '../components/ErrorAlert'
import PageBanner from '../components/PageBanner'
import { useAnalysis } from '../hooks/useAnalysis'
import { exportProjectBrief, formatApiError } from '../services/api'

const LIST_SECTIONS = [
  { key: 'confirmed_objectives', label: '1. Project Objectives', icon: Target },
  {
    key: 'confirmed_functional_requirements',
    label: '3. Confirmed Functional Requirements',
    icon: Star,
  },
  {
    key: 'confirmed_non_functional_requirements',
    label: '4. Confirmed Non-Functional Requirements',
    icon: ShieldCheck,
  },
  { key: 'scope_and_deliverables', label: '5. Scope & Deliverables', icon: CheckCircle2 },
  { key: 'unclear_details', label: '6. Unclear Details (To Be Clarified)', icon: HelpCircle },
  { key: 'missing_information', label: '7. Missing Information', icon: Info },
  {
    key: 'assumptions_requiring_confirmation',
    label: '8. Questions & Items Requiring Confirmation',
    icon: Lightbulb,
  },
]

export default function ProjectBriefPage() {
  const { activeRecord, updateEditedBrief } = useAnalysis()
  const [draft, setDraft] = useState(null)
  const [isEditing, setIsEditing] = useState(false)
  const [hasUnsavedEdits, setHasUnsavedEdits] = useState(false)
  const [saveError, setSaveError] = useState('')
  const [savedNotice, setSavedNotice] = useState(false)
  const [copied, setCopied] = useState(false)
  const [clientName, setClientName] = useState('')
  const [showPreview, setShowPreview] = useState(false)
  const [exportingFormat, setExportingFormat] = useState('')
  const [exportError, setExportError] = useState(null)

  useEffect(() => {
    if (activeRecord) {
      setDraft(activeRecord.editedBrief || activeRecord.analysis.project_brief)
      setHasUnsavedEdits(false)
      setSaveError('')
    }
  }, [activeRecord])

  if (!activeRecord || !draft) {
    return (
      <div className="mx-auto max-w-7xl">
        <EmptyState
          title="Project Brief"
          description="No active analysis is selected. Run a new analysis to generate an editable, evidence-backed project brief."
        />
      </div>
    )
  }

  const handleFieldChange = (key, value) => {
    setDraft((prev) => ({ ...prev, [key]: value }))
    setHasUnsavedEdits(true)
    setSaveError('')
  }

  const handleListChange = (key, rawText) => {
    const items = rawText.split('\n')
    setDraft((prev) => ({ ...prev, [key]: items }))
    setHasUnsavedEdits(true)
    setSaveError('')
  }

  const handleSave = async () => {
    const cleaned = {
      ...draft,
      ...Object.fromEntries(
        LIST_SECTIONS.map(({ key }) => [
          key,
          (draft[key] || []).map((line) => line.trim()).filter(Boolean),
        ])
      ),
    }
    setDraft(cleaned)
    setSaveError('')
    try {
      const ok = await updateEditedBrief(cleaned)
      if (ok === false) {
        setSaveError('Failed to save changes. Please retry before exporting.')
        return
      }
      setHasUnsavedEdits(false)
      setIsEditing(false)
      setSavedNotice(true)
      setTimeout(() => setSavedNotice(false), 2500)
    } catch {
      setSaveError('Failed to save changes. Please retry before exporting.')
    }
  }

  const handleReset = async () => {
    const original = activeRecord.analysis.project_brief
    setDraft(original)
    setSaveError('')
    const ok = await updateEditedBrief(original)
    if (ok !== false) {
      setHasUnsavedEdits(false)
    }
  }

  const buildMarkdown = () =>
    [
      `# ${activeRecord.analysis.project_title}`,
      '',
      '## Project Overview',
      draft.project_overview,
      '',
      '## 2. Target Users',
      draft.target_users,
      '',
      ...LIST_SECTIONS.flatMap(({ key, label }) => [
        `## ${label}`,
        ...(draft[key] || []).map((item) => `- ${item}`),
        '',
      ]),
    ].join('\n')

  const handleCopyMarkdown = async () => {
    try {
      await navigator.clipboard.writeText(buildMarkdown())
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      // Clipboard fallback ignored
    }
  }

  const handleDownloadMarkdown = () => {
    const blob = new Blob([buildMarkdown()], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${activeRecord.analysis.project_title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-brief.md`
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleExportDocument = async (format) => {
    setExportError(null)
    setExportingFormat(format)
    try {
      const { blob, filename } = await exportProjectBrief(activeRecord.id, {
        format,
        clientName: clientName.trim(),
      })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setExportError(formatApiError(err))
    } finally {
      setExportingFormat('')
    }
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageBanner
        icon={FileText}
        title="Project Brief"
        subtitle="Review, preview, and export a client-ready Project Brief in PDF, DOCX, or Markdown."
      />

      {exportError && (
        <ErrorAlert
          title={exportError.title}
          message={exportError.message}
          details={exportError.details}
        />
      )}

      {/* Export Controls Bar */}
      <div className="card flex flex-col gap-4 p-5 sm:flex-row sm:items-end sm:justify-between">
        <div className="flex-1 max-w-sm">
          <label
            htmlFor="brief-client-name"
            className="block text-xs font-semibold text-slate-700"
          >
            Client Name (Optional — for Cover Page)
          </label>
          <input
            id="brief-client-name"
            type="text"
            maxLength={120}
            value={clientName}
            onChange={(e) => setClientName(e.target.value)}
            placeholder="e.g. Acme Retail Ltd."
            className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowPreview((v) => !v)}
            className="btn-secondary py-2 text-xs"
          >
            <Eye className="h-3.5 w-3.5" />
            {showPreview ? 'Hide Preview' : 'Preview Brief'}
          </button>
          <button
            type="button"
            disabled={Boolean(exportingFormat) || hasUnsavedEdits}
            onClick={() => handleExportDocument('pdf')}
            className="btn-primary py-2 text-xs disabled:cursor-not-allowed disabled:opacity-60"
          >
            {exportingFormat === 'pdf' ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Download className="h-3.5 w-3.5" />
            )}
            Export PDF
          </button>
          <button
            type="button"
            disabled={Boolean(exportingFormat) || hasUnsavedEdits}
            onClick={() => handleExportDocument('docx')}
            className="btn-secondary py-2 text-xs disabled:cursor-not-allowed disabled:opacity-60"
          >
            {exportingFormat === 'docx' ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Download className="h-3.5 w-3.5" />
            )}
            Export DOCX
          </button>
        </div>
      </div>

      {(hasUnsavedEdits || saveError) && (
        <div
          role="status"
          className={`rounded-xl border px-4 py-2.5 text-xs font-medium ${
            saveError
              ? 'border-rose-200 bg-rose-50 text-rose-800'
              : 'border-amber-200 bg-amber-50 text-amber-900'
          }`}
        >
          {saveError ||
            'You have unsaved edits. Save your changes before exporting to PDF or DOCX.'}
        </div>
      )}

      {showPreview && (
        <div className="card border-2 border-brand-200 bg-white p-6 space-y-5">
          <div className="flex items-start justify-between border-b border-slate-200 pb-4">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wider text-brand-700">
                BriefReady Document Preview
              </p>
              <h2 className="mt-1 text-xl font-bold text-slate-900">
                {activeRecord.analysis.project_title}
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                {clientName.trim() ? `Prepared for ${clientName.trim()} • ` : ''}
                Generated {new Date().toLocaleDateString()} •{' '}
                {(activeRecord.analysisType || 'standard').toUpperCase()} Mode
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowPreview(false)}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              aria-label="Close Preview"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="grid gap-4 md:grid-cols-2 text-xs text-slate-700">
            <div className="rounded-xl bg-slate-50 p-4">
              <h3 className="font-bold text-slate-900">Project Overview</h3>
              <p className="mt-1.5 leading-relaxed">{draft.project_overview}</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-4">
              <h3 className="font-bold text-slate-900">
                Summary Counts &amp; Conflicts
              </h3>
              <ul className="mt-1.5 space-y-1">
                <li>
                  • Confirmed Requirements:{' '}
                  {(activeRecord.analysis.confirmed_requirements || []).length}
                </li>
                <li>
                  • Unclear Requirements:{' '}
                  {(activeRecord.analysis.unclear_requirements || []).length}
                </li>
                <li>
                  • Missing Information:{' '}
                  {(activeRecord.analysis.missing_requirements || []).length ||
                    'To Be Confirmed'}
                </li>
                <li>
                  • Detected Conflicts:{' '}
                  {(activeRecord.analysis.contradictions || []).length}
                </li>
                <li>
                  • Clarification Questions:{' '}
                  {(activeRecord.analysis.clarification_questions || []).length}
                </li>
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Top Overview + Key Details */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="card p-5 lg:col-span-6">
          <p className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900">
            <Info className="h-4 w-4 text-brand-600" />
            Project Overview
          </p>
          <div className="flex items-start gap-4">
            <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
              <FileText className="h-8 w-8" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">
                {activeRecord.analysis.project_title}
              </h2>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                {draft.project_overview}
              </p>
            </div>
          </div>
        </div>

        <div className="card p-5 lg:col-span-6">
          <div className="mb-4 flex items-center justify-between">
            <p className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Settings2 className="h-4 w-4 text-brand-600" />
              Key Details
            </p>
            <Link
              to="/results"
              className="inline-flex items-center gap-1 rounded-lg border border-brand-200 bg-brand-50/50 px-3 py-1 text-xs font-semibold text-brand-700 hover:bg-brand-100"
            >
              View Analysis
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <p className="flex items-center gap-1 text-[11px] text-slate-500">
                <Calendar className="h-3.5 w-3.5 text-brand-600" />
                Analysis Date
              </p>
              <p className="mt-1 text-xs font-semibold text-slate-900">
                {new Date(activeRecord.createdAt).toLocaleDateString()}
              </p>
            </div>
            <div>
              <p className="text-[11px] text-slate-500">Analysis Type</p>
              <p className="mt-1 text-xs font-semibold capitalize text-slate-900">
                {activeRecord.analysisType || 'standard'}
              </p>
            </div>
            <div>
              <p className="text-[11px] text-slate-500">Status</p>
              <span className="mt-1 inline-flex rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
                Completed
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Main Brief + Quick Links */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="card space-y-5 p-6 lg:col-span-8">
          <div className="flex flex-col gap-3 border-b border-slate-100 pb-4 sm:flex-row sm:items-center sm:justify-between">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <FileText className="h-5 w-5 text-brand-600" />
              Full Project Brief
            </h2>

            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={handleDownloadMarkdown}
                className="btn-secondary py-1.5 text-xs"
              >
                <Download className="h-3.5 w-3.5" />
                Download .md
              </button>
              <button
                type="button"
                onClick={handleCopyMarkdown}
                className="btn-secondary py-1.5 text-xs"
              >
                {copied ? (
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                ) : (
                  <Copy className="h-3.5 w-3.5" />
                )}
                {copied ? 'Copied' : 'Copy Text'}
              </button>
              {isEditing ? (
                <>
                  <button
                    type="button"
                    onClick={handleReset}
                    className="btn-secondary py-1.5 text-xs"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Reset
                  </button>
                  <button
                    type="button"
                    onClick={handleSave}
                    className="btn-primary py-1.5 text-xs"
                  >
                    <Save className="h-3.5 w-3.5" />
                    Save Edits
                  </button>
                </>
              ) : (
                <button
                  type="button"
                  onClick={() => setIsEditing(true)}
                  className="btn-primary py-1.5 text-xs"
                >
                  <Edit3 className="h-3.5 w-3.5" />
                  {savedNotice ? 'Saved ✓' : 'Edit Brief'}
                </button>
              )}
            </div>
          </div>

          <div className="flex items-start gap-2.5 rounded-xl border border-brand-200/80 bg-brand-50/50 p-3 text-xs text-brand-900">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
            <span>
              <strong>Human Review Required:</strong> Confirmed sections contain only
              evidence-backed commitments. Unresolved details are marked{' '}
              <em>&ldquo;To be confirmed&rdquo;</em>.
            </span>
          </div>

          {isEditing ? (
            <div className="space-y-5">
              <div>
                <label
                  htmlFor="brief-overview"
                  className="block text-sm font-semibold text-slate-900"
                >
                  Project Overview
                </label>
                <textarea
                  id="brief-overview"
                  rows={3}
                  value={draft.project_overview || ''}
                  onChange={(e) => handleFieldChange('project_overview', e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 p-3 text-sm text-slate-800 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
              </div>

              <div>
                <label
                  htmlFor="brief-target-users"
                  className="block text-sm font-semibold text-slate-900"
                >
                  2. Target Users
                </label>
                <input
                  id="brief-target-users"
                  type="text"
                  value={draft.target_users || ''}
                  onChange={(e) => handleFieldChange('target_users', e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-800 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                />
              </div>

              {LIST_SECTIONS.map(({ key, label }) => (
                <div key={key}>
                  <label
                    htmlFor={`brief-${key}`}
                    className="block text-sm font-semibold text-slate-900"
                  >
                    {label}
                  </label>
                  <p className="text-xs text-slate-500">One item per line.</p>
                  <textarea
                    id={`brief-${key}`}
                    rows={Math.max(2, Math.min(6, (draft[key] || []).length + 1))}
                    value={(draft[key] || []).join('\n')}
                    onChange={(e) => handleListChange(key, e.target.value)}
                    className="mt-1.5 w-full rounded-xl border border-slate-200 p-3 text-sm leading-relaxed text-slate-800 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                  />
                </div>
              ))}
            </div>
          ) : (
            <div className="space-y-6">
              <div>
                <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                  <Target className="h-4 w-4 text-brand-600" />
                  1. Project Objectives
                </h3>
                <ul className="mt-2 space-y-1.5 pl-6 text-sm text-slate-700 list-disc">
                  {(draft.confirmed_objectives || []).map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                  <Users className="h-4 w-4 text-brand-600" />
                  2. Target Users
                </h3>
                <p className="mt-2 pl-6 text-sm text-slate-700">
                  {draft.target_users || 'To be confirmed'}
                </p>
              </div>

              {LIST_SECTIONS.slice(1).map(({ key, label, icon: Icon }) => (
                <div key={key}>
                  <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                    <Icon className="h-4 w-4 text-brand-600" />
                    {label}
                  </h3>
                  <ul className="mt-2 space-y-1.5 pl-6 text-sm text-slate-700">
                    {(draft[key] || []).length === 0 ? (
                      <li className="italic text-slate-400">None listed</li>
                    ) : (
                      (draft[key] || []).map((item, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <Check className="mt-1 h-3.5 w-3.5 shrink-0 text-brand-600" />
                          <span>{item}</span>
                        </li>
                      ))
                    )}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right Quick Links + CTA */}
        <div className="space-y-5 lg:col-span-4">
          <div className="card p-5">
            <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900">
              <Zap className="h-4 w-4 text-brand-600" />
              Quick Links
            </h2>
            <div className="space-y-2.5">
              <Link
                to="/deliverables"
                className="flex items-center justify-between rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 transition-colors hover:border-brand-300 hover:bg-brand-50/40"
              >
                <div>
                  <p className="text-xs font-semibold text-slate-900">
                    View Deliverables
                  </p>
                  <p className="text-[11px] text-slate-500">
                    See what needs to be delivered
                  </p>
                </div>
                <ChevronRight className="h-4 w-4 text-slate-400" />
              </Link>
              <Link
                to="/questions"
                className="flex items-center justify-between rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 transition-colors hover:border-brand-300 hover:bg-brand-50/40"
              >
                <div>
                  <p className="text-xs font-semibold text-slate-900">
                    View Clarification Questions
                  </p>
                  <p className="text-[11px] text-slate-500">
                    Check pending questions
                  </p>
                </div>
                <ChevronRight className="h-4 w-4 text-slate-400" />
              </Link>
              <Link
                to="/analyses"
                className="flex items-center justify-between rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 transition-colors hover:border-brand-300 hover:bg-brand-50/40"
              >
                <div>
                  <p className="text-xs font-semibold text-slate-900">
                    View Analysis History
                  </p>
                  <p className="text-[11px] text-slate-500">Explore past analyses</p>
                </div>
                <ChevronRight className="h-4 w-4 text-slate-400" />
              </Link>
            </div>
          </div>

          <div className="promo-card-bg rounded-2xl p-5 text-white shadow-md">
            <div className="mb-2 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-white/15">
              <Lightbulb className="h-5 w-5 text-amber-300" />
            </div>
            <h3 className="text-base font-bold">Need to make changes?</h3>
            <p className="mt-1 text-xs leading-relaxed text-purple-100">
              Run a new analysis or edit your project brief details above.
            </p>
            <Link
              to="/analyze"
              className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-white px-4 py-2 text-xs font-semibold text-brand-700 shadow-sm hover:bg-purple-50"
            >
              Start New Analysis
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
