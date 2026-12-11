import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  BarChart3,
  Calendar,
  CheckCircle2,
  CheckSquare,
  Download,
  FileText,
  HelpCircle,
  Lightbulb,
  MessageSquareWarning,
  Play,
  Quote,
  XCircle,
  Zap,
} from 'lucide-react'
import EmptyState from '../components/EmptyState'
import PageBanner from '../components/PageBanner'
import StatCard from '../components/StatCard'
import StatusBadge from '../components/StatusBadge'
import { useAnalysis } from '../hooks/useAnalysis'

const TABS = [
  { id: 'overview', label: 'Overview', icon: BarChart3 },
  { id: 'confirmed', label: 'Confirmed', icon: CheckCircle2 },
  { id: 'unclear', label: 'Unclear', icon: HelpCircle },
  { id: 'missing', label: 'Missing', icon: AlertTriangle },
  { id: 'conflicts', label: 'Conflicts', icon: AlertCircle },
]

const CONFLICT_STATUS_OPTIONS = [
  { value: 'unresolved', label: 'Unresolved' },
  { value: 'resolved', label: 'Resolved' },
  { value: 'needs_client_clarification', label: 'Needs Client Clarification' },
]

export default function AnalysisResultsPage() {
  const { activeRecord, updateConflictStatus } = useAnalysis()
  const location = useLocation()
  const [activeTab, setActiveTab] = useState('confirmed')

  if (!activeRecord) {
    return (
      <div className="mx-auto max-w-7xl">
        <EmptyState
          title="Analysis Results"
          description="No active requirement analysis is selected. Start a new analysis or choose one from My Analyses to view confirmed, unclear, and missing requirements."
        />
      </div>
    )
  }

  const { analysis, sourceText, createdAt } = activeRecord
  const confirmed = analysis.confirmed_requirements || []
  const unclear = analysis.unclear_requirements || []
  const missing = analysis.missing_requirements || []
  const conflicts = analysis.contradictions || []
  const conflictStates = activeRecord.conflictStates || {}
  const vagueTerms = analysis.vague_terms || []
  const total = confirmed.length + unclear.length + missing.length

  const pct = (n) => (total > 0 ? Math.round((n / total) * 100) : 0)
  const confirmedPct = pct(confirmed.length)
  const unclearPct = pct(unclear.length)
  const missingPct = pct(missing.length)

  const handleDownloadJson = () => {
    const blob = new Blob([JSON.stringify(analysis, null, 2)], {
      type: 'application/json',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${analysis.project_title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageBanner
        icon={BarChart3}
        title={analysis.project_title}
        subtitle={
          <span className="inline-flex items-center gap-2">
            <Calendar className="h-3.5 w-3.5" />
            Analyzed on {new Date(createdAt).toLocaleString()}
          </span>
        }
        action={
          <Link
            to="/analyses"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-800 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to My Analyses
          </Link>
        }
        rightBadge={
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold capitalize text-brand-800 shadow-xs">
              {activeRecord.analysisType || analysis.analysis_type || 'standard'} Mode
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-3.5 py-1.5 text-xs font-semibold text-emerald-800 shadow-xs">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              Analysis Completed
            </span>
          </div>
        }
      />

      {/* 4 Stat Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          variant="confirmed"
          icon={CheckCircle2}
          value={confirmed.length}
          label="Confirmed Requirements"
          badgeText={`${confirmedPct}% of total`}
          onClick={() => setActiveTab('confirmed')}
        />
        <StatCard
          variant="unclear"
          icon={AlertCircle}
          value={unclear.length}
          label="Unclear Requirements"
          badgeText={`${unclearPct}% of total`}
          onClick={() => setActiveTab('unclear')}
        />
        <StatCard
          variant="missing"
          icon={XCircle}
          value={missing.length}
          label="Missing Requirements"
          badgeText={`${missingPct}% of total`}
          onClick={() => setActiveTab('missing')}
        />
        <StatCard
          variant="neutral"
          icon={FileText}
          value={total}
          label="Total Points"
          badgeText={`${vagueTerms.length} vague terms`}
          onClick={() => setActiveTab('overview')}
        />
      </div>

      {/* Tab & Workspace Navigation */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {TABS.map(({ id, label, icon: Icon }) => {
            const isActive = activeTab === id
            const count =
              id === 'confirmed'
                ? confirmed.length
                : id === 'unclear'
                  ? unclear.length
                  : id === 'missing'
                    ? missing.length
                    : id === 'conflicts'
                      ? conflicts.length
                      : null
            return (
              <button
                key={id}
                type="button"
                onClick={() => setActiveTab(id)}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] text-white shadow-sm'
                    : 'border border-slate-200 bg-white text-slate-700 hover:border-brand-200 hover:text-brand-700'
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
                {count !== null && (
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs tabular-nums ${
                      isActive ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {count}
                  </span>
                )}
              </button>
            )
          })}
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to="/brief"
            className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-semibold transition-all duration-150 ${
              location.pathname === '/brief'
                ? 'border-[#7C3AED] bg-[#7C3AED] text-white shadow-sm'
                : 'border-[#C4B5FD] bg-[#EDE9FE] text-[#6D28D9] hover:border-[#7C3AED] hover:bg-[#DDD6FE]'
            }`}
          >
            <FileText
              className={`h-3.5 w-3.5 ${
                location.pathname === '/brief' ? 'text-white' : 'text-[#7C3AED]'
              }`}
            />
            Project Brief
          </Link>
          <Link
            to="/deliverables"
            className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-semibold transition-all duration-150 ${
              location.pathname === '/deliverables'
                ? 'border-[#16A34A] bg-[#16A34A] text-white shadow-sm'
                : 'border-[#86EFAC] bg-[#DCFCE7] text-[#15803D] hover:border-[#16A34A] hover:bg-[#BBF7D0]'
            }`}
          >
            <CheckSquare
              className={`h-3.5 w-3.5 ${
                location.pathname === '/deliverables' ? 'text-white' : 'text-[#16A34A]'
              }`}
            />
            Deliverables
          </Link>
          <Link
            to="/questions"
            className={`inline-flex items-center gap-1.5 rounded-xl border px-3.5 py-2 text-xs font-semibold transition-all duration-150 ${
              location.pathname === '/questions'
                ? 'border-[#D97706] bg-[#D97706] text-white shadow-sm'
                : 'border-[#FCD34D] bg-[#FEF3C7] text-[#B45309] hover:border-[#D97706] hover:bg-[#FDE68A]'
            }`}
          >
            <HelpCircle
              className={`h-3.5 w-3.5 ${
                location.pathname === '/questions' ? 'text-white' : 'text-[#D97706]'
              }`}
            />
            Questions
          </Link>
        </div>
      </div>

      {/* Overview Tab (matches My_Analysis2.png) */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="card p-6 lg:col-span-6">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <BarChart3 className="h-5 w-5 text-brand-600" />
                Requirements Breakdown
              </h2>

              <div className="mt-6 flex flex-col items-center gap-6 sm:flex-row">
                <div className="relative h-40 w-40 shrink-0">
                  <svg viewBox="0 0 36 36" className="h-full w-full -rotate-90">
                    <circle
                      cx="18"
                      cy="18"
                      r="14"
                      fill="none"
                      stroke="#f1f5f9"
                      strokeWidth="4.5"
                    />
                    {total > 0 && (
                      <>
                        <circle
                          cx="18"
                          cy="18"
                          r="14"
                          fill="none"
                          stroke="#10b981"
                          strokeWidth="4.5"
                          strokeDasharray={`${(confirmedPct / 100) * 87.96} 87.96`}
                        />
                        <circle
                          cx="18"
                          cy="18"
                          r="14"
                          fill="none"
                          stroke="#f59e0b"
                          strokeWidth="4.5"
                          strokeDasharray={`${(unclearPct / 100) * 87.96} 87.96`}
                          strokeDashoffset={`-${(confirmedPct / 100) * 87.96}`}
                        />
                        <circle
                          cx="18"
                          cy="18"
                          r="14"
                          fill="none"
                          stroke="#ef4444"
                          strokeWidth="4.5"
                          strokeDasharray={`${(missingPct / 100) * 87.96} 87.96`}
                          strokeDashoffset={`-${((confirmedPct + unclearPct) / 100) * 87.96}`}
                        />
                      </>
                    )}
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center">
                    <span className="text-2xl font-bold tabular-nums text-slate-900">
                      {total}
                    </span>
                    <span className="text-xs text-slate-500">Total</span>
                  </div>
                </div>

                <div className="flex-1 space-y-3 text-sm">
                  <div className="flex items-center justify-between gap-4">
                    <span className="flex items-center gap-2 text-slate-700">
                      <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
                      Confirmed
                    </span>
                    <span className="font-semibold tabular-nums text-slate-900">
                      {confirmedPct}% ({confirmed.length})
                    </span>
                  </div>
                  <div className="flex items-center justify-between gap-4">
                    <span className="flex items-center gap-2 text-slate-700">
                      <span className="h-2.5 w-2.5 rounded-full bg-amber-500" />
                      Unclear
                    </span>
                    <span className="font-semibold tabular-nums text-slate-900">
                      {unclearPct}% ({unclear.length})
                    </span>
                  </div>
                  <div className="flex items-center justify-between gap-4">
                    <span className="flex items-center gap-2 text-slate-700">
                      <span className="h-2.5 w-2.5 rounded-full bg-rose-500" />
                      Missing
                    </span>
                    <span className="font-semibold tabular-nums text-slate-900">
                      {missingPct}% ({missing.length})
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <div className="card border-purple-200/70 bg-gradient-to-br from-white to-[#f5f3ff] p-6 lg:col-span-6">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Lightbulb className="h-5 w-5 text-brand-600" />
                Key Insights
              </h2>
              <ul className="mt-4 space-y-3 text-sm text-slate-700">
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                  <span>
                    {confirmed.length} requirements are explicitly backed by verbatim
                    phrases ({confirmedPct}% confirmed).
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                  <span>
                    {unclear.length} requirements need clarification before estimating
                    effort or architecture.
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                  <span>
                    {missing.length} important contextual details are missing from the
                    original request.
                  </span>
                </li>
              </ul>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="card p-6 lg:col-span-6">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <FileText className="h-5 w-5 text-brand-600" />
                Analysis Summary
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-600">
                {analysis.project_overview}
              </p>
              <button
                type="button"
                onClick={() => setActiveTab('confirmed')}
                className="btn-primary mt-4 py-2 text-xs"
              >
                Inspect Evidence Breakdown
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="card border-emerald-200/70 bg-gradient-to-br from-white to-[#eefbf3] p-6 lg:col-span-6">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <Zap className="h-5 w-5 text-emerald-600" />
                Quick Actions
              </h2>
              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <Link
                  to="/brief"
                  className="flex flex-col items-center justify-center rounded-xl border border-brand-200 bg-white p-3 text-center text-xs font-semibold text-slate-800 hover:border-brand-400"
                >
                  <FileText className="mb-1.5 h-5 w-5 text-brand-600" />
                  View Project Brief
                </Link>
                <button
                  type="button"
                  onClick={handleDownloadJson}
                  className="flex flex-col items-center justify-center rounded-xl border border-brand-200 bg-white p-3 text-center text-xs font-semibold text-slate-800 hover:border-brand-400"
                >
                  <Download className="mb-1.5 h-5 w-5 text-brand-600" />
                  Download Report
                </button>
                <Link
                  to="/questions"
                  className="flex flex-col items-center justify-center rounded-xl border border-brand-200 bg-white p-3 text-center text-xs font-semibold text-slate-800 hover:border-brand-400"
                >
                  <HelpCircle className="mb-1.5 h-5 w-5 text-brand-600" />
                  View Questions
                </Link>
                <Link
                  to="/analyze"
                  className="flex flex-col items-center justify-center rounded-xl border border-brand-200 bg-white p-3 text-center text-xs font-semibold text-slate-800 hover:border-brand-400"
                >
                  <Play className="mb-1.5 h-5 w-5 text-brand-600" />
                  Start New Analysis
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Confirmed Tab */}
      {activeTab === 'confirmed' && (
        <section className="space-y-4">
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/80 px-4 py-3 text-xs text-emerald-900">
            <strong>Confirmed Requirements:</strong> Explicitly supported by exact
            phrases in the original client request. No assumptions are included here.
          </div>

          {confirmed.length === 0 ? (
            <div className="card p-6 text-sm text-slate-600">
              No requirements could be confirmed with explicit evidence from this request.
            </div>
          ) : (
            <div className="grid gap-4">
              {confirmed.map((item, idx) => (
                <div key={idx} className="card border-l-4 border-l-emerald-500 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-base font-semibold text-slate-900">
                      {item.requirement}
                    </h3>
                    <div className="flex items-center gap-2">
                      <StatusBadge variant="neutral">
                        {item.category.replace('_', ' ')}
                      </StatusBadge>
                      <StatusBadge variant="confirmed">Confirmed</StatusBadge>
                    </div>
                  </div>

                  <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <p className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-500">
                      <Quote className="h-3.5 w-3.5 text-brand-600" />
                      Original Phrase Evidence
                    </p>
                    {Array.isArray(item.evidence_items) && item.evidence_items.length > 1 ? (
                      <ul className="space-y-1 text-sm italic text-slate-800">
                        {item.evidence_items.map((ev, evIdx) => (
                          <li key={evIdx}>&ldquo;{ev}&rdquo;</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-sm italic text-slate-800">
                        &ldquo;{item.evidence}&rdquo;
                      </p>
                    )}
                  </div>

                  <p className="mt-3 text-sm text-slate-600">{item.explanation}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Unclear Tab */}
      {activeTab === 'unclear' && (
        <section className="space-y-4">
          <div className="rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs text-amber-900">
            <strong>Unclear Requirements:</strong> Mentioned by the client, but
            insufficiently specific or contradictory to estimate or implement without clarification.
          </div>

          {unclear.length === 0 ? (
            <div className="card p-6 text-sm text-slate-600">
              No unclear requirements were flagged in this request.
            </div>
          ) : (
            <div className="grid gap-4">
              {unclear.map((item, idx) => (
                <div key={idx} className="card border-l-4 border-l-amber-500 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-base font-semibold text-slate-900">
                      {item.requirement}
                    </h3>
                    <StatusBadge variant="unclear">Needs Clarification</StatusBadge>
                  </div>

                  <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <p className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-500">
                      <Quote className="h-3.5 w-3.5 text-amber-600" />
                      Original Phrase Evidence
                    </p>
                    {Array.isArray(item.evidence_items) && item.evidence_items.length > 1 ? (
                      <ul className="space-y-1 text-sm italic text-slate-800">
                        {item.evidence_items.map((ev, evIdx) => (
                          <li key={evIdx}>&ldquo;{ev}&rdquo;</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-sm italic text-slate-800">
                        &ldquo;{item.evidence}&rdquo;
                      </p>
                    )}
                  </div>

                  <div className="mt-3 grid gap-3 sm:grid-cols-2">
                    <div className="rounded-xl bg-amber-50/60 p-3">
                      <p className="text-xs font-semibold text-amber-900">
                        What is Ambiguous
                      </p>
                      <p className="mt-1 text-sm text-slate-700">{item.ambiguity}</p>
                    </div>
                    <div className="rounded-xl bg-brand-50/60 p-3">
                      <p className="text-xs font-semibold text-brand-900">
                        Suggested Clarification
                      </p>
                      <p className="mt-1 text-sm text-slate-700">
                        {item.clarification_needed}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Missing Tab */}
      {activeTab === 'missing' && (
        <section className="space-y-4">
          <div className="rounded-xl border border-rose-200 bg-rose-50/80 px-4 py-3 text-xs text-rose-900">
            <strong>Missing Requirements:</strong> Important contextual information not
            provided in the client&apos;s message. These items were{' '}
            <strong>not</strong> requested by the client and have no invented source
            phrases.
          </div>

          {missing.length === 0 ? (
            <div className="card p-6 text-sm text-slate-600">
              No missing contextual requirements were identified.
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {missing.map((item, idx) => (
                <div key={idx} className="card border-l-4 border-l-rose-500 p-5">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-base font-semibold text-slate-900">
                      {item.field}
                    </h3>
                    <StatusBadge variant={item.importance}>
                      {item.importance} importance
                    </StatusBadge>
                  </div>
                  <p className="mt-2 text-sm text-slate-600">{item.reason}</p>
                  <p className="mt-3 text-xs italic text-slate-400">
                    Not present in original client request
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Conflicts Tab */}
      {activeTab === 'conflicts' && (
        <section className="space-y-4">
          <div className="rounded-xl border border-rose-200 bg-rose-50/80 px-4 py-3 text-xs text-rose-900">
            <strong>Detected Requirement Conflicts:</strong> Mutually incompatible or
            overlapping statements identified across the client request. Review each
            conflict and update its resolution status before exporting your Project Brief.
          </div>

          {conflicts.length === 0 ? (
            <div className="card p-6 text-sm text-slate-600">
              No requirement conflicts or contradictions were detected in this request.
            </div>
          ) : (
            <div className="grid gap-4">
              {conflicts.map((conflict, idx) => {
                const conflictKey = `conflict-${idx}`
                const savedStatus =
                  conflictStates[conflictKey]?.status || conflict.status || 'unresolved'
                const refs = conflict.conflicting_requirements || []
                const stmtA = refs[0] || { requirement: 'Statement A', evidence: '' }
                const stmtB = refs[1] || { requirement: 'Statement B', evidence: '' }
                const title =
                  conflict.title || `${stmtA.requirement} vs. ${stmtB.requirement}`
                const severity = (conflict.severity || 'high').toLowerCase()

                return (
                  <div key={conflictKey} className="card border-l-4 border-l-rose-500 p-5">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <h3 className="text-base font-semibold text-slate-900">{title}</h3>
                          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium capitalize text-slate-700">
                            {conflict.category || 'other'}
                          </span>
                          {conflict.is_duplicate && (
                            <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-xs font-medium text-indigo-800">
                              Duplicate / Overlap
                            </span>
                          )}
                          <StatusBadge variant={severity}>
                            {severity} severity
                          </StatusBadge>
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        <label
                          htmlFor={`conflict-status-${idx}`}
                          className="text-xs font-medium text-slate-500"
                        >
                          Status:
                        </label>
                        <select
                          id={`conflict-status-${idx}`}
                          value={savedStatus}
                          onChange={(e) =>
                            updateConflictStatus?.(conflictKey, e.target.value)
                          }
                          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
                        >
                          {CONFLICT_STATUS_OPTIONS.map((opt) => (
                            <option key={opt.value} value={opt.value}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    <div className="mt-3 grid gap-3 sm:grid-cols-2">
                      <div className="rounded-xl border border-rose-200/80 bg-rose-50/40 p-3">
                        <p className="text-xs font-semibold text-rose-900">
                          First Conflicting Statement
                        </p>
                        <p className="mt-1 text-sm font-medium text-slate-800">
                          {stmtA.requirement}
                        </p>
                        {stmtA.evidence && (
                          <p className="mt-1.5 text-xs italic text-slate-600">
                            &ldquo;{stmtA.evidence}&rdquo;
                          </p>
                        )}
                      </div>
                      <div className="rounded-xl border border-rose-200/80 bg-rose-50/40 p-3">
                        <p className="text-xs font-semibold text-rose-900">
                          Second Conflicting Statement
                        </p>
                        <p className="mt-1 text-sm font-medium text-slate-800">
                          {stmtB.requirement}
                        </p>
                        {stmtB.evidence && (
                          <p className="mt-1.5 text-xs italic text-slate-600">
                            &ldquo;{stmtB.evidence}&rdquo;
                          </p>
                        )}
                      </div>
                    </div>

                    {Array.isArray(conflict.evidence) && conflict.evidence.length > 0 && (
                      <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
                        <p className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-500">
                          <Quote className="h-3.5 w-3.5 text-rose-600" />
                          Source Evidence
                        </p>
                        <ul className="space-y-1 text-xs italic text-slate-700">
                          {conflict.evidence.map((ev, evIdx) => (
                            <li key={evIdx}>&ldquo;{ev}&rdquo;</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    <p className="mt-3 text-sm text-slate-700">
                      <strong className="font-semibold text-slate-900">Why it conflicts:</strong>{' '}
                      {conflict.explanation}
                    </p>
                    <p className="mt-2 rounded-lg bg-brand-50/70 px-3 py-2 text-xs text-brand-900">
                      <strong>Suggested Clarification Question:</strong>{' '}
                      {conflict.clarification_question}
                    </p>
                  </div>
                )
              })}
            </div>
          )}
        </section>
      )}

      {/* Vague-Language Warnings */}
      {vagueTerms.length > 0 && (
        <section className="card p-6">
          <div className="mb-4 flex items-center gap-2">
            <MessageSquareWarning className="h-5 w-5 text-amber-600" />
            <h2 className="text-base font-semibold text-slate-900">
              Vague-Language Warnings ({vagueTerms.length})
            </h2>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {vagueTerms.map((vt, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-amber-200/80 bg-amber-50/40 p-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-amber-900">
                    &ldquo;{vt.term}&rdquo;
                  </span>
                  <StatusBadge variant="unclear">Vague</StatusBadge>
                </div>
                <p className="mt-1.5 text-xs italic text-slate-600">
                  Found in: &ldquo;{vt.evidence}&rdquo;
                </p>
                <p className="mt-1.5 text-xs text-slate-700">{vt.why_vague}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Original Client Request Reference */}
      <details className="card p-5">
        <summary className="cursor-pointer text-sm font-semibold text-slate-800">
          View Original Client Request
        </summary>
        <p className="mt-3 whitespace-pre-wrap rounded-xl border border-slate-100 bg-slate-50 p-4 text-sm leading-relaxed text-slate-700">
          {sourceText}
        </p>
      </details>
    </div>
  )
}
