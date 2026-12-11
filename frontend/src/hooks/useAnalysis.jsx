import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import {
  createAnalysisRecord,
  deleteAllAnalysisRecords,
  deleteAnalysisRecord,
  fetchAnalyses,
  formatApiError,
  updateAnalysisRecord,
} from '../services/api'
import { buildNotifications } from '../utils/notifications'
import {
  clearLegacyGlobalAnalyses,
  clearUserLocalCache,
  loadActiveAnalysisId,
  loadNotificationState,
  loadUserUiSettings,
  saveActiveAnalysisId,
  saveNotificationState,
  saveUserUiSettings,
} from '../utils/storage'
import { useAuth } from './useAuth'

const AnalysisContext = createContext(null)

const DEFAULT_SETTINGS = {
  theme: 'light',
  compactSidebar: false,
  defaultAnalysisType: 'standard',
  language: 'English',
  notifyComplete: true,
  notifyWarnings: true,
  notifyDeliverables: true,
  notifyQuestions: true,
  notifyGeneral: true,
}

function applyThemeToDom(theme) {
  const prefersDark =
    typeof window !== 'undefined' &&
    window.matchMedia &&
    window.matchMedia('(prefers-color-scheme: dark)').matches
  const isDark = theme === 'dark' || (theme === 'system' && prefersDark)
  if (typeof document !== 'undefined') {
    document.documentElement.classList.toggle('dark', isDark)
  }
}

export function AnalysisProvider({ children }) {
  const { user } = useAuth()
  const [activeRecord, setActiveRecord] = useState(null)
  const [recentRecords, setRecentRecords] = useState([])
  const [totalRecords, setTotalRecords] = useState(0)
  const [analysesLoading, setAnalysesLoading] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [syncError, setSyncError] = useState(null)
  const [uiSettings, setUiSettings] = useState(() =>
    loadUserUiSettings(user?.id, DEFAULT_SETTINGS)
  )
  const [notifState, setNotifState] = useState(() => loadNotificationState(user?.id))
  const PAGE_SIZE = 20

  useEffect(() => {
    applyThemeToDom(uiSettings.theme || 'light')
    if (uiSettings.theme !== 'system' || !window.matchMedia) return undefined
    const mq = window.matchMedia('(prefers-color-scheme: dark)')
    const listener = () => applyThemeToDom('system')
    mq.addEventListener('change', listener)
    return () => mq.removeEventListener('change', listener)
  }, [uiSettings.theme])

  // Load only the authenticated user's analyses, settings & notification state; clear immediately on logout or account switch
  useEffect(() => {
    clearLegacyGlobalAnalyses()
    setActiveRecord(null)
    setRecentRecords([])
    setTotalRecords(0)
    setSyncError(null)
    setUiSettings(loadUserUiSettings(user?.id, DEFAULT_SETTINGS))
    setNotifState(loadNotificationState(user?.id))

    if (!user?.id) {
      setAnalysesLoading(false)
      return undefined
    }

    let cancelled = false
    setAnalysesLoading(true)

    fetchAnalyses({ limit: PAGE_SIZE, offset: 0 })
      .then((data) => {
        if (cancelled) return
        const records = Array.isArray(data?.analyses) ? data.analyses : []
        setRecentRecords(records)
        setTotalRecords(typeof data?.total === 'number' ? data.total : records.length)
        const preferredId = loadActiveAnalysisId(user.id)
        const matched =
          (preferredId && records.find((r) => r.id === preferredId)) ||
          records[0] ||
          null
        setActiveRecord(matched)
        if (matched) {
          saveActiveAnalysisId(user.id, matched.id)
        }
      })
      .catch((err) => {
        if (cancelled) return
        setSyncError(formatApiError(err))
      })
      .finally(() => {
        if (!cancelled) {
          setAnalysesLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [user?.id])

  const resetUiSettings = () => {
    setUiSettings(DEFAULT_SETTINGS)
    saveUserUiSettings(user?.id, DEFAULT_SETTINGS)
  }

  const updateSettings = (partial) => {
    const updated = { ...uiSettings, ...partial }
    setUiSettings(updated)
    saveUserUiSettings(user?.id, updated)
  }

  const { notifications, unreadCount: unreadNotificationCount } = useMemo(
    () => buildNotifications(recentRecords, uiSettings, notifState),
    [recentRecords, uiSettings, notifState]
  )

  const markNotificationRead = (notifId) => {
    if (!user?.id || !notifId) return
    setNotifState((prev) => {
      if (prev.readIds.includes(notifId)) return prev
      const next = { ...prev, readIds: [...prev.readIds, notifId] }
      saveNotificationState(user.id, next)
      return next
    })
  }

  const markAllNotificationsRead = () => {
    if (!user?.id) return
    setNotifState((prev) => {
      const merged = Array.from(
        new Set([...prev.readIds, ...notifications.map((n) => n.id)])
      )
      const next = { ...prev, readIds: merged }
      saveNotificationState(user.id, next)
      return next
    })
  }

  const dismissNotification = (notifId) => {
    if (!user?.id || !notifId) return
    setNotifState((prev) => {
      if (prev.dismissedIds.includes(notifId)) return prev
      const next = {
        ...prev,
        dismissedIds: [...prev.dismissedIds, notifId],
      }
      saveNotificationState(user.id, next)
      return next
    })
  }

  const setNewAnalysis = async (sourceText, analysisData, analysisType = 'standard') => {
    setSyncError(null)
    const deliverables = (analysisData.deliverables || []).map((d, idx) => ({
      id: `del-${idx}`,
      ...d,
      status: d.status || 'pending',
    }))

    const payload = {
      analysisType,
      sourceText,
      analysis: analysisData,
      editedBrief: analysisData.project_brief || null,
      deliverables,
      questionStates: {},
    }

    const data = await createAnalysisRecord(payload)
    const savedRecord = data.record
    setActiveRecord(savedRecord)
    setRecentRecords((prev) => [savedRecord, ...prev.filter((r) => r.id !== savedRecord.id)])
    setTotalRecords((prev) => prev + 1)
    if (user?.id) {
      saveActiveAnalysisId(user.id, savedRecord.id)
    }
    return savedRecord
  }

  const loadMoreAnalyses = async () => {
    if (!user?.id || loadingMore || recentRecords.length >= totalRecords) return
    setLoadingMore(true)
    setSyncError(null)
    try {
      const data = await fetchAnalyses({
        limit: PAGE_SIZE,
        offset: recentRecords.length,
      })
      const nextBatch = Array.isArray(data?.analyses) ? data.analyses : []
      setTotalRecords(typeof data?.total === 'number' ? data.total : totalRecords)
      setRecentRecords((prev) => {
        const seen = new Set(prev.map((r) => r.id))
        const unique = nextBatch.filter((r) => !seen.has(r.id))
        return [...prev, ...unique]
      })
    } catch (err) {
      setSyncError(formatApiError(err))
    } finally {
      setLoadingMore(false)
    }
  }

  const selectRecentAnalysis = (record) => {
    setActiveRecord(record)
    if (user?.id && record?.id) {
      saveActiveAnalysisId(user.id, record.id)
    }
  }

  const syncRecordPatch = async (recordId, patchPayload, optimisticRecord, prevRecord) => {
    setSyncError(null)
    setActiveRecord(optimisticRecord)
    setRecentRecords((prev) =>
      prev.map((r) => (r.id === recordId ? optimisticRecord : r))
    )
    try {
      const data = await updateAnalysisRecord(recordId, patchPayload)
      const authoritative = data.record
      setActiveRecord((cur) => (cur?.id === recordId ? authoritative : cur))
      setRecentRecords((prev) =>
        prev.map((r) => (r.id === recordId ? authoritative : r))
      )
      return true
    } catch (err) {
      setSyncError(formatApiError(err))
      if (prevRecord) {
        setActiveRecord((cur) => (cur?.id === recordId ? prevRecord : cur))
        setRecentRecords((prev) =>
          prev.map((r) => (r.id === recordId ? prevRecord : r))
        )
      }
      return false
    }
  }

  const updateEditedBrief = (updatedBrief) => {
    if (!activeRecord) return Promise.resolve(false)
    const prevRecord = activeRecord
    const optimistic = { ...activeRecord, editedBrief: updatedBrief }
    return syncRecordPatch(
      activeRecord.id,
      { editedBrief: updatedBrief },
      optimistic,
      prevRecord
    )
  }

  const toggleDeliverableStatus = (deliverableId) => {
    if (!activeRecord) return
    const prevRecord = activeRecord
    const updatedDeliverables = activeRecord.deliverables.map((item) =>
      item.id === deliverableId
        ? {
            ...item,
            status: item.status === 'completed' ? 'pending' : 'completed',
          }
        : item
    )
    const optimistic = { ...activeRecord, deliverables: updatedDeliverables }
    syncRecordPatch(
      activeRecord.id,
      { deliverables: updatedDeliverables },
      optimistic,
      prevRecord
    )
  }

  const updateQuestionState = (questionIndex, status, answerText = '') => {
    if (!activeRecord) return
    const prevRecord = activeRecord
    const existing = activeRecord.questionStates || {}
    const updatedStates = {
      ...existing,
      [questionIndex]: {
        status,
        answerText,
        updatedAt: new Date().toISOString(),
      },
    }
    const optimistic = { ...activeRecord, questionStates: updatedStates }
    syncRecordPatch(
      activeRecord.id,
      { questionStates: updatedStates },
      optimistic,
      prevRecord
    )
  }

  const updateConflictStatus = (conflictKey, status) => {
    if (!activeRecord) return
    const prevRecord = activeRecord
    const existing = activeRecord.conflictStates || {}
    const updatedStates = {
      ...existing,
      [conflictKey]: {
        status,
        updatedAt: new Date().toISOString(),
      },
    }
    const optimistic = { ...activeRecord, conflictStates: updatedStates }
    syncRecordPatch(
      activeRecord.id,
      { conflictStates: updatedStates },
      optimistic,
      prevRecord
    )
  }

  const deleteSingleAnalysis = async (analysisId) => {
    setSyncError(null)
    try {
      await deleteAnalysisRecord(analysisId)
      const remaining = recentRecords.filter((r) => r.id !== analysisId)
      setRecentRecords(remaining)
      setTotalRecords((prev) => Math.max(0, prev - 1))
      if (activeRecord?.id === analysisId) {
        const nextActive = remaining[0] || null
        setActiveRecord(nextActive)
        if (user?.id) {
          saveActiveAnalysisId(user.id, nextActive?.id || null)
        }
      }
    } catch (err) {
      setSyncError(formatApiError(err))
    }
  }

  const clearAllHistory = async () => {
    setSyncError(null)
    try {
      await deleteAllAnalysisRecords()
      clearUserLocalCache(user?.id)
      setActiveRecord(null)
      setRecentRecords([])
      setTotalRecords(0)
      setNotifState({ readIds: [], dismissedIds: [] })
    } catch (err) {
      setSyncError(formatApiError(err))
    }
  }

  const hasMoreRecords = recentRecords.length < totalRecords

  return (
    <AnalysisContext.Provider
      value={{
        activeRecord,
        recentRecords,
        totalRecords,
        hasMoreRecords,
        analysesLoading,
        loadingMore,
        syncError,
        uiSettings,
        notifications,
        unreadNotificationCount,
        markNotificationRead,
        markAllNotificationsRead,
        dismissNotification,
        updateSettings,
        resetUiSettings,
        setNewAnalysis,
        selectRecentAnalysis,
        loadMoreAnalyses,
        updateEditedBrief,
        toggleDeliverableStatus,
        updateQuestionState,
        updateConflictStatus,
        deleteSingleAnalysis,
        clearAllHistory,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  )
}

export function useAnalysis() {
  const ctx = useContext(AnalysisContext)
  if (!ctx) {
    throw new Error('useAnalysis must be used within an AnalysisProvider')
  }
  return ctx
}
