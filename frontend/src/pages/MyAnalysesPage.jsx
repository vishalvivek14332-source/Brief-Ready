import { useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  Calendar,
  CheckCircle2,
  Clock,
  Download,
  FileText,
  FolderSearch,
  HelpCircle,
  Lightbulb,
  Search,
  Star,
  Trash2,
  XCircle,
} from 'lucide-react'
import EmptyState from '../components/EmptyState'
import ErrorAlert from '../components/ErrorAlert'
import PageBanner from '../components/PageBanner'
import StatCard from '../components/StatCard'
import { useAnalysis } from '../hooks/useAnalysis'

export default function MyAnalysesPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const {
    recentRecords,
    totalRecords,
    hasMoreRecords,
    analysesLoading,
    loadingMore,
    syncError,
    activeRecord,
    selectRecentAnalysis,
    loadMoreAnalyses,
    deleteSingleAnalysis,
    clearAllHistory,
  } = useAnalysis()

  const [filterText, setFilterText] = useState(searchParams.get('q') || '')

  const filteredRecords = useMemo(() => {
    const q = filterText.trim().toLowerCase()
    if (!q) return recentRecords
    return recentRecords.filter(
      (rec) =>
        rec.analysis.project_title.toLowerCase().includes(q) ||
        (rec.sourceText || '').toLowerCase().includes(q)
    )
  }, [recentRecords, filterText])

  const selected =
    filteredRecords.find((r) => r.id === activeRecord?.id) ||
    filteredRecords[0] ||
    activeRecord

  const handleDownloadJson = (rec) => {
    const blob = new Blob([JSON.stringify(rec.analysis, null, 2)], {
      type: 'application/json',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${rec.analysis.project_title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  if (analysesLoading && recentRecords.length === 0) {
    return (
      <div className="mx-auto max-w-7xl space-y-6">
        <PageBanner
          icon={FolderSearch}
          title="My Analyses"
          subtitle="Loading your saved analysis history..."
        />
        <div className="card p-8 text-center text-sm text-slate-500">
          Loading saved analyses...
        </div>
      </div>
    )
  }

  if (recentRecords.length === 0 && !activeRecord) {
    return (
      <div className="mx-auto max-w-7xl space-y-6">
        <PageBanner
          icon={FolderSearch}
          title="My Analyses"
          subtitle="View and manage your past analysis results."
        />
        {syncError && (
          <ErrorAlert title={syncError.title} message={syncError.message} details={syncError.details} />
        )}
        <EmptyState headingLevel="h2" />
      </div>
    )
  }

  const confirmedCount = selected?.analysis?.confirmed_requirements?.length || 0
  const unclearCount = selected?.analysis?.unclear_requirements?.length || 0
  const missingCount = selected?.analysis?.missing_requirements?.length || 0

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageBanner
        icon={FolderSearch}
        title="My Analyses"
        subtitle="View and manage your past requirement analysis results."
        rightBadge={
          recentRecords.length > 0 && (
            <button
              type="button"
              onClick={clearAllHistory}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/60 bg-white/85 px-3 py-2 text-xs font-semibold text-rose-700 shadow-xs transition-colors hover:bg-white"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear History
            </button>
          )
        }
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left History List */}
        <div className="card flex flex-col p-4 lg:col-span-4">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-brand-600" />
              <h2 className="text-sm font-bold text-slate-900">Analysis History</h2>
            </div>
            <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-bold text-brand-700">
              {totalRecords > recentRecords.length
                ? `${recentRecords.length} / ${totalRecords}`
                : filteredRecords.length}
            </span>
          </div>

          <div className="relative mb-3">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={filterText}
              onChange={(e) => setFilterText(e.target.value)}
              placeholder="Filter history..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-1.5 pl-8 pr-3 text-xs text-slate-800 focus:border-brand-400 focus:bg-white focus:outline-none"
            />
          </div>

          <div className="space-y-2.5">
            {filteredRecords.length === 0 ? (
              <p className="py-6 text-center text-xs text-slate-500">
                No matching analyses found.
              </p>
            ) : (
              filteredRecords.map((rec) => {
                const isSelected = selected?.id === rec.id
                return (
                  <button
                    key={rec.id}
                    type="button"
                    onClick={() => selectRecentAnalysis(rec)}
                    className={`w-full rounded-xl border p-3 text-left transition-all ${
                      isSelected
                        ? 'border-brand-500 bg-brand-50/50 ring-1 ring-brand-500'
                        : 'border-slate-200/80 bg-white hover:border-brand-200'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-slate-900">
                          {rec.analysis.project_title}
                        </p>
                        <p className="mt-0.5 flex items-center gap-1.5 text-[11px] text-slate-500">
                          <span>{new Date(rec.createdAt).toLocaleString()}</span>
                          <span className="rounded bg-brand-50 px-1.5 py-0.2 font-semibold capitalize text-brand-700">
                            {rec.analysisType || rec.analysis?.analysis_type || 'standard'}
                          </span>
                        </p>
                      </div>
                      <div className="flex shrink-0 items-center gap-1 text-[11px] font-semibold">
                        <span className="rounded-md bg-emerald-50 px-1.5 py-0.5 text-emerald-700">
                          {rec.analysis.confirmed_requirements.length}✓
                        </span>
                        <span className="rounded-md bg-amber-50 px-1.5 py-0.5 text-amber-700">
                          {rec.analysis.unclear_requirements.length}!
                        </span>
                        <span className="rounded-md bg-rose-50 px-1.5 py-0.5 text-rose-700">
                          {rec.analysis.missing_requirements.length}✕
                        </span>
                      </div>
                    </div>
                  </button>
                )
              })
            )}

            {hasMoreRecords && !filterText.trim() && (
              <button
                type="button"
                onClick={loadMoreAnalyses}
                disabled={loadingMore}
                className="btn-secondary mt-2 w-full py-2 text-xs"
              >
                {loadingMore ? 'Loading more...' : `Load More (${totalRecords - recentRecords.length} remaining)`}
              </button>
            )}
          </div>
        </div>

        {/* Right Selected Analysis Details */}
        {selected && (
          <div className="space-y-5 lg:col-span-8">
            <div className="card p-5">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">
                    {selected.analysis.project_title}
                  </h2>
                  <p className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-500">
                    <Calendar className="h-3.5 w-3.5" />
                    {new Date(selected.createdAt).toLocaleString()}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link to="/brief" className="btn-secondary py-1.5 text-xs">
                    <FileText className="h-3.5 w-3.5" />
                    View Brief
                  </Link>
                  <button
                    type="button"
                    onClick={() => handleDownloadJson(selected)}
                    className="btn-secondary py-1.5 text-xs"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Download JSON
                  </button>
                  <button
                    type="button"
                    onClick={() => deleteSingleAnalysis(selected.id)}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 transition-colors hover:bg-rose-100"
                    aria-label="Delete selected analysis"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('/results')}
                    className="btn-primary py-1.5 text-xs"
                  >
                    Full Report
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              <div className="mt-5 grid gap-3 sm:grid-cols-3">
                <StatCard
                  variant="confirmed"
                  icon={CheckCircle2}
                  value={confirmedCount}
                  label="Confirmed Requirements"
                />
                <StatCard
                  variant="unclear"
                  icon={AlertCircle}
                  value={unclearCount}
                  label="Unclear Requirements"
                />
                <StatCard
                  variant="missing"
                  icon={XCircle}
                  value={missingCount}
                  label="Missing Requirements"
                />
              </div>

              {/* Shortcut Pills */}
              <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                <Link
                  to="/results"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] px-3.5 py-2 text-xs font-semibold text-white shadow-xs"
                >
                  Overview &amp; Evidence
                </Link>
                <Link
                  to="/brief"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:border-brand-200 hover:bg-brand-50"
                >
                  Project Brief
                </Link>
                <Link
                  to="/deliverables"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:border-brand-200 hover:bg-brand-50"
                >
                  Deliverables ({selected.deliverables?.length || 0})
                </Link>
                <Link
                  to="/questions"
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:border-brand-200 hover:bg-brand-50"
                >
                  Clarification Questions (
                  {selected.analysis.clarification_questions?.length || 0})
                </Link>
              </div>
            </div>

            <div className="grid gap-5 md:grid-cols-12">
              <div className="card space-y-4 p-5 md:col-span-7">
                <h3 className="text-sm font-bold text-slate-900">Analysis Overview</h3>
                <p className="text-sm leading-relaxed text-slate-600">
                  {selected.analysis.project_overview}
                </p>

                {selected.analysis.clarification_questions?.[0] && (
                  <div className="rounded-xl border border-brand-200/80 bg-brand-50/60 p-3.5">
                    <p className="flex items-center gap-1.5 text-xs font-bold text-brand-900">
                      <Lightbulb className="h-4 w-4 text-brand-600" />
                      Top Clarification Need:
                    </p>
                    <p className="mt-1 text-xs text-slate-700">
                      {selected.analysis.clarification_questions[0].question}
                    </p>
                  </div>
                )}
              </div>

              <div className="card p-5 md:col-span-5">
                <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                  <Star className="h-4 w-4 text-brand-600" />
                  Key Highlights
                </h3>
                <ul className="mt-3 space-y-2.5 text-xs text-slate-700">
                  <li className="flex items-start gap-2">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                    <span>{confirmedCount} evidence-verified requirements</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <HelpCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
                    <span>{unclearCount} ambiguous or conflicting areas flagged</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" />
                    <span>{missingCount} missing contextual requirements</span>
                  </li>
                </ul>
              </div>
            </div>

            <div className="card grid gap-4 p-5 sm:grid-cols-3">
              <div>
                <p className="text-[11px] font-medium text-slate-500">Analysis Type</p>
                <p className="mt-0.5 text-sm font-semibold capitalize text-slate-900">
                  {selected.analysisType || 'standard'} Analysis
                </p>
              </div>
              <div>
                <p className="text-[11px] font-medium text-slate-500">Deliverables</p>
                <p className="mt-0.5 text-sm font-semibold text-slate-900">
                  {selected.deliverables?.length || 0} confirmed items
                </p>
              </div>
              <div>
                <p className="text-[11px] font-medium text-slate-500">Generated On</p>
                <p className="mt-0.5 text-sm font-semibold text-slate-900">
                  {new Date(selected.createdAt).toLocaleDateString()}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
