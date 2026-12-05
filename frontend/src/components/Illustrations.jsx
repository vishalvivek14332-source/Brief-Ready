export function HeroPlanningIllustration() {
  return (
    <svg
      viewBox="0 0 380 220"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="h-auto w-full max-w-[305px] drop-shadow-xl"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="heroCardGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.98" />
          <stop offset="100%" stopColor="#f5f3ff" stopOpacity="0.94" />
        </linearGradient>
        <linearGradient id="heroGlass" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#c4b5fd" stopOpacity="0.35" />
          <stop offset="100%" stopColor="#7c3aed" stopOpacity="0.15" />
        </linearGradient>
      </defs>

      {/* Ambient glow rings */}
      <circle cx="215" cy="110" r="95" fill="url(#heroGlass)" />
      <circle cx="215" cy="110" r="68" stroke="#ddd6fe" strokeOpacity="0.28" strokeDasharray="4 4" />

      {/* Back floating document */}
      <g transform="translate(88, 22) rotate(-7)">
        <rect width="170" height="130" rx="14" fill="#ede9fe" fillOpacity="0.88" />
        <rect x="16" y="18" width="64" height="8" rx="4" fill="#a78bfa" />
        <rect x="16" y="36" width="128" height="6" rx="3" fill="#c4b5fd" />
        <rect x="16" y="50" width="104" height="6" rx="3" fill="#c4b5fd" />
      </g>

      {/* Main structured brief card */}
      <g transform="translate(124, 34)">
        <rect
          width="196"
          height="148"
          rx="16"
          fill="url(#heroCardGrad)"
          stroke="#ddd6fe"
          strokeWidth="1.5"
        />
        {/* Header bar */}
        <rect x="16" y="16" width="28" height="28" rx="8" fill="#7c3aed" />
        <path
          d="M25 30l3.5 3.5L35 26"
          stroke="#ffffff"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <rect x="54" y="20" width="88" height="8" rx="4" fill="#1e1b4b" fillOpacity="0.85" />
        <rect x="54" y="33" width="56" height="5" rx="2.5" fill="#7c3aed" fillOpacity="0.45" />

        {/* Confirmed row */}
        <rect x="16" y="56" width="164" height="22" rx="7" fill="#ecfdf5" />
        <circle cx="29" cy="67" r="5.5" fill="#10b981" />
        <path d="M26.5 67l1.8 1.8 3.2-3.4" stroke="#fff" strokeWidth="1.5" strokeLinecap="round" />
        <rect x="41" y="64" width="76" height="6" rx="3" fill="#065f46" fillOpacity="0.7" />
        <rect x="134" y="62" width="38" height="10" rx="5" fill="#a7f3d0" />

        {/* Unclear row */}
        <rect x="16" y="84" width="164" height="22" rx="7" fill="#fffbeb" />
        <circle cx="29" cy="95" r="5.5" fill="#f59e0b" />
        <rect x="28.2" y="92" width="1.6" height="3.8" rx="0.8" fill="#fff" />
        <circle cx="29" cy="97.8" r="0.9" fill="#fff" />
        <rect x="41" y="92" width="66" height="6" rx="3" fill="#92400e" fillOpacity="0.65" />
        <rect x="134" y="90" width="38" height="10" rx="5" fill="#fde68a" />

        {/* Missing row */}
        <rect x="16" y="112" width="164" height="22" rx="7" fill="#fff1f2" />
        <circle cx="29" cy="123" r="5.5" fill="#ef4444" />
        <path d="M27 121l4 4m0-4l-4 4" stroke="#fff" strokeWidth="1.4" strokeLinecap="round" />
        <rect x="41" y="120" width="82" height="6" rx="3" fill="#9f1239" fillOpacity="0.65" />
        <rect x="134" y="118" width="38" height="10" rx="5" fill="#fecdd3" />
      </g>

      {/* Floating AI verification badge */}
      <g transform="translate(52, 122)">
        <rect
          width="98"
          height="52"
          rx="12"
          fill="#1e1b4b"
          stroke="#8b5cf6"
          strokeWidth="1.5"
        />
        <circle cx="22" cy="26" r="10" fill="#7c3aed" />
        <path
          d="M18 26l2.5 2.5L26 23"
          stroke="#fff"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <rect x="38" y="18" width="46" height="6" rx="3" fill="#e9d5ff" />
        <rect x="38" y="29" width="34" height="5" rx="2.5" fill="#a78bfa" />
      </g>

      {/* Magnifying lens accent */}
      <g transform="translate(292, 134)">
        <circle cx="22" cy="22" r="18" fill="#ede9fe" fillOpacity="0.7" stroke="#4c1d95" strokeWidth="4" />
        <line x1="35" y1="35" x2="50" y2="50" stroke="#4c1d95" strokeWidth="5.5" strokeLinecap="round" />
      </g>

      {/* Sparkle stars */}
      <path d="M70 52l3 8 8 3-8 3-3 8-3-8-8-3 8-3 3-8z" fill="#ddd6fe" />
      <path d="M342 42l2 5 5 2-5 2-2 5-2-5-5-2 5-2 2-5z" fill="#fde68a" />
    </svg>
  )
}

export function EmptyHistoryIllustration({ className = 'mx-auto h-20 w-32' }) {
  return (
    <svg
      viewBox="0 0 180 120"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <circle cx="90" cy="60" r="48" fill="#ede9fe" fillOpacity="0.65" />
      <rect x="44" y="28" width="76" height="62" rx="10" fill="#ffffff" stroke="#cbd5e1" strokeWidth="1.5" />
      <rect x="56" y="42" width="40" height="6" rx="3" fill="#7c3aed" fillOpacity="0.7" />
      <rect x="56" y="55" width="52" height="5" rx="2.5" fill="#cbd5e1" />
      <rect x="56" y="66" width="38" height="5" rx="2.5" fill="#cbd5e1" />
      <circle cx="122" cy="74" r="16" fill="#f5f3ff" stroke="#7c3aed" strokeWidth="3" />
      <line x1="134" y1="86" x2="146" y2="98" stroke="#6d28d9" strokeWidth="4" strokeLinecap="round" />
    </svg>
  )
}

export function BannerArtwork() {
  return (
    <svg
      viewBox="0 0 150 96"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="h-20 w-32 drop-shadow-md"
      aria-hidden="true"
    >
      <g transform="translate(18, 10) rotate(5)">
        <rect width="92" height="72" rx="12" fill="#ffffff" fillOpacity="0.94" stroke="#ddd6fe" />
        <rect x="14" y="16" width="12" height="12" rx="3.5" fill="#7c3aed" />
        <path d="M17.5 22l2 2 3.5-4" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" />
        <rect x="32" y="19" width="44" height="6" rx="3" fill="#c4b5fd" />

        <rect x="14" y="34" width="12" height="12" rx="3.5" fill="#7c3aed" />
        <path d="M17.5 40l2 2 3.5-4" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" />
        <rect x="32" y="37" width="36" height="6" rx="3" fill="#c4b5fd" />

        <rect x="14" y="52" width="12" height="12" rx="3.5" fill="#10b981" />
        <path d="M17.5 58l2 2 3.5-4" stroke="#fff" strokeWidth="1.6" strokeLinecap="round" />
        <rect x="32" y="55" width="40" height="6" rx="3" fill="#a7f3d0" />
      </g>
      <circle cx="110" cy="64" r="15" fill="#ede9fe" fillOpacity="0.7" stroke="#4c1d95" strokeWidth="3.5" />
      <line x1="121" y1="75" x2="134" y2="88" stroke="#4c1d95" strokeWidth="4.5" strokeLinecap="round" />
    </svg>
  )
}

export function PromoShieldIllustration() {
  return (
    <svg
      viewBox="0 0 112 88"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className="h-20 w-28 shrink-0 drop-shadow-md"
      aria-hidden="true"
    >
      <rect x="10" y="10" width="76" height="62" rx="12" fill="#ffffff" fillOpacity="0.16" stroke="#ddd6fe" strokeOpacity="0.45" />
      <rect x="20" y="22" width="40" height="6" rx="3" fill="#ffffff" fillOpacity="0.85" />
      <rect x="20" y="34" width="54" height="5" rx="2.5" fill="#e9d5ff" fillOpacity="0.7" />
      <rect x="20" y="45" width="44" height="5" rx="2.5" fill="#e9d5ff" fillOpacity="0.55" />
      <circle cx="84" cy="56" r="18" fill="#1e1b4b" fillOpacity="0.85" stroke="#c4b5fd" strokeWidth="1.5" />
      <path d="M77 56l4.5 4.5 9.5-9.5" stroke="#34d399" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}
