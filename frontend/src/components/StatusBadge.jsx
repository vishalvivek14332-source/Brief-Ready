const STYLES = {
  confirmed: 'border-emerald-200 bg-emerald-50 text-emerald-700',
  unclear: 'border-amber-200 bg-amber-50 text-amber-800',
  missing: 'border-rose-200 bg-rose-50 text-rose-700',
  high: 'border-rose-200 bg-rose-50 text-rose-700',
  medium: 'border-amber-200 bg-amber-50 text-amber-800',
  low: 'border-slate-200 bg-slate-100 text-slate-700',
  neutral: 'border-brand-200 bg-brand-50 text-brand-700',
}

export default function StatusBadge({ variant = 'neutral', children }) {
  const style = STYLES[variant] || STYLES.neutral
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${style}`}
    >
      {children}
    </span>
  )
}
