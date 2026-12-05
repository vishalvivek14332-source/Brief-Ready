import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Eye,
  Headphones,
  HelpCircle,
  Lightbulb,
} from 'lucide-react'
import EmptyState from '../components/EmptyState'
import PageBanner from '../components/PageBanner'
import StatCard from '../components/StatCard'
import StatusBadge from '../components/StatusBadge'
import { useAnalysis } from '../hooks/useAnalysis'

export default function ClarificationQuestionsPage() {
  const { activeRecord, updateQuestionState } = useAnalysis()
  const [statusFilter, setStatusFilter] = useState('all')
  const [priorityFilter, setPriorityFilter] = useState('all')
  const [editingIndex, setEditingIndex] = useState(null)
  const [answerDraft, setAnswerDraft] = useState('')
  const [viewingIndex, setViewingIndex] = useState(null)
  const [copied, setCopied] = useState(false)

  if (!activeRecord) {
    return (
      <div className="mx-auto max-w-7xl">
        <EmptyState
          title="Clarification Questions"
          description="No active analysis is selected. Run a new analysis to generate prioritised clarification questions for your client."
        />
      </div>
    )
  }

  const questions = activeRecord.analysis.clarification_questions || []
  const questionStates = activeRecord.questionStates || {}

  const answeredCount = questions.filter(
    (_, idx) => questionStates[idx]?.status === 'answered'
  ).length
  const pendingCount = questions.length - answeredCount

  const filtered = questions
    .map((q, idx) => ({
      ...q,
      idx,
      state: questionStates[idx] || { status: 'pending', answerText: '' },
    }))
    .filter((item) => {
      if (statusFilter !== 'all' && item.state.status !== statusFilter) return false
      if (priorityFilter !== 'all' && item.priority !== priorityFilter) return false
      return true
    })

  const handleCopyQuestions = async () => {
    const text = filtered
      .map(
        (q, i) =>
          `${i + 1}. [${q.priority.toUpperCase()}] ${q.question}\n   Why: ${q.reason}`
      )
      .join('\n\n')
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      // Ignore clipboard errors
    }
  }

  const openMarkAnswered = (item) => {
    setEditingIndex(item.idx)
    setAnswerDraft(item.state.answerText || '')
    setViewingIndex(null)
  }

  const saveAnswer = (idx) => {
    updateQuestionState(idx, 'answered', answerDraft.trim() || 'Marked as answered')
    setEditingIndex(null)
    setAnswerDraft('')
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageBanner
        icon={HelpCircle}
        title="Clarification Questions"
        subtitle="Ask for more details on unclear or missing information from the client."
      />

      {/* 3 Stat Cards */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          variant="purple"
          icon={HelpCircle}
          value={questions.length}
          label="Total Questions"
          onClick={() => setStatusFilter('all')}
        />
        <StatCard
          variant="neutral"
          icon={CheckCircle2}
          value={answeredCount}
          label="Answered"
          onClick={() => setStatusFilter('answered')}
        />
        <StatCard
          variant="unclear"
          icon={Clock}
          value={pendingCount}
          label="Pending"
          onClick={() => setStatusFilter('pending')}
        />
      </div>

      {/* Filters + Copy */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {[
            { id: 'all', label: `All Questions (${questions.length})` },
            { id: 'pending', label: `Pending (${pendingCount})` },
            { id: 'answered', label: `Answered (${answeredCount})` },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setStatusFilter(tab.id)}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
                statusFilter === tab.id
                  ? 'bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] text-white shadow-sm'
                  : 'border border-slate-200 bg-white text-slate-700 hover:border-brand-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex gap-1 rounded-xl border border-slate-200 bg-white p-1">
            {['all', 'high', 'medium', 'low'].map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPriorityFilter(p)}
                className={`rounded-lg px-2.5 py-1 text-xs font-medium capitalize ${
                  priorityFilter === p
                    ? 'bg-brand-50 text-brand-700'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {p === 'all' ? 'All Priorities' : p}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={handleCopyQuestions}
            disabled={filtered.length === 0}
            className="btn-secondary py-2 text-xs"
          >
            {copied ? (
              <Check className="h-3.5 w-3.5 text-emerald-600" />
            ) : (
              <Copy className="h-3.5 w-3.5" />
            )}
            {copied ? 'Copied List' : 'Copy Questions'}
          </button>
        </div>
      </div>

      {/* Main Questions + Insights */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-8">
          {filtered.length === 0 ? (
            <div className="card p-6 text-center text-sm text-slate-600">
              No clarification questions match the selected filters.
            </div>
          ) : (
            filtered.map((q) => {
              const isAnswered = q.state.status === 'answered'
              return (
                <div key={q.idx} className="card p-5">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                    <div className="flex items-start gap-3">
                      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-100 text-xs font-bold text-brand-700">
                        {q.idx + 1}
                      </span>
                      <div>
                        <h3 className="text-sm font-bold text-slate-900 sm:text-base">
                          {q.question}
                        </h3>
                        <p className="mt-1 text-xs leading-relaxed text-slate-600">
                          {q.reason}
                        </p>
                        <div className="mt-2.5 flex flex-wrap items-center gap-2">
                          <StatusBadge variant={q.priority}>
                            {q.priority} priority
                          </StatusBadge>
                          <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-[11px] font-medium text-brand-700">
                            {q.related_requirement}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="flex shrink-0 items-center gap-2 pl-10 sm:pl-0">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold ${
                          isAnswered
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-amber-50 text-amber-700'
                        }`}
                      >
                        {isAnswered ? (
                          <CheckCircle2 className="h-3.5 w-3.5" />
                        ) : (
                          <Clock className="h-3.5 w-3.5" />
                        )}
                        {isAnswered ? 'Answered' : 'Pending'}
                      </span>

                      {isAnswered ? (
                        <button
                          type="button"
                          onClick={() =>
                            setViewingIndex(viewingIndex === q.idx ? null : q.idx)
                          }
                          className="btn-secondary py-1.5 text-xs"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          View Answer
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={() => openMarkAnswered(q)}
                          className="btn-secondary py-1.5 text-xs"
                        >
                          <Check className="h-3.5 w-3.5" />
                          Mark as Answered
                        </button>
                      )}
                    </div>
                  </div>

                  {editingIndex === q.idx && (
                    <div className="mt-4 space-y-2 border-t border-slate-100 pt-3">
                      <textarea
                        rows={2}
                        value={answerDraft}
                        onChange={(e) => setAnswerDraft(e.target.value)}
                        placeholder="Record the client's answer or decision..."
                        className="w-full rounded-xl border border-slate-200 p-2.5 text-xs text-slate-800 focus:border-brand-500 focus:outline-none"
                      />
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => setEditingIndex(null)}
                          className="btn-secondary py-1 text-xs"
                        >
                          Cancel
                        </button>
                        <button
                          type="button"
                          onClick={() => saveAnswer(q.idx)}
                          className="btn-primary py-1 text-xs"
                        >
                          Save Answer
                        </button>
                      </div>
                    </div>
                  )}

                  {viewingIndex === q.idx && isAnswered && (
                    <div className="mt-4 flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-900">
                      <div>
                        <p className="font-semibold">Recorded Answer:</p>
                        <p className="mt-0.5">{q.state.answerText}</p>
                      </div>
                      <button
                        type="button"
                        onClick={() => updateQuestionState(q.idx, 'pending', '')}
                        className="shrink-0 text-xs font-semibold text-emerald-700 hover:underline"
                      >
                        Reopen
                      </button>
                    </div>
                  )}
                </div>
              )
            })
          )}
        </div>

        <div className="space-y-5 lg:col-span-4">
          <div className="card border-purple-200/70 bg-gradient-to-br from-white to-[#f5f3ff] p-5">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Lightbulb className="h-4 w-4 text-brand-600" />
              Key Insights
            </h2>
            <ul className="mt-3 space-y-2.5 text-xs text-slate-700">
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                <span>
                  {pendingCount} questions are still pending (
                  {questions.length > 0
                    ? Math.round((pendingCount / questions.length) * 100)
                    : 0}
                  % of total).
                </span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                <span>
                  Prioritise high-priority questions first to unblock estimation and
                  architecture.
                </span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
                <span>
                  Answering these will help turn unclear details into confirmed
                  deliverables.
                </span>
              </li>
            </ul>
          </div>

          <div className="promo-card-bg rounded-2xl p-5 text-white shadow-md">
            <div className="mb-2 inline-flex h-9 w-9 items-center justify-center rounded-xl bg-white/15">
              <Headphones className="h-5 w-5 text-white" />
            </div>
            <h3 className="text-base font-bold">Need more help?</h3>
            <p className="mt-1 text-xs text-purple-100">
              View the full analysis for more details and evidence context.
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
