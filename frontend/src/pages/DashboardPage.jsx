import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  CheckSquare,
  Eye,
  FilePlus2,
  FileText,
  HelpCircle,
  History,
  Play,
  Sparkles,
  Trophy,
  XCircle,
  Zap,
} from 'lucide-react'
import {
  EmptyHistoryIllustration,
  HeroPlanningIllustration,
  PromoShieldIllustration,
} from '../components/Illustrations'
import StatCard from '../components/StatCard'
import { useAnalysis } from '../hooks/useAnalysis'
import { useAuth } from '../hooks/useAuth'
import { checkHealth } from '../services/api'
import { SAMPLE_REQUESTS } from '../utils/sampleRequests'

function buildDaysSeries(records, numDays) {
  const days = []
  const now = new Date()
  for (let i = numDays - 1; i >= 0; i--) {
    const d = new Date(now)
    d.setDate(now.getDate() - i)
    const key = d.toISOString().slice(0, 10)
    const label =
      numDays <= 7
        ? d.toLocaleDateString(undefined, { weekday: 'short' })
        : d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
    const count = records.filter((r) => (r.createdAt || '').slice(0, 10) === key).length
    days.push({ key, label, count })
  }
  return days
}

export default function DashboardPage() {
  const navigate = useNavigate()
  const { recentRecords, activeRecord, selectRecentAnalysis } = useAnalysis()
  const { user } = useAuth()
  const firstName = user?.full_name?.trim().split(/\s+/)[0]
  const [daysWindow, setDaysWindow] = useState(7)
  const [hoveredIdx, setHoveredIdx] = useState(null)

  useEffect(() => {
    checkHealth().catch(() => {})
  }, [])

  const totals = useMemo(() => {
    const source =
      recentRecords.length > 0 ? recentRecords : activeRecord ? [activeRecord] : []
    return source.reduce(
      (acc, rec) => {
        acc.confirmed += rec.analysis?.confirmed_requirements?.length || 0
        acc.unclear += rec.analysis?.unclear_requirements?.length || 0
        acc.missing += rec.analysis?.missing_requirements?.length || 0
        return acc
      },
      { confirmed: 0, unclear: 0, missing: 0 }
    )
  }, [recentRecords, activeRecord])

  const activitySeries = useMemo(
    () => buildDaysSeries(recentRecords, daysWindow),
    [recentRecords, daysWindow]
  )
  const maxActivity = Math.max(1, ...activitySeries.map((d) => d.count))

  const handleOpenRecent = (record) => {
    selectRecentAnalysis(record)
    navigate('/results')
  }

  const totalAll = totals.confirmed + totals.unclear + totals.missing
  const pct = (n) => (totalAll > 0 ? Math.round((n / totalAll) * 100) : 0)

  return (
    <div className="mx-auto max-w-7xl space-y-4 pb-5">
      {/* Premium Welcome Hero */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#24104f] via-[#4c1d95] to-[#6d28d9] px-6 py-5 text-white shadow-elevated sm:px-8 sm:py-5">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -left-16 -top-16 h-56 w-56 rounded-full bg-purple-400/20 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-20 right-10 h-64 w-64 rounded-full bg-indigo-400/20 blur-3xl"
        />

        <div className="relative z-10 grid items-center gap-4 lg:grid-cols-12">
          <div className="space-y-2.5 lg:col-span-7">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-white/20 bg-white/10 px-3 py-0.5 text-[11px] font-semibold text-purple-100 backdrop-blur-xs">
              <Sparkles className="h-3 w-3 text-amber-300" />
              AI Requirement Intelligence
            </span>
            <h1 className="text-xl font-bold tracking-tight text-white sm:text-2xl">
              {firstName ? `Welcome back, ${firstName}!` : 'Welcome back!'}
            </h1>
            <p className="max-w-xl text-xs leading-relaxed text-purple-100/90 sm:text-sm">
              Transform informal client messages into evidence-verified project briefs,
              confirmed deliverables, and prioritised clarification questions.
            </p>
            <div className="flex flex-wrap items-center gap-2.5 pt-0.5">
              <Link
                to="/analyze"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-xs font-semibold text-brand-700 shadow-md transition-all hover:bg-purple-50 hover:shadow-lg sm:text-sm"
              >
                <Play className="h-3.5 w-3.5 fill-current" />
                Start New Analysis
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/analyses"
                className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-3.5 py-2 text-xs font-medium text-white backdrop-blur-xs transition-colors hover:bg-white/20 sm:text-sm"
              >
                <History className="h-4 w-4" />
                View History
              </Link>
            </div>
          </div>

          <div className="hidden justify-end lg:col-span-5 lg:flex">
            <HeroPlanningIllustration />
          </div>
        </div>
      </section>

      {/* 4 Stat Cards */}
      <div className="grid gap-3.5 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          variant="confirmed"
          icon={CheckCircle2}
          value={totals.confirmed}
          label="Confirmed Requirements"
          badgeText={totalAll > 0 ? `${pct(totals.confirmed)}% of extracted` : 'No analyses yet'}
        />
        <StatCard
          variant="unclear"
          icon={AlertCircle}
          value={totals.unclear}
          label="Unclear Requirements"
          badgeText={totalAll > 0 ? `${pct(totals.unclear)}% need clarity` : 'No analyses yet'}
        />
        <StatCard
          variant="missing"
          icon={XCircle}
          value={totals.missing}
          label="Missing Requirements"
          badgeText={totalAll > 0 ? `${pct(totals.missing)}% context gaps` : 'No analyses yet'}
        />
        <StatCard
          variant="neutral"
          icon={History}
          value={recentRecords.length}
          label="Previous Analyses"
          badgeText="View History →"
          onClick={() => navigate('/analyses')}
        />
      </div>

      {/* Analysis Activity + Quick Actions */}
      <div className="grid items-stretch gap-4 lg:grid-cols-12">
        <div className="card flex min-w-0 flex-col justify-between p-5 lg:col-span-7">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                <BarChart3 className="h-4 w-4" />
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  Analysis Activity
                </h2>
                <p className="text-[11px] text-slate-500">
                  Daily requirement analyses run in this workspace
                </p>
              </div>
            </div>
            <select
              aria-label="Activity timeframe"
              value={daysWindow}
              onChange={(e) => {
                setDaysWindow(Number(e.target.value))
                setHoveredIdx(null)
              }}
              className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 focus:border-brand-400 focus:outline-none"
            >
              <option value={7}>Last 7 Days</option>
              <option value={14}>Last 14 Days</option>
            </select>
          </div>

          {recentRecords.length === 0 ? (
            <div className="flex flex-1 flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-slate-50/60 px-4 py-5 text-center">
              <EmptyHistoryIllustration className="mx-auto h-16 w-24" />
              <p className="mt-1.5 text-sm font-semibold text-slate-800">
                No analysis activity yet
              </p>
              <p className="mt-0.5 max-w-xs text-xs text-slate-500">
                Run your first requirement analysis to populate daily activity metrics.
              </p>
              <Link to="/analyze" className="btn-primary mt-3 py-1.5 text-xs">
                Create First Analysis
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          ) : (
            <div className="relative pt-1">
              <svg
                viewBox="0 0 560 185"
                className="h-44 w-full overflow-visible"
                role="img"
                aria-label="Analyses completed over selected period"
              >
                <defs>
                  <linearGradient id="activityArea" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#7c3aed" stopOpacity="0.28" />
                    <stop offset="100%" stopColor="#7c3aed" stopOpacity="0.0" />
                  </linearGradient>
                </defs>
                {(() => {
                  const yMax = Math.max(3, maxActivity)
                  return [0, 1, 2, 3].map((step) => {
                    const y = 145 - (step / 3) * 112
                    const tickVal = Math.round((step / 3) * yMax)
                    return (
                      <g key={step}>
                        <text
                          x="18"
                          y={y + 4}
                          textAnchor="end"
                          className="fill-slate-400 text-[10px]"
                        >
                          {tickVal}
                        </text>
                        <line
                          x1="28"
                          y1={y}
                          x2="540"
                          y2={y}
                          stroke="#e2e8f0"
                          strokeDasharray="3 3"
                        />
                      </g>
                    )
                  })
                })()}
                {(() => {
                  const yMax = Math.max(3, maxActivity)
                  const stepX =
                    activitySeries.length > 1
                      ? 496 / (activitySeries.length - 1)
                      : 0
                  const pts = activitySeries.map((d, idx) => {
                    const x = 44 + idx * stepX
                    const y = 145 - (d.count / yMax) * 112
                    return { ...d, x, y, idx }
                  })
                  const linePath = pts
                    .map((p, idx) => `${idx === 0 ? 'M' : 'L'} ${p.x} ${p.y}`)
                    .join(' ')
                  const areaPath = `${linePath} L ${pts[pts.length - 1].x} 145 L ${pts[0].x} 145 Z`
                  const defaultHighlight = pts.reduce(
                    (best, cur) => (cur.count >= best.count ? cur : best),
                    pts[pts.length - 1]
                  )
                  const activePt =
                    hoveredIdx !== null ? pts[hoveredIdx] : defaultHighlight

                  return (
                    <>
                      <path d={areaPath} fill="url(#activityArea)" />
                      <path
                        d={linePath}
                        fill="none"
                        stroke="#6d28d9"
                        strokeWidth="2.6"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                      <line
                        x1={activePt.x}
                        y1={activePt.y}
                        x2={activePt.x}
                        y2="145"
                        stroke="#7c3aed"
                        strokeDasharray="3 3"
                        strokeOpacity="0.6"
                      />
                      {pts.map((p) => {
                        const showLabel =
                          daysWindow <= 7 || p.idx % 2 === 0 || p.idx === pts.length - 1
                        const isActive = p.idx === activePt.idx
                        return (
                          <g
                            key={p.key}
                            className="cursor-pointer"
                            onMouseEnter={() => setHoveredIdx(p.idx)}
                            onMouseLeave={() => setHoveredIdx(null)}
                          >
                            <circle cx={p.x} cy={p.y} r="14" fill="transparent" />
                            <circle
                              cx={p.x}
                              cy={p.y}
                              r={isActive ? '5.5' : '4'}
                              fill={isActive ? '#6d28d9' : '#ffffff'}
                              stroke="#6d28d9"
                              strokeWidth="2.5"
                            />
                            {showLabel && (
                              <text
                                x={p.x}
                                y="166"
                                textAnchor="middle"
                                className="fill-slate-500 text-[10px]"
                              >
                                {p.label}
                              </text>
                            )}
                          </g>
                        )
                      })}
                      <g
                        transform={`translate(${Math.min(495, Math.max(65, activePt.x))}, ${Math.max(12, activePt.y - 30)})`}
                      >
                        <rect
                          x="-44"
                          y="0"
                          width="88"
                          height="22"
                          rx="6"
                          fill="#4c1d95"
                        />
                        <text
                          x="0"
                          y="14"
                          textAnchor="middle"
                          className="fill-white text-[10px] font-semibold"
                        >
                          {activePt.label}: {activePt.count}
                        </text>
                      </g>
                    </>
                  )
                })()}
              </svg>
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="card flex flex-col p-5 lg:col-span-5">
          <div className="mb-3 flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
              <Zap className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Quick Actions</h2>
              <p className="text-[11px] text-slate-500">
                Jump directly into your active brief workflow
              </p>
            </div>
          </div>

          <div className="grid flex-1 gap-3 sm:grid-cols-2">
            <Link
              to="/analyze"
              className="group flex h-full items-center justify-between rounded-xl border border-purple-200/80 bg-[#f5f3ff] p-3.5 transition-all duration-200 hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-sm motion-reduce:transition-none"
            >
              <div className="flex items-center gap-2.5">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-brand-600 text-white shadow-xs">
                  <FilePlus2 className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-slate-900 sm:text-sm">New Analysis</p>
                  <p className="text-[11px] text-slate-500">Analyse a request</p>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 shrink-0 text-brand-600 transition-transform group-hover:translate-x-0.5" />
            </Link>

            <Link
              to="/brief"
              className="group flex h-full items-center justify-between rounded-xl border border-blue-200/80 bg-[#eff6ff] p-3.5 transition-all duration-200 hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-sm motion-reduce:transition-none"
            >
              <div className="flex items-center gap-2.5">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-blue-600 text-white shadow-xs">
                  <FileText className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-slate-900 sm:text-sm">View Brief</p>
                  <p className="text-[11px] text-slate-500">See project details</p>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 shrink-0 text-blue-600 transition-transform group-hover:translate-x-0.5" />
            </Link>

            <Link
              to="/deliverables"
              className="group flex h-full items-center justify-between rounded-xl border border-emerald-200/80 bg-[#eefbf3] p-3.5 transition-all duration-200 hover:-translate-y-0.5 hover:border-emerald-300 hover:shadow-sm motion-reduce:transition-none"
            >
              <div className="flex items-center gap-2.5">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-600 text-white shadow-xs">
                  <CheckSquare className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-slate-900 sm:text-sm">Deliverables</p>
                  <p className="text-[11px] text-slate-500">Track checklist</p>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 shrink-0 text-emerald-600 transition-transform group-hover:translate-x-0.5" />
            </Link>

            <Link
              to="/questions"
              className="group flex h-full items-center justify-between rounded-xl border border-amber-200/80 bg-[#fff8ec] p-3.5 transition-all duration-200 hover:-translate-y-0.5 hover:border-amber-300 hover:shadow-sm motion-reduce:transition-none"
            >
              <div className="flex items-center gap-2.5">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-amber-500 text-white shadow-xs">
                  <HelpCircle className="h-4 w-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-slate-900 sm:text-sm">Questions</p>
                  <p className="text-[11px] text-slate-500">Resolve ambiguities</p>
                </div>
              </div>
              <ArrowRight className="h-4 w-4 shrink-0 text-amber-600 transition-transform group-hover:translate-x-0.5" />
            </Link>
          </div>
        </div>
      </div>

      {/* Recent Analyses + Promo Card */}
      <div className="grid items-start gap-5 lg:grid-cols-12">
        <div className="card min-w-0 p-5 lg:col-span-8">
          <div className="mb-3.5 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                <History className="h-4 w-4" />
              </div>
              <h2 className="text-base font-bold text-slate-900">
                Recent Analyses
              </h2>
            </div>
            <Link
              to="/analyses"
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700"
            >
              View All <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {recentRecords.length === 0 ? (
            <div className="flex flex-col items-center justify-between gap-4 rounded-2xl border border-dashed border-slate-200 bg-slate-50/70 p-4 sm:flex-row sm:text-left">
              <div className="flex flex-col items-center gap-3 sm:flex-row">
                <EmptyHistoryIllustration className="h-16 w-24 shrink-0" />
                <div className="text-center sm:text-left">
                  <p className="text-sm font-semibold text-slate-800">
                    No analyses stored yet
                  </p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Create your first analysis or try a sample request below.
                  </p>
                  <div className="mt-2.5 flex flex-wrap justify-center gap-1.5 sm:justify-start">
                    {SAMPLE_REQUESTS.map((sample) => (
                      <button
                        key={sample.id}
                        type="button"
                        onClick={() =>
                          navigate('/analyze', { state: { prefillText: sample.text } })
                        }
                        className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 transition-colors hover:border-brand-300 hover:text-brand-700"
                      >
                        {sample.title}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
              <Link
                to="/analyze"
                className="btn-primary shrink-0 py-1.5 text-xs"
              >
                Create First Analysis
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[540px] text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-100 text-xs font-semibold text-slate-500">
                    <th className="pb-2.5">Project</th>
                    <th className="pb-2.5">Date &amp; Time</th>
                    <th className="pb-2.5">Breakdown</th>
                    <th className="pb-2.5">Status</th>
                    <th className="pb-2.5 text-right">View</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {recentRecords.slice(0, 5).map((rec) => (
                    <tr
                      key={rec.id}
                      className="transition-colors hover:bg-slate-50/80"
                    >
                      <td className="py-3 pr-3 font-semibold text-slate-900">
                        {rec.analysis.project_title}
                      </td>
                      <td className="py-3 text-xs text-slate-500">
                        {new Date(rec.createdAt).toLocaleString()}
                      </td>
                      <td className="py-3">
                        <div className="flex items-center gap-1.5 text-[11px] font-semibold">
                          <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-emerald-700">
                            {rec.analysis.confirmed_requirements.length} Conf
                          </span>
                          <span className="rounded-md bg-amber-50 px-2 py-0.5 text-amber-700">
                            {rec.analysis.unclear_requirements.length} Uncl
                          </span>
                          <span className="rounded-md bg-rose-50 px-2 py-0.5 text-rose-700">
                            {rec.analysis.missing_requirements.length} Miss
                          </span>
                        </div>
                      </td>
                      <td className="py-3">
                        <span className="inline-flex rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                          Complete
                        </span>
                      </td>
                      <td className="py-3 text-right">
                        <button
                          type="button"
                          onClick={() => handleOpenRecent(rec)}
                          className="inline-flex h-8 w-8 items-center justify-center rounded-xl border border-slate-200 text-brand-600 transition-colors hover:border-brand-300 hover:bg-brand-50"
                          aria-label={`View ${rec.analysis.project_title}`}
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Promo Card */}
        <div className="promo-card-bg relative flex flex-col justify-between overflow-hidden rounded-2xl p-5 text-white shadow-md lg:col-span-4">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -right-10 -top-10 h-32 w-32 rounded-full bg-white/10 blur-xl"
          />
          <div className="relative z-10 flex items-start justify-between gap-3">
            <div>
              <div className="mb-2.5 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-white/15 ring-1 ring-white/20">
                <Trophy className="h-4 w-4 text-amber-300" />
              </div>
              <h2 className="text-base font-bold">Build Better Projects</h2>
              <p className="mt-1.5 text-xs leading-relaxed text-purple-100">
                Never turn unverified assumptions into scope commitments. BriefReady
                validates every quote against the client&apos;s exact words.
              </p>
            </div>
            <PromoShieldIllustration />
          </div>
          <div className="relative z-10 mt-4">
            <button
              type="button"
              onClick={() =>
                navigate('/analyze', {
                  state: { prefillText: SAMPLE_REQUESTS[0].text },
                })
              }
              className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-xs font-semibold text-brand-700 shadow-sm transition-colors hover:bg-purple-50"
            >
              Try Sample Request
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
