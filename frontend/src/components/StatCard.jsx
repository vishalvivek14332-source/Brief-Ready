const VARIANTS = {
  confirmed: {
    wrap: 'border-emerald-200/80 bg-gradient-to-br from-white to-[#eefbf3]',
    accentBar: 'bg-emerald-500',
    iconBg: 'bg-emerald-500 text-white shadow-emerald-500/25',
    pill: 'bg-emerald-100 text-emerald-700',
    stroke: '#10b981',
  },
  unclear: {
    wrap: 'border-amber-200/80 bg-gradient-to-br from-white to-[#fff8ec]',
    accentBar: 'bg-amber-500',
    iconBg: 'bg-amber-500 text-white shadow-amber-500/25',
    pill: 'bg-amber-100 text-amber-800',
    stroke: '#f59e0b',
  },
  missing: {
    wrap: 'border-rose-200/80 bg-gradient-to-br from-white to-[#fff1f2]',
    accentBar: 'bg-rose-500',
    iconBg: 'bg-rose-500 text-white shadow-rose-500/25',
    pill: 'bg-rose-100 text-rose-700',
    stroke: '#ef4444',
  },
  neutral: {
    wrap: 'border-blue-200/80 bg-gradient-to-br from-white to-[#eff6ff]',
    accentBar: 'bg-blue-500',
    iconBg: 'bg-blue-500 text-white shadow-blue-500/25',
    pill: 'bg-blue-100 text-blue-700',
    stroke: '#3b82f6',
  },
  purple: {
    wrap: 'border-purple-200/80 bg-gradient-to-br from-white to-[#f5f3ff]',
    accentBar: 'bg-brand-600',
    iconBg: 'bg-brand-600 text-white shadow-purple-600/25',
    pill: 'bg-brand-100 text-brand-700',
    stroke: '#7c3aed',
  },
}

export default function StatCard({
  variant = 'neutral',
  icon: Icon,
  value,
  label,
  badgeText,
  onClick,
}) {
  const styles = VARIANTS[variant] || VARIANTS.neutral
  const Wrapper = onClick ? 'button' : 'div'

  return (
    <Wrapper
      type={onClick ? 'button' : undefined}
      onClick={onClick}
      className={`group relative flex w-full items-center justify-between overflow-hidden rounded-2xl border px-4 py-3.5 text-left shadow-card transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md motion-reduce:transition-none motion-reduce:hover:translate-y-0 ${styles.wrap}`}
    >
      <span
        aria-hidden="true"
        className={`absolute inset-x-0 top-0 h-1 ${styles.accentBar}`}
      />
      <div className="flex items-center gap-3.5 pt-0.5">
        {Icon && (
          <div
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl shadow-md ${styles.iconBg}`}
          >
            <Icon className="h-5 w-5" />
          </div>
        )}
        <div>
          <p className="text-xl font-bold leading-none tracking-tight tabular-nums text-slate-900">
            {value}
          </p>
          <p className="mt-1 text-xs font-medium text-slate-600">{label}</p>
          {badgeText && (
            <span
              className={`mt-1 inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-semibold ${styles.pill}`}
            >
              {badgeText}
            </span>
          )}
        </div>
      </div>

      <svg
        width="56"
        height="30"
        viewBox="0 0 56 30"
        fill="none"
        className="hidden shrink-0 overflow-visible opacity-90 transition-opacity group-hover:opacity-100 sm:block"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id={`sparkGrad-${variant}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={styles.stroke} stopOpacity="0.3" />
            <stop offset="100%" stopColor={styles.stroke} stopOpacity="0" />
          </linearGradient>
        </defs>
        <path
          d="M2 23 C12 15, 20 19, 28 11 C36 4, 44 12, 54 3 L54 29 L2 29 Z"
          fill={`url(#sparkGrad-${variant})`}
        />
        <path
          d="M2 23 C12 15, 20 19, 28 11 C36 4, 44 12, 54 3"
          stroke={styles.stroke}
          strokeWidth="2.4"
          strokeLinecap="round"
          style={{ filter: `drop-shadow(0 3px 3px ${styles.stroke}55)` }}
        />
      </svg>
    </Wrapper>
  )
}
