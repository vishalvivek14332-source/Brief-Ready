import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Bell, Check, ChevronDown, LogOut, Menu, Palette, Search, User, X } from 'lucide-react'
import { useAnalysis } from '../hooks/useAnalysis'
import { useAuth } from '../hooks/useAuth'

export default function TopBar({ onOpenMobileNav }) {
  const navigate = useNavigate()
  const searchInputRef = useRef(null)
  const {
    recentRecords,
    selectRecentAnalysis,
    notifications,
    unreadNotificationCount,
    markNotificationRead,
    markAllNotificationsRead,
    dismissNotification,
  } = useAnalysis()
  const { user, logout } = useAuth()
  const [query, setQuery] = useState('')
  const [showNotifs, setShowNotifs] = useState(false)
  const [showProfileMenu, setShowProfileMenu] = useState(false)

  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        searchInputRef.current?.focus()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const matchingRecords = query.trim()
    ? recentRecords.filter((rec) =>
        rec.analysis.project_title.toLowerCase().includes(query.trim().toLowerCase())
      )
    : []

  const displayName = user?.full_name || 'BriefReady User'
  const initials = displayName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0].toUpperCase())
    .join('')

  return (
    <header className="relative z-30 shrink-0 border-b border-slate-200/70 bg-[#f5f4ff]/95 px-4 py-3 backdrop-blur-md sm:px-6">
      <div className="flex items-center justify-between gap-4">
        <div className="flex flex-1 items-center gap-3">
          <button
            type="button"
            onClick={onOpenMobileNav}
            className="inline-flex items-center justify-center rounded-xl border border-slate-200 bg-white p-2 text-slate-600 shadow-sm hover:bg-slate-50 lg:hidden"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" />
          </button>

          <div className="relative w-full max-w-md">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              ref={searchInputRef}
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && query.trim()) {
                  navigate(`/analyses?q=${encodeURIComponent(query.trim())}`)
                  setQuery('')
                }
              }}
              placeholder="Search analyses..."
              aria-label="Search analyses"
              className="w-full rounded-full border border-slate-200/90 bg-white py-2 pl-10 pr-20 text-sm text-slate-800 shadow-xs transition-all placeholder:text-slate-400 focus:border-brand-400 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
            />
            <kbd className="pointer-events-none absolute right-3 top-1/2 hidden -translate-y-1/2 rounded-md border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] font-semibold text-slate-400 sm:inline-block">
              Ctrl + K
            </kbd>

            {query.trim() && (
              <div className="absolute left-0 right-0 top-full z-40 mt-1.5 rounded-2xl border border-slate-200 bg-white p-2 shadow-elevated">
                {matchingRecords.length === 0 ? (
                  <p className="px-3 py-2 text-xs text-slate-500">
                    No local analyses match &ldquo;{query}&rdquo;.
                  </p>
                ) : (
                  matchingRecords.map((rec) => (
                    <button
                      key={rec.id}
                      type="button"
                      onClick={() => {
                        selectRecentAnalysis(rec)
                        setQuery('')
                        navigate('/results')
                      }}
                      className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-xs transition-colors hover:bg-brand-50"
                    >
                      <span className="font-medium text-slate-800">
                        {rec.analysis.project_title}
                      </span>
                      <span className="text-slate-400">
                        {rec.analysis.confirmed_requirements.length} confirmed
                      </span>
                    </button>
                  ))
                )}
              </div>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2.5 sm:gap-3">
          {/* Notifications */}
          <div className="relative">
            <button
              type="button"
              onClick={() => {
                setShowNotifs((prev) => !prev)
                setShowProfileMenu(false)
              }}
              className="relative flex h-9 w-9 items-center justify-center rounded-full border border-slate-200 bg-white text-slate-600 shadow-xs transition-all hover:border-brand-300 hover:text-brand-600"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadNotificationCount > 0 && (
                <span
                  data-testid="notif-badge"
                  className="absolute -right-0.5 -top-0.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white ring-2 ring-white"
                >
                  {unreadNotificationCount}
                </span>
              )}
            </button>

            {showNotifs && (
              <div className="absolute right-0 top-full z-40 mt-2 w-80 rounded-2xl border border-slate-200 bg-white p-3.5 shadow-elevated">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-bold text-slate-900">Notifications</p>
                  <div className="flex items-center gap-2">
                    {unreadNotificationCount > 0 && (
                      <button
                        type="button"
                        onClick={markAllNotificationsRead}
                        className="text-[11px] font-semibold text-brand-600 hover:underline"
                      >
                        Mark all read
                      </button>
                    )}
                    <span className="rounded-full bg-brand-50 px-2 py-0.5 text-[10px] font-semibold text-brand-700">
                      {unreadNotificationCount} unread
                    </span>
                  </div>
                </div>
                {notifications.length === 0 ? (
                  <p className="mt-2.5 text-xs text-slate-500">
                    No active notifications matching your preferences.
                  </p>
                ) : (
                  <div className="mt-2.5 max-h-72 space-y-1.5 overflow-y-auto pr-0.5">
                    {notifications.slice(0, 8).map((item) => (
                      <div
                        key={item.id}
                        className={`flex items-start justify-between gap-2 rounded-xl p-2.5 text-xs transition-colors ${
                          item.read ? 'bg-slate-50/70 opacity-80' : 'bg-brand-50/50'
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => {
                            markNotificationRead(item.id)
                            selectRecentAnalysis(item.record)
                            setShowNotifs(false)
                            navigate(item.route)
                          }}
                          className="min-w-0 flex-1 text-left"
                        >
                          <p className="truncate font-semibold text-slate-800">
                            {!item.read && (
                              <span
                                aria-hidden="true"
                                className="mr-1.5 inline-block h-1.5 w-1.5 rounded-full bg-brand-600 align-middle"
                              />
                            )}
                            {item.title}
                          </p>
                          <p className="mt-0.5 truncate text-[11px] text-slate-500">
                            {item.detail}
                          </p>
                        </button>
                        <div className="flex shrink-0 items-center gap-1">
                          {!item.read && (
                            <button
                              type="button"
                              onClick={() => markNotificationRead(item.id)}
                              className="rounded-lg p-1 text-slate-400 hover:bg-white hover:text-brand-600"
                              aria-label={`Mark ${item.title} as read`}
                            >
                              <Check className="h-3.5 w-3.5" />
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => dismissNotification(item.id)}
                            className="rounded-lg p-1 text-slate-400 hover:bg-white hover:text-rose-600"
                            aria-label={`Dismiss ${item.title}`}
                          >
                            <X className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Profile Dropdown */}
          <div className="relative">
            <button
              type="button"
              onClick={() => {
                setShowProfileMenu((prev) => !prev)
                setShowNotifs(false)
              }}
              className="flex items-center gap-2 rounded-full border border-slate-200 bg-white py-1 pl-1 pr-3 shadow-xs transition-all hover:border-brand-300"
            >
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-[#7c3aed] to-[#5b21b6] text-xs font-bold text-white">
                {initials || 'BR'}
              </span>
              <span className="hidden text-xs font-semibold text-slate-800 sm:inline">
                {displayName}
              </span>
              <ChevronDown className="hidden h-3.5 w-3.5 text-slate-400 sm:inline" />
            </button>

            {showProfileMenu && (
              <div className="absolute right-0 top-full z-40 mt-2 w-56 rounded-2xl border border-slate-200 bg-white p-2 shadow-elevated">
                {user && (
                  <div className="border-b border-slate-100 px-3 py-2">
                    <p className="truncate text-xs font-bold text-slate-900">
                      {user.full_name}
                    </p>
                    <p className="truncate text-[11px] text-slate-500">
                      {user.email}
                    </p>
                  </div>
                )}
                <div className="mt-1 space-y-0.5">
                  <button
                    type="button"
                    onClick={() => {
                      setShowProfileMenu(false)
                      navigate('/settings?tab=account')
                    }}
                    className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-xs font-medium text-slate-700 hover:bg-brand-50 hover:text-brand-700"
                  >
                    <User className="h-3.5 w-3.5" />
                    Account Settings
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setShowProfileMenu(false)
                      navigate('/settings?tab=appearance')
                    }}
                    className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-xs font-medium text-slate-700 hover:bg-brand-50 hover:text-brand-700"
                  >
                    <Palette className="h-3.5 w-3.5" />
                    Appearance &amp; Theme
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      setShowProfileMenu(false)
                      await logout()
                      navigate('/login', { replace: true })
                    }}
                    className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-xs font-medium text-rose-600 hover:bg-rose-50"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    Sign Out
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}
