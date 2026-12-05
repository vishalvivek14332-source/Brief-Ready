import { Link } from 'react-router-dom'
import { Sparkles } from 'lucide-react'
import { EmptyHistoryIllustration } from './Illustrations'

export default function EmptyState({
  title = 'No active requirement analysis',
  description = 'Paste a client request or load a sample request to generate traceable requirements, a project brief, deliverables, and clarification questions.',
  headingLevel = 'h1',
}) {
  const HeadingTag = headingLevel === 'h2' ? 'h2' : 'h1'

  return (
    <div className="mx-auto max-w-2xl px-4 py-12">
      <div className="card p-8 text-center shadow-elevated">
        <EmptyHistoryIllustration />
        <HeadingTag className="mt-3 text-xl font-bold tracking-tight text-slate-900">
          {title}
        </HeadingTag>
        <p className="mt-2 text-sm leading-relaxed text-slate-600">{description}</p>
        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          <Link to="/analyze" className="btn-primary">
            <Sparkles className="h-4 w-4" />
            Start New Analysis
          </Link>
          <Link to="/dashboard" className="btn-secondary">
            Back to Dashboard
          </Link>
        </div>
      </div>
    </div>
  )
}
