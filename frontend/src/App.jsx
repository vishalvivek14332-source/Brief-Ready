import { lazy, Suspense } from 'react'
import { Loader2 } from 'lucide-react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AppShell from './components/AppShell'
import ProtectedRoute from './components/ProtectedRoute'
import { AnalysisProvider } from './hooks/useAnalysis'
import { AuthProvider } from './hooks/useAuth'

const AnalysisResultsPage = lazy(() => import('./pages/AnalysisResultsPage'))
const ClarificationQuestionsPage = lazy(() => import('./pages/ClarificationQuestionsPage'))
const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const DeliverablesPage = lazy(() => import('./pages/DeliverablesPage'))
const LandingPage = lazy(() => import('./pages/LandingPage'))
const LoginPage = lazy(() => import('./pages/LoginPage'))
const MyAnalysesPage = lazy(() => import('./pages/MyAnalysesPage'))
const NewAnalysisPage = lazy(() => import('./pages/NewAnalysisPage'))
const ProjectBriefPage = lazy(() => import('./pages/ProjectBriefPage'))
const SettingsPage = lazy(() => import('./pages/SettingsPage'))
const SignupPage = lazy(() => import('./pages/SignupPage'))

function PageFallback({ fullScreen = false }) {
  return (
    <div
      className={`flex items-center justify-center ${
        fullScreen ? 'min-h-screen bg-[#f5f4ff]' : 'min-h-[320px]'
      }`}
    >
      <div className="flex items-center gap-2.5 rounded-2xl border border-slate-200/80 bg-white px-5 py-3 text-sm font-medium text-slate-600 shadow-card">
        <Loader2 className="h-4 w-4 animate-spin text-brand-600" />
        Loading workspace...
      </div>
    </div>
  )
}

function ProtectedApp({ children }) {
  return (
    <ProtectedRoute>
      <AppShell>
        <Suspense fallback={<PageFallback />}>{children}</Suspense>
      </AppShell>
    </ProtectedRoute>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <AnalysisProvider>
        <BrowserRouter>
          <Routes>
            <Route
              path="/login"
              element={
                <Suspense fallback={<PageFallback fullScreen />}>
                  <LoginPage />
                </Suspense>
              }
            />
            <Route
              path="/signup"
              element={
                <Suspense fallback={<PageFallback fullScreen />}>
                  <SignupPage />
                </Suspense>
              }
            />
            <Route
              path="/"
              element={
                <ProtectedApp>
                  <DashboardPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/dashboard"
              element={
                <ProtectedApp>
                  <DashboardPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/landing"
              element={
                <ProtectedApp>
                  <LandingPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/analyze"
              element={
                <ProtectedApp>
                  <NewAnalysisPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/analyses"
              element={
                <ProtectedApp>
                  <MyAnalysesPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/results"
              element={
                <ProtectedApp>
                  <AnalysisResultsPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/brief"
              element={
                <ProtectedApp>
                  <ProjectBriefPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/deliverables"
              element={
                <ProtectedApp>
                  <DeliverablesPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/questions"
              element={
                <ProtectedApp>
                  <ClarificationQuestionsPage />
                </ProtectedApp>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedApp>
                  <SettingsPage />
                </ProtectedApp>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AnalysisProvider>
    </AuthProvider>
  )
}
