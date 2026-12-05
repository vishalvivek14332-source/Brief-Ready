export const NOTIFICATION_CATEGORY_KEYS = {
  complete: 'notifyComplete',
  warnings: 'notifyWarnings',
  deliverables: 'notifyDeliverables',
  questions: 'notifyQuestions',
  general: 'notifyGeneral',
}

export function buildNotifications(
  records = [],
  uiSettings = {},
  notifState = { readIds: [], dismissedIds: [] }
) {
  const readSet = new Set(notifState.readIds || [])
  const dismissedSet = new Set(notifState.dismissedIds || [])
  const items = []

  for (const rec of records) {
    const title = rec?.analysis?.project_title || 'Untitled Analysis'
    const confirmedCount = rec?.analysis?.confirmed_requirements?.length || 0
    const unclearCount = rec?.analysis?.unclear_requirements?.length || 0
    const vagueCount = rec?.analysis?.vague_terms?.length || 0
    const contradictionCount = rec?.analysis?.contradictions?.length || 0

    if (uiSettings.notifyComplete !== false) {
      const id = `complete:${rec.id}`
      if (!dismissedSet.has(id)) {
        items.push({
          id,
          category: 'complete',
          record: rec,
          route: '/results',
          title: `Analysis completed: ${title}`,
          detail: `${confirmedCount} confirmed · ${unclearCount} unclear`,
          read: readSet.has(id),
        })
      }
    }

    const warningTotal = unclearCount + vagueCount + contradictionCount
    if (uiSettings.notifyWarnings !== false && warningTotal > 0) {
      const id = `warnings:${rec.id}`
      if (!dismissedSet.has(id)) {
        items.push({
          id,
          category: 'warnings',
          record: rec,
          route: '/results',
          title: `Warnings in ${title}`,
          detail: `${unclearCount} unclear · ${vagueCount} vague terms${
            contradictionCount > 0 ? ` · ${contradictionCount} contradictions` : ''
          }`,
          read: readSet.has(id),
        })
      }
    }

    const pendingDeliverables = (rec?.deliverables || []).filter(
      (d) => d.status !== 'completed'
    ).length
    if (uiSettings.notifyDeliverables !== false && pendingDeliverables > 0) {
      const id = `deliverables:${rec.id}`
      if (!dismissedSet.has(id)) {
        items.push({
          id,
          category: 'deliverables',
          record: rec,
          route: '/deliverables',
          title: `${pendingDeliverables} pending deliverable${
            pendingDeliverables === 1 ? '' : 's'
          }`,
          detail: title,
          read: readSet.has(id),
        })
      }
    }

    const questions = rec?.analysis?.clarification_questions || []
    const pendingQuestions = questions.filter(
      (_, idx) => rec?.questionStates?.[idx]?.status !== 'answered'
    ).length
    if (uiSettings.notifyQuestions !== false && pendingQuestions > 0) {
      const id = `questions:${rec.id}`
      if (!dismissedSet.has(id)) {
        items.push({
          id,
          category: 'questions',
          record: rec,
          route: '/questions',
          title: `${pendingQuestions} clarification question${
            pendingQuestions === 1 ? '' : 's'
          } pending`,
          detail: title,
          read: readSet.has(id),
        })
      }
    }
  }

  const unreadCount = items.filter((n) => !n.read).length
  return { notifications: items, unreadCount }
}
