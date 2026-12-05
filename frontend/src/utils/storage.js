const LEGACY_ACTIVE_ANALYSIS_KEY = 'briefready_active_analysis'
const LEGACY_RECENT_ANALYSES_KEY = 'briefready_recent_analyses'
const ACTIVE_ID_PREFIX = 'briefready_active_analysis_id_'
const NOTIF_STATE_PREFIX = 'briefready_notif_state_'
const USER_SETTINGS_PREFIX = 'briefready_ui_settings_'

export function clearLegacyGlobalAnalyses() {
  try {
    localStorage.removeItem(LEGACY_ACTIVE_ANALYSIS_KEY)
    localStorage.removeItem(LEGACY_RECENT_ANALYSES_KEY)
  } catch {
    // Ignore storage errors
  }
}

export function saveActiveAnalysisId(userId, analysisId) {
  if (!userId) return
  try {
    if (analysisId) {
      localStorage.setItem(`${ACTIVE_ID_PREFIX}${userId}`, String(analysisId))
    } else {
      localStorage.removeItem(`${ACTIVE_ID_PREFIX}${userId}`)
    }
  } catch {
    // Ignore storage quota errors
  }
}

export function loadActiveAnalysisId(userId) {
  if (!userId) return null
  try {
    return localStorage.getItem(`${ACTIVE_ID_PREFIX}${userId}`)
  } catch {
    return null
  }
}

export function loadNotificationState(userId) {
  if (!userId) return { readIds: [], dismissedIds: [] }
  try {
    const raw = localStorage.getItem(`${NOTIF_STATE_PREFIX}${userId}`)
    if (!raw) return { readIds: [], dismissedIds: [] }
    const parsed = JSON.parse(raw)
    return {
      readIds: Array.isArray(parsed.readIds) ? parsed.readIds : [],
      dismissedIds: Array.isArray(parsed.dismissedIds) ? parsed.dismissedIds : [],
    }
  } catch {
    return { readIds: [], dismissedIds: [] }
  }
}

export function saveNotificationState(userId, state) {
  if (!userId) return
  try {
    localStorage.setItem(`${NOTIF_STATE_PREFIX}${userId}`, JSON.stringify(state))
  } catch {
    // Ignore storage quota errors
  }
}

export function loadUserUiSettings(userId, defaultSettings) {
  try {
    if (userId) {
      const userRaw = localStorage.getItem(`${USER_SETTINGS_PREFIX}${userId}`)
      if (userRaw) {
        return { ...defaultSettings, ...JSON.parse(userRaw) }
      }
    }
    const globalRaw = localStorage.getItem('briefready_ui_settings')
    return globalRaw ? { ...defaultSettings, ...JSON.parse(globalRaw) } : defaultSettings
  } catch {
    return defaultSettings
  }
}

export function saveUserUiSettings(userId, settings) {
  try {
    if (userId) {
      localStorage.setItem(`${USER_SETTINGS_PREFIX}${userId}`, JSON.stringify(settings))
    } else {
      localStorage.setItem('briefready_ui_settings', JSON.stringify(settings))
    }
  } catch {
    // Ignore storage quota errors
  }
}

export function clearUserLocalCache(userId) {
  clearLegacyGlobalAnalyses()
  if (!userId) return
  try {
    localStorage.removeItem(`${ACTIVE_ID_PREFIX}${userId}`)
    localStorage.removeItem(`${NOTIF_STATE_PREFIX}${userId}`)
  } catch {
    // Ignore storage errors
  }
}
