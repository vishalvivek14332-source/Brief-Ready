import { useState } from 'react'
import Sidebar from './Sidebar'
import TopBar from './TopBar'

export default function AppShell({ children }) {
  const [mobileOpen, setMobileOpen] = useState(false)

  return (
    <div className="flex h-screen overflow-hidden bg-[#f5f4ff] text-slate-900">
      <Sidebar mobileOpen={mobileOpen} onClose={() => setMobileOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <TopBar onOpenMobileNav={() => setMobileOpen(true)} />
        <main
          id="app-main-scroll"
          className="flex-1 overflow-y-auto px-4 py-3.5 sm:px-6 lg:px-7"
        >
          {children}
        </main>
      </div>
    </div>
  )
}
