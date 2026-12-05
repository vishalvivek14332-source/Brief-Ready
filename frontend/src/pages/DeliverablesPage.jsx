import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  CheckSquare,
  Clock,
  Download,
  FileText,
  History,
  ListChecks,
  Star,
  Trophy,
  Zap,
} from 'lucide-react'
import EmptyState from '../components/EmptyState'
import PageBanner from '../components/PageBanner'
import { useAnalysis } from '../hooks/useAnalysis'

export default function DeliverablesPage() {
  const { activeRecord, toggleDeliverableStatus } = useAnalysis()
  const [filter, setFilter] = useState('all')

  if (!activeRecord) {
    return (
      <div className="mx-auto max-w-7xl">
        <EmptyState
          title="Deliverables Checklist"
          description="No active analysis is selected. Run a new analysis to generate a checklist of deliverables backed by confirmed requirements."
        />
      </div>
    )
  }

  const deliverables = activeRecord.deliverables || []
  const missingCount = activeRecord.analysis?.missing_requirements?.length || 0
  const completedCount = deliverables.filter((d) => d.status === 'completed').length
  const pendingCount = deliverables.length - completedCount
  const progress =
    deliverables.length > 0
      ? Math.round((completedCount / deliverables.length) * 100)
      : 0

  const visibleItems = deliverables.filter((item) => {
    if (filter === 'completed') return item.status === 'completed'
    if (filter === 'pending') return item.status !== 'completed'
    return true
  })

  const handleDownloadChecklist = (format) => {
    const content =
      format === 'json'
        ? JSON.stringify(deliverables, null, 2)
        : [
            `# ${activeRecord.analysis.project_title} — Deliverables Checklist`,
            '',
            ...deliverables.map(
              (d) =>
                `- [${d.status === 'completed' ? 'x' : ' '}] ${d.item} (Source: ${d.source_requirement})`
            ),
          ].join('\n')

    const blob = new Blob([content], {
      type: format === 'json' ? 'application/json' : 'text/markdown',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `deliverables-checklist.${format === 'json' ? 'json' : 'md'}`
    a.click()
    URL.revokeObjectURL(url)
  }

  const circumference = 2 * Math.PI * 14

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageBanner
        icon={CheckSquare}
        title="Deliverables Checklist"
        subtitle="Track confirmed deliverables derived strictly from verified client requirements."
      />

      {/* Overall Progress Card */}
      <div className="card p-5">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-1 items-center gap-4">
            <div className="relative h-16 w-16 shrink-0">
              <svg viewBox="0 0 36 36" className="h-full w-full -rotate-90">
                <circle
                  cx="18"
                  cy="18"
                  r="14"
                  fill="none"
                  stroke="#e2e8f0"
                  strokeWidth="3.5"
                />
                <circle
                  cx="18"
                  cy="18"
                  r="14"
                  fill="none"
                  stroke="#10b981"
                  strokeWidth="3.5"
                  strokeLinecap="round"
                  strokeDasharray={`${(progress / 100) * circumference} ${circumference}`}
                />
              </svg>
              <span className="absolute inset-0 flex items-center justify-center text-sm font-bold tabular-nums text-slate-900">
                {progress}%
              </span>
            </div>

            <div className="flex-1">
              <h2 className="text-base font-bold text-slate-900">Overall Progress</h2>
              <p className="text-xs text-slate-500">
                {completedCount} of {deliverables.length} deliverables completed
              </p>
              <div className="mt-2.5 h-2.5 w-full max-w-md overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] transition-all"
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4 border-t border-slate-100 pt-4 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-0">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-100 text-brand-700">
                <CheckCircle2 className="h-4 w-4" />
              </span>
              <div>
                <p className="text-lg font-bold leading-none tabular-nums text-slate-900">
                  {completedCount}
                </p>
                <p className="mt-0.5 text-[11px] text-slate-500">Completed</p>
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-amber-100 text-amber-700">
                <Clock className="h-4 w-4" />
              </span>
              <div>
                <p className="text-lg font-bold leading-none tabular-nums text-slate-900">
                  {pendingCount}
                </p>
                <p className="mt-0.5 text-[11px] text-slate-500">Pending</p>
              </div>
            </div>

            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-rose-100 text-rose-700">
                <AlertCircle className="h-4 w-4" />
              </span>
              <div>
                <p className="text-lg font-bold leading-none tabular-nums text-slate-900">
                  {missingCount}
                </p>
                <p className="mt-0.5 text-[11px] text-slate-500">Missing Req.</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Main List + Sidebar Insights */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="card p-5 lg:col-span-8">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <ListChecks className="h-5 w-5 text-brand-600" />
              Deliverables List
            </h2>
            <div className="flex gap-1.5 rounded-xl bg-slate-100 p-1">
              {['all', 'pending', 'completed'].map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setFilter(tab)}
                  className={`rounded-lg px-3 py-1 text-xs font-semibold capitalize transition-colors ${
                    filter === tab
                      ? 'bg-white text-brand-700 shadow-xs'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {tab === 'all' ? 'All Items' : tab}
                </button>
              ))}
            </div>
          </div>

          {visibleItems.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 p-6 text-center text-sm text-slate-600">
              {deliverables.length === 0
                ? 'No confirmed deliverables could be generated because no requirements were confirmed.'
                : 'No deliverables match the selected filter.'}
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {visibleItems.map((item) => {
                const isDone = item.status === 'completed'
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => toggleDeliverableStatus(item.id)}
                    className="flex w-full items-center justify-between gap-4 py-3.5 text-left transition-colors hover:bg-slate-50/70"
                  >
                    <div className="flex items-start gap-3">
                      <span
                        className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${
                          isDone
                            ? 'bg-emerald-500 text-white'
                            : 'bg-amber-100 text-amber-700'
                        }`}
                      >
                        {isDone ? (
                          <CheckCircle2 className="h-4 w-4" />
                        ) : (
                          <Clock className="h-3.5 w-3.5" />
                        )}
                      </span>
                      <div>
                        <p
                          className={`text-sm font-semibold ${
                            isDone ? 'text-slate-500 line-through' : 'text-slate-900'
                          }`}
                        >
                          {item.item}
                        </p>
                        <p className="mt-0.5 text-xs text-slate-500">
                          Source requirement: {item.source_requirement}
                        </p>
                      </div>
                    </div>

                    <span
                      className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        isDone
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-amber-50 text-amber-700'
                      }`}
                    >
                      {isDone ? 'Completed' : 'Pending'}
                    </span>
                  </button>
                )
              })}
            </div>
          )}
        </div>

        <div className="space-y-5 lg:col-span-4">
          <div className="card border-purple-200/70 bg-gradient-to-br from-white to-[#f5f3ff] p-5">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Star className="h-4 w-4 text-brand-600" />
              Key Insights
            </h2>
            <ul className="mt-3 space-y-2.5 text-xs text-slate-700">
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                <span>
                  {completedCount} out of {deliverables.length} confirmed deliverables
                  marked ready.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                <span>
                  Every item above is strictly traced to a verified confirmed
                  requirement.
                </span>
              </li>
              {missingCount > 0 && (
                <li className="flex items-start gap-2">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" />
                  <span>
                    {missingCount} missing contextual requirements may add deliverables
                    once clarified.
                  </span>
                </li>
              )}
            </ul>
          </div>

          <div className="card p-5">
            <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900">
              <Zap className="h-4 w-4 text-brand-600" />
              Quick Actions
            </h2>
            <div className="space-y-2.5">
              <button
                type="button"
                onClick={() => handleDownloadChecklist('md')}
                className="btn-secondary w-full justify-center py-2 text-xs"
              >
                <Download className="h-3.5 w-3.5" />
                Download Checklist (.md)
              </button>
              <button
                type="button"
                onClick={() => handleDownloadChecklist('json')}
                className="btn-secondary w-full justify-center py-2 text-xs"
              >
                <FileText className="h-3.5 w-3.5" />
                Export as JSON
              </button>
              <Link
                to="/brief"
                className="btn-secondary w-full justify-center py-2 text-xs"
              >
                <History className="h-3.5 w-3.5" />
                View Project Brief
              </Link>
            </div>
          </div>

          <div className="promo-card-bg rounded-2xl p-5 text-white shadow-md">
            <div className="mb-2 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-white/15">
              <Trophy className="h-5 w-5 text-amber-300" />
            </div>
            <h3 className="text-base font-bold">
              {progress === 100 ? 'All Done!' : 'On Track!'}
            </h3>
            <p className="mt-1 text-xs text-purple-100">
              You&apos;re {progress}% complete with your confirmed deliverables.
            </p>
            <Link
              to="/results"
              className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-white px-4 py-2 text-xs font-semibold text-brand-700 shadow-sm hover:bg-purple-50"
            >
              View Analysis Details
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
