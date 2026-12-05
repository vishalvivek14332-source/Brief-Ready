import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  CheckSquare,
  FileText,
  HelpCircle,
  Quote,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import PageBanner from '../components/PageBanner'

const HOW_IT_WORKS = [
  {
    step: '01',
    title: 'Paste the Client Request',
    description:
      'Drop in any informal email, chat message, or upload a .txt/.md brief—no formatting required.',
  },
  {
    step: '02',
    title: 'Traceable AI Analysis',
    description:
      'Gemini extracts confirmed, unclear, and missing requirements while deterministic Python validation verifies every source quote.',
  },
  {
    step: '03',
    title: 'Review Brief & Clarify',
    description:
      'Edit the structured brief, track confirmed deliverables, and send prioritised clarification questions before quoting.',
  },
]

const FEATURES = [
  {
    icon: Quote,
    title: 'Exact Phrase Evidence',
    description:
      'Every confirmed and unclear requirement is linked to verbatim evidence from the client’s original message.',
  },
  {
    icon: AlertTriangle,
    title: 'Vague-Language Warnings',
    description:
      'Automatically flags subjective terms like "simple", "fast", "modern", or "secure" that cause scope creep.',
  },
  {
    icon: CheckCircle2,
    title: 'Confirmed vs. Missing Split',
    description:
      'Keeps assumptions out of scope. Missing budget, deadlines, or user details are separated from confirmed commitments.',
  },
  {
    icon: FileText,
    title: 'Editable Project Brief',
    description:
      'Generates a clean, editable brief where unresolved items are explicitly marked "To be confirmed".',
  },
  {
    icon: CheckSquare,
    title: 'Evidence-Only Deliverables',
    description:
      'Interactive deliverables checklist built strictly from confirmed requirements—never invented features.',
  },
  {
    icon: HelpCircle,
    title: 'Prioritised Questions',
    description:
      'Actionable High, Medium, and Low priority questions ready to copy and send back to your client.',
  },
]

export default function LandingPage() {
  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageBanner
        icon={ShieldCheck}
        title="Transform unclear client requests into structured, actionable project briefs."
        subtitle="BriefReady helps freelancers, student developers, and small teams validate informal client messages with zero silent assumptions."
        action={
          <div className="flex flex-wrap gap-3">
            <Link to="/analyze" className="btn-primary">
              <Sparkles className="h-4 w-4" />
              Start New Analysis
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/dashboard" className="btn-secondary">
              Open Dashboard
            </Link>
          </div>
        }
      />

      <div className="grid gap-5 md:grid-cols-3">
        {HOW_IT_WORKS.map((item) => (
          <div key={item.step} className="card p-6">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-brand-100 text-xs font-bold text-brand-700">
              {item.step}
            </span>
            <h2 className="mt-4 text-base font-bold text-slate-900">{item.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              {item.description}
            </p>
          </div>
        ))}
      </div>

      <div className="card p-6">
        <h2 className="text-lg font-bold text-slate-900">
          Built for Responsible, Evidence-Backed Scoping
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Every output is validated against the original client text before you see it.
        </p>

        <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, description }) => (
            <div
              key={title}
              className="rounded-2xl border border-slate-200/80 bg-[#f8f7ff] p-5 transition-colors hover:border-brand-200 hover:bg-white"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-100 text-brand-700">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-3 text-sm font-bold text-slate-900">{title}</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                {description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
