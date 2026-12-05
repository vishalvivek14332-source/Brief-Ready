import { BannerArtwork } from './Illustrations'

export default function PageBanner({
  icon: Icon,
  title,
  subtitle,
  action,
  rightBadge,
}) {
  return (
    <section className="banner-gradient relative overflow-hidden rounded-2xl border border-purple-200/70 px-6 py-5 shadow-sm">
      <svg
        aria-hidden="true"
        viewBox="0 0 800 180"
        preserveAspectRatio="none"
        className="pointer-events-none absolute inset-0 h-full w-full opacity-35"
      >
        <path
          d="M420 180 C500 90, 620 130, 800 20 L800 180 Z"
          fill="#8b5cf6"
          fillOpacity="0.35"
        />
        <path
          d="M520 180 C600 110, 700 140, 800 60 L800 180 Z"
          fill="#6d28d9"
          fillOpacity="0.25"
        />
      </svg>

      <div className="relative z-10 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          {Icon && (
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-[#7c3aed] to-[#5b21b6] text-white shadow-md shadow-purple-700/25 ring-1 ring-white/25">
              <Icon className="h-6 w-6" />
            </div>
          )}
          <div>
            <h1 className="text-xl font-bold tracking-tight text-slate-900 sm:text-2xl">
              {title}
            </h1>
            {subtitle && (
              <p className="mt-1 text-sm text-slate-700">{subtitle}</p>
            )}
            {action && <div className="mt-3.5">{action}</div>}
          </div>
        </div>

        {rightBadge && <div className="shrink-0">{rightBadge}</div>}
      </div>

      {!rightBadge && (
        <div className="pointer-events-none absolute right-5 top-1/2 hidden -translate-y-1/2 md:block">
          <BannerArtwork />
        </div>
      )}
    </section>
  )
}
