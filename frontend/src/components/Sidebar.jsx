import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  CheckSquare,
  FileCheck2,
  FileText,
  HelpCircle,
  History,
  Home,
  LogOut,
  PlusSquare,
  Rocket,
  Settings,
  X,
} from 'lucide-react'
import { useAnalysis } from '../hooks/useAnalysis'
import { useAuth } from '../hooks/useAuth'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: Home, exactPaths: ['/'] },
  { to: '/analyze', label: 'New Analysis', icon: PlusSquare },
  { to: '/analyses', label: 'My Analyses', icon: History, alsoActive: ['/results'] },
  { to: '/brief', label: 'Project Brief', icon: FileText },
  { to: '/deliverables', label: 'Deliverables', icon: CheckSquare },
  { to: '/questions', label: 'Clarification Questions', icon: HelpCircle },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export default function Sidebar({ mobileOpen, onClose }) {
  const location = useLocation()
  const navigate = useNavigate()
  const { user, logout } = useAuth()
  const { uiSettings } = useAnalysis()
  const isAnalyzePage = location.pathname === '/analyze'

  const handleLogout = async () => {
    onClose()
    await logout()
    navigate('/login', { replace: true })
  }

  const displayName = user?.full_name || 'BriefReady User'
  const initials = displayName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0].toUpperCase())
    .join('')

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-950/55 backdrop-blur-xs lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`sidebar-bg fixed inset-y-0 left-0 z-50 flex h-screen flex-col justify-between overflow-hidden border-r border-white/10 px-4 py-4 text-slate-200 transition-all duration-200 motion-reduce:transition-none lg:static lg:h-full lg:shrink-0 lg:translate-x-0 ${
          uiSettings.compactSidebar ? 'w-56' : 'w-64'
        } ${mobileOpen ? 'translate-x-0' : '-translate-x-full'}`}
      >
        <div className="flex min-h-0 flex-1 flex-col gap-5">
          {/* Brand */}
          <div className="flex items-center justify-between px-1.5">
            <Link to="/" onClick={onClose} className="group flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#8b5cf6] to-[#6d28d9] text-white shadow-lg shadow-purple-900/40 ring-1 ring-white/20 transition-transform group-hover:scale-105">
                <FileCheck2 className="h-5 w-5" />
              </div>
              <div>
                <p className="text-lg font-bold leading-none tracking-tight text-white">
                  Brief<span className="text-[#c4b5fd]">Ready</span>
                </p>
                <p className="mt-1 text-[10px] font-medium tracking-wide text-purple-200/70">
                  AI Scope Intelligence
                </p>
              </div>
            </Link>
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
              aria-label="Close sidebar"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {/* Nav Links */}
          <nav className="flex-1 space-y-1 overflow-y-auto pr-0.5" aria-label="Main navigation">
            {NAV_ITEMS.map(({ to, label, icon: Icon, alsoActive, exactPaths }) => {
              const forceActive =
                alsoActive?.some((p) => location.pathname.startsWith(p)) ||
                exactPaths?.includes(location.pathname)
              return (
                <NavLink
                  key={to}
                  to={to}
                  onClick={onClose}
                  className={({ isActive }) => {
                    const active = isActive || forceActive
                    return `group relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-150 motion-reduce:transition-none ${
                      active
                        ? 'bg-gradient-to-r from-[#6d28d9] to-[#7c3aed] text-white shadow-md shadow-purple-950/50 ring-1 ring-white/15'
                        : 'text-slate-300 hover:bg-white/8 hover:text-white'
                    }`
                  }}
                >
                  <Icon className="h-4 w-4 shrink-0 transition-transform group-hover:scale-105" />
                  <span className="truncate">{label}</span>
                </NavLink>
              )
            })}
          </nav>
        </div>

        {/* Bottom Promo, Profile & Sign Out */}
        <div className="shrink-0 space-y-2.5 pt-3">
          <div className="promo-card-bg relative overflow-hidden rounded-2xl p-3.5 text-center shadow-lg ring-1 ring-white/15">
            <div
              aria-hidden="true"
              className="pointer-events-none absolute -right-6 -top-6 h-20 w-20 rounded-full bg-white/15 blur-lg"
            />
            <div className="mx-auto mb-2.5 flex h-9 w-9 items-center justify-center rounded-xl bg-white/15 text-white ring-1 ring-white/20">
              <Rocket className="h-4 w-4" />
            </div>
            <p className="text-sm font-semibold text-white">Analyze Smarter</p>
            <p className="mt-1 text-xs leading-relaxed text-purple-100/90">
              Evidence-backed project briefs in seconds.
            </p>
            <Link
              to={isAnalyzePage ? '/dashboard' : '/analyze'}
              onClick={onClose}
              className="mt-3 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-white/20 px-3 py-2 text-xs font-semibold text-white backdrop-blur transition-colors hover:bg-white/30"
            >
              {isAnalyzePage ? 'Back to Dashboard' : 'Start New Analysis'}
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {user && (
            <Link
              to="/settings?tab=account"
              onClick={onClose}
              className="flex items-center gap-2.5 rounded-xl border border-white/10 bg-white/5 px-3 py-2 transition-colors hover:bg-white/10"
            >
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#8b5cf6] to-[#6d28d9] text-xs font-bold text-white">
                {initials}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-semibold text-white">
                  {displayName}
                </p>
                <p className="truncate text-[10px] text-slate-400">{user.email}</p>
              </div>
            </Link>
          )}

          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3.5 py-2 text-sm font-medium text-slate-400 transition-colors hover:bg-white/5 hover:text-white"
          >
            <LogOut className="h-4 w-4" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>
    </>
  )
}
