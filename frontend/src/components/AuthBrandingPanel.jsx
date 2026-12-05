import { Link } from 'react-router-dom'
import {
  AlertCircle,
  CheckCircle2,
  FileCheck2,
  HelpCircle,
  Quote,
  ShieldCheck,
  XCircle,
} from 'lucide-react'

export default function AuthBrandingPanel() {
  return (
    <div className="sidebar-bg relative hidden flex-col justify-between overflow-hidden p-8 text-white lg:col-span-5 lg:flex lg:p-10">
      {/* Subtle violet glow accents */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -right-16 -top-16 h-64 w-64 rounded-full bg-purple-600/25 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-20 -left-16 h-72 w-72 rounded-full bg-indigo-500/20 blur-3xl"
      />

      {/* Brand header */}
      <div className="relative z-10">
        <Link to="/login" className="inline-flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#8b5cf6] to-[#6d28d9] text-white shadow-lg">
            <FileCheck2 className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xl font-bold leading-none tracking-tight text-white">
              Brief<span className="text-[#a78bfa]">Ready</span>
            </p>
            <p className="mt-1 text-xs text-slate-300">
              Turn Client Ideas into Clear Plans
            </p>
          </div>
        </Link>

        <div className="mt-10 space-y-3">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-purple-400/30 bg-purple-500/15 px-3 py-1 text-xs font-medium text-purple-200">
            <ShieldCheck className="h-3.5 w-3.5 text-[#a78bfa]" />
            Traceable AI Requirement Analysis
          </span>
          <h2 className="text-2xl font-bold leading-snug text-white">
            Transform unclear client requests into structured, actionable project
            briefs.
          </h2>
          <p className="text-sm leading-relaxed text-slate-300">
            Separate confirmed commitments from vague language and missing context
            before you estimate or write a single line of code.
          </p>
        </div>

        {/* Visual Mini Preview Card */}
        <div className="mt-8 rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-sm">
          <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-purple-200">
            <Quote className="h-3.5 w-3.5 text-[#a78bfa]" />
            Evidence-Verified Output
          </p>
          <div className="mt-3 space-y-2.5 text-xs">
            <div className="flex items-center justify-between rounded-xl bg-emerald-500/15 px-3 py-2 text-emerald-200">
              <span className="flex items-center gap-2 font-medium">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Stripe pickup checkout
              </span>
              <span className="rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-semibold">
                Confirmed
              </span>
            </div>
            <div className="flex items-center justify-between rounded-xl bg-amber-500/15 px-3 py-2 text-amber-200">
              <span className="flex items-center gap-2 font-medium">
                <AlertCircle className="h-4 w-4 text-amber-400" />
                &ldquo;Look modern and be fast&rdquo;
              </span>
              <span className="rounded-full bg-amber-500/20 px-2 py-0.5 text-[10px] font-semibold">
                Unclear
              </span>
            </div>
            <div className="flex items-center justify-between rounded-xl bg-rose-500/15 px-3 py-2 text-rose-200">
              <span className="flex items-center gap-2 font-medium">
                <XCircle className="h-4 w-4 text-rose-400" />
                Admin order workflow
              </span>
              <span className="rounded-full bg-rose-500/20 px-2 py-0.5 text-[10px] font-semibold">
                Missing
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Footer highlights */}
      <div className="relative z-10 mt-8 space-y-2 border-t border-white/10 pt-5 text-xs text-slate-300">
        <p className="flex items-center gap-2">
          <CheckCircle2 className="h-3.5 w-3.5 text-[#a78bfa]" />
          Verbatim quote verification on every requirement
        </p>
        <p className="flex items-center gap-2">
          <HelpCircle className="h-3.5 w-3.5 text-[#a78bfa]" />
          Prioritised client clarification questions &amp; deliverables checklist
        </p>
      </div>
    </div>
  )
}
